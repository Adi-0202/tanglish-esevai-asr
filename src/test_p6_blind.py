"""Checks the blind dev check and the agreement rule (D-061) with fake clips: .venv/bin/python src/test_p6_blind.py"""
import tempfile
from pathlib import Path

import p6_prepare as p6
import transcribe_app as T
from fastapi.testclient import TestClient

p6.TRANS = Path(tempfile.mkdtemp())
CARD = {"words": "EC", "must_say": "token 12"}
SPEC = (("SPK_001_01", "test"), ("SPK_013_01", "dev"), ("SPK_013_02", "dev"))
CLIPS = {i: {"id": i, "speaker": i[:7], "clip_no": 1, "split": s, "rec": "1|t1", "wav": Path(__file__), "dur": 5.0,
             "room": "quiet", "card": CARD} for i, s in SPEC}
p6.load_clips = lambda: CLIPS
p6.load_drafts = lambda: {(i, "1|t1"): {"draft": "DRAFT TEXT"} for i in CLIPS}
c = TestClient(T.make_app(), base_url="http://127.0.0.1:8765")
assert T.in_blind_sample("SPK_013_01") and not T.in_blind_sample("SPK_013_02")


def save(who, cid, text="abc", mode=""):
    return c.post("/api/save", json={"who": who, "id": cid, "rec": "1|t1", "text": text, "listened": True,
                                     "mode": mode}).status_code


def get(cid, who, mode=""):
    return c.get(f"/api/clip/{cid}", params={"who": who, "mode": mode})


# ---- blind dev check
assert c.get("/api/clips", params={"who": "aditya", "mode": "blind"}).status_code == 403, "owner saw the cards"
ids = [x["id"] for x in c.get("/api/clips", params={"who": "friend", "mode": "blind"}).json()]
assert ids == ["SPK_013_01"], f"only sampled dev clips are offered blind: {ids}"
b = get("SPK_013_01", "friend", "blind").json()
assert b["text"] == "" and b["words"] is None and b["must_say"] is None and not b["has_draft"], "blind clip leaks help"
assert get("SPK_013_02", "friend", "blind").status_code == 403, "non-sampled clip opened blind"
assert get("SPK_001_01", "friend", "blind").status_code == 403, "test clip opened blind"
hint = lambda mode: c.post("/api/check", json={"id": "SPK_013_01", "text": "token 13", "mode": mode}).json()["hints"]  # noqa: E731
assert hint("") and hint("blind") == [], "blind check leaks the card value through the spelling check"
assert save("friend", "SPK_013_01", "blind words", "blind") == 200
assert get("SPK_013_01", "friend", "blind").json()["text"] == "blind words"
assert T.load_typed() == {}, "a blind save must never become a reference"
assert get("SPK_013_01", "aditya").json()["text"] == "DRAFT TEXT", "blind text must not show in normal typing"
assert save("aditya", "SPK_013_01", "x", "blind") == 403, "owner typed blind"
assert save("aditya", "SPK_013_01", "reference words") == 200
assert get("SPK_013_01", "final", "blind").status_code == 403
# the friend opens the draft-based version -> no more blind edits, and later blind rows would not count
assert get("SPK_013_02", "friend").status_code == 200                 # not in the sample: nothing logged
assert get("SPK_013_01", "friend", "blind").status_code == 200
assert get("SPK_013_01", "friend").status_code == 200                 # draft seen now
assert get("SPK_013_01", "friend", "blind").status_code == 403
assert save("friend", "SPK_013_01", "edited after the draft", "blind") == 403
assert c.get("/api/clips", params={"who": "friend", "mode": "blind"}).json() == []

# ---- agreement uses the version from before "final" first opened the clip
assert save("aditya", "SPK_001_01", "one two") == 200
assert save("friend", "SPK_001_01", "one three") == 200
assert get("SPK_001_01", "final").status_code == 200          # final sees both texts now
assert save("aditya", "SPK_001_01", "one three") == 200       # owner copies the friend's text afterwards
T.export_test("aditya", "friend")
assert (p6.TRANS / "test_aditya.txt").read_text() == "SPK_001_01\tone two\n", "a late edit counted for agreement"
assert T.load_typed()[("SPK_001_01", "1|t1")]["aditya"]["text"] == "one three", "the newest text is still kept"
print("ALL OK")

# ---- blind_dev_check on the fake data (draft-based ref "reference words", blind "blind words")
import blind_dev_check as BD  # noqa: E402
p6.load_drafts = lambda: {(i, "1|t1"): {"raw": "reference words", "draft": "reference words"} for i in CLIPS}
BD.OUT = p6.TRANS / "out"
r = BD.run(draws=200)
assert r["clips"] == 1 and r["agreement"]["WER"] == 50.0, r
assert r["B_draft"]["WER_vs_draft_based_ref"] == 0.0 and r["B_draft"]["WER_vs_blind_ref"] == 50.0, r
assert r["B_draft"]["diff_points"] == -50.0, "negative = B looks better against the draft-based reference"
print("ALL OK (blind_dev_check)")
