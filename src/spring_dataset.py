"""Read SPRING-INX clips by offset from session FLAC files (works locally and on Kaggle).

The FLACs are uploaded as several Kaggle datasets (parts); attach all of them to the notebook.
`audio_dir` may be any folder ABOVE the FLACs: every *.flac below it is found once and cached.

    from spring_dataset import load_manifest, load_clip, find_manifest
    rows = load_manifest(find_manifest("dev_300.tsv", "/kaggle/input"))
    audio = load_clip(rows[0], "/kaggle/input")          # float32, 16 kHz mono
    # locally: load_clip(rows[0], "data/spring/flac")
"""
import csv
from functools import lru_cache
from pathlib import Path

import soundfile as sf

SR = 16000


@lru_cache(maxsize=None)
def flac_index(audio_dir):
    idx = {p.stem: p for p in Path(audio_dir).rglob("*.flac")}
    assert idx, f"no .flac files found under {audio_dir}"
    return idx


def find_manifest(name, root="/kaggle/input"):
    hits = sorted(Path(root).rglob(name))
    assert hits, f"{name} not found under {root}"
    return hits[0]


def load_manifest(path):
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def load_clip(row, audio_dir):
    a, b = round(float(row["start"]) * SR), round(float(row["end"]) * SR)
    audio, sr = sf.read(flac_index(str(audio_dir))[row["wav_id"]], start=a, stop=b, dtype="float32")
    assert sr == SR
    return audio
