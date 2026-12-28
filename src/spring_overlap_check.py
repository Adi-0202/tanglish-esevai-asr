"""Possible speaker overlap in our SPRING held-out sets (audit Group 4, D-064). Reads saved files only; runs no model.

SPRING-INX's utt2spk maps every utterance to itself, so the corpus gives no speaker labels. Our held-out sets
(D-025) are disjoint by RECORDING (wav), but the recording names look like <kind>_r<NNN>_s<NNN>; if s<NNN> is a
speaker, the same person could be in train and in a held-out set, which would make SPRING held-out scores too good.

    .venv/bin/python src/spring_overlap_check.py [--set spring_dev_heldout] [--systems A_whisper_small B_s1_train_full_single ...]

For every held-out group it marks "shared" when its (kind, s-id as a NUMBER) also occurs in train_pool, then prints
WER per sub-corpus (SHA1P shared / SHA1P not shared / CRESC / IN) for each system from the saved per-clip scores.
The sub-corpora differ a lot in difficulty, so only rows of the SAME sub-corpus may be compared; with few not-shared
SHA1P groups this is a weak check. s-ids repeat across many r-sessions, so they may be session numbers, not people.
Conclusion for the paper either way: the held-out sets are recording-disjoint, not proven speaker-disjoint.
Writes results/spring_overlap_check__<set>.md (+ .json). Record it in results/result_metrics.md (tag CHECK).
"""
import argparse
import csv
import json
import re
import sys
from pathlib import Path

csv.field_size_limit(sys.maxsize)
ROOT = Path(__file__).resolve().parents[1]
MAN = ROOT / "data/spring/manifests"
SCORES = ROOT / "results/scores"
OUT = ROOT / "results/spring_overlap_check"
PAT = re.compile(r"^(ta_\w+?_[MC])_r(\d+)_[sS](\d+)$")


def groups(name):
    with open(MAN / f"{name}.tsv", encoding="utf-8") as f:
        return {r["group"] for r in csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE)}


def speaker_key(group):
    m = PAT.match(group)
    return (m.group(1), int(m.group(3))) if m else None       # s042 = s0042 = s42


def part(group, shared):
    if group.startswith("ta_IN_"):
        return "IN (no s-id)"
    if group.startswith("ta_CRESC"):
        return "CRESC shared" if group in shared else "CRESC not shared"
    return "SHA1P shared" if group in shared else "SHA1P not shared"


def shared_groups(held, train):
    train_keys = {speaker_key(g) for g in train} - {None}
    return {g for g in held if speaker_key(g) in train_keys}


def wer(rows):
    n = sum(int(r["n_words"]) for r in rows)
    return round(100 * sum(int(r["word_err"]) for r in rows) / n, 2) if n else None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--set", default="spring_dev_heldout")
    ap.add_argument("--systems", nargs="+", default=["A_whisper_small", "B_s1_train_full_single"])
    a = ap.parse_args()
    held_name = a.set.replace("spring_", "")
    held, train = groups(held_name), groups("train_pool")
    shared = shared_groups(held, train)
    res = {"set": a.set, "groups": len(held), "groups_possible_overlap": len(shared),
           "groups_without_s_id": sum(speaker_key(g) is None for g in held), "systems": {}}
    L = [f"# SPRING held-out: possible speaker overlap ({a.set})", "",
         f"{len(held)} recording groups; {len(shared)} share a `<kind>_s<id>` with train_pool (possible same speaker); "
         f"{res['groups_without_s_id']} have no s-id (IN recordings). SPRING gives no speaker labels (utt2spk = utterance).", ""]
    parts = ["SHA1P shared", "SHA1P not shared", "CRESC shared", "CRESC not shared", "IN (no s-id)"]
    present = [x for x in parts if any(part(g, shared) == x for g in held)]
    L += ["Groups per part: " + ", ".join(f"{x} {sum(part(g, shared) == x for g in held)}" for x in present), "",
          "| System | WER all | " + " | ".join(present) + " |", "|---|---|" + "---|" * len(present)]
    for s in a.systems:
        p = SCORES / f"{a.set}__{s}.utts.tsv"
        if not p.exists():
            L.append(f"| {s} | (no score file) | | |")
            continue
        with open(p, encoding="utf-8") as f:
            rows = list(csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE))
        x = {"all": wer(rows), **{k: wer([r for r in rows if part(r["unit"], shared) == k]) for k in present}}
        res["systems"][s] = x
        L.append(f"| {s} | {x['all']} | " + " | ".join(str(x[k]) for k in present) + " |")
    L += ["", "Compare only within one sub-corpus (SHA1P shared vs SHA1P not shared); the parts differ in difficulty. "
          "With few not-shared groups this is a weak check. Paper: recording-disjoint, not proven speaker-disjoint."]
    OUT.parent.mkdir(parents=True, exist_ok=True)
    Path(f"{OUT}__{a.set}.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    Path(f"{OUT}__{a.set}.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main()
