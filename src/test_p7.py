"""Plants leaks on purpose and checks that p7_freeze catches each one: .venv/bin/python src/test_p7.py"""
import json
import tempfile
from pathlib import Path

import numpy as np
import p6_prepare as p6
import p7_freeze as F
import soundfile as sf

U = F.Unseen(p6._csv(F.GLOSS))


def clip(i, split, text, **k):
    return {"id": i, "speaker": i[:7], "split": split, "text": F.normalize(text), "raw_text": text, "card_id": i,
            "planned_card": i, "sha": i, "dur": 10.0, "n_tokens": 50, "must_say": "", "room": "quiet", "gender": "M",
            "device": "phone", "terms": "", "pool": split, **k}


tr = clip("SPK_021_01", "train", "income certificate க்கு apply பண்ணணும்")
te = clip("SPK_001_01", "test", "பட்டா transfer க்கு என்ன document வேணும்")
ok = {"SPK_021": True, "SPK_001": True}
# clean data gives no alarm
assert F.check_speakers_and_cards([tr, te], ok) == [] and F.check_same_audio([tr, te]) == []
assert F.check_unseen([tr, te], U, ["சரி வாங்க"]) == [] and F.check_similar([tr, te]) == ([], []) and F.check_text([tr, te]) == ([], [])
# each planted problem is caught
assert "two splits" in F.check_speakers_and_cards([tr, clip("SPK_021_02", "test", "x")], ok)[0]
assert "card" in F.check_speakers_and_cards([tr, {**te, "card_id": tr["id"], "planned_card": tr["id"]}], ok)[0]
assert "planned" in F.check_speakers_and_cards([{**tr, "planned_card": "Z"}], ok)[0]
assert "consent" in F.check_speakers_and_cards([tr], {"SPK_021": False})[0]
assert F.check_same_audio([tr, {**te, "sha": tr["sha"]}])
assert "same text" in F.check_similar([tr, {**te, "text": tr["text"]}])[0][0]
assert F.check_similar([tr, clip("SPK_001_02", "test", tr["raw_text"] + " sir")])[1]
assert F.check_similar([tr, {**tr, "id": "SPK_021_09"}]) == ([], [])                       # same split is fine
for t in ("TANGEDCO office", "tangedco ல", "pds 502 க்கு", "PDS-502", "அடங்கல் copy", "அடங்கலுக்கு", "guideline value",
          "தமிழ் புதல்வனுக்கு", "எல் எல் ஆர் வாங்கணும்", "a register copy", "DigiLocker app"):
    assert F.check_unseen([clip("SPK_021_03", "train", t)], U), f"missed held-out word in: {t}"
for t in ("PDS-501 க்கு", "PDS card", "certificate", "அடங்காது", "unemployment", "பசி அடங்கலைன்னா"):
    assert not F.check_unseen([clip("SPK_021_03", "train", t)], U), f"false alarm: {t}"
assert not F.check_unseen([clip("SPK_012_01", "dev", "TANGEDCO")], U)                      # allowed in dev
assert F.check_unseen([clip("SPK_012_01", "dev", "FMB sketch")], U)                        # test word in dev
assert not F.check_unseen([clip("SPK_001_01", "test", "FMB sketch")], U)
assert F.check_unseen([], U, ["அந்த TANGEDCO office"])
assert F.check_text([{**tr, "dur": 31.0}])[0] and F.check_text([{**tr, "text": ""}])[0]
assert F.check_text([{**tr, "must_say": "survey number 53/6A"}])[1]
row = lambda t, unsure=False: {"text": t, "unsure": unsure}  # noqa: E731
assert F.pick_text("dev", {"a": row("x"), "b": row("y")}) == ("y", None) and F.pick_text("train", {})[1]
assert F.pick_text("test", {"a": row("x")})[1] and F.pick_text("test", {"a": row("x"), "b": row("y")})[1]
assert F.pick_text("test", {"a": row("OTP யே"), "b": row("OTP ஏ")})[0]
assert F.pick_text("test", {"a": row("x"), "b": row("y"), "final": row("z")}) == ("z", None)
# freeze, reload with the training loader, then detect a changed file
d = Path(tempfile.mkdtemp())
F.ROOT, F.OUT, F.SUMMARY = d, d / "frozen", d / "s.md"
rng = np.random.default_rng(0)
for c in (tr, te):
    c["wav"], c["x"] = d / f"{c['id']}.wav", (rng.normal(0, 3000, 16001)).astype("int16")
    sf.write(c["wav"], c["x"], 16000, subtype="PCM_16")
F.write_frozen([tr, te], {})
from spring_dataset import load_clip, load_manifest  # noqa: E402
r = load_manifest(d / "frozen/train.tsv")[0]
assert r["text"] == tr["text"] and np.array_equal((load_clip(r, d / "frozen/audio") * 32768).astype("int16"), tr["x"])


def verify_code():
    try:
        F.verify()
    except SystemExit as e:
        return e.code


assert verify_code() == 0
with open(d / "frozen/test.tsv", "a") as f:
    f.write("x")
assert verify_code() == 1
json.loads((d / "frozen/hashes.json").read_text())
try:
    F.write_frozen([tr, te], {})
    raise AssertionError("froze twice")
except SystemExit:
    pass
print("ALL OK")
