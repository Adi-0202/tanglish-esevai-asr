"""How many glossary words are on the cards, and how many have been recorded so far?

  .venv/bin/python src/glossary_coverage.py        (writes results/glossary_coverage.md)

"On the card" = in the card's words, must-say value or situation (same rule as src/make_cards.py).
"Heard" = found in the typed text, or in model B's draft when nothing is typed yet. Drafts misspell civic words, so for
drafts this is a LOWER limit; "near" also accepts a close spelling (>= 80 % same letters). Test clips are counted by card only.
"""
import collections
import csv
import difflib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import p6_prepare as p6  # noqa: E402
from make_cards import word_regex  # noqa: E402

GLOSS = {r["word"]: r for r in csv.DictReader(open(ROOT / "data/glossary/glossary_v1.csv", encoding="utf-8"))}
RX = {w: word_regex(w) for w in GLOSS}


def squash(t):
    return "".join(ch for ch in t.lower() if not ch.isspace() and ch != "-")


def near(word, text):
    w, toks, n = squash(word), text.split(), len(word.replace("-", " ").split())
    if len(w) < 5 or any(ch.isdigit() for ch in w):       # short words and codes: a close spelling is a different word
        return w in {squash(" ".join(toks[i:i + k])) for i in range(len(toks)) for k in range(1, n + 2)}
    return any(difflib.SequenceMatcher(None, w, squash(" ".join(toks[i:i + k]))).ratio() >= 0.8
               for i in range(len(toks)) for k in range(max(1, n - 1), n + 2))


def main():
    cards = {c["card_id"]: c for c in p6._csv(ROOT / "data/cards/cards.tsv", "\t")}
    plan = p6._csv(ROOT / "data/cards/assignment.csv")
    on = {k: {w for w, rx in RX.items() if rx.search(" ".join([c["words"], c["must_say"], c["situation"]]))}
          for k, c in cards.items()}
    clips, drafts = p6.load_clips(), p6.load_drafts()
    typed = {}
    for r in p6._jsonl(p6.TRANS / "typed.jsonl"):
        typed[(r["id"], r["rec"])] = r["text"]

    groups = collections.OrderedDict()
    for label, keep in (("Planned: all 60 speakers", lambda r: True), ("Planned: 48 core speakers", lambda r: r["tier"] == "core"),
                        ("Planned: core train only", lambda r: r["tier"] == "core" and r["split"] == "train")):
        groups[label] = [on[r["card_id"]] for r in plan if keep(r)]
    for label, sp in (("Recorded: all", None), ("Recorded: train", "train"), ("Recorded: dev", "dev"), ("Recorded: test", "test")):
        groups[label] = [on[c["card"]["card_id"]] for c in clips.values() if sp in (None, c["split"])]

    n_role = collections.Counter(g["role"] for g in GLOSS.values())
    out = ["# Glossary coverage", "", f"Glossary: {len(GLOSS)} words = {dict(n_role)}. Recorded so far: {len(clips)} clips, "
           f"{len({c['speaker'] for c in clips.values()})} speakers.", "",
           "| Clips | Number | Glossary words on their cards | seen | dev_unseen | test_unseen | seen words on 5+ clips |", "|---|---|---|---|---|---|---|"]
    for label, sets in groups.items():
        cnt = collections.Counter(w for s in sets for w in s)
        role = collections.Counter(GLOSS[w]["role"] for w in cnt)
        five = sum(n >= 5 and GLOSS[w]["role"] == "seen" for w, n in cnt.items())
        out.append(f"| {label} | {len(sets)} | {len(cnt)} / {len(GLOSS)} | {role['seen']} / {n_role['seen']} | "
                   f"{role['dev_unseen']} / {n_role['dev_unseen']} | {role['test_unseen']} / {n_role['test_unseen']} | {five} |")

    exact, close, pairs, hit, hit_near = set(), set(), 0, 0, 0
    asked = set()
    for c in clips.values():
        if c["split"] == "test":
            continue
        key = (c["id"], c["rec"])
        text = typed.get(key) or drafts.get(key, {}).get("draft", "")
        listed = [w.strip() for w in c["card"]["words"].split("|") if w.strip() in GLOSS]
        e = {w for w, rx in RX.items() if rx.search(text)}
        k = e | {w for w in GLOSS if near(w, text)}
        exact |= e
        close |= k
        asked |= set(listed)
        pairs += len(listed)
        hit += sum(w in e for w in listed)
        hit_near += sum(w in k for w in listed)
    out += ["", f"Heard in train + dev clips ({len(typed)} typed, the rest model drafts): **{len(exact)}** different glossary words "
            f"exactly, **{len(close)}** with close spellings.",
            f"Words listed on those cards: {len(asked)} different, {pairs} card-word pairs; found in the clip's text: "
            f"{hit} exactly ({100 * hit / pairs:.0f} %), {hit_near} with close spellings ({100 * hit_near / pairs:.0f} %)."]
    never = [w for w in GLOSS if w not in set().union(*groups["Planned: all 60 speakers"])]
    todo = [w for w in GLOSS if w not in set().union(*groups["Recorded: all"])]
    out += ["", f"On no card at all ({len(never)}): " + (", ".join(never) or "none"), "",
            f"Not on a recorded card yet ({len(todo)}):"]
    for role in ("seen", "dev_unseen", "test_unseen"):
        out.append(f"- {role}: " + (", ".join(w for w in todo if GLOSS[w]["role"] == role) or "none"))
    text = "\n".join(out) + "\n"
    (ROOT / "results/glossary_coverage.md").write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
