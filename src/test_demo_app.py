"""Checks for the P17 demo page that need no model download (models are only loaded on a real transcribe call).

  .venv/bin/python src/test_demo_app.py
"""
import base64
import sys

import numpy as np
from fastapi.testclient import TestClient

import demo_app as d

OK = True


def check(name, cond, extra=""):
    global OK
    OK &= bool(cond)
    print(("ok   " if cond else "FAIL ") + name + (f"  ({extra})" if extra and not cond else ""))


m = d.Marker()
w = m.words("என் patta transfer application REV-104 ல 2 OTP வரல")
kinds = {x["w"]: (x["kind"], x["term"]) for x in w}
check("civic word marked", kinds["patta"][0] == "civic" or kinds["transfer"][0] == "civic", kinds)
check("code marked", kinds["REV-104"][0] == "code", kinds["REV-104"])
check("number marked", kinds["2"][0] == "num", kinds["2"])
check("Tamil word plain", kinds["வரல"] == ("ta", ""), kinds["வரல"])
check("hyp_hits marks the wrong word", d.hyp_hits("OTP வரல சார்".split(), "OTP வரல்ல சார்".split()) == [True, False, True])
check("hyp_hits with empty ref", d.hyp_hits([], ["a"]) == [False])
w2 = m.words("OTP வரல்ல சார்", ref="OTP வரல சார்")
check("words carry ok flags with a reference", [x["ok"] for x in w2] == [True, False, True], w2)
s = m.score("REV-104 apply பண்ணனும்", "REV-104 apply பண்ணனும்")
check("score: perfect output", s["word_err"] == 0 and s["n_num"] == 1 and s["num_hit"] == 1, s)
check("unseen civic words labelled unseen", all(x["term"] in ("", "seen", "unseen") for x in w))

app = d.make_app(["A", "B"], d.PORT)
c = TestClient(app, base_url=f"http://127.0.0.1:{d.PORT}")
check("systems listed", [x["key"] for x in c.get("/api/systems").json()] == ["A", "B"])
clips = c.get("/api/clips").json()
check("only dev clips offered", all(x["id"] for x in clips) and "wav" not in (clips[0] if clips else {}))
train_ids = [k for k, v in __import__("p6_prepare").load_clips().items() if v["split"] != "dev"]
if train_ids:
    check("train/test clip audio refused", c.get(f"/api/audio/{train_ids[0]}").status_code == 404)
    r = c.post("/api/transcribe", json={"system": "A", "clip": train_ids[0]})
    check("train/test clip transcribe refused", r.status_code == 404, r.status_code)
pcm = base64.b64encode(np.zeros(1000, "<i2").tobytes()).decode()
check("too-short audio refused", c.post("/api/transcribe", json={"system": "A", "pcm16": pcm}).status_code == 400)
long = base64.b64encode(np.zeros(31 * 16000, "<i2").tobytes()).decode()
check("too-long audio refused", c.post("/api/transcribe", json={"system": "A", "pcm16": long}).status_code == 400)
check("unknown system refused", c.post("/api/transcribe", json={"system": "C", "pcm16": pcm}).status_code == 400)
check("non-JSON post refused", c.post("/api/transcribe", content=b"x").status_code == 415)
far = TestClient(app, base_url="http://example.com")
check("other hosts refused", far.get("/api/systems").status_code == 403)

print("\nALL OK" if OK else "\nSOME CHECKS FAILED")
sys.exit(0 if OK else 1)
