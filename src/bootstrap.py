"""Is system B really better than system A? Paired speaker-resampling bootstrap + Holm correction (P9).

Clips from one speaker (or one SPRING recording group) are not independent, so we resample whole UNITS:
draw the units with replacement 10,000 times, recompute corpus WER of both systems on the same draw, and look
at the difference B - A (negative = B has fewer errors = better).

    .venv/bin/python src/bootstrap.py results/scores/X.utts.tsv results/scores/Y.utts.tsv [--metric wer|cer|wer_relaxed]

Prints: WER of A and B, mean difference, 95 % range, and the exact paired p-value (D-061).

p-value (D-061): an exact per-unit sign-flip (permutation) test, sign_flip_p(). Under "no difference" A and B are
interchangeable inside each speaker, so every way of swapping them is equally likely; p = share of the 2^units swaps
whose total difference is at least as large as the real one. With 8 speakers there are 256 swaps, so the smallest
possible p is 2/256 = 0.0078: the bootstrap p (which can be 0) is no longer used for decisions.
A difference counts as real only if the bootstrap 95 % range excludes 0 AND the Holm-adjusted exact p < 0.05
(and, with several seeds, it is larger than the seed spread). Holm runs over the fixed planned family in
docs/analysis_plan.md (Part C), never over every test someone happens to run.
"""
import itertools
import argparse
import csv
import sys

import numpy as np

csv.field_size_limit(sys.maxsize)
METRICS = {"wer": ("word_err", "n_words"), "cer": ("char_err", "n_chars"), "wer_fair": ("f_word_err", "f_n_words"),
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


def sign_flip_p(err_a, err_b, exact_max=16, draws=200000, seed=0):
    """Two-sided paired permutation p-value over units (exact when units <= exact_max, else Monte Carlo).
    Swapping A and B inside a unit flips the sign of that unit's error difference; the word counts are shared."""
    d = np.asarray(err_b, dtype=float) - np.asarray(err_a, dtype=float)
    u = len(d)
    obs = abs(d.sum())
    if u == 0 or obs == 0:
        return 1.0
    if u <= exact_max:
        signs = np.array(list(itertools.product((1.0, -1.0), repeat=u)))
    else:
        signs = np.random.default_rng(seed).choice((1.0, -1.0), size=(draws, u))
    stats = np.abs(signs @ d)
    p = float((stats >= obs - 1e-9).mean())
    return p if u <= exact_max else max(p, 1.0 / draws)


def min_p(units, exact_max=16):
    """Smallest p the exact test can give when this many units differ (units with no difference do not count)."""
    if units == 0:
        return 1.0
    return 2.0 / 2 ** units if units <= exact_max else 0.0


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
    ea, eb, n = [a[k][0] for k in keys], [b[k][0] for k in keys], [a[k][1] for k in keys]
    res = paired_bootstrap(ea, eb, n, draws)
    res["p_boot"], res["p"] = res["p"], sign_flip_p(ea, eb)
    return res


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("a")
    ap.add_argument("b")
    ap.add_argument("--metric", default="wer", choices=list(METRICS))
    ap.add_argument("--draws", type=int, default=10000)
    x = ap.parse_args()
    r = compare(x.a, x.b, x.metric, x.draws)
    print(f"{x.metric.upper()}  A = {r['A']:.2f} %   B = {r['B']:.2f} %   ({r['units']} units)")
    print(f"B - A = {r['diff']:+.2f} points, 95 % range [{r['lo']:+.2f}, {r['hi']:+.2f}], exact p = {r['p']:.4f}"
          f" (smallest possible with {r['units']} units: {min_p(r['units']):.4f})")
    if not (r["lo"] > 0 or r["hi"] < 0):
        print("NOT a clear difference (range includes 0)")
    else:
        print("range excludes 0; it is 'real' only if the Holm-adjusted exact p over the planned family is < 0.05 "
              "(D-061: use src/p16_results.py compare for the family)")
