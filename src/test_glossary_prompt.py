"""Checks for the glossary prompt word list (D-059).  .venv/bin/python src/test_glossary_prompt.py"""
import sys

from asr_metrics import Glossary
from glossary_prompt import count_terms, glossary_rows, pick, prompt_text

OK = True


def check(name, cond, extra=""):
    global OK
    OK &= bool(cond)
    print(("ok   " if cond else "FAIL ") + name + (f"  ({extra})" if extra and not cond else ""))


rows, gl = glossary_rows(), Glossary()
by_role = {}
for r in rows.values():
    by_role.setdefault(r["role"], []).append(r["word"])
seen, unseen = by_role["seen"], by_role["test_unseen"] + by_role["dev_unseen"]

texts = [f"{seen[0]} வேணும்", f"{seen[0]} {seen[1]} பண்ணனும்", f"{seen[2]} ok", f"{unseen[0]} {unseen[0]} {unseen[0]}"]
c = count_terms(texts, gl)
words, counts = pick(c, rows, n=3)
check("most frequent first", words[0] == seen[0] and counts[seen[0]] == 2, words)
check("unseen words never counted", all(rows[g]["role"] == "seen" for g in c) and unseen[0] not in words, words)
check("ties keep glossary order", words[1:] == [seen[1], seen[2]], words)
check("n respected", len(pick(c, rows, n=2)[0]) == 2)
check("same input, same list", pick(count_terms(texts, gl), rows, n=3)[0] == words)
check("prompt text is a plain comma list", prompt_text(["OTP", "patta"]) == "OTP, patta.")

print("\nALL OK" if OK else "\nSOME CHECKS FAILED")
sys.exit(0 if OK else 1)
