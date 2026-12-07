"""P5: copy the card data the recorder needs into app/recorder/data/ (run after every make_cards.py + make_examples.py).

The recorder folder must be self-contained, because it is uploaded as a Hugging Face Space.
Only non-private data is copied: cards, assignment, and the speaker SLOTS (IDs, split, collector,
gender). Real names (data/private/) are never copied.

    .venv/bin/python src/build_recorder.py
"""
import csv
import json
import shutil
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
DST = ROOT / "app" / "recorder" / "data"
SLOT_COLS = ["speaker_id", "tier", "split", "collector", "gender", "pilot", "record_order"]


def main():
    DST.mkdir(parents=True, exist_ok=True)
    shutil.copy(ROOT / "data" / "cards" / "cards.tsv", DST / "cards.tsv")
    shutil.copy(ROOT / "data" / "cards" / "assignment.csv", DST / "assignment.csv")
    shutil.copy(ROOT / "data" / "cards" / "examples.tsv", DST / "examples.tsv")   # "Need an idea?" (D-042)
    rows = list(csv.DictReader(open(ROOT / "data" / "speaker_sheet.csv", encoding="utf-8")))
    with open(DST / "speakers.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=SLOT_COLS)
        w.writeheader()
        w.writerows({k: r[k] for k in SLOT_COLS} for r in rows)
    spec = yaml.safe_load(open(ROOT / "data" / "cards" / "card_spec.yaml", encoding="utf-8"))
    (DST / "meta.json").write_text(json.dumps({"practice": spec["practice"], "instruction": spec["instruction"]},
                                              ensure_ascii=False, indent=1), encoding="utf-8")
    print("copied cards, assignment, speaker slots, practice cards ->", DST)


if __name__ == "__main__":
    main()
