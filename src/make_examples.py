"""Build one example sentence per card for the recorder's "Need an idea?" button (D-042).

Input:  data/cards/cards.tsv (from make_cards.py) + data/cards/examples.yaml (frames per template, phrase per word,
        hand-written examples for the 30 test_unseen cards).
Output: data/cards/examples.tsv (card_id, example) + data/cards/examples/<SPK>.md is NOT made (the recorder shows them).
Check:  every card word and every "Must say" value appears in its example; the script fails otherwise.

    .venv/bin/python src/make_examples.py      (then src/build_recorder.py)
"""
import csv
import re
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
from make_cards import attach, is_tamil  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
CARDS = ROOT / "data" / "cards" / "cards.tsv"
SPEC = ROOT / "data" / "cards" / "examples.yaml"
OUT = ROOT / "data" / "cards" / "examples.tsv"
LABELS = ["mobile number (last 4 digits) ", "service code ", "application number ", "service number ",
          "reference number ", "transaction ID ", "survey number ", "year ", "token ", "fee ", "service charge "]
CODE = re.compile(r"^[A-Z]{3}-\d{3}$")


def value(item):
    for lab in LABELS:
        if item.startswith(lab):
            return item[len(lab):]
    return item


def build(c, spec):
    words = [w.strip() for w in c["words"].split("|") if w.strip()]
    must = [m.strip() for m in c["must_say"].split("|") if m.strip()]
    if c["pool"] == "test_unseen":
        text = spec["unseen"][c["card_id"]]
    else:
        text = spec["frames"][c["template"]]
        topic = words[0]
        if is_tamil(topic):
            for e in ("க்கு", "ல"):
                text = text.replace("{T} " + e + " ", attach(topic, e) + " ")
        text = text.replace("{T}", topic)
        ph = []
        for w in words[1:]:
            ph.append(spec["code_phrase"].format(w=w) if CODE.match(w) else spec["phrases"][w])
        text = text.replace("{W}", " ".join(ph))
    for i, m in enumerate(must, 1):
        text = text.replace(f"{{M{i}}}", m).replace(f"{{V{i}}}", value(m))
    text = re.sub(r"\s+", " ", text).strip()
    def has(w):     # Tamil topics may carry their ending joined on (புதுமை பெணுக்கு), as on the cards
        forms = [w] + ([attach(w, "க்கு"), attach(w, "ல")] if is_tamil(w) else [])
        return any(f.lower() in text.lower() for f in forms)
    missing = [w for w in words if not has(w)] + [value(m) for m in must if value(m) not in text]
    if "{" in text:
        missing.append("unfilled slot")
    return text, missing


def main():
    spec = yaml.safe_load(open(SPEC, encoding="utf-8"))
    cards = list(csv.DictReader(open(CARDS, encoding="utf-8"), delimiter="\t"))
    rows, bad = [], []
    for c in cards:
        try:
            text, missing = build(c, spec)
        except KeyError as e:
            bad.append(f"{c['card_id']}: no frame/phrase for {e}")
            continue
        if missing:
            bad.append(f"{c['card_id']}: example lacks {missing}: {text}")
        rows.append({"card_id": c["card_id"], "example": text})
    with open(OUT, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["card_id", "example"], delimiter="\t")
        w.writeheader()
        w.writerows(rows)
    print(f"{len(rows)} examples -> {OUT}")
    for b in bad:
        print("FAIL", b)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
