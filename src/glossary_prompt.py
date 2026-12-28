"""P14 extra 2: the glossary prompt (D-059). Whisper is given 15 likely civic words as "previous text" before it listens.

Rule (fixed before any e-Sevai result): the 15 glossary terms with role "seen" that occur most often in the frozen TRAIN
transcripts (data/private/frozen/train.tsv), ties broken by glossary order. Never dev/test text, never dev_unseen /
test_unseen words (the prompt must not hand the model the words we test it on).
Until the freeze exists, --preview counts the words on the train cards instead (a stand-in, never used for results).

    .venv/bin/python src/glossary_prompt.py              # after P7 freeze -> data/glossary/prompt_v1.txt
    .venv/bin/python src/glossary_prompt.py --preview    # from train cards  -> data/private/p14/prompt_preview.txt

Use: src/transcribe.py --prompt-file data/glossary/prompt_v1.txt  (output names end in __prompt).
Report: WER, civic seen/unseen, and FALSE INSERTIONS (civic words written that were not said) with and without it.
"""
import argparse
import collections
import csv
import sys
from pathlib import Path

from asr_metrics import GLOSSARY, Glossary, prep

ROOT = Path(__file__).resolve().parents[1]
FROZEN_TRAIN = ROOT / "data/private/frozen/train.tsv"
CARDS = ROOT / "data/cards/cards.tsv"
N = 15
MAX_TOKENS = 120     # Whisper: prompt + 225 new tokens must stay under 448; keep it small


def glossary_rows():
    with open(GLOSSARY, encoding="utf-8") as f:
        return {r["id"]: r for r in csv.DictReader(f)}


def count_terms(texts, gl):
    c = collections.Counter()
    for t in texts:
        for _, _, gid, role in gl.find(prep(t)):
            if role == "seen":
                c[gid] += 1
    return c


def pick(counts, rows, n=N):
    order = {gid: i for i, gid in enumerate(rows)}
    best = sorted(counts, key=lambda g: (-counts[g], order[g]))[:n]
    assert all(rows[g]["role"] == "seen" for g in best)
    return [rows[g]["word"] for g in best], {rows[g]["word"]: counts[g] for g in best}


def prompt_text(words):
    return ", ".join(words) + "."


def n_tokens(text):
    from transformers import WhisperProcessor
    return len(WhisperProcessor.from_pretrained("openai/whisper-small").get_prompt_ids(text))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--preview", action="store_true", help="count words on the train cards (before the freeze)")
    ap.add_argument("--n", type=int, default=N)
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    rows, gl = glossary_rows(), Glossary()
    if a.preview:
        with open(CARDS, encoding="utf-8") as f:
            texts = [w for r in csv.DictReader(f, delimiter="\t") if r["pool"] == "train" for w in r["words"].split("|")]
        source, out = "train cards (preview)", Path(a.out or ROOT / "data/private/p14/prompt_preview.txt")
    else:
        if not FROZEN_TRAIN.exists():
            sys.exit(f"no {FROZEN_TRAIN.relative_to(ROOT)} yet: run src/p7_freeze.py --freeze first (or use --preview)")
        with open(FROZEN_TRAIN, encoding="utf-8") as f:
            texts = [r["text"] for r in csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE)]
        source, out = f"frozen train transcripts ({len(texts)} clips)", Path(a.out or ROOT / "data/glossary/prompt_v1.txt")
    words, counts = pick(count_terms(texts, gl), rows, a.n)
    text = prompt_text(words)
    k = n_tokens(text)
    if k > MAX_TOKENS:
        sys.exit(f"prompt is {k} tokens (> {MAX_TOKENS}); use fewer words")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text + "\n", encoding="utf-8")
    print(f"source: {source}\n" + "\n".join(f"  {c:4d}  {w}" for w, c in counts.items()))
    print(f"prompt ({k} Whisper tokens): {text}\n-> {out.relative_to(ROOT) if out.is_relative_to(ROOT) else out}")


if __name__ == "__main__":
    main()
