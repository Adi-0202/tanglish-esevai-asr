"""Checks for the noisy test copies (P15) on MADE-UP audio in a temp folder (no real test clip is read):
    .venv/bin/python src/test_p15.py"""
import csv
import hashlib
import json
import shutil
import tempfile
from pathlib import Path

import numpy as np
import soundfile as sf

from noise_mix import SR, mix_noise
from p15_noisy_test import build, read_tsv

COLS = ["utt_id", "wav_id", "start", "end", "dur", "n_tokens", "drop_reason", "text", "split", "speaker", "room"]


def fake_frozen(root, loud=False):
    rng = np.random.default_rng(0)
    (root / "audio").mkdir(parents=True)
    rows = []
    for spk in ("SPK_901", "SPK_902"):
        for n in range(1, 6):
            cid = f"{spk}_{n:02d}"
            t = np.arange(int(SR * (2 + n * 0.5))) / SR
            x = (0.9 if loud and n == 1 else 0.2) * np.sin(2 * np.pi * 220 * t) * (1 + 0.3 * rng.standard_normal(len(t)))
            x = np.clip(x, -1, 1).astype(np.float32)
            sf.write(root / "audio" / f"{cid}.flac", x, SR, subtype="PCM_16")
            rows.append({"utt_id": cid, "wav_id": cid, "start": "0.000", "end": f"{len(x) / SR:.6f}",
                         "dur": f"{len(x) / SR:.3f}", "n_tokens": 10, "drop_reason": "", "text": "fake text",
                         "split": "test", "speaker": spk, "room": "quiet" if n <= 3 else "noisy"})
    with open(root / "test.tsv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, COLS, delimiter="\t")
        w.writeheader()
        w.writerows(rows)
    (root / "hashes.json").write_text(json.dumps({"test.tsv": hashlib.sha256((root / "test.tsv").read_bytes()).hexdigest()}))


def fake_noise(folder, seeds):
    folder.mkdir(parents=True)
    for s in seeds:
        rng = np.random.default_rng(s)
        sf.write(folder / f"noise_{s}.wav", (0.1 * rng.standard_normal(SR * (3 + s))).astype(np.float32), SR)


def must_fail(fn, why):
    try:
        fn()
    except SystemExit as e:
        return str(e)
    raise AssertionError(f"should have refused: {why}")


def main():
    tmp = Path(tempfile.mkdtemp())
    try:
        fz, tn, trn = tmp / "frozen", tmp / "test_noise", tmp / "train_noise"
        fake_frozen(fz, loud=True)
        fake_noise(tn, [1, 2])
        fake_noise(trn, [7])
        build(fz, tn, tmp / "out1", (20, 10, 5), 123, trn)
        build(fz, tn, tmp / "out2", (20, 10, 5), 123, trn)
        o = tmp / "out1"

        # 1. files and ids
        quiet = read_tsv(o / "esevai_test_quiet.tsv")
        assert len(quiet) == 6 and len(read_tsv(o / "esevai_test_realnoise.tsv")) == 4 and len(read_tsv(o / "esevai_test.tsv")) == 10
        for L in (20, 10, 5):
            rs = read_tsv(o / f"esevai_test_quiet_snr{L}.tsv")
            assert [r["utt_id"] for r in rs] == [r["utt_id"] for r in quiet], "utt_id must stay the clip id"
            assert all(r["wav_id"] == f"{r['utt_id']}__snr{L}" for r in rs)
            assert all((o / "audio" / f"{r['wav_id']}.flac").exists() for r in rs)
        # 2. same result every time
        for p in sorted((o / "audio").glob("*.flac")):
            assert p.read_bytes() == (tmp / "out2" / "audio" / p.name).read_bytes(), p.name
        assert (o / "noise_plan.tsv").read_text() == (tmp / "out2" / "noise_plan.tsv").read_text()
        # 3. one noise stretch per clip at every level: the added parts are the same signal, only louder
        for r in quiet:
            x, _ = sf.read(fz / "audio" / f"{r['wav_id']}.flac", dtype="float32")
            parts = []
            for L in (20, 5):
                y, _ = sf.read(o / "audio" / f"{r['wav_id']}__snr{L}.flac", dtype="float32")
                g = np.dot(y, x) / np.dot(x, x)            # undo a possible turn-down (noise is ~uncorrelated with x)
                parts.append(y / g - x)
            c = np.corrcoef(parts[0], parts[1])[0, 1]
            assert c > 0.99, (r["utt_id"], c)
        # 4. SNR measured on the saved files, and no clipping on the loud clip
        readme = (o / "README.md").read_text()
        worst = float(readme.split("Largest SNR error ")[1].split(" dB")[0])
        assert worst < 0.1, worst
        y, _ = sf.read(o / "audio" / "SPK_901_01__snr5.flac", dtype="float32")
        assert np.max(np.abs(y)) <= 0.991, np.max(np.abs(y))
        # 5. refusals
        must_fail(lambda: build(fz, tn, tmp / "out1", (20,), 123, trn), "output folder exists")
        shutil.copy(tn / "noise_2.wav", trn / "copy_of_test_noise.wav")
        msg = must_fail(lambda: build(fz, tn, tmp / "out3", (20,), 123, trn), "test noise = train noise")
        assert "must not be training noise" in msg
        (trn / "copy_of_test_noise.wav").unlink()
        with open(fz / "test.tsv", "a", encoding="utf-8") as f:
            f.write("SPK_999_01\tSPK_999_01\t0\t1\t1\t1\t\tchanged\ttest\tSPK_999\tquiet\n")
        must_fail(lambda: build(fz, tn, tmp / "out4", (20,), 123, trn), "test.tsv changed after freeze")
        (fz / "hashes.json").unlink()
        must_fail(lambda: build(fz, tn, tmp / "out5", (20,), 123, trn), "not frozen")
        # 6. the training side still mixes at the asked SNR
        rng = np.random.default_rng(5)
        s = (0.2 * np.sin(np.arange(SR * 2) / 7)).astype(np.float32)
        n = (0.1 * rng.standard_normal(SR * 3)).astype(np.float32)
        m = mix_noise(s, n, 10, rng)
        assert abs(10 * np.log10(np.mean(s ** 2) / np.mean((m - s) ** 2)) - 10) < 0.01
        print("ALL OK")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
