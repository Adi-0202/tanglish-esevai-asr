"""P16 / analysis plan item 13: about 150 errors from systems A, B and C, labelled by hand.

  make      pick error pieces at random (same number from each system) and write a BLIND sheet:
            the labeller does not see which system made the error (the key is in a separate file).
            .venv/bin/python src/p16_error_sheet.py make --set esevai_test \\
                --systems A=A_whisper_small B=B C=C-small_seed0 --n 150
  tally     after labelling: count labels per system -> results/p16/error_labels.md/.json (counts only, no text)
            .venv/bin/python src/p16_error_sheet.py tally
  examples  5-10 worked examples (reference + what each system wrote), chosen where the systems differ most
            .venv/bin/python src/p16_error_sheet.py examples --set esevai_test \\
                --systems A=A_whisper_small B=B C=C-small_seed0 --n 8

How to label (fill the `label` column of data/private/p16/error_sheet.tsv, one label per row; listen to the clip
data/private/frozen/audio/<utt_id>.flac when unsure):
  boundary   the error sits where Tamil and English meet (wrong split / merge / wrong language at a switch)
  civic      a civic word, scheme name, office or acronym is wrong (Patta, EB, VAO, OTP, ...)
  ending     English word right or nearly right, but the Tamil ending on it is wrong or dropped (form-ல, OTP-ஆ)
  sound      a word that sounds similar was written (close letters, wrong vowel, near-homophone)
  number     a number, ID, code or date is wrong
  invented   words that were never said (hallucination, repeated text, made-up English)
  key_wrong  the reference (our typed transcript) is wrong; the system is right or equally fair
  other      none of the above (write a few words in `note`)
Sheet and key stay in data/private/ (they hold speaker speech text); only label counts are published.
"""
import argparse
import collections
import csv
import json
import random
import sys
from pathlib import Path

import jiwer

from error_analysis import MAX_REGION, classify

csv.field_size_limit(sys.maxsize)
ROOT = Path(__file__).resolve().parents[1]
SCORES = ROOT / "results/scores"
PRIV = ROOT / "data/private/p16"
OUT = ROOT / "results/p16"
LABELS = ["boundary", "civic", "ending", "sound", "number", "invented", "key_wrong", "other"]
SHEET_COLS = ["item", "utt_id", "speaker", "reference_marked", "system_output_marked", "ref_words", "hyp_words",
              "auto_type", "label", "note"]


def load(set_, system, scores=SCORES):
    p = Path(scores) / f"{set_}__{system}.utts.tsv"
    if not p.exists():
        sys.exit(f"missing {p}: score that system first (src/score.py)")
    with open(p, encoding="utf-8") as f:
        return list(csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE))


def pieces(ref, hyp):
    """Error pieces with positions: (ref_start, ref_end, hyp_start, hyp_end).
    Same rule as error_analysis.regions: a short run of errors (<= MAX_REGION words each side) stays whole,
    a longer run is split into single-word pieces."""
    if not ref and not hyp:
        return []
    if not ref:
        return [(0, 0, j, j + 1) for j in range(len(hyp))]
    if not hyp:
        return [(i, i + 1, 0, 0) for i in range(len(ref))]
    o = jiwer.process_words(" ".join(ref), " ".join(hyp))
    out, run = [], []
    for ch in o.alignments[0] + [None]:
        if ch is not None and ch.type != "equal":
            run.append(ch)
            continue
        if run:
            rs, re_ = run[0].ref_start_idx, run[-1].ref_end_idx
            hs, he = run[0].hyp_start_idx, run[-1].hyp_end_idx
            if max(re_ - rs, he - hs) <= MAX_REGION:
                out.append((rs, re_, hs, he))
            else:
                for c in run:
                    if c.type == "substitute":
                        out += [(c.ref_start_idx + k, c.ref_start_idx + k + 1, c.hyp_start_idx + k, c.hyp_start_idx + k + 1)
                                for k in range(c.ref_end_idx - c.ref_start_idx)]
                    elif c.type == "delete":
                        out += [(i, i + 1, c.hyp_start_idx, c.hyp_start_idx) for i in range(c.ref_start_idx, c.ref_end_idx)]
                    else:
                        out += [(c.ref_start_idx, c.ref_start_idx, j, j + 1) for j in range(c.hyp_start_idx, c.hyp_end_idx)]
        run = []
    return out


def mark(words, s, e):
    """Show the whole sentence with the error piece in [[ ]] (an empty piece shows as [[ ]] at its place)."""
    return " ".join(words[:s] + ["[[", *words[s:e], "]]"] + words[e:])


def parse_systems(items):
    out = {}
    for it in items:
        if "=" not in it:
            sys.exit(f"--systems wants LABEL=score_name, e.g. A=A_whisper_small (got {it})")
        k, v = it.split("=", 1)
        out[k] = v
    return out


def cmd_make(a):
    sheet, key = Path(a.priv) / "error_sheet.tsv", Path(a.priv) / "error_key.tsv"
    if sheet.exists() and not a.force:
        sys.exit(f"{sheet} exists (it may already hold your labels). Use --force only to start again.")
    systems = parse_systems(a.systems)
    per = a.n // len(systems)
    rng = random.Random(a.seed)
    items = []
    for label, name in systems.items():
        pool = []
        for r in load(a.set, name, a.scores):
            ref, hyp = r["ref_norm"].split(), r["hyp_norm"].split()
            for rs, re_, hs, he in pieces(ref, hyp):
                pool.append({"utt_id": r["id"], "speaker": r["unit"],
                             "reference_marked": mark(ref, rs, re_), "system_output_marked": mark(hyp, hs, he),
                             "ref_words": " ".join(ref[rs:re_]), "hyp_words": " ".join(hyp[hs:he]),
                             "auto_type": classify(ref[rs:re_], hyp[hs:he]), "system": label})
        pool.sort(key=lambda d: (d["utt_id"], d["reference_marked"], d["system_output_marked"]))
        take = rng.sample(pool, min(per, len(pool)))
        print(f"{label} ({name}): {len(pool)} error pieces, took {len(take)}")
        items += take
    rng.shuffle(items)                       # blind: systems mixed, no system column in the sheet
    Path(a.priv).mkdir(parents=True, exist_ok=True)
    with open(sheet, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter="\t", lineterminator="\n")
        w.writerow(SHEET_COLS)
        for i, d in enumerate(items, 1):
            d["item"] = f"E{i:03d}"
            w.writerow([d.get(c, "") for c in SHEET_COLS])
    with open(key, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter="\t", lineterminator="\n")
        w.writerow(["item", "system", "score_name", "set"])
        for d in items:
            w.writerow([d["item"], d["system"], systems[d["system"]], a.set])
    print(f"-> {sheet} ({len(items)} rows to label; labels: {', '.join(LABELS)})\n-> {key} (do not open while labelling)")


def cmd_tally(a):
    sheet, key = Path(a.priv) / "error_sheet.tsv", Path(a.priv) / "error_key.tsv"
    with open(sheet, encoding="utf-8") as f:
        rows = list(csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE))
    with open(key, encoding="utf-8") as f:
        k = {r["item"]: r for r in csv.DictReader(f, delimiter="\t")}
    bad = [r["item"] for r in rows if r["label"].strip() not in LABELS]
    if bad and not a.partial:
        sys.exit(f"{len(bad)} rows have no valid label (first: {bad[:5]}). Allowed: {', '.join(LABELS)}. "
                 "Use --partial to count only the labelled rows.")
    rows = [r for r in rows if r["label"].strip() in LABELS]
    systems = sorted({k[r["item"]]["system"] for r in rows})
    cnt = {s: collections.Counter(r["label"].strip() for r in rows if k[r["item"]]["system"] == s) for s in systems}
    auto = collections.Counter((r["auto_type"], r["label"].strip()) for r in rows)
    sets = sorted({v["set"] for v in k.values()})
    L = [f"## Hand-labelled errors ({len(rows)} labelled, set {', '.join(sets)}, labeller blind to system)", "",
         "| Label | " + " | ".join(f"{s} ({k_name(k, s)})" for s in systems) + " |", "|---|" + "---|" * len(systems)]
    for lab in LABELS:
        L.append(f"| {lab} | " + " | ".join(f"{cnt[s][lab]} ({100 * cnt[s][lab] / max(1, sum(cnt[s].values())):.0f} %)"
                                            for s in systems) + " |")
    L.append("| total | " + " | ".join(str(sum(cnt[s].values())) for s in systems) + " |")
    L += ["", "Counts (share of that system's labelled errors). Each system's errors were sampled at random, so the "
          "shares describe what kind of errors it makes, not how many.", "",
          "Automatic type vs hand label (how far the quick automatic sorting agrees with a human):", "",
          "| Automatic type | Hand label | Count |", "|---|---|---|"]
    L += [f"| {t} | {lab} | {n} |" for (t, lab), n in sorted(auto.items(), key=lambda x: -x[1])]
    OUT.mkdir(parents=True, exist_ok=True)
    (Path(a.out) / "error_labels.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    (Path(a.out) / "error_labels.json").write_text(json.dumps(
        {"labelled": len(rows), "unlabelled": len(bad), "sets": sets,
         "per_system": {s: {"score_name": k_name(k, s), **dict(cnt[s])} for s in systems},
         "auto_vs_hand": [[t, lab, n] for (t, lab), n in auto.items()]}, indent=1), encoding="utf-8")
    print("\n".join(L) + f"\n\n-> {Path(a.out) / 'error_labels.md'}")


def k_name(k, s):
    return next(v["score_name"] for v in k.values() if v["system"] == s)


def cmd_examples(a):
    systems = parse_systems(a.systems)
    rows = {lab: {r["id"]: r for r in load(a.set, name, a.scores)} for lab, name in systems.items()}
    labs = list(systems)
    first, last = labs[0], labs[-1]
    ids = sorted(set.intersection(*(set(v) for v in rows.values())))
    err = lambda lab, u: int(rows[lab][u]["word_err"])

    def score(u):
        # good teaching examples: short-ish, first system clearly worse than the last, and a civic word or code inside
        r = rows[first][u]
        n = int(r["n_words"])
        if not 4 <= n <= 25 or any(int(rows[l][u]["loop"]) or int(rows[l][u]["runaway"]) for l in labs):
            return None                        # loops are counted elsewhere; they teach nothing word by word
        if any(err(l, u) < err(last, u) for l in labs):
            return None
        gain = min(err(first, u), n) - err(last, u)
        bonus = int(r["civic_all_n"]) + int(r["n_num"]) + int(r["n_endings"])
        return gain + 2 * bonus if gain > 0 else None
    cand = sorted((s, u) for u in ids if (s := score(u)) is not None)[::-1]
    by_spk, pick = collections.Counter(), []
    for _, u in cand:                          # at most 2 per speaker
        spk = rows[first][u]["unit"]
        if by_spk[spk] < 2:
            pick.append(u)
            by_spk[spk] += 1
        if len(pick) == a.n:
            break
    L = [f"# Worked examples ({a.set}) - PRIVATE draft, pick the ones for the paper by hand", ""]
    for u in pick:
        L += [f"## {u} (speaker {rows[first][u]['unit']})", "", f"- **Reference:** {rows[first][u]['ref_norm']}"]
        for lab in labs:
            r = rows[lab][u]
            L.append(f"- **{lab}** ({systems[lab]}, {r['word_err']}/{r['n_words']} word errors): {r['hyp_norm']}")
        L.append("")
    out = Path(a.priv) / f"worked_examples__{a.set}.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(L), encoding="utf-8")
    print(f"{len(pick)} examples from {len(cand)} candidates -> {out}")


def main():
    global OUT
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--priv", default=str(PRIV), help="private folder for sheet, key, examples")
    ap.add_argument("--out", default=str(OUT), help="folder for the published label counts")
    ap.add_argument("--scores", default=str(SCORES))
    sub = ap.add_subparsers(dest="cmd", required=True)
    m = sub.add_parser("make"); m.add_argument("--set", required=True); m.add_argument("--systems", nargs="+", required=True)
    m.add_argument("--n", type=int, default=150); m.add_argument("--seed", type=int, default=20261228)
    m.add_argument("--force", action="store_true")
    t = sub.add_parser("tally"); t.add_argument("--partial", action="store_true")
    e = sub.add_parser("examples"); e.add_argument("--set", required=True); e.add_argument("--systems", nargs="+", required=True)
    e.add_argument("--n", type=int, default=8)
    a = ap.parse_args()
    OUT = Path(a.out)
    {"make": cmd_make, "tally": cmd_tally, "examples": cmd_examples}[a.cmd](a)


if __name__ == "__main__":
    main()
