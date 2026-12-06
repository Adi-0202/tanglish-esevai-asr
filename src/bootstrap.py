"""Is system B really better than system A? Paired speaker-resampling bootstrap + Holm correction (P9).

Clips from one speaker (or one SPRING recording group) are not independent, so we resample whole UNITS:
draw the units with replacement 10,000 times, recompute corpus WER of both systems on the same draw, and look
at the difference B - A (negative = B has fewer errors = better).

    .venv/bin/python src/bootstrap.py results/scores/X.utts.tsv results/scores/Y.utts.tsv [--metric wer|cer|wer_relaxed]

Prints: WER of A and B, mean difference, 95 % range, two-sided p-value. A difference counts as real only if the 95 %
range excludes 0 (and, with several seeds, is larger than the seed spread). Use holm() over the planned comparisons
listed in docs/analysis_plan.md (Part C).
"""
import argparse
import csv
import sys

import numpy as np

csv.field_size_limit(sys.maxsize)
METRICS = {"wer": ("word_err", "n_words"), "cer": ("char_err", "n_chars"),
           "wer_relaxed": ("r_word_err", "r_n_words"), "cer_relaxed": ("r_char_err", "r_n_chars")}


def per_unit(path, err_col, n_col):
    d = {}
    for r in csv.DictReader(open(path, encoding="utf-8"), delimiter="\t", quoting=csv.QUOTE_NONE):
        e, n = d.get(r["unit"], (0, 0))
        d[r["unit"]] = (e + int(r[err_col]), n + int(r[n_col]))
    return d, {r_id for r_id in d}


def paired_bootstrap(err_a, err_b, n, draws=10000, seed=0):
    """err_a, err_b, n: arrays per unit (same order). Returns dict with rates in %."""
    err_a, err_b, n = (np.asarray(x, dtype=float) for x in (err_a, err_b, n))
    u = len(n)
    rng = np.random.default_rng(seed)
    counts = rng.multinomial(u, np.full(u, 1.0 / u), size=draws)          # draws x units
    tot = counts @ n
    tot[tot == 0] = np.nan
    wa, wb = counts @ err_a / tot, counts @ err_b / tot
    diff = 100 * (wb - wa)
    diff = diff[~np.isnan(diff)]
    p = 2 * min((diff <= 0).mean(), (diff >= 0).mean())
    return {"A": 100 * err_a.sum() / n.sum(), "B": 100 * err_b.sum() / n.sum(),
            "diff": 100 * (err_b.sum() - err_a.sum()) / n.sum(), "boot_mean": diff.mean(),
            "lo": np.percentile(diff, 2.5), "hi": np.percentile(diff, 97.5), "p": min(1.0, p), "units": u}


def holm(pvals):
    """Holm-adjusted p-values, same order as given."""
    m = len(pvals)
    order = sorted(range(m), key=lambda i: pvals[i])
    adj, run = [0.0] * m, 0.0
    for rank, i in enumerate(order):
        run = max(run, min(1.0, (m - rank) * pvals[i]))
        adj[i] = run
    return adj


def compare(path_a, path_b, metric="wer", draws=10000):
    e, n = METRICS[metric]
    a, ua = per_unit(path_a, e, n)
    b, ub = per_unit(path_b, e, n)
    if ua != ub or any(a[k][1] != b[k][1] for k in a):
        sys.exit("the two files do not cover the same references (units or word counts differ)")
    keys = sorted(a)
    return paired_bootstrap([a[k][0] for k in keys], [b[k][0] for k in keys], [a[k][1] for k in keys], draws)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("a")
    ap.add_argument("b")
    ap.add_argument("--metric", default="wer", choices=list(METRICS))
    ap.add_argument("--draws", type=int, default=10000)
    x = ap.parse_args()
    r = compare(x.a, x.b, x.metric, x.draws)
    print(f"{x.metric.upper()}  A = {r['A']:.2f} %   B = {r['B']:.2f} %   ({r['units']} units)")
    print(f"B - A = {r['diff']:+.2f} points, 95 % range [{r['lo']:+.2f}, {r['hi']:+.2f}], p = {r['p']:.4f}")
    print("real difference" if r["lo"] > 0 or r["hi"] < 0 else "NOT a clear difference (range includes 0)")
