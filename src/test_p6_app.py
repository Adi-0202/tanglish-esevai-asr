"""Checks the typing page's rules with fake clips (no real data is read or written): .venv/bin/python src/test_p6_app.py"""
import tempfile
from pathlib import Path

import p6_prepare as p6
import transcribe_app as T
from fastapi.testclient import TestClient

p6.TRANS = Path(tempfile.mkdtemp())
CARD = {"words": "EC", "must_say": "survey number 53/6A | token 12"}
CLIPS = {i: {"id": i, "speaker": i[:7], "clip_no": 1, "split": s, "rec": "1|t1", "wav": Path(__file__), "dur": 5.0,
             "room": "quiet", "card": CARD} for i, s in (("SPK_001_01", "test"), ("SPK_012_01", "dev"))}
p6.load_clips = lambda: CLIPS
# a draft for the test clip is planted on purpose: the page must still hide it
p6.load_drafts = lambda: {(i, "1|t1"): {"draft": "DRAFT TEXT"} for i in CLIPS}
c = TestClient(T.make_app(), base_url="http://127.0.0.1:8765")


def save(who, cid, text="abc", rec="1|t1", listened=True):
    return c.post("/api/save", json={"who": who, "id": cid, "rec": rec, "text": text, "listened": listened}).status_code


def get(cid, who):
    return c.get(f"/api/clip/{cid}", params={"who": who}).json()


t = get("SPK_001_01", "aditya")
assert t["text"] == "" and not t["has_draft"] and t["words"] is None and t["must_say"] is None, "test clip leaks help"
assert get("SPK_012_01", "aditya")["text"] == "DRAFT TEXT"
assert save("aditya", "SPK_001_01", "secret one") == 200
f = get("SPK_001_01", "friend")
assert f["text"] == "" and f["saved_by"] is None, "friend can see the owner's test text"
assert c.get("/api/clips?who=friend").json()[0]["state"] == "todo"
assert get("SPK_001_01", "aditya")["text"] == "secret one"
assert save("aditya", "SPK_012_01", "dev text") == 200 and get("SPK_012_01", "friend")["text"] == "dev text"
assert save("aditya", "SPK_012_01", "") == 400 and save("aditya", "SPK_012_01", listened=False) == 400
assert save("aditya", "SPK_012_01", rec="0|old") == 409 and save("A B", "SPK_012_01") == 400
h = c.post("/api/check", json={"id": "SPK_012_01", "text": "survey number 53/67 token 12"}).json()["hints"]
assert len(h) == 1 and "53/6A" in h[0]
assert c.post("/api/check", json={"id": "SPK_001_01", "text": "53/67"}).json()["hints"] == [], "test clip gets a card hint"
assert c.get("/", headers={"host": "evil.example"}).status_code == 403
CLIPS["SPK_012_01"]["rec"] = "2|t2"                           # recorded again
assert c.get("/api/clips?who=aditya").json()[1]["state"] == "again" and get("SPK_012_01", "aditya")["saved_by"] is None
assert save("friend", "SPK_001_01", "secret two") == 200
T.export_test("aditya", "friend")
assert (p6.TRANS / "test_friend.txt").read_text() == "SPK_001_01\tsecret two\n"
f = get("SPK_001_01", "final")                                # settling: only now are both texts shown together
assert f["both"] == {"aditya": "secret one", "friend": "secret two"} and f["text"] == ""
assert [x["id"] for x in c.get("/api/clips?who=final").json()] == ["SPK_001_01"], "final must list only double-typed test clips"
assert save("final", "SPK_012_01", rec="2|t2") == 403
assert get("SPK_001_01", "aditya")["both"] is None
assert save("final", "SPK_001_01", "settled") == 200 and save("friend", "SPK_001_01", "changed my mind") == 403
assert get("SPK_001_01", "friend")["locked"] and get("SPK_001_01", "friend")["text"] == "secret two"
CLIPS["SPK_001_01"]["rec"] = "2|t2"                           # recorded again: only one person typed the new take
assert save("aditya", "SPK_001_01", rec="2|t2") == 200
assert c.get("/api/clip/SPK_001_01?who=final").status_code == 403 and c.get("/api/clips?who=final").json() == []
assert c.get("/style.css").status_code == 200
print("ALL OK")
