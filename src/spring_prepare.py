"""P8: build cleaned SPRING-INX manifests, held-out splits and nested training subsets.

Why our own held-out split: the official SPRING-INX train/dev/eval are split by UTTERANCE, not by
recording. All 985 recordings appear in train and dev, and 804 also in eval, so the same voices are in
train and test. We hold out whole recording groups (Left+Right of a call together) for our dev/test.

Outputs (data/spring/, git-ignored) and results/spring_prep_stats.md (committed):
    manifests/all.tsv          every utterance + filter flags
    manifests/train_pool.tsv   clean utts usable for training (never our dev/test groups, never official eval)
    manifests/train_{10,25,50,100}h.tsv, train_full.tsv   nested subsets (10h is inside 25h, ...)
    manifests/dev_heldout.tsv  clean utts of held-out dev groups;  dev_300.tsv quick in-training eval
    manifests/test_heldout.tsv clean utts of held-out test groups (MAIN SPRING test; log every use)
    manifests/eval_official.tsv  clean official eval (for comparison with other papers only)

    .venv/bin/python src/spring_prepare.py
"""
import csv
import random
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

from transformers import WhisperTokenizer

sys.path.insert(0, str(Path(__file__).parent))
from text_norm import normalize  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
SPRING = ROOT / "Datasets" / "SPRING_INX_Tamil_R1"
OUT = ROOT / "data" / "spring" / "manifests"
STATS = ROOT / "results" / "spring_prep_stats.md"

SEED = 20261202
MIN_DUR = 0.5            # seconds
MAX_CPS = 25.0           # normalized characters (no spaces) per second: above = text too long for audio
MIN_CPS, MIN_CPS_DUR = 2.0, 3.0   # below 2 chars/s on clips > 3 s = text too short for audio
MAX_TOKENS = 440         # Whisper decoder limit 448, minus prefix tokens
TEST_HOURS, DEV_HOURS = 5.0, 3.0
SUBSETS = [10, 25, 50, 100]


def read_kaldi(p):
    d = {}
    for line in open(p, encoding="utf-8"):
        line = line.rstrip("\n")
        if line.strip():
            k, _, v = line.partition("\t") if "\t" in line else line.partition(" ")
            d[k] = v.strip()
    return d


def group_of(wav_id):
    return re.sub(r"_(Left|Right)$", "", wav_id)


def kind_of(wav_id):
    return "IN" if "_IN_" in wav_id else re.search(r"ta_([A-Z0-9]+_[A-Z])_", wav_id).group(1)


def main():
    tok = WhisperTokenizer.from_pretrained("openai/whisper-small", language="tamil", task="transcribe")
    rows = []
    for split in ("train", "dev", "eval"):
        text, segs = read_kaldi(SPRING / split / "text"), read_kaldi(SPRING / split / "segments")
        for utt, seg in segs.items():
            wav, a, b = seg.split()
            a, b = float(a), float(b)
            raw = text.get(utt, "")
            norm = normalize(raw)
            dur = b - a
            cps = len(norm.replace(" ", "")) / dur if dur > 0 else 999
            ntok = len(tok(norm).input_ids) if norm else 0
            reason = ("empty_text" if not norm else
                      "too_short" if dur < MIN_DUR else
                      "text_too_long_for_audio" if cps > MAX_CPS else
                      "text_too_short_for_audio" if (cps < MIN_CPS and dur > MIN_CPS_DUR) else
                      "too_many_tokens" if ntok > MAX_TOKENS else "")
            rows.append(dict(utt_id=utt, official_split=split, wav_id=wav, group=group_of(wav), kind=kind_of(wav),
                             start=f"{a:.3f}", end=f"{b:.3f}", dur=f"{dur:.3f}", n_tokens=ntok,
                             drop_reason=reason, text=norm, raw_text=raw))

    # ---- held-out recording groups, stratified by recording kind ----
    rng = random.Random(SEED)
    hours_by_group = defaultdict(float)
    kind_by_group = {}
    for r in rows:
        hours_by_group[r["group"]] += float(r["dur"]) / 3600
        kind_by_group[r["group"]] = r["kind"]
    groups = sorted(hours_by_group)
    rng.shuffle(groups)
    total = sum(hours_by_group.values())
    kind_hours = Counter()
    for g in groups:
        kind_hours[kind_by_group[g]] += hours_by_group[g]
    role = {}
    for target_name, target_h in (("test", TEST_HOURS), ("dev", DEV_HOURS)):
        got = Counter()
        for g in groups:
            k = kind_by_group[g]
            want = target_h * kind_hours[k] / total
            if g not in role and got[k] < want:
                role[g] = target_name
                got[k] += hours_by_group[g]
    for r in rows:
        r["heldout"] = role.get(r["group"], "")

    # ---- write manifests ----
    OUT.mkdir(parents=True, exist_ok=True)
    cols = ["utt_id", "official_split", "wav_id", "group", "kind", "heldout", "start", "end", "dur",
            "n_tokens", "drop_reason", "text", "raw_text"]

    def write(name, rs):
        with open(OUT / name, "w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=cols, delimiter="\t", quoting=csv.QUOTE_MINIMAL)
            w.writeheader()
            w.writerows(rs)
        return rs

    clean = [r for r in rows if not r["drop_reason"]]
    write("all.tsv", rows)
    pool = write("train_pool.tsv", [r for r in clean if not r["heldout"] and r["official_split"] != "eval"])
    dev = write("dev_heldout.tsv", [r for r in clean if r["heldout"] == "dev"])
    test = write("test_heldout.tsv", [r for r in clean if r["heldout"] == "test"])
    evo = write("eval_official.tsv", [r for r in clean if r["official_split"] == "eval"])
    dev300 = rng.sample(dev, 300)
    write("dev_300.tsv", sorted(dev300, key=lambda r: r["utt_id"]))

    order = pool[:]
    rng.shuffle(order)
    subsets, acc, i = {}, 0.0, 0
    for h in SUBSETS:
        while i < len(order) and acc < h * 3600:
            acc += float(order[i]["dur"])
            i += 1
        subsets[h] = write(f"train_{h}h.tsv", order[:i])
    write("train_full.tsv", order)

    # ---- stats ----
    H = lambda rs: sum(float(r["dur"]) for r in rs) / 3600  # noqa: E731
    drops = Counter(r["drop_reason"] for r in rows if r["drop_reason"])
    drop_h = defaultdict(float)
    for r in rows:
        if r["drop_reason"]:
            drop_h[r["drop_reason"]] += float(r["dur"]) / 3600
    toks = sorted(int(r["n_tokens"]) for r in clean)
    tps = sorted(int(r["n_tokens"]) / float(r["dur"]) for r in clean)
    g_test = {r["group"] for r in test}
    g_dev = {r["group"] for r in dev}
    g_train = {r["group"] for r in pool}
    assert not (g_test & g_train) and not (g_dev & g_train) and not (g_test & g_dev)
    lines = [
        "# SPRING-INX Tamil R1: preparation stats (P8)", "",
        f"Generated by `src/spring_prepare.py` (seed {SEED}). Manifests in `data/spring/manifests/` (not in git).", "",
        f"Total: {len(rows):,} utterances, {H(rows):.1f} h, {len(hours_by_group)} recording groups (Left+Right of a call = 1 group).", "",
        "## Dropped by cleaning", "", "| Reason | Utterances | Hours |", "|---|---|---|",
        *[f"| {k} | {v:,} | {drop_h[k]:.2f} |" for k, v in drops.most_common()],
        f"| **kept** | {len(clean):,} | {H(clean):.1f} |", "",
        "## Splits (recording-group disjoint: no recording is in two of these)", "",
        "| Set | Utterances | Hours | Groups | Use |", "|---|---|---|---|---|",
        f"| train_pool | {len(pool):,} | {H(pool):.1f} | {len(g_train)} | Stage 1 training |",
        f"| dev_heldout | {len(dev):,} | {H(dev):.1f} | {len(g_dev)} | model selection (dev_300 = quick check during training) |",
        f"| test_heldout | {len(test):,} | {H(test):.1f} | {len(g_test)} | **main SPRING test** (log every use) |",
        f"| eval_official | {len(evo):,} | {H(evo):.1f} | - | official eval, for comparison only (shares recordings with official train) |", "",
        "## Nested training subsets (each contains the smaller ones)", "", "| Subset | Utterances | Hours |", "|---|---|---|",
        *[f"| train_{h}h | {len(subsets[h]):,} | {H(subsets[h]):.1f} |" for h in SUBSETS],
        f"| train_full | {len(order):,} | {H(order):.1f} |", "",
        "## Whisper token lengths (clean utterances, incl. special tokens)", "",
        f"median {toks[len(toks)//2]}, 95th pct {toks[int(.95*len(toks))]}, max {toks[-1]}; "
        f"tokens per second: median {tps[len(tps)//2]:.1f}, 95th pct {tps[int(.95*len(tps))]:.1f}", "",
    ]
    STATS.write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
