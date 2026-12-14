"""WER_translit: WER where an English word written in Tamil letters (or the reverse) counts as right.

Re-scores saved per-utterance files (results/scores/*.utts.tsv, normalised ref/hyp) with the
transliteration-aware matcher in translit_match.py (D-047). Dev data only.

  .venv/bin/python src/score_translit.py            # all dev systems below
Writes results/translit/summary.json and results/translit/rewrites_<system>.tsv (every accepted
match, for checking by eye; not in git).
"""
import csv
import json
import sys
from pathlib import Path

import jiwer

sys.path.insert(0, str(Path(__file__).resolve().parent))
from translit_match import rewrite, script  # noqa: E402

csv.field_size_limit(sys.maxsize)
ROOT = Path(__file__).resolve().parents[1]
SCORES = ROOT / "results" / "scores"
OUT = ROOT / "results" / "translit"
SYSTEMS = [
    ("Whisper-Small zero-shot", "spring_dev_heldout__A_whisper_small"),
    ("IndicConformer RNNT", "spring_dev_heldout__indicconformer_rnnt"),
    ("IndicConformer CTC", "spring_dev_heldout__indicconformer_ctc"),
    ("Small+LoRA 10h", "spring_dev_heldout__B_s1_train_10h_single_3ep"),
    ("Small+LoRA 25h", "spring_dev_heldout__B_s1_train_25h_single"),
    ("Small+LoRA 50h", "spring_dev_heldout__B_s1_train_50h_single"),
    ("Small+LoRA 100h", "spring_dev_heldout__B_s1_train_100h_single"),
    ("B (Small+LoRA 208h)", "spring_dev_heldout__B_s1_train_full_single"),
    ("Small full FT 208h", "spring_dev_heldout__S1_s1_train_full_single_fullft"),
    ("Medium+LoRA 208h", "spring_dev_heldout__S1_s1_train_full_single_medium_lr1e-4"),
    ("Turbo+LoRA 208h", "spring_dev_heldout__S1_s1_train_full_single_turbo"),
]


def errors(ref, hyp):
    if not ref:
        return len(hyp), [], 0
    if not hyp:
        return len(ref), [False] * len(ref), 0
    o = jiwer.process_words(" ".join(ref), " ".join(hyp))
    hits = [False] * len(ref)
    for ch in o.alignments[0]:
        if ch.type == "equal":
            for k in range(ch.ref_start_idx, ch.ref_end_idx):
                hits[k] = True
    return o.substitutions + o.deletions + o.insertions, hits, 0


def score(stem, slug):
    rows = list(csv.DictReader(open(SCORES / f"{stem}.utts.tsv", encoding="utf-8"), delimiter="\t",
                               quoting=csv.QUOTE_NONE))
    n = e0 = e1 = n_en = hit0 = hit1 = r_en = r_ta = 0
    examples = []
    for row in rows:
        ref, hyp = row["ref_norm"].split(), row["hyp_norm"].split()
        new, a, b = rewrite(ref, hyp)
        r_en += a
        r_ta += b
        err0, h0, _ = errors(ref, hyp)
        err1, h1, _ = errors(ref, new)
        n += len(ref)
        e0 += err0
        e1 += err1
        en = [i for i, w in enumerate(ref) if script(w) == "en"]
        n_en += len(en)
        hit0 += sum(h0[i] for i in en) if h0 else 0
        hit1 += sum(h1[i] for i in en) if h1 else 0
        if new != hyp:
            changed = [(h, w) for h, w in zip(hyp, new) if h != w] if len(new) == len(hyp) else []
            examples.append((row["id"], row["ref_norm"], row["hyp_norm"], " | ".join(f"{h}->{w}" for h, w in changed)))
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / f"rewrites_{slug}.tsv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter="\t")
        w.writerow(["utt_id", "ref", "hyp", "changed"])
        w.writerows(examples)
    return {"n_words": n, "WER": round(100 * e0 / n, 2), "WER_translit": round(100 * e1 / n, 2),
            "WER_points_from_script": round(100 * (e0 - e1) / n, 2),
            "english_word_acc": round(100 * hit0 / max(n_en, 1), 2),
            "english_word_acc_translit": round(100 * hit1 / max(n_en, 1), 2),
            "n_english_ref_words": n_en, "matches_en_ref_ta_hyp": r_en, "matches_ta_ref_en_hyp": r_ta,
            "utts_changed": len(examples)}


def main():
    res = {}
    for label, stem in SYSTEMS:
        if not (SCORES / f"{stem}.utts.tsv").exists():
            print("missing", stem)
            continue
        slug = stem.split("__", 1)[1]
        res[label] = score(stem, slug)
        r = res[label]
        print(f"{label:24s} WER {r['WER']:6.2f} -> translit {r['WER_translit']:6.2f}  "
              f"English acc {r['english_word_acc']:5.1f} -> {r['english_word_acc_translit']:5.1f}  "
              f"matches en->ta {r['matches_en_ref_ta_hyp']}, ta->en {r['matches_ta_ref_en_hyp']}")
    (OUT / "summary.json").write_text(json.dumps(res, indent=1, ensure_ascii=False))
    print("wrote", OUT)


if __name__ == "__main__":
    main()
