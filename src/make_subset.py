"""Fixed random subset of a manifest (same seed -> same utterances everywhere: Mac and Kaggle).

Used for the slow big models (Whisper-Medium / Large-v3-Turbo): test_300 = 300 utterances of test_heldout.

    .venv/bin/python src/make_subset.py --manifest data/spring/manifests/test_heldout.tsv --n 300 --out test_300.tsv
"""
import argparse
import csv
import random

SEED = 20261206


def subset(manifest, n, out, seed=SEED):
    with open(manifest, encoding="utf-8") as f:
        rd = csv.DictReader(f, delimiter="\t")
        cols, rows = rd.fieldnames, [r for r in rd if not r.get("drop_reason")]
    rows.sort(key=lambda r: r["utt_id"])
    pick = sorted(random.Random(seed).sample(rows, min(n, len(rows))), key=lambda r: r["utt_id"])
    with open(out, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols, delimiter="\t")
        w.writeheader()
        w.writerows(pick)
    return len(pick)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--manifest", required=True)
    ap.add_argument("--n", type=int, default=300)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    print(subset(a.manifest, a.n, a.out), "utterances ->", a.out)
