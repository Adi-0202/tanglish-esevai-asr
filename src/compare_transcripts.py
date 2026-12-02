"""Compare two people's transcripts of the same clips (agreement test, P1 and P6).

Each file: one transcript per line, same clip order. Optional "clip_id<TAB>text" lines.
Prints rule problems, every differing line (raw), and WER/CER after normalize().

    .venv/bin/python src/compare_transcripts.py data/agreement_test/owner.txt data/agreement_test/friend.txt
"""
import re
import sys

import jiwer

from text_norm import check_rules, normalize


def load(path):
    rows = []
    for line in open(path, encoding="utf-8"):
        line = line.rstrip("\n")
        if not line.strip() or line.startswith("#"):
            continue
        m = re.match(r"^\s*([A-Za-z0-9_\-]+)\s*(?:\t|:\s)\s*(.*)$", line)   # "id<TAB>text" or "id: text"
        key, txt = (m.group(1), m.group(2)) if m else (str(len(rows) + 1), line)
        rows.append((key, txt.strip()))
    return rows


def main(a_path, b_path):
    a, b = load(a_path), load(b_path)
    if len(a) != len(b):
        sys.exit(f"different number of lines: {len(a)} vs {len(b)}")
    for name, rows in (("A", a), ("B", b)):
        for key, txt in rows:
            for p in check_rules(txt):
                print(f"[{name} {key}] rule: {p}")
    print()
    n_diff = 0
    for (ka, ta), (_, tb) in zip(a, b):
        if ta != tb:
            n_diff += 1
            print(f"[{ka}]\n  A: {ta}\n  B: {tb}")
    ra = [normalize(t) or "<empty>" for _, t in a]
    rb = [normalize(t) or "<empty>" for _, t in b]
    print(f"\nlines identical (raw): {len(a) - n_diff}/{len(a)}")
    print(f"WER (B vs A, normalized): {100 * jiwer.wer(ra, rb):.1f} %")
    print(f"CER (B vs A, normalized): {100 * jiwer.cer(ra, rb):.1f} %")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
