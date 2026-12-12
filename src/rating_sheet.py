"""Build a human rating sheet: reference + model output, raters score the meaning 1-5.

Picks clips from the per-utterance score files of several systems (dev data only),
puts every *different* output of a clip in the sheet once (identical outputs of two
models are rated once and shared), and writes:

  <out>/sheet.csv  for raters: clip, item, reference, output, meaning (blank), note (blank)
                   grouped by clip (same reference on each row), clips and outputs shuffled,
                   no model names (raters must not know which model wrote what)
  <out>/key.tsv    hidden: item -> clip, unit, systems, ref, hyp, Tanglish counts
  <out>/info.json  settings

Each rater gets a copy of sheet.csv, fills the `meaning` column, and returns it as
<out>/ratings_<RATER_ID>.csv (use R1, R2, ... not names). Then run metric_agreement.py.

  .venv/bin/python src/rating_sheet.py --out data/rating/spring_dev \\
      --system zero-shot=results/scores/spring_dev_heldout__A_whisper_small.utts.tsv \\
      --system B=results/scores/spring_dev_heldout__B_s1_train_full_single.utts.tsv ...

Defaults: the 5 SPRING dev systems below, 100 clips, seed 20261212.
"""
import argparse
import csv
import json
import random
import sys
from collections import defaultdict
from pathlib import Path

csv.field_size_limit(sys.maxsize)
ROOT = Path(__file__).resolve().parents[1]
S = ROOT / "results" / "scores"
DEFAULT_SYSTEMS = [
    f"zero-shot={S / 'spring_dev_heldout__A_whisper_small.utts.tsv'}",
    f"10h={S / 'spring_dev_heldout__B_s1_train_10h_single_3ep.utts.tsv'}",
    f"50h={S / 'spring_dev_heldout__B_s1_train_50h_single.utts.tsv'}",
    f"B={S / 'spring_dev_heldout__B_s1_train_full_single.utts.tsv'}",
    f"indicconformer={S / 'spring_dev_heldout__indicconformer_rnnt.utts.tsv'}",   # D-046
]
KEEP = ["n_words", "word_err", "n_chars", "char_err", "n_en", "en_hit", "n_endings", "ending_err",
        "n_switch_words", "switch_err", "civic_all_n", "civic_all_err", "loop"]


def read_tsv(path):
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="data/rating/spring_dev")
    ap.add_argument("--system", action="append", help="label=path/to/X.utts.tsv (repeat)")
    ap.add_argument("--n-clips", type=int, default=100)
    ap.add_argument("--min-words", type=int, default=3)
    ap.add_argument("--max-words", type=int, default=25)
    ap.add_argument("--seed", type=int, default=20261212)
    a = ap.parse_args()
    systems = [s.split("=", 1) for s in (a.system or DEFAULT_SYSTEMS)]
    out = Path(a.out)
    if (out / "key.tsv").exists():
        sys.exit(f"{out}/key.tsv exists: a sheet was already handed out. Use a new --out.")

    rows = {lab: {r["id"]: r for r in read_tsv(p)} for lab, p in systems}
    common = set.intersection(*(set(d) for d in rows.values()))
    first = rows[systems[0][0]]
    ok = []
    for cid in sorted(common):
        n = len(first[cid]["ref_norm"].split())
        hyps = {rows[lab][cid]["hyp_norm"] for lab, _ in systems}
        if a.min_words <= n <= a.max_words and len(hyps) >= 2:   # something to compare
            ok.append(cid)
    # spread over recordings: round-robin over units in random order
    rng = random.Random(a.seed)
    by_unit = defaultdict(list)
    for cid in ok:
        by_unit[first[cid]["unit"]].append(cid)
    units = sorted(by_unit)
    rng.shuffle(units)
    for u in units:
        rng.shuffle(by_unit[u])
    picked = []
    while len(picked) < a.n_clips and any(by_unit.values()):
        for u in units:
            if by_unit[u] and len(picked) < a.n_clips:
                picked.append(by_unit[u].pop())
    rng.shuffle(picked)

    key, sheet = [], []
    for ci, cid in enumerate(picked, 1):
        outs = defaultdict(list)                       # hyp text -> systems
        for lab, _ in systems:
            outs[rows[lab][cid]["hyp_norm"]].append(lab)
        hyps = list(outs)
        rng.shuffle(hyps)
        for k, hyp in enumerate(hyps):
            item = f"c{ci:03d}{'abcdefgh'[k]}"
            r0 = rows[outs[hyp][0]][cid]
            key.append({"item": item, "clip": cid, "unit": r0["unit"], "systems": "+".join(outs[hyp]),
                        "ref": r0["ref_norm"], "hyp": hyp, **{c: r0[c] for c in KEEP}})
            sheet.append({"clip": f"c{ci:03d}", "item": item, "reference": r0["ref_norm"],
                          "output": hyp if hyp else "(empty)", "meaning": "", "note": ""})

    out.mkdir(parents=True, exist_ok=True)
    with open(out / "sheet.csv", "w", encoding="utf-8-sig", newline="") as f:   # BOM: Excel shows Tamil
        w = csv.DictWriter(f, fieldnames=list(sheet[0]))
        w.writeheader()
        w.writerows(sheet)
    with open(out / "key.tsv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(key[0]), delimiter="\t", quoting=csv.QUOTE_NONE, escapechar="\\")
        w.writeheader()
        w.writerows(key)
    info = {"systems": dict(systems), "n_clips": len(picked), "n_items": len(key), "seed": a.seed,
            "min_words": a.min_words, "max_words": a.max_words, "eligible_clips": len(ok)}
    (out / "info.json").write_text(json.dumps(info, indent=1))
    print(f"{len(picked)} clips, {len(key)} items to rate (of {len(picked) * len(systems)} outputs) -> {out}")


if __name__ == "__main__":
    main()
