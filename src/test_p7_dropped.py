"""Checks speaker status dropped / partial in p7_freeze (D-063) with fake clips: .venv/bin/python src/test_p7_dropped.py"""
import tempfile
from pathlib import Path

import p6_prepare as p6
import p7_freeze as F

d = Path(tempfile.mkdtemp())
wav = d / "x.wav"
wav.write_bytes(b"RIFF")
CARD = {"card_id": "C1", "pool": "seen", "must_say": "", "words": ""}
SHEET = [{"speaker_id": s, "tier": "core", "split": sp, "gender": "M", "status": st}
         for s, sp, st in (("SPK_001", "test", "recorded"), ("SPK_002", "test", "dropped"),
                           ("SPK_021", "train", "partial"), ("SPK_022", "train", "planned"))]
CLIPS = {}
for spk, split, n in (("SPK_001", "test", 20), ("SPK_002", "test", 3), ("SPK_021", "train", 5)):
    for k in range(1, n + 1):
        cid = f"{spk}_{k:02d}"
        CLIPS[cid] = {"id": cid, "speaker": spk, "clip_no": k, "split": split, "rec": "1|t", "wav": wav, "dur": 5.0,
                      "room": "quiet", "card": CARD}
typed = {(c, "1|t"): ({"aditya": {"text": "சரி", "unsure": False}, "friend": {"text": "சரி", "unsure": False}}
                      if CLIPS[c]["split"] == "test" else {"aditya": {"text": "சரி", "unsure": False}}) for c in CLIPS}
real_csv = p6._csv
p6._csv = lambda path, delim=",": (SHEET if str(path).endswith("speaker_sheet.csv") else
                                   [{"speaker_id": c["speaker"], "clip_no": str(c["clip_no"]), "card_id": "C1"}
                                    for c in CLIPS.values()] if str(path).endswith("assignment.csv") else real_csv(path, delim))
p6._jsonl = lambda path: []
p6.load_clips = lambda: CLIPS
p6.TRANS = d
F.load_typed = lambda: typed
ready, todo, consent, skip = F.collect()
ids = {c["id"] for c in ready}
assert not any(i.startswith("SPK_002") for i in ids), "a dropped speaker's clips must be left out"
assert sum(i.startswith("SPK_021") for i in ids) == 5, "a partial speaker's clips are kept"
assert sum(v.startswith("speaker dropped") for v in skip.values()) == 3
assert todo == ["train SPK_022: not recorded (or set status dropped / partial in speaker_sheet.csv)"], todo
look = F.check_balance(ready)
assert any("SPK_002" in x for x in look) and any("fewer than 8" in x for x in look), look
# held-out reach after drops: only one test speaker says REV-107 -> LOOK line
real_csv_ = real_csv
unseen = F.Unseen(real_csv_(F.GLOSS))
for c in ready:
    c["text"] = "REV-107 க்கு apply" if c["speaker"] == "SPK_001" else "சரி"
look = F.check_balance(ready, unseen=unseen)
assert any("REV-107 (1)" in x for x in look), look
print("ALL OK")
