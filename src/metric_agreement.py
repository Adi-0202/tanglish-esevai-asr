"""Which metric agrees best with people?  (meta-evaluation for the SLT-Eval paper)

Reads a rating folder made by rating_sheet.py (key.tsv + ratings_<RATER>.csv) and reports:

1. Rater agreement: Krippendorff's alpha (interval), pairwise Spearman, exact / within-1 agreement.
   If raters do not agree with each other, no metric can be judged against them.
2. Segment level: for every rated output, the human score (mean of raters) against each metric,
   Kendall tau-b and Spearman; 95 % bootstrap range by re-drawing clips; and whether each metric
   beats plain WER (paired bootstrap on the same draws).
3. Within-clip pair accuracy: two outputs of the same clip that people scored differently
   (by >= 0.5): does the metric put them in the same order? (metric tie = half right)
4. System level: mean human score per model next to each metric's corpus score.

Metrics (all turned into "higher = better" before correlating):
  WER, CER                      plain
  WER_spacing                   spacing-only errors forgiven
  WER_lenient                   spacing + close-spelling errors forgiven (error_analysis.py rules)
  chrF                          character n-gram F-score (n = 1..6, beta 2, spaces ignored)
  WER_translit                  English written in Tamil letters (or the reverse) counts as right (D-047)
  english_err, ending_err, switch_err   Tanglish metrics, only on outputs whose reference has such words

The metric list and the analysis are fixed BEFORE any real ratings are seen (D-045).

  .venv/bin/python src/metric_agreement.py data/rating/spring_dev [--name spring_dev] [--draws 2000]
Writes results/human_eval/<name>.summary.json.
"""
import argparse
import csv
import json
import sys
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from error_analysis import classify, regions  # noqa: E402
from translit_match import rewrite  # noqa: E402
import jiwer  # noqa: E402

csv.field_size_limit(sys.maxsize)
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "human_eval"
SCALE = (1, 5)


# ------------------------------------------------------------------ metrics per item

def chrf(ref, hyp, n_max=6, beta=2.0):
    r, h = ref.replace(" ", ""), hyp.replace(" ", "")
    if not r and not h:
        return 100.0
    ps, rs = [], []
    for n in range(1, n_max + 1):
        rc = Counter(r[i:i + n] for i in range(len(r) - n + 1))
        hc = Counter(h[i:i + n] for i in range(len(h) - n + 1))
        if not rc or not hc:
            continue
        m = sum((rc & hc).values())
        ps.append(m / sum(hc.values()))
        rs.append(m / sum(rc.values()))
    if not ps:
        return 0.0
    p, rr = np.mean(ps), np.mean(rs)
    return 0.0 if p + rr == 0 else 100 * (1 + beta ** 2) * p * rr / (beta ** 2 * p + rr)


def translit_errors(ref, hyp):
    new = rewrite(ref, hyp)[0]
    if not ref or not new:
        return max(len(ref), len(new))
    o = jiwer.process_words(" ".join(ref), " ".join(new))
    return o.substitutions + o.deletions + o.insertions


def item_metrics(k):
    ref, hyp = k["ref"].split(), k["hyp"].split()
    n = max(len(ref), 1)
    cost = Counter()
    for r, h, c in regions(ref, hyp):
        cost[classify(r, h)] += c
    tot = sum(cost.values())
    m = {
        "WER": -100 * int(k["word_err"]) / n,
        "CER": -100 * int(k["char_err"]) / max(int(k["n_chars"]), 1),
        "WER_spacing": -100 * (tot - cost["spacing"]) / n,
        "WER_lenient": -100 * (tot - cost["spacing"] - cost["close_spelling"]) / n,
        "chrF": chrf(k["ref"], k["hyp"]),
        "WER_translit": -100 * translit_errors(ref, hyp) / n,
    }
    for name, num, den in (("english_err", "en_hit", "n_en"), ("ending_err", "ending_err", "n_endings"),
                           ("switch_err", "switch_err", "n_switch_words")):
        d = int(k[den])
        if d:
            v = int(k[num])
            m[name] = -100 * ((d - v) if name == "english_err" else v) / d
    return m


# ------------------------------------------------------------------ statistics

def ranks(x):
    x = np.asarray(x, float)
    order = x.argsort(kind="mergesort")
    r = np.empty(len(x))
    r[order] = np.arange(len(x))
    for v in np.unique(x):          # average ranks for ties
        idx = x == v
        if idx.sum() > 1:
            r[idx] = r[idx].mean()
    return r


def spearman(a, b):
    ra, rb = ranks(a), ranks(b)
    if ra.std() == 0 or rb.std() == 0:
        return float("nan")
    return float(np.corrcoef(ra, rb)[0, 1])


def kendall_tau_b(a, b):
    a, b = np.asarray(a, float), np.asarray(b, float)
    da = np.sign(a[:, None] - a[None, :])
    db = np.sign(b[:, None] - b[None, :])
    iu = np.triu_indices(len(a), 1)
    da, db = da[iu], db[iu]
    nc_nd = float((da * db).sum())
    denom = np.sqrt(float((da != 0).sum()) * float((db != 0).sum()))
    return nc_nd / denom if denom else float("nan")


def kripp_alpha_interval(table):
    """table: list of lists, ratings per item (missing allowed)."""
    units = [np.asarray(v, float) for v in table if len(v) >= 2]
    allv = np.concatenate(units)
    n = len(allv)
    do = sum(((u[:, None] - u[None, :]) ** 2).sum() / (len(u) - 1) for u in units) / n
    de = ((allv[:, None] - allv[None, :]) ** 2).sum() / (n * (n - 1))
    return float(1 - do / de) if de else float("nan")


def pair_accuracy(clip_of, human, metric, min_gap=0.5):
    by_clip = defaultdict(list)
    for i, c in enumerate(clip_of):
        by_clip[c].append(i)
    right = total = 0.0
    for idx in by_clip.values():
        for i, j in combinations(idx, 2):
            if np.isnan(metric[i]) or np.isnan(metric[j]) or abs(human[i] - human[j]) < min_gap:
                continue
            total += 1
            hs, ms = np.sign(human[i] - human[j]), np.sign(metric[i] - metric[j])
            right += 1.0 if hs == ms else (0.5 if ms == 0 else 0.0)
    return (round(100 * right / total, 1) if total else None), int(total)


# ------------------------------------------------------------------ main

def read_ratings(folder, items):
    raters = {}
    for p in sorted(folder.glob("ratings_*.csv")):
        rid = p.stem.split("_", 1)[1]
        got, bad = {}, []
        with open(p, encoding="utf-8-sig") as f:
            for row in csv.DictReader(f):
                it, v = (row.get("item") or "").strip(), (row.get("meaning") or "").strip()
                if it not in items:
                    continue
                try:
                    v = int(float(v))
                    assert SCALE[0] <= v <= SCALE[1]
                    got[it] = v
                except (ValueError, AssertionError):
                    bad.append(it)
        missing = sorted(set(items) - set(got))
        print(f"rater {rid}: {len(got)} rated, {len(missing)} missing/invalid" + (f" e.g. {missing[:5]}" if missing else ""))
        raters[rid] = got
    if len(raters) < 1:
        sys.exit(f"no ratings_*.csv in {folder}")
    return raters


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("folder")
    ap.add_argument("--name")
    ap.add_argument("--draws", type=int, default=2000)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--out-dir", default=str(OUT), help="where the summary goes (tests: a scratch folder)")
    a = ap.parse_args()
    folder = Path(a.folder)
    name = a.name or folder.name
    with open(folder / "key.tsv", encoding="utf-8") as f:
        key = list(csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE, escapechar="\\"))
    items = {k["item"]: k for k in key}
    raters = read_ratings(folder, items)
    rids = sorted(raters)

    # 1. rater agreement
    agree = {"n_raters": len(rids)}
    if len(rids) >= 2:
        agree["krippendorff_alpha_interval"] = round(kripp_alpha_interval(
            [[raters[r][i] for r in rids if i in raters[r]] for i in items]), 3)
        pairs = {}
        for r1, r2 in combinations(rids, 2):
            both = [i for i in items if i in raters[r1] and i in raters[r2]]
            x = np.array([raters[r1][i] for i in both])
            y = np.array([raters[r2][i] for i in both])
            pairs[f"{r1}-{r2}"] = {"n": len(both), "spearman": round(spearman(x, y), 3),
                                   "exact_%": round(100 * float((x == y).mean()), 1),
                                   "within1_%": round(100 * float((abs(x - y) <= 1).mean()), 1)}
        agree["pairs"] = pairs

    # 2-4. metrics vs mean human score (items rated by at least one rater)
    rated = [k for k in key if any(k["item"] in raters[r] for r in rids)]
    human = np.array([np.mean([raters[r][k["item"]] for r in rids if k["item"] in raters[r]]) for k in rated])
    mets = [item_metrics(k) for k in rated]
    names = list(dict.fromkeys(n for m in mets for n in m))
    M = {n: np.array([m.get(n, np.nan) for m in mets]) for n in names}
    clip_of = [k["clip"] for k in rated]
    clips = sorted(set(clip_of))
    clip_idx = defaultdict(list)
    for i, c in enumerate(clip_of):
        clip_idx[c].append(i)

    rng = np.random.default_rng(a.seed)
    draws = [np.concatenate([clip_idx[clips[j]] for j in rng.integers(0, len(clips), len(clips))])
             for _ in range(a.draws)]
    seg = {}
    boot = {}
    for n in names:
        ok = ~np.isnan(M[n])
        tau = kendall_tau_b(human[ok], M[n][ok])
        bt = []
        for d in draws:
            d = d[ok[d]]
            bt.append(kendall_tau_b(human[d], M[n][d]))
        boot[n] = np.array(bt)
        pa, npairs = pair_accuracy(clip_of, human, M[n])
        seg[n] = {"n_items": int(ok.sum()), "kendall_tau_b": round(tau, 3),
                  "tau_95": [round(float(np.nanpercentile(bt, 2.5)), 3), round(float(np.nanpercentile(bt, 97.5)), 3)],
                  "spearman": round(spearman(human[ok], M[n][ok]), 3),
                  "pair_accuracy_%": pa, "n_pairs": npairs}
    for n in names:            # better than WER? (same items only matter for the full-coverage metrics)
        if n == "WER" or seg[n]["n_items"] != seg["WER"]["n_items"]:
            continue
        diff = boot[n] - boot["WER"]
        p = 2 * min(float(np.nanmean(diff <= 0)), float(np.nanmean(diff >= 0)))
        seg[n]["vs_WER_tau_diff"] = round(seg[n]["kendall_tau_b"] - seg["WER"]["kendall_tau_b"], 3)
        seg[n]["vs_WER_95"] = [round(float(np.nanpercentile(diff, 2.5)), 3), round(float(np.nanpercentile(diff, 97.5)), 3)]
        seg[n]["vs_WER_p"] = round(min(p, 1.0), 4)

    # system level: an item can belong to several systems (identical outputs)
    systems = sorted({s for k in rated for s in k["systems"].split("+")})
    sysl = {}
    for s in systems:
        idx = [i for i, k in enumerate(rated) if s in k["systems"].split("+")]
        ks = [rated[i] for i in idx]
        nw = sum(int(k["n_words"]) for k in ks)
        sysl[s] = {"n_clips": len(idx), "human_mean": round(float(human[idx].mean()), 3),
                   "WER": round(100 * sum(int(k["word_err"]) for k in ks) / nw, 2),
                   "WER_lenient": round(float(-sum(M["WER_lenient"][i] * max(int(rated[i]["n_words"]), 1) for i in idx) / nw), 2),
                   "chrF": round(float(np.mean([M["chrF"][i] for i in idx])), 2)}

    summary = {"name": name, "folder": str(folder), "n_items_rated": len(rated), "n_clips": len(clips),
               "draws": a.draws, "rater_agreement": agree, "segment_level": seg, "system_level": sysl}
    out = Path(a.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{name}.summary.json").write_text(json.dumps(summary, indent=1, ensure_ascii=False))

    print(json.dumps(agree, indent=1))
    print(f"\n{'metric':12s} {'items':>5s} {'tau_b':>6s} {'95 % range':>16s} {'spearman':>8s} {'pair acc':>8s} {'vs WER (p)':>14s}")
    for n in names:
        s = seg[n]
        vs = f"{s['vs_WER_tau_diff']:+.3f} ({s['vs_WER_p']})" if "vs_WER_p" in s else ""
        print(f"{n:12s} {s['n_items']:5d} {s['kendall_tau_b']:6.3f} {str(s['tau_95']):>16s} {s['spearman']:8.3f} "
              f"{str(s['pair_accuracy_%']):>8s} {vs:>14s}")
    print("\nsystem level:")
    for s, v in sysl.items():
        print(f"  {s:10s} {v}")
    print("wrote", out / f"{name}.summary.json")


if __name__ == "__main__":
    main()
