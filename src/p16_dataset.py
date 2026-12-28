"""P16 / analysis plan B1: describe our e-Sevai dataset (the Dataset section of the paper).

    .venv/bin/python src/p16_dataset.py              # real: the frozen data (after src/p7_freeze.py --freeze)
    .venv/bin/python src/p16_dataset.py --preview    # now: recordings so far, model-B DRAFTS as text (train/dev only)
    add --no-spring to skip the SPRING comparison column (needs data/spring/manifests/train_pool.tsv)

Writes
  real:    results/dataset_description.md + .json (counts only: no transcripts, no names)
           data/private/p16/clip_info.tsv (one row per clip, used by src/p16_results.py breakdowns)
  preview: data/private/p16/preview/... (same files; draft-based, never reported)

Sections: size per split; speakers (gender, age band, district, device, collector); audio (length, speech level,
estimated SNR, quiet vs real-noise clips, recorder warnings); language (English share, CMI, switch points, endings,
numbers; SPRING beside it); civic words (seen / dev_unseen / test_unseen, acronyms, codes per split); card use
(share of "words to use" and "must say" values actually spoken); example copying (D-042: share of a transcript's
word triples that also occur in its card's example sentence).
Estimated SNR = 95th minus 10th percentile of 25 ms frame energies (dB): a rough speech-vs-background number,
fine for comparing clips, not a lab measurement.
"""
import argparse
import collections
import csv
import json
import re
import statistics as st
from pathlib import Path

import numpy as np
import soundfile as sf

import p6_prepare as p6
from asr_metrics import Glossary, prep
from spring_corpus_stats import describe
from tanglish_tags import tag, utterance_stats

ROOT = Path(__file__).resolve().parents[1]
FROZEN = ROOT / "data/private/frozen"
PRIV = ROOT / "data/private/p16"
GLOSS = ROOT / "data/glossary/glossary_v1.csv"
SPRING_TRAIN = ROOT / "data/spring/manifests/train_pool.tsv"
SPLITS = ("train", "dev", "test")
CODE = re.compile(r"^[A-Z]{2,4}-\d{3}$")


# ------------------------------------------------------------------ inputs
def _jsonl(path):
    return [json.loads(l) for l in open(path, encoding="utf-8") if l.strip()] if Path(path).exists() else []


def recorder_meta():
    """Newest take per clip from the recorder log: warnings, saved anyway, speech level, collector."""
    newest = {}
    for r in _jsonl(p6.REC / "meta/clips.jsonl"):
        newest[f"{r['speaker_id']}_{int(r['clip_no']):02d}"] = r
    return newest


def people():
    return {r["speaker_id"]: r for r in _jsonl(p6.REC / "meta/speakers.jsonl")}


def device(person):
    d = (person.get("phone_model") or "").lower()
    return "phone" if "phone" in d and "laptop" not in d else "laptop" if ("laptop" in d or "mac" in d) else \
        "earphones/bluetooth" if ("airpod" in d or "bluetooth" in d or "earphone" in d) else (d or "unknown")


def frozen_rows():
    if not (FROZEN / "hashes.json").exists():
        raise SystemExit("nothing is frozen yet: use --preview now, or run src/p7_freeze.py --freeze first")
    rows = []
    for s in SPLITS:
        for r in p6._csv(FROZEN / f"{s}.tsv", "\t"):
            rows.append({**r, "audio": FROZEN / "audio" / f"{r['wav_id']}.flac", "label": "typed"})
    return rows


def preview_rows():
    sheet = {r["speaker_id"]: r for r in p6._csv(ROOT / "data/speaker_sheet.csv")}
    drafts, ppl = p6.load_drafts(), people()
    rows = []
    for c in p6.load_clips().values():
        d = drafts.get((c["id"], c["rec"]))
        if c["split"] == "test" or not d:
            continue
        rows.append({"utt_id": c["id"], "split": c["split"], "speaker": c["speaker"], "card_id": c["card"]["card_id"],
                     "room": c["room"], "gender": sheet[c["speaker"]]["gender"], "dur": c["dur"],
                     "device": device(ppl.get(c["speaker"], {})), "text": d["draft"], "audio": c["wav"],
                     "label": "model_B_draft"})
    return rows


# ------------------------------------------------------------------ per clip
def audio_stats(path):
    x, sr = sf.read(path, dtype="float32", always_2d=True)
    x = x.mean(axis=1)
    f, h = int(0.025 * sr), int(0.010 * sr)
    if len(x) < f:
        return None, None
    fr = np.lib.stride_tricks.sliding_window_view(x, f)[::h]
    db = 10 * np.log10(np.mean(fr ** 2, axis=1) + 1e-12)
    return round(float(np.percentile(db, 95)), 1), round(float(np.percentile(db, 95) - np.percentile(db, 10)), 1)


def grams(toks, n=3):
    return {tuple(toks[i:i + n]) for i in range(len(toks) - n + 1)}


def clip_info(rows, cards, examples, meta, gl, gtype):
    out = []
    for r in rows:
        toks = prep(r["text"])
        low = [t.lower() for t in toks]
        s = utterance_stats(" ".join(toks))
        level, snr = audio_stats(r["audio"])
        card = cards.get(r["card_id"], {})
        words = [w.strip() for w in card.get("words", "").split("|") if w.strip()]
        joined = " " + " ".join(low) + " "
        used = sum(1 for w in words if " " + " ".join(t.lower() for t in prep(w)) + " " in joined)
        must = [v for v in card.get("must_say", "").split("|") if v.strip()]
        must_tok = [[t for t in prep(v) if re.search(r"\d", t)] for v in must]
        must_tok = [m for m in must_tok if m]
        must_ok = sum(1 for m in must_tok if all(t in toks for t in m))
        ex = grams([t.lower() for t in prep(examples.get(r["card_id"], ""))])
        g = grams(low)
        terms = gl.find(toks)
        m = meta.get(r["utt_id"], {})
        out.append({
            "utt_id": r["utt_id"], "split": r["split"], "speaker": r["speaker"], "gender": r.get("gender", ""),
            "device": r.get("device", ""), "room": r.get("room", ""), "card_id": r.get("card_id", ""),
            "collector": m.get("collector", ""), "dur": round(float(r["dur"]), 2), "speech_db": level, "snr_est": snr,
            "warnings": len(m.get("warnings") or []), "saved_anyway": int(bool(m.get("saved_anyway"))),
            "n_words": s["n_words"], "n_en": s["n_en"], "n_ta": s["n_ta"], "en_share": round(s["en_share"], 3),
            "cmi": round(s["cmi"], 1), "n_switch": s["n_switch"], "n_ending": s["n_ending"],
            "n_num": sum(1 for t in toks if tag(t) == "num"), "n_code": sum(1 for t in toks if CODE.match(t)),
            "civic_seen": sum(1 for t in terms if t[3] == "seen"),
            "civic_dev_unseen": sum(1 for t in terms if t[3] == "dev_unseen"),
            "civic_test_unseen": sum(1 for t in terms if t[3] == "test_unseen"),
            "n_acronym_terms": sum(1 for t in terms if gtype.get(t[2]) == "acronym"),
            "card_words": len(words), "card_words_used": used, "must_say": len(must_tok), "must_say_ok": must_ok,
            "copy_overlap": round(len(g & ex) / len(g), 3) if g and ex else "",
            "label": r["label"], "_terms": [t[2] for t in terms], "_toks": toks, "_text": r["text"],
        })
    return out


# ------------------------------------------------------------------ tables
def pct(a, b):
    return f"{100 * a / b:.1f}" if b else "–"


def med(xs):
    xs = [x for x in xs if x not in (None, "")]
    return st.median(xs) if xs else None


def size_table(info):
    L = ["| Split | Speakers | M / F | Clips | Hours | Clip length median (s) | Words | Words per second |",
         "|---|---|---|---|---|---|---|---|"]
    for s in SPLITS + ("all",):
        rs = [r for r in info if s == "all" or r["split"] == s]
        if not rs:
            continue
        spk = {r["speaker"]: r["gender"] for r in rs}
        g = collections.Counter(spk.values())
        sec = sum(r["dur"] for r in rs)
        L.append(f"| {s} | {len(spk)} | {g.get('M', 0)} / {g.get('F', 0)} | {len(rs)} | {sec / 3600:.2f} | "
                 f"{med([r['dur'] for r in rs]):.1f} | {sum(r['n_words'] for r in rs)} | {sum(r['n_words'] for r in rs) / sec:.2f} |")
    return L


def speaker_table(info, ppl):
    L = ["| Split | Age bands | Districts | Devices | Collectors |", "|---|---|---|---|---|"]
    for s in SPLITS:
        spk = sorted({r["speaker"] for r in info if r["split"] == s})
        if not spk:
            continue
        c = lambda f: ", ".join(f"{k} {v}" for k, v in collections.Counter(f(x) for x in spk).most_common())
        L.append(f"| {s} | {c(lambda x: ppl.get(x, {}).get('age_band') or '?')} | "
                 f"{len({ppl.get(x, {}).get('home_district') for x in spk} - {None, ''})} | "
                 f"{c(lambda x: next(r['device'] for r in info if r['speaker'] == x) or '?')} | "
                 f"{c(lambda x: ppl.get(x, {}).get('collector') or '?')} |")
    return L


def audio_table(info):
    L = ["| Group | Clips | Speech level median (dB) | Estimated SNR median (dB) | Clips with a recorder warning % | Saved anyway % |",
         "|---|---|---|---|---|---|"]
    groups = [(s, [r for r in info if r["split"] == s]) for s in SPLITS]
    groups += [("test, quiet clips", [r for r in info if r["split"] == "test" and r["room"] == "quiet"]),
               ("test, real-noise clips", [r for r in info if r["split"] == "test" and r["room"] != "quiet"])]
    for name, rs in groups:
        if rs:
            L.append(f"| {name} | {len(rs)} | {med([r['speech_db'] for r in rs])} | {med([r['snr_est'] for r in rs])} | "
                     f"{pct(sum(r['warnings'] > 0 for r in rs), len(rs))} | {pct(sum(r['saved_anyway'] for r in rs), len(rs))} |")
    return L


LANG_KEYS = [("utterances", "Utterances", "{:.0f}"), ("hours", "Hours", "{:.2f}"), ("words_per_sec", "Words per second", "{:.2f}"),
             ("en_word_share_%", "English words %", "{:.1f}"), ("utts_with_english_%", "Utterances with English %", "{:.1f}"),
             ("utts_mixed_%", "Mixed utterances %", "{:.1f}"), ("CMI_all_utts", "CMI (all)", "{:.1f}"),
             ("CMI_mixed_utts", "CMI (mixed only)", "{:.1f}"), ("switches_per_utt", "Switch points per utterance", "{:.2f}"),
             ("number_words_%", "Number tokens %", "{:.2f}"), ("endings_after_english", "Tamil endings after English", "{:.0f}")]


def language_table(info, spring):
    cols = {s: describe([{"text": r["_text"], "dur": r["dur"]} for r in info if r["split"] == s]) for s in SPLITS
            if any(r["split"] == s for r in info)}
    if spring:
        cols["SPRING train_pool"] = spring
    L = ["| Measure | " + " | ".join(cols) + " |", "|---|" + "---|" * len(cols)]
    for k, name, fmt in LANG_KEYS:
        L.append(f"| {name} | " + " | ".join(fmt.format(c[k]) for c in cols.values()) + " |")
    top = {s: ", ".join(f"{w} {n}" for w, n in c["_endings"].most_common(6)) for s, c in cols.items()}
    return L, top


def civic_table(info, gtype):
    L = ["| Split | Clips with a civic word % | Seen-word uses | Unique glossary words | dev_unseen uses | test_unseen uses | "
         "Acronym-term uses | Clips with a code % | Clips with a number % |", "|---|---|---|---|---|---|---|---|---|"]
    for s in SPLITS:
        rs = [r for r in info if r["split"] == s]
        if not rs:
            continue
        uniq = {t for r in rs for t in r["_terms"]}
        L.append(f"| {s} | {pct(sum(bool(r['_terms']) for r in rs), len(rs))} | {sum(r['civic_seen'] for r in rs)} | "
                 f"{len(uniq)} | {sum(r['civic_dev_unseen'] for r in rs)} | {sum(r['civic_test_unseen'] for r in rs)} | "
                 f"{sum(r['n_acronym_terms'] for r in rs)} | {pct(sum(r['n_code'] > 0 for r in rs), len(rs))} | "
                 f"{pct(sum(r['n_num'] > 0 for r in rs), len(rs))} |")
    return L


def card_table(info):
    L = ["| Split | Card words spoken % | Must-say values spoken % | Example copying: median share of word triples | "
         "Clips with > 50 % copied triples % |", "|---|---|---|---|---|"]
    for s in SPLITS:
        rs = [r for r in info if r["split"] == s]
        if not rs:
            continue
        ov = [r["copy_overlap"] for r in rs if r["copy_overlap"] != ""]
        L.append(f"| {s} | {pct(sum(r['card_words_used'] for r in rs), sum(r['card_words'] for r in rs))} | "
                 f"{pct(sum(r['must_say_ok'] for r in rs), sum(r['must_say'] for r in rs))} | "
                 f"{med(ov) if ov else '–'} | {pct(sum(o > 0.5 for o in ov), len(ov))} |")
    return L


# ------------------------------------------------------------------ main
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--preview", action="store_true", help="recordings so far, model-B drafts as text (never reported)")
    ap.add_argument("--no-spring", action="store_true")
    a = ap.parse_args()
    rows = preview_rows() if a.preview else frozen_rows()
    if not rows:
        raise SystemExit("no clips")
    cards = {r["card_id"]: r for r in p6._csv(ROOT / "data/cards/cards.tsv", "\t")}
    examples = {r["card_id"]: r["example"] for r in p6._csv(ROOT / "data/cards/examples.tsv", "\t")}
    gtype = {r["id"]: r["type"] for r in csv.DictReader(open(GLOSS, encoding="utf-8"))}
    ppl = people()
    info = clip_info(rows, cards, examples, recorder_meta(), Glossary(), gtype)
    spring = None
    if not a.no_spring and SPRING_TRAIN.exists():
        spring = describe([r for r in p6._csv(SPRING_TRAIN, "\t") if not r.get("drop_reason")])

    lang, top_end = language_table(info, spring)
    title = "Our e-Sevai dataset: description" + (" (PREVIEW: model-B drafts as text, never report)" if a.preview else "")
    L = [f"# {title}", "", f"Made by `src/p16_dataset.py`{' --preview' if a.preview else ''} (analysis plan B1). "
         "Counts only: no transcripts, no names.", "",
         "## 1. Size", "", *size_table(info), "",
         "## 2. Speakers (from the recorder form; no names)", "", *speaker_table(info, ppl), "",
         "## 3. Audio", "", "Estimated SNR = 95th minus 10th percentile of 25 ms frame energy (rough).", "", *audio_table(info), "",
         "## 4. Language (same code as the SPRING description, R-002)", "", *lang, "",
         "Most common Tamil endings after English words: " + "; ".join(f"**{s}**: {v}" for s, v in top_end.items()), "",
         "## 5. Civic words, codes and numbers", "", *civic_table(info, gtype), "",
         "## 6. How speakers used the cards (D-042 risk: copying the example sentence)", "", *card_table(info), ""]
    out_dir = PRIV / "preview" if a.preview else ROOT / "results"
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "dataset_description.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    (out_dir / "dataset_description.json").write_text(json.dumps(
        {"preview": a.preview, "clips": len(info),
         "language": {k: {kk: vv for kk, vv in v.items() if not kk.startswith("_")} for k, v in
                      {s: describe([{"text": r["_text"], "dur": r["dur"]} for r in info if r["split"] == s])
                       for s in SPLITS if any(r["split"] == s for r in info)}.items()}}, indent=1), encoding="utf-8")
    priv = PRIV / "preview" if a.preview else PRIV
    priv.mkdir(parents=True, exist_ok=True)
    keys = [k for k in info[0] if not k.startswith("_")]
    with open(priv / "clip_info.tsv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, keys, delimiter="\t", extrasaction="ignore")
        w.writeheader()
        w.writerows(info)
    print("\n".join(L))
    print(f"\nwritten: {(out_dir / 'dataset_description.md').relative_to(ROOT)}, {(priv / 'clip_info.tsv').relative_to(ROOT)}")


if __name__ == "__main__":
    main()
