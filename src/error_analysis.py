"""Error analysis: which word errors are real, and which are spelling / spacing noise?

Reads the per-utterance score files written by score.py (`results/scores/*.utts.tsv`,
columns ref_norm / hyp_norm, already normalised) and, for each model:

1. Splits every word error into *error regions* (runs of non-matching words between
   two matching words) and gives each region one type:
     spacing        same letters, only the spaces differ  (சாப்டியா டா -> சாப்டியாடா)
     wrong_language a Tamil word heard as English or the reverse (real error)
     close_spelling letters differ by <= 30 % (spoken vs written spelling, or a
                    changed ending: could be harmless OR a meaning change)
     english        an English (Latin) reference word is wrong
     deleted        words dropped
     inserted       extra words
     other          a different word
   The WER cost of a region is its S + D + I, so the types add up to the WER.
2. "Lenient WER" with spacing errors forgiven, then also close spellings.
3. WER by clip length and by recording kind.
4. How inconsistent the SPRING references themselves are about spacing
   (word pairs "a b" that also appear joined as "ab" in the training text).

Dev data only (never the test split). Usage:
  .venv/bin/python src/error_analysis.py
Writes results/error_analysis/{summary.json, examples_<model>.tsv, top_subs_<model>.tsv} (B, indicconformer).
"""
import csv
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

import jiwer
from rapidfuzz.distance import Levenshtein

csv.field_size_limit(sys.maxsize)
ROOT = Path(__file__).resolve().parents[1]
SCORES = ROOT / "results" / "scores"
MANIFESTS = ROOT / "data" / "spring" / "manifests"
OUT = ROOT / "results" / "error_analysis"

MODELS = [  # (label, hours of training data, score file stem)
    ("zero-shot", 0, "spring_dev_heldout__A_whisper_small"),
    ("10h", 10, "spring_dev_heldout__B_s1_train_10h_single_3ep"),
    ("25h", 25, "spring_dev_heldout__B_s1_train_25h_single"),
    ("50h", 50, "spring_dev_heldout__B_s1_train_50h_single"),
    ("100h", 100, "spring_dev_heldout__B_s1_train_100h_single"),
    ("B (208h)", 208, "spring_dev_heldout__B_s1_train_full_single"),
    ("Small full FT (208h)", 208, "spring_dev_heldout__S1_s1_train_full_single_fullft"),
    ("Medium+LoRA (208h)", 208, "spring_dev_heldout__S1_s1_train_full_single_medium_lr1e-4"),
    ("Turbo+LoRA (208h)", 208, "spring_dev_heldout__S1_s1_train_full_single_turbo"),
    ("IndicConformer rnnt", 0, "spring_dev_heldout__indicconformer_rnnt"),
    ("IndicConformer ctc", 0, "spring_dev_heldout__indicconformer_ctc"),
]
EXAMPLE_FILES = {"B (208h)": "B", "IndicConformer rnnt": "indicconformer"}  # examples_<slug>.tsv
TYPES = ["spacing", "wrong_language", "close_spelling", "english", "deleted", "inserted", "other"]
CLOSE = 0.30
MAX_REGION = 3
TYPO_RARE, TYPO_COMMON = 2, 20
LATIN = re.compile(r"[a-z]")
TAMIL = re.compile(r"[஀-௿]")
LEN_BINS = [(0, 2), (2, 4), (4, 8), (8, 15), (15, 1e9)]


def read_tsv(path):
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def regions(ref, hyp):
    """Yield (ref_words, hyp_words, cost) error pieces.

    A run of errors between two matching words is kept whole when it is short
    (<= MAX_REGION words on both sides), so spacing / spelling can be judged on
    the joined letters. Longer runs are split back into single-word pieces, so one
    long garbled stretch is not forgiven (or blamed) as a whole."""
    if not ref and not hyp:
        return
    if not ref:
        yield from (([], [w], 1) for w in hyp)
        return
    if not hyp:
        yield from (([w], [], 1) for w in ref)
        return
    o = jiwer.process_words(" ".join(ref), " ".join(hyp))
    run = []
    for ch in o.alignments[0] + [None]:
        if ch is not None and ch.type != "equal":
            run.append((ch.type, ref[ch.ref_start_idx:ch.ref_end_idx], hyp[ch.hyp_start_idx:ch.hyp_end_idx]))
            continue
        if run:
            r = [w for _, rr, _ in run for w in rr]
            h = [w for _, _, hh in run for w in hh]
            if max(len(r), len(h)) <= MAX_REGION:
                yield r, h, sum(len(rr) if t != "insert" else len(hh) for t, rr, hh in run)
            else:
                for t, rr, hh in run:
                    if t == "substitute":
                        yield from (([a], [b], 1) for a, b in zip(rr, hh))
                    elif t == "delete":
                        yield from (([a], [], 1) for a in rr)
                    else:
                        yield from (([], [b], 1) for b in hh)
        run = []


def classify(r, h):
    if not h:
        return "deleted"
    if not r:
        return "inserted"
    rj, hj = "".join(r), "".join(h)
    if rj == hj:
        return "spacing"
    r_en, h_en = bool(LATIN.search(rj)), bool(LATIN.search(hj))
    r_ta, h_ta = bool(TAMIL.search(rj)), bool(TAMIL.search(hj))
    if (r_en and not r_ta and h_ta and not h_en) or (r_ta and not r_en and h_en and not h_ta):
        return "wrong_language"
    if Levenshtein.normalized_distance(rj, hj) <= CLOSE:
        return "close_spelling"
    if r_en:
        return "english"
    return "other"


def len_bin(d):
    for lo, hi in LEN_BINS:
        if lo <= d < hi:
            return f"{lo}-{hi if hi < 1e9 else '+'}s"


def analyse(stem, meta, vocab):
    rows = read_tsv(SCORES / f"{stem}.utts.tsv")
    n_words = 0
    cost = Counter()
    count = Counter()
    by_len = defaultdict(lambda: [0, 0])
    by_kind = defaultdict(lambda: [0, 0])
    examples = defaultdict(list)
    subs = Counter()
    ref_typo = [0, 0]  # pieces, cost
    for row in rows:
        ref, hyp = row["ref_norm"].split(), row["hyp_norm"].split()
        n_words += len(ref)
        err = 0
        for r, h, c in regions(ref, hyp):
            t = classify(r, h)
            cost[t] += c
            count[t] += 1
            err += c
            examples[t].append((row["id"], " ".join(r), " ".join(h), row["ref_norm"], row["hyp_norm"]))
            if r and h and len(r) == 1 and len(h) == 1:
                subs[(r[0], h[0], t)] += 1
                if t == "close_spelling" and vocab[r[0]] <= TYPO_RARE and vocab[h[0]] >= TYPO_COMMON:
                    ref_typo[0] += 1
                    ref_typo[1] += c
        m = meta.get(row["id"], {})
        for table, key in ((by_len, len_bin(float(m.get("dur", 0)))), (by_kind, m.get("kind", "?"))):
            table[key][0] += err
            table[key][1] += len(ref)
    total = sum(cost.values())
    wer = 100 * total / n_words
    forgive1 = total - cost["spacing"]
    forgive2 = forgive1 - cost["close_spelling"]
    return {
        "n_utts": len(rows),
        "n_words": n_words,
        "WER": round(wer, 2),
        "WER_spacing_forgiven": round(100 * forgive1 / n_words, 2),
        "WER_spacing_spelling_forgiven": round(100 * forgive2 / n_words, 2),
        "share_of_errors_%": {t: round(100 * cost[t] / total, 1) for t in TYPES},
        "wer_points": {t: round(100 * cost[t] / n_words, 2) for t in TYPES},
        "regions": {t: count[t] for t in TYPES},
        "likely_reference_typo": {"pieces": ref_typo[0], "wer_points": round(100 * ref_typo[1] / n_words, 2)},
        "WER_by_length": {k: [round(100 * e / max(n, 1), 1), n] for k, (e, n) in sorted(by_len.items(), key=lambda kv: float(kv[0].split("-")[0]))},
        "WER_by_kind": {k: [round(100 * e / max(n, 1), 1), n] for k, (e, n) in sorted(by_kind.items())},
    }, examples, subs


def spacing_inconsistency(words, bigrams):
    """How often the training references write the same thing both split and joined."""
    pairs = {(a, b): n for (a, b), n in bigrams.items() if words.get(a + b, 0) >= 2 and n >= 2}
    top = sorted(pairs.items(), key=lambda kv: -min(kv[1], words[kv[0][0] + kv[0][1]]))[:25]
    return {
        "word_types": len(words),
        "pairs_written_both_ways": len(pairs),
        "split_occurrences": sum(pairs.values()),
        "joined_occurrences": sum(words[a + b] for a, b in pairs),
        "top": [{"split": f"{a} {b}", "n_split": n, "n_joined": words[a + b]} for (a, b), n in top],
    }


def write_examples(slug, examples, subs):
    with open(OUT / f"examples_{slug}.tsv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter="\t")
        w.writerow(["type", "utt_id", "ref_words", "hyp_words", "ref_sentence", "hyp_sentence"])
        for t in TYPES:
            for ex in examples[t][:40]:
                w.writerow([t, *ex])
    with open(OUT / f"top_subs_{slug}.tsv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter="\t")
        w.writerow(["ref", "hyp", "type", "count"])
        for (r, h, t), n in subs.most_common(100):
            w.writerow([r, h, t, n])


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    meta = {r["utt_id"]: r for r in read_tsv(MANIFESTS / "dev_heldout.tsv")}
    words, bigrams = Counter(), Counter()
    for row in read_tsv(MANIFESTS / "train_pool.tsv"):
        toks = row["text"].lower().split()
        words.update(toks)
        bigrams.update(zip(toks, toks[1:]))
    summary = {"close_spelling_threshold": CLOSE, "max_region_words": MAX_REGION,
               "typo_rule": f"ref word <= {TYPO_RARE}x and hyp word >= {TYPO_COMMON}x in train_pool text", "models": {}}
    for label, hours, stem in MODELS:
        if not (SCORES / f"{stem}.utts.tsv").exists():
            print("missing", stem)
            continue
        s, examples, subs = analyse(stem, meta, words)
        s["train_hours"] = hours
        summary["models"][label] = s
        if label in EXAMPLE_FILES:
            write_examples(EXAMPLE_FILES[label], examples, subs)
        print(f"{label:10s} WER {s['WER']:6.2f}  spacing-forgiven {s['WER_spacing_forgiven']:6.2f}  "
              f"+spelling {s['WER_spacing_spelling_forgiven']:6.2f}  typo {s['likely_reference_typo']}  shares {s['share_of_errors_%']}")
    summary["reference_spacing_inconsistency"] = spacing_inconsistency(words, bigrams)
    ri = summary["reference_spacing_inconsistency"]
    print(f"train refs: {ri['pairs_written_both_ways']} word pairs written both split and joined "
          f"({ri['split_occurrences']} split / {ri['joined_occurrences']} joined occurrences)")
    (OUT / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8")
    print("wrote", OUT)


if __name__ == "__main__":
    main()
