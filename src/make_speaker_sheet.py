"""P3: create the speaker sheet (60 planned slots; the first 48 = 'core' are the guaranteed minimum).

Why fixed slots: every speaker is tied to ONE split (train/dev/test) BEFORE recording, so no voice can
end up in both training and testing. Core slots alone already give a complete 32/8/8 design
(24 M / 24 F); stretch slots (12) are recorded only if more people are available.

Writes (only if they do not exist yet, so filled-in sheets are never overwritten):
    data/speaker_sheet.csv            in git: IDs, split, collector, gender, ... (NO names)
    data/private/speakers.csv         NOT in git: speaker_id -> real name, phone (for scheduling only)

    .venv/bin/python src/make_speaker_sheet.py
    .venv/bin/python src/make_speaker_sheet.py --check     # validate the filled-in sheet any time
"""
import argparse
import csv
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SHEET = ROOT / "data" / "speaker_sheet.csv"
PRIVATE = ROOT / "data" / "private" / "speakers.csv"
COLS = ["speaker_id", "tier", "split", "collector", "gender", "pilot", "record_order", "status", "consent_research",
        "consent_release", "session_date", "age_band", "home_district", "phone_model", "quiet_room", "noisy_place",
        "notes"]
STATUSES = {"planned", "booked", "recorded", "checked", "partial", "dropped"}   # partial / dropped: see p7_freeze (D-063)

# (split, tier, collector, genders in ID order). Owner and friend each record 2M+2F in every block,
# so collector and gender are balanced inside every split (D-007).
BLOCKS = [
    ("test", "core", "owner", "MMFF"), ("test", "core", "friend", "MMFF"),
    ("test", "stretch", "owner", "M"), ("test", "stretch", "friend", "F"),
    ("dev", "core", "owner", "MMFF"), ("dev", "core", "friend", "MMFF"),
    ("dev", "stretch", "owner", "F"), ("dev", "stretch", "friend", "M"),
    ("train", "core", "owner", "MMMMMMMMFFFFFFFF"), ("train", "core", "friend", "MMMMMMMMFFFFFFFF"),
    ("train", "stretch", "owner", "MMFF"), ("train", "stretch", "friend", "MMFF"),
]
PILOT = {"SPK_011", "SPK_012", "SPK_013", "SPK_015", "SPK_017"}   # 5 dev core speakers: 3 owner + 2 friend, 3 M + 2 F


def order_of(r):
    """Recording order: pilot (dev) -> test core -> other dev core -> train core -> stretch (test, dev, train)."""
    key = {("test", "core"): 1, ("dev", "core"): 2, ("train", "core"): 3,
           ("test", "stretch"): 4, ("dev", "stretch"): 5, ("train", "stretch"): 6}[(r["split"], r["tier"])]
    return (0 if r["pilot"] == "yes" else key, r["speaker_id"])


def build():
    rows, n = [], 0
    for split, tier, coll, genders in BLOCKS:
        for g in genders:
            n += 1
            sid = f"SPK_{n:03d}"
            rows.append(dict.fromkeys(COLS, "") | dict(speaker_id=sid, tier=tier, split=split, collector=coll,
                                                         gender=g, pilot="yes" if sid in PILOT else "no",
                                                         status="planned"))
    for i, r in enumerate(sorted(rows, key=order_of), 1):
        r["record_order"] = i
    return rows


def check(rows):
    ok = True

    def bad(msg):
        nonlocal ok
        ok = False
        print("PROBLEM:", msg)

    ids = [r["speaker_id"] for r in rows]
    if len(ids) != len(set(ids)):
        bad("duplicate speaker_id")
    for r in rows:
        if r["status"] not in STATUSES:
            bad(f"{r['speaker_id']}: status '{r['status']}' not in {sorted(STATUSES)}")
        if r["status"] in {"recorded", "checked", "partial"} and r["consent_research"] != "yes":
            bad(f"{r['speaker_id']}: recorded without consent_research=yes")
    live = [r for r in rows if r["status"] != "dropped"]
    print(f"{'split':6} {'tier':8} {'M':>3} {'F':>3} {'owner':>6} {'friend':>6}  recorded")
    for split in ("train", "dev", "test"):
        for tier in ("core", "stretch"):
            rs = [r for r in live if r["split"] == split and r["tier"] == tier]
            g, c = Counter(r["gender"] for r in rs), Counter(r["collector"] for r in rs)
            done = sum(r["status"] in {"recorded", "checked"} for r in rs)
            print(f"{split:6} {tier:8} {g['M']:3} {g['F']:3} {c['owner']:6} {c['friend']:6}  {done}/{len(rs)}")
    core = [r for r in live if r["tier"] == "core"]
    need = {"train": 32, "dev": 8, "test": 8}
    for s, k in need.items():
        n = sum(r["split"] == s for r in core)
        if n < k:
            bad(f"core {s} has {n} speakers, minimum is {k}: fill a dropped slot with a NEW person of the same "
                f"gender and collector (new speaker_id at the end, same split)")
    print("OK" if ok else "fix the problems above")
    return ok


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    if not SHEET.exists():
        with open(SHEET, "w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=COLS)
            w.writeheader()
            w.writerows(build())
        print("wrote", SHEET)
    if not PRIVATE.exists():
        PRIVATE.parent.mkdir(parents=True, exist_ok=True)
        with open(PRIVATE, "w", encoding="utf-8", newline="") as f:
            w = csv.writer(f)
            w.writerow(["speaker_id", "real_name", "phone", "college_or_place", "notes"])
            for r in build():
                w.writerow([r["speaker_id"], "", "", "", ""])
        print("wrote", PRIVATE, "(git-ignored)")
    rows = list(csv.DictReader(open(SHEET, encoding="utf-8")))
    sys.exit(0 if check(rows) else 1)


if __name__ == "__main__":
    main()
