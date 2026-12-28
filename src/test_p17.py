"""Checks for p17_release.py on a made-up frozen dataset (nothing real is read except the cards and glossary).

  .venv/bin/python src/test_p17.py
"""
import argparse
import csv
import hashlib
import json
import sys
import tempfile
from pathlib import Path

import numpy as np
import soundfile as sf

import p17_release as rel

OK = True


def check(name, cond, extra=""):
    global OK
    OK &= bool(cond)
    print(("ok   " if cond else "FAIL ") + name + (f"  ({extra})" if extra and not cond else ""))


def must_exit(fn, why):
    try:
        fn()
    except SystemExit as e:
        check(f"refuses: {why}", e.code not in (0, None), e.code)
        return
    check(f"refuses: {why}", False, "did not stop")


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


cards = {r["card_id"]: r for r in rel.read_tsv(rel.CARDS)}
card_num = next(c for c in cards.values() if any(ch.isdigit() for ch in c["must_say"]) and
                len(rel.digits(c["must_say"])) >= 6)
dummy = card_num["must_say"].split()[-1]
plain = next(c for c in cards.values() if not rel.digits(c["must_say"] + c["situation"]))


def fake(root, extra_text=""):
    (root / "audio").mkdir(parents=True)
    rows = {"train": [], "dev": [], "test": []}
    spk = {"SPK_101": ("train", "F"), "SPK_102": ("train", "M"), "SPK_103": ("dev", "F"), "SPK_104": ("test", "M"),
           "SPK_105": ("test", "F")}
    for s, (split, g) in spk.items():
        for n in (1, 2):
            uid = f"{s}_{n:02d}"
            sf.write(root / "audio" / f"{uid}.flac", np.random.default_rng(n).normal(0, .05, 16000).astype("float32"), 16000)
            text = f"என் number {dummy} சார்" if n == 1 else "patta transfer பண்ணனும்" + extra_text
            rows[split].append({"utt_id": uid, "wav_id": uid, "start": "0", "end": "1", "dur": "1.0", "n_tokens": "5",
                                "drop_reason": "", "text": text, "raw_text": text + " SECRET_RAW", "split": split,
                                "speaker": s, "card_id": card_num["card_id"] if n == 1 else plain["card_id"], "pool": split,
                                "room": "quiet", "gender": g, "device": "phone", "terms": ""})
    for s in rows:
        rel.write_tsv(root / f"{s}.tsv", rows[s], list(rows["train"][0]))
    hashes = {str(p.relative_to(root)): sha(p) for p in sorted(root.rglob("*")) if p.is_file()}
    (root / "hashes.json").write_text(json.dumps(hashes))


def speakers(path):
    recs = [
        {"speaker_id": "SPK_101", "consent_research": True, "consent_release": True, "age_band": "18-25", "collector": "COLLECTOR_X",
         "home_district": "DISTRICT_X", "phone_model": "MODEL_X", "notes": "NOTE_X", "session_date": "2026-12-20"},
        {"speaker_id": "SPK_102", "consent_research": True, "consent_release": False, "age_band": "18-25"},
        {"speaker_id": "SPK_103", "consent_research": True, "consent_release": True, "age_band": "26-35"},
        {"speaker_id": "SPK_104", "consent_research": True, "consent_release": True, "age_band": "18-25"},
        {"speaker_id": "SPK_104", "consent_research": True, "consent_release": True, "age_band": "18-25"},
        {"speaker_id": "SPK_105", "consent_research": True, "consent_release": "yes", "age_band": "18-25"},
    ]
    path.write_text("\n".join(json.dumps(r) for r in recs) + "\n")


def args(**kw):
    return argparse.Namespace(**{"license": "cc-by-4.0", "withdrawn": [], "allow": [], "out": None, **kw})


with tempfile.TemporaryDirectory() as tmp:
    tmp = Path(tmp)
    fz, sp = tmp / "frozen", tmp / "speakers.jsonl"
    fake(fz)
    speakers(sp)
    out = rel.build_dataset(args(withdrawn=["SPK_105"]), fz, sp, tmp / "rel")
    got = {r["speaker"] for s in rel.SPLITS for r in rel.read_tsv(out / f"{s}.tsv")}
    check("only consenting, not withdrawn speakers", got == {"SPK_101", "SPK_103", "SPK_104"}, got)
    check("audio only for released clips", sorted(p.stem for p in (out / "audio").iterdir()) ==
          sorted(f"{s}_0{n}" for s in got for n in (1, 2)))
    blob = "".join(p.read_text(encoding="utf-8") for p in out.rglob("*") if p.suffix in (".tsv", ".md", ".json"))
    check("no private fields leak", not any(x in blob for x in ("COLLECTOR_X", "DISTRICT_X", "MODEL_X", "NOTE_X",
                                                                 "2026-12-20", "SECRET_RAW")))
    check("public columns only", list(rel.read_tsv(out / "train.tsv")[0]) == rel.CLIP_COLS)
    check("age band kept", rel.read_tsv(out / "speakers.tsv")[0]["age_band"] == "18-25")
    ck = json.loads((out / "checksums.json").read_text())
    check("checksums match files", all(sha(out / k) == v for k, v in ck.items()) and "audio/SPK_101_01.flac" in ck)
    card = (out / "README.md").read_text()
    check("dataset card has licence + sizes", "license: cc-by-4.0" in card and "| train | 2 | 1 (1 / 0)" in card, card[:400])
    check("cards limited to used cards", {r["card_id"] for r in rel.read_tsv(out / "cards.tsv")} ==
          {card_num["card_id"], plain["card_id"]})
    must_exit(lambda: rel.build_dataset(args(), fz, sp, tmp / "rel"), "existing output folder")

    fz2 = tmp / "frozen2"
    fake(fz2, extra_text=" 9876543210")
    must_exit(lambda: rel.build_dataset(args(), fz2, sp, tmp / "rel2"), "phone-like number not on the card")
    ok = rel.build_dataset(args(allow=[f"{s}_02" for s in ("SPK_101", "SPK_103", "SPK_104", "SPK_105")]), fz2, sp, tmp / "rel3")
    check("--allow passes a listened number", ok.exists())

    (fz / "audio" / "SPK_101_01.flac").write_bytes(b"changed")
    must_exit(lambda: rel.build_dataset(args(), fz, sp, tmp / "rel4"), "audio changed after the freeze")
    check("no half-built folder left", not (tmp / "rel4").exists())
    (fz / "train.tsv").write_text((fz / "train.tsv").read_text() + "\n")
    must_exit(lambda: rel.build_dataset(args(), fz, sp, tmp / "rel5"), "manifest changed after the freeze")
    (fz / "hashes.json").unlink()
    must_exit(lambda: rel.build_dataset(args(), fz, sp, tmp / "rel6"), "not frozen")

    # model card from real saved SPRING scores (B), into the temp folder
    mc = rel.model_card(argparse.Namespace(system="B_s1_train_full_single", repo="Adi-0202/tanglish-s1-train-full-single",
                                           base="openai/whisper-small", license="cc-by-4.0"), out_dir=tmp / "p17")
    t = mc.read_text()
    summ = json.loads((rel.SCORES / "spring_dev_heldout__B_s1_train_full_single.summary.json").read_text())
    check("model card copies WER from the saved file", f"| WER % | {summ['WER']} |" in t, t[t.find("| WER"):][:80])
    check("missing sets left out", "e-Sevai test" not in t)
    must_exit(lambda: rel.model_card(argparse.Namespace(system="nope", repo="x", base="y", license="z"),
                                     out_dir=tmp / "p17"), "system with no scores")

print("\nALL OK" if OK else "\nSOME CHECKS FAILED")
sys.exit(0 if OK else 1)
