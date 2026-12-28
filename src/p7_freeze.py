"""P7: check our dataset for leaks and mistakes, then freeze it.

    .venv/bin/python src/p7_freeze.py              # check only, run it any time (also half-way)
    .venv/bin/python src/p7_freeze.py --freeze     # write the final files; refuses while any STOP or TO DO is left
    .venv/bin/python src/p7_freeze.py --verify     # later: are the frozen files still unchanged?

STOP  = a real problem (leak, wrong card, no consent ...)      -> must be fixed
TO DO = work not finished (not recorded, not typed, unsettled) -> must be finished
LOOK  = worth a listen or a read; does not block

Full report (has transcripts, stays private): data/private/p7_report.md
Frozen data (private): data/private/frozen/{train,dev,test}.tsv + audio/*.flac, same format as the SPRING manifests, so
src/train_stage1.py and src/transcribe.py can read them.   Public summary (no transcripts): results/dataset_freeze.md

To leave a clip out on purpose: add a line "SPK_021_07<TAB>reason" to data/private/transcripts/excluded.tsv
A speaker who will not finish (D-063): set status in data/speaker_sheet.csv to
  dropped  -> no longer required; any clips they made are left out (listed in the report)
  partial  -> the clips they recorded are kept; the missing clips no longer block the freeze
Test answer key: the text saved by "final"; if nobody disagreed, the text both typists wrote.
"""
import argparse
import collections
import csv
import hashlib
import json
import re
import sys
from datetime import date
from pathlib import Path

import p6_prepare as p6
from asr_metrics import Glossary, Relaxer
from tanglish_tags import utterance_stats
from text_norm import check_rules, normalize
from transcribe_app import load_typed

ROOT = p6.ROOT
OUT = ROOT / "data/private/frozen"
REPORT = ROOT / "data/private/p7_report.md"
SUMMARY = ROOT / "results/dataset_freeze.md"
SPRING = ROOT / "data/spring/manifests/train_pool.tsv"
GLOSS = ROOT / "data/glossary/glossary_v1.csv"
SPLITS = ("train", "dev", "test")
# Read by hand: ordinary words that only look like a held-out word. அடங்கலைன்னா = "if it does not subside" (verb).
NOT_THE_WORD = {"அடங்கலைன்னா"}
SIMILAR, MAX_SEC, MAX_TOK = 0.80, 30.0, 440
DECODE_WARN = 200            # D-064: frozen decoding stops at 225 new tokens
CLIPS_PER_SPEAKER = 20
COLS = ["utt_id", "wav_id", "start", "end", "dur", "n_tokens", "drop_reason", "text", "raw_text", "split", "speaker",
        "card_id", "pool", "room", "gender", "device", "terms"]


# ---------------------------------------------------------------- unseen words

def _toks(text):
    return normalize(text).replace("-", " ").lower().split()


class Unseen:
    """Finds held-out words, also in lower case, without the hyphen, with a Tamil ending, or spelled in Tamil letters."""

    def __init__(self, rows):
        self.forms = []
        acronyms = set()
        for r in rows:
            if r["role"] == "seen":
                continue
            for f in [r["word"], *r["other_spellings"].split(";")]:
                if _toks(f):
                    self.forms.append((_toks(f), r["word"], r["role"]))
                acronyms |= {t for t in normalize(f).split() if t.isalpha() and t.isupper()}
        self.relax = Relaxer(acronyms, {})
        self.firsts = {f[0][:3] for f, _, _ in self.forms}

    @staticmethod
    def _same(want, got, last):
        if want == got:
            return True
        return last and not want.isascii() and got.startswith(want.rstrip("்"))    # அடங்கல் -> அடங்கலுக்கு

    def find(self, text):
        hits, plain = set(), [t for t in _toks(text) if t not in NOT_THE_WORD]
        for toks in (plain, self.relax(plain)[0]):
            for i, t in enumerate(toks):
                if t[:3] not in self.firsts:
                    continue
                for form, word, role in self.forms:
                    n = len(form)
                    if len(toks) - i >= n and all(self._same(form[k], toks[i + k], k == n - 1) for k in range(n)):
                        hits.add((word, role))
        return hits


# ---------------------------------------------------------------- checks: each returns a list of messages

def check_speakers_and_cards(clips, consent):
    out, spk, card = [], collections.defaultdict(set), collections.defaultdict(set)
    for c in clips:
        spk[c["speaker"]].add(c["split"])
        card[c["card_id"]].add(c["split"])
        if c["card_id"] != c["planned_card"]:
            out.append(f"{c['id']}: recorded card {c['card_id']}, planned {c['planned_card']}")
    out += [f"{s} is in two splits: {sorted(v)}" for s, v in spk.items() if len(v) > 1]
    out += [f"card {k} is in two splits: {sorted(v)}" for k, v in card.items() if len(v) > 1]
    out += [f"{s}: no research consent saved" for s in spk if consent.get(s) is not True]
    return out


def check_same_audio(clips):
    seen, out = {}, []
    for c in clips:
        if c["sha"] in seen:
            out.append(f"{c['id']} and {seen[c['sha']]} are the same audio")
        seen.setdefault(c["sha"], c["id"])
    return out


def check_unseen(clips, unseen, spring_texts=()):
    out = []
    for c in clips:
        for word, role in unseen.find(c["text"]):
            if c["split"] == "train" or (c["split"] == "dev" and role == "test_unseen"):
                out.append(f"{c['id']} ({c['split']}): held-out word `{word}` was spoken. "
                           "If you hear it, put the clip in excluded.tsv")
    n = collections.Counter(w for t in spring_texts for w, _ in unseen.find(t))
    return out + [f"SPRING train text has held-out word `{w}` {k} times" for w, k in n.items()]


def _grams(text):
    t = f"  {text}  "
    return {t[i:i + 3] for i in range(len(t) - 2)}


def check_similar(clips):
    """Same sentence in two splits -> stop; more than 80 % of letter-triples shared -> look."""
    stop, look = [], []
    g = [(c, _grams(c["text"])) for c in clips if c["text"]]
    for i, (a, ga) in enumerate(g):
        for b, gb in g[i + 1:]:
            if a["split"] == b["split"]:
                continue
            if a["text"] == b["text"]:
                stop.append(f"{a['id']} ({a['split']}) and {b['id']} ({b['split']}) have the same text: {a['text']}")
            elif 2 * min(len(ga), len(gb)) / (len(ga) + len(gb)) > SIMILAR:
                s = 2 * len(ga & gb) / (len(ga) + len(gb))
                if s > SIMILAR:
                    look.append(f"{a['id']} ({a['split']}) and {b['id']} ({b['split']}) are {100 * s:.0f} % alike")
    return stop, look


def check_text(clips):
    stop, look = [], []
    for c in clips:
        if not c["text"]:
            stop.append(f"{c['id']}: nothing is left after cleaning the text")
        if c["dur"] > MAX_SEC or c["n_tokens"] > MAX_TOK:
            stop.append(f"{c['id']}: too long for Whisper ({c['dur']:.1f} s, {c['n_tokens']} tokens)")
        elif c["n_tokens"] > DECODE_WARN:
            look.append(f"{c['id']}: {c['n_tokens']} reference tokens, close to the 225-token decoding cap (D-035); "
                        "a model output this long would be cut, counted as deletions (D-064)")
        look += [f"{c['id']}: {p}" for p in check_rules(c["raw_text"])]
        for part in filter(None, (x.strip() for x in c["must_say"].split("|"))):
            v = part.split()[-1]
            if re.search(r"\d", v) and v.lower() not in c["text"].lower():
                look.append(f"{c['id']}: card says {part}, transcript does not. Fine if the speaker said it differently")
    return stop, look


def pick_text(split, rows):
    """(raw text, None) or (None, what is still to do)."""
    if split != "test":
        if not rows:
            return None, "not typed"
        r = list(rows.values())[-1]
        return (None, "marked 'listen again later'") if r["unsure"] else (r["text"], None)
    if "final" in rows:
        return (None, "final text marked 'listen again later'") if rows["final"]["unsure"] else (rows["final"]["text"], None)
    if len(rows) < 2:
        return None, f"test clip typed by {len(rows)} of 2 people"
    if len({normalize(r["text"]) for r in rows.values()}) > 1:
        return None, "the two typists differ: settle it on the typing page as `final`"
    if any(r["unsure"] for r in rows.values()):
        return None, "marked 'listen again later'"
    return next(iter(rows.values()))["text"], None


# ---------------------------------------------------------------- collect, report, write

def excluded():
    f = p6.TRANS / "excluded.tsv"
    if not f.exists():
        return {}
    rows = [ln.split("\t", 1) for ln in f.read_text(encoding="utf-8").splitlines() if ln.strip()]
    bad = [r[0] for r in rows if len(r) < 2 or not r[1].strip()]
    if bad:
        sys.exit(f"excluded.tsv: write a reason after a tab for {bad}")
    return {r[0].strip(): r[1].strip() for r in rows}


def device(speaker_row):
    d = (speaker_row.get("phone_model") or "").lower()
    if any(w in d for w in ("airpod", "bluetooth", "buds")):
        return "bluetooth"
    return "laptop" if "laptop" in d or "mac" in d else "phone" if d else ""


def collect():
    from transformers import WhisperTokenizerFast
    tok = WhisperTokenizerFast.from_pretrained("openai/whisper-small", language="ta", task="transcribe")
    typed, skip, todo, ready = load_typed(), excluded(), [], []
    plan = {(r["speaker_id"], int(r["clip_no"])): r["card_id"] for r in p6._csv(ROOT / "data/cards/assignment.csv")}
    sheet = {r["speaker_id"]: r for r in p6._csv(ROOT / "data/speaker_sheet.csv")}
    people = {r["speaker_id"]: r for r in p6._jsonl(p6.REC / "meta/speakers.jsonl")}
    gl, count = Glossary(), collections.Counter()
    clips = p6.load_clips()
    unknown = set(skip) - set(clips)
    if unknown:
        sys.exit(f"excluded.tsv has unknown clips: {sorted(unknown)}")
    status = {spk: r.get("status", "") for spk, r in sheet.items()}
    for c in clips.values():
        count[c["speaker"]] += 1
        if status.get(c["speaker"]) == "dropped":
            skip.setdefault(c["id"], "speaker dropped (speaker_sheet status)")
        if c["id"] in skip:
            continue
        raw, why = pick_text(c["split"], typed.get((c["id"], c["rec"]), {}))
        if why:
            todo.append((c["split"], c["speaker"], why))
            continue
        text = normalize(raw)
        c.update(card_id=c["card"]["card_id"], pool=c["card"]["pool"], must_say=c["card"]["must_say"],
                 planned_card=plan[c["speaker"], c["clip_no"]], raw_text=raw, text=text,
                 n_tokens=len(tok(text).input_ids), sha=hashlib.sha256(c["wav"].read_bytes()).hexdigest(),
                 gender=sheet[c["speaker"]]["gender"], device=device(people.get(c["speaker"], {})),
                 terms=" ".join(sorted({h[2] for h in gl.find(text.split())})))
        ready.append(c)
    todo = [f"{s} {spk}: {n} clips {why}" for (s, spk, why), n in collections.Counter(todo).items()]
    for spk, r in sheet.items():
        if status[spk] in ("dropped", "partial"):
            continue
        if r["tier"] == "core" and not count[spk]:
            todo.append(f"{r['split']} {spk}: not recorded (or set status dropped / partial in speaker_sheet.csv)")
        elif 0 < count[spk] < CLIPS_PER_SPEAKER:
            todo.append(f"{r['split']} {spk}: only {count[spk]} of {CLIPS_PER_SPEAKER} clips recorded "
                        "(or set status partial in speaker_sheet.csv)")
    consent = {s: p.get("consent_research") for s, p in people.items()}
    return ready, sorted(todo), consent, skip


def check_devices(clips):
    """D-061: test speakers record on phones (laptops remove background noise). If train is mostly laptops, B -> C
    also changes the device, so the gain could partly be the device. LOOK item, not a STOP."""
    spk = {}
    for c in clips:
        spk[c["speaker"]] = (c["split"], c["device"])
    share = lambda split: [d == "phone" for s, d in spk.values() if s == split]   # noqa: E731
    test, train = share("test"), share("train")
    if test and train and sum(test) / len(test) >= 0.5 and sum(train) / len(train) < 1 / 3:
        return [f"device mix: {sum(train)} of {len(train)} train speakers used a phone, but test is on phones. "
                "Record more train speakers on phones (D-061: at least 1 in 3), or say so in Limitations."]
    return []


def check_balance(clips, sheet_path=None, unseen=None, need=5):
    """D-063: after dropping speakers, say how many speakers each split really has, and whether every test_unseen
    word is still SPOKEN by >= need test speakers (D-028), since dropped/partial speakers may miss those cards (LOOK)."""
    sheet = p6._csv(sheet_path or ROOT / "data/speaker_sheet.csv")
    out = []
    for split in SPLITS:
        planned = [r for r in sheet if r["split"] == split and r["tier"] == "core"]
        have = {c["speaker"] for c in clips if c["split"] == split}
        dropped = [r["speaker_id"] for r in planned if r.get("status") in ("dropped", "partial")]
        if dropped:
            out.append(f"{split}: {len(have)} speakers in the data; dropped or partial: {', '.join(dropped)} "
                       "(say so in the Dataset section)")
    if 0 < len({c["speaker"] for c in clips if c["split"] == "test"}) < 8:
        out.append("test has fewer than 8 speakers: the exact test (D-061) gets weaker; record a reserve test speaker")
    if unseen is not None and any(r.get("status") in ("dropped", "partial") for r in sheet):
        reach = collections.defaultdict(set)
        for c in clips:
            if c["split"] == "test":
                for word, role in unseen.find(c["text"]):
                    if role == "test_unseen":
                        reach[word].add(c["speaker"])
        words = {r["word"] for r in p6._csv(GLOSS) if r["role"] == "test_unseen"}
        low = sorted(f"{w} ({len(reach[w])})" for w in words if len(reach[w]) < need)
        if low:
            out.append(f"after dropped/partial speakers these held-out test words are spoken by fewer than {need} test "
                       f"speakers: {', '.join(low)} (report it; the unseen-word numbers get noisier)")
    return out


def run_checks(ready, consent):
    unseen = Unseen(p6._csv(GLOSS))
    spring = [r["text"] for r in p6._csv(SPRING, "\t")] if SPRING.exists() else []
    s1, l1 = check_similar(ready)
    s2, l2 = check_text(ready)
    stop = check_speakers_and_cards(ready, consent) + check_same_audio(ready) + check_unseen(ready, unseen, spring)
    if not spring:
        stop.append(f"{SPRING.relative_to(ROOT)} is missing, so held-out words could not be checked in SPRING")
    return stop + s1 + s2, l1 + l2 + check_devices(ready) + check_balance(ready, unseen=unseen)


def stats_table(ready):
    L = ["| | " + " | ".join(SPLITS) + " |", "|---|" + "---|" * len(SPLITS)]
    by = {s: [c for c in ready if c["split"] == s] for s in SPLITS}
    st = {s: [utterance_stats(c["text"]) for c in by[s]] for s in SPLITS}

    def line(name, f):
        L.append(f"| {name} | " + " | ".join(f(s) if by[s] else "-" for s in SPLITS) + " |")
    line("Speakers (M / F)", lambda s: "{} ({} / {})".format(
        len({c["speaker"] for c in by[s]}), *(len({c["speaker"] for c in by[s] if c["gender"] == g}) for g in "MF")))
    line("Clips", lambda s: str(len(by[s])))
    line("Minutes", lambda s: f"{sum(c['dur'] for c in by[s]) / 60:.1f}")
    line("Words", lambda s: str(sum(x["n_words"] for x in st[s])))
    line("English share of words", lambda s: "{:.1f} %".format(
        100 * sum(x["n_en"] for x in st[s]) / max(1, sum(x["n_en"] + x["n_ta"] for x in st[s]))))
    line("Language switches per clip", lambda s: f"{sum(x['n_switch'] for x in st[s]) / len(st[s]):.1f}")
    line("Clips with an English word + Tamil ending", lambda s: f"{100 * sum(x['n_ending'] > 0 for x in st[s]) / len(st[s]):.0f} %")
    line("Clips with a glossary word", lambda s: f"{100 * sum(bool(c['terms']) for c in by[s]) / len(by[s]):.0f} %")
    line("Quiet / noisy clips", lambda s: "{} / {}".format(*(sum(c["room"] == r for c in by[s]) for r in ("quiet", "noisy"))))
    line("Speakers by device", lambda s: ", ".join(f"{k or '?'} {v}" for k, v in sorted(
        collections.Counter(dict.fromkeys((c["speaker"], c["device"]) for c in by[s]) and
                            [d for _, d in dict.fromkeys((c["speaker"], c["device"]) for c in by[s])]).items())))
    return "\n".join(L)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write_frozen(ready, skip):
    import soundfile as sf
    if OUT.exists():
        sys.exit(f"{OUT.relative_to(ROOT)} already exists: the data is frozen. It must not change any more.")
    tmp = OUT.with_name("frozen_tmp")
    if tmp.exists():
        sys.exit(f"{tmp.relative_to(ROOT)} is left from a stopped run. Look at it, remove it, then run again.")
    (tmp / "audio").mkdir(parents=True)
    for c in ready:
        x, sr = sf.read(c["wav"], dtype="int16")
        assert sr == 16000 and x.ndim == 1, c["id"]
        sf.write(tmp / "audio" / f"{c['id']}.flac", x, sr, subtype="PCM_16")
        c["dur"] = len(x) / sr
    for s in SPLITS:
        with open(tmp / f"{s}.tsv", "w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, COLS, delimiter="\t", extrasaction="ignore")
            w.writeheader()
            for c in (c for c in ready if c["split"] == s):
                w.writerow({**c, "utt_id": c["id"], "wav_id": c["id"], "start": "0.000", "end": f"{c['dur']:.6f}",
                            "dur": f"{c['dur']:.3f}", "drop_reason": ""})
    hashes = {str(p.relative_to(tmp)): sha(p) for p in sorted(tmp.rglob("*")) if p.is_file()}
    (tmp / "hashes.json").write_text(json.dumps(hashes, indent=1))
    tmp.rename(OUT)
    L = [f"# Frozen e-Sevai dataset ({date.today()})", "", "Made by `src/p7_freeze.py --freeze`. All checks passed.", "",
         stats_table(ready), "", f"Clips left out on purpose: {len(skip)}", "", "| File | SHA-256 |", "|---|---|"]
    L += [f"| {s}.tsv | `{hashes[s + '.tsv']}` |" for s in SPLITS]
    L += [f"| hashes.json (all audio) | `{sha(OUT / 'hashes.json')}` |", ""]
    SUMMARY.write_text("\n".join(L), encoding="utf-8")
    print(f"FROZEN -> {OUT.relative_to(ROOT)}\nsummary -> {SUMMARY.relative_to(ROOT)}")


def verify():
    if not OUT.exists():
        sys.exit("nothing is frozen yet")
    want = json.loads((OUT / "hashes.json").read_text())
    if sha(OUT / "hashes.json") not in SUMMARY.read_text(encoding="utf-8"):
        sys.exit("hashes.json does not match results/dataset_freeze.md")
    have = {str(p.relative_to(OUT)) for p in OUT.rglob("*") if p.is_file()} - {"hashes.json"}
    bad = sorted(k for k in set(want) | have if k not in have or k not in want or sha(OUT / k) != want[k])
    print(f"CHANGED: {bad}" if bad else f"OK: all {len(want)} frozen files are unchanged")
    raise SystemExit(bool(bad))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--freeze", action="store_true")
    ap.add_argument("--verify", action="store_true")
    a = ap.parse_args()
    if a.verify:
        verify()
    ready, todo, consent, skip = collect()
    stop, look = run_checks(ready, consent)
    L = [f"# P7 check ({date.today()}): private, has transcripts", "", f"Clips ready: {len(ready)}. Left out: {len(skip)}.", ""]
    for name, items in (("STOP", stop), ("TO DO", todo), ("LOOK", look)):
        L += [f"## {name} ({len(items)})", "", *(f"- {x}" for x in items), ""]
    L += ["## Statistics so far", "", stats_table(ready), ""]
    REPORT.write_text("\n".join(L), encoding="utf-8")
    print(f"clips ready: {len(ready)}   STOP: {len(stop)}   TO DO: {len(todo)}   LOOK: {len(look)}")
    for x in (stop + todo)[:12]:
        print(" -", x)
    print(f"full report: {REPORT.relative_to(ROOT)}")
    if a.freeze:
        if stop or todo or not ready:
            sys.exit("NOT frozen: finish every STOP and TO DO first.")
        write_frozen(ready, skip)


if __name__ == "__main__":
    main()
