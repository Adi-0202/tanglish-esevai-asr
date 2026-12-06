"""Score one system's output against references (P9).

    .venv/bin/python src/score.py --ref data/spring/manifests/dev_heldout.tsv --hyp results/hyp/A_dev.tsv \
        --name spring_dev__A_whisper_small

ref TSV: needs an id column (utt_id or id), a text column (text) and a resampling-unit column (speaker_id, or
         group for SPRING = recording group). Rows with a non-empty drop_reason are skipped.
hyp TSV: columns utt_id (or id) and hyp (raw model output). Every reference id must have a hypothesis
         (an empty string is allowed = the model said nothing).

Writes results/scores/<name>.utts.tsv (one row per utterance; input for bootstrap.py) and
results/scores/<name>.summary.json, and prints the summary.
If the reference file is a TEST set, log the run in logs/test_access_log.md first (CLAUDE.md rule 7).
"""
import argparse
import csv
import json
import sys
from pathlib import Path

from asr_metrics import Scorer, summarize

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results/scores"
csv.field_size_limit(sys.maxsize)


def read_tsv(path):
    return list(csv.DictReader(open(path, encoding="utf-8"), delimiter="\t", quoting=csv.QUOTE_NONE))


def pick(cols, *names):
    for n in names:
        if n in cols:
            return n
    sys.exit(f"none of the columns {names} found in {cols}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ref", required=True)
    ap.add_argument("--hyp", required=True)
    ap.add_argument("--name", required=True, help="e.g. spring_dev__A_whisper_small")
    ap.add_argument("--unit", default=None, help="resampling unit column (default: speaker_id or group)")
    ap.add_argument("--partial", action="store_true",
                    help="score only references that have a hypothesis (quick DEV checks; never for reported numbers)")
    a = ap.parse_args()

    refs = [r for r in read_tsv(a.ref) if not r.get("drop_reason")]
    rid, rtext = pick(refs[0].keys(), "utt_id", "id"), pick(refs[0].keys(), "text")
    unit = a.unit or pick(refs[0].keys(), "speaker_id", "group")
    hyps = read_tsv(a.hyp)
    hid, htext = pick(hyps[0].keys(), "utt_id", "id"), pick(hyps[0].keys(), "hyp")
    hmap = {h[hid]: (h[htext] or "") for h in hyps}
    missing = [r[rid] for r in refs if r[rid] not in hmap]
    if missing and a.partial:
        print(f"PARTIAL: scoring {len(refs) - len(missing)} of {len(refs)} references")
        refs = [r for r in refs if r[rid] in hmap]
    elif missing:
        sys.exit(f"{len(missing)} reference ids have no hypothesis, e.g. {missing[:3]}")

    sc = Scorer.for_refs([r[rtext] for r in refs])
    rows = []
    for r in refs:
        row = {"id": r[rid], "unit": r[unit], **sc.utterance(r[rtext], hmap[r[rid]])}
        rows.append(row)

    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / f"{a.name}.utts.tsv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()), delimiter="\t", quoting=csv.QUOTE_NONE,
                           escapechar="\\")
        w.writeheader()
        w.writerows(rows)
    summ = {"name": a.name, "ref": str(a.ref), "hyp": str(a.hyp), **summarize(rows)}
    (OUT / f"{a.name}.summary.json").write_text(json.dumps(summ, indent=1, ensure_ascii=False), encoding="utf-8")
    width = max(len(k) for k in summ)
    for k, v in summ.items():
        print(f"{k:<{width}}  {v}")


if __name__ == "__main__":
    main()
