"""P8: convert SPRING-INX session wavs to FLAC (lossless, about half the size) for upload to Kaggle.

Clips are NOT pre-cut: the training loader reads each utterance by (start, end) offset from the
session FLAC (soundfile can seek in FLAC). This avoids ~100k tiny files on Kaggle.

    .venv/bin/python src/spring_to_flac.py            # resumable: skips files already done
"""
import sys
import time
from pathlib import Path

import soundfile as sf

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "Datasets" / "SPRING_INX_Tamil_R1" / "Audio"
DST = ROOT / "data" / "spring" / "flac"


def main():
    DST.mkdir(parents=True, exist_ok=True)
    wavs = sorted(SRC.glob("*.wav"))
    t0, done = time.time(), 0
    for i, w in enumerate(wavs, 1):
        out = DST / (w.stem + ".flac")
        if out.exists() and out.stat().st_size > 0:
            continue
        audio, sr = sf.read(w, dtype="int16")
        assert sr == 16000 and audio.ndim == 1, (w, sr, audio.shape)
        tmp = out.with_suffix(".part")
        sf.write(tmp, audio, sr, format="FLAC", subtype="PCM_16")
        tmp.rename(out)
        done += 1
        if done % 50 == 0:
            print(f"{i}/{len(wavs)} files, {time.time() - t0:.0f}s", flush=True)
    print(f"finished: {len(list(DST.glob('*.flac')))} flac files in {DST}", flush=True)


if __name__ == "__main__":
    sys.exit(main())
