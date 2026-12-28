"""Decoding-cap check (D-064): frozen decoding stops after 225 new tokens (D-035). Reads saved files only.

    .venv/bin/python src/cap_check.py --ref data/spring/manifests/dev_heldout.tsv \
        --hyps results/hyp/spring_dev_heldout__A_whisper_small.tsv results/hyp/spring_dev_heldout__B_s1_train_full_single.tsv \
        --name spring_dev_heldout

Counts (1) references longer than the cap (these can never be fully right: the end is cut for every system) and
(2) per system, outputs that reached the cap (>= 220 tokens: cut off, or a runaway loop). Uses the Whisper tokenizer.
Writes results/cap_check__<name>.md (+ .json). Record the numbers in results/result_metrics.md.
"""
import argparse
import csv
import json
import sys
from pathlib import Path

csv.field_size_limit(sys.maxsize)
ROOT = Path(__file__).resolve().parents[1]
CAP, NEAR = 225, 220


def read(path):
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ref", required=True)
    ap.add_argument("--hyps", nargs="*", default=[])
    ap.add_argument("--name", required=True)
    a = ap.parse_args()
    from transformers import WhisperTokenizerFast
    tok = WhisperTokenizerFast.from_pretrained("openai/whisper-small", language="ta", task="transcribe")
    n = lambda t: len(tok(t, add_special_tokens=False).input_ids)   # noqa: E731
    refs = [r for r in read(a.ref) if not r.get("drop_reason")]
    rid = "utt_id" if "utt_id" in refs[0] else "id"
    rlen = [n(r["text"]) for r in refs]
    over = sum(x > CAP for x in rlen)
    res = {"refs": len(refs), "refs_over_cap": over, "ref_max_tokens": max(rlen), "systems": {}}
    L = [f"# Decoding cap check: {a.name} (cap {CAP} new tokens, D-035)", "",
         f"{len(refs)} references; **{over} are longer than {CAP} tokens** (max {max(rlen)}): their end is cut for every "
         "system, so they always count some deletions.", "", "| System | outputs | reached the cap (>= 220 tokens) |",
         "|---|---|---|"]
    ids = {r[rid] for r in refs}
    for h in a.hyps:
        rows = [r for r in read(h) if r.get("utt_id", r.get("id")) in ids]
        hit = sum(n(r["hyp"] or "") >= NEAR for r in rows)
        name = Path(h).stem
        res["systems"][name] = {"outputs": len(rows), "at_cap": hit}
        L.append(f"| {name} | {len(rows)} | {hit} ({100 * hit / max(1, len(rows)):.1f} %) |")
    out = ROOT / f"results/cap_check__{a.name}"
    Path(f"{out}.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    Path(f"{out}.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main()
