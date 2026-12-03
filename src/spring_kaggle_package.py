"""P8: build the folders to upload as PRIVATE Kaggle datasets, and verify FLAC == WAV.

Our internet is slow (~1 GB/h) and a single 12 GB `kaggle datasets create` is lost completely if it
breaks (Kaggle only creates the dataset at the end). So the FLACs are split into N parts of ~2 GB, each
its own private dataset `<user>/spring-inx-tamil-flac-p1 ... -pN`. Part 1 also holds the manifests,
the loader and the README. A break now costs at most one part. On Kaggle, attach all parts; the loader
finds every FLAC under /kaggle/input wherever it is mounted.

Creates data/spring/kaggle_upload/part1..partN (hard links, no extra disk space). Then the OWNER runs:

    .venv/bin/python src/spring_kaggle_package.py --user YOUR_KAGGLE_USERNAME
    .venv/bin/python src/kaggle_upload_parts.py --user YOUR_KAGGLE_USERNAME   # resumable, skips done parts
"""
import argparse
import csv
import json
import os
import random
import shutil
from pathlib import Path

import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parents[1]
WAV = ROOT / "Datasets" / "SPRING_INX_Tamil_R1" / "Audio"
SP = ROOT / "data" / "spring"
UP = SP / "kaggle_upload"
SLUG = "spring-inx-tamil-flac"
MANIFESTS = ["train_pool.tsv", "train_10h.tsv", "train_25h.tsv", "train_50h.tsv", "train_100h.tsv", "train_full.tsv",
             "dev_heldout.tsv", "dev_300.tsv", "test_heldout.tsv", "eval_official.tsv"]


def verify(n=20):
    rows = list(csv.DictReader(open(SP / "manifests" / "train_pool.tsv", encoding="utf-8"), delimiter="\t"))
    for r in random.Random(0).sample(rows, n):
        a, b = round(float(r["start"]) * 16000), round(float(r["end"]) * 16000)
        x, _ = sf.read(WAV / f"{r['wav_id']}.wav", start=a, stop=b, dtype="int16")
        y, _ = sf.read(SP / "flac" / f"{r['wav_id']}.flac", start=a, stop=b, dtype="int16")
        assert np.array_equal(x, y), r["utt_id"]
    print(f"verified {n} random clips: FLAC samples identical to WAV")


def split_by_size(files, n):
    """Greedy: biggest file first into the currently smallest part -> parts of nearly equal size."""
    parts = [[] for _ in range(n)]
    size = [0] * n
    for f in sorted(files, key=lambda p: -p.stat().st_size):
        i = size.index(min(size))
        parts[i].append(f)
        size[i] += f.stat().st_size
    return parts


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--user", required=True, help="your Kaggle username")
    ap.add_argument("--parts", type=int, default=6)
    args = ap.parse_args()
    flacs = sorted((SP / "flac").glob("*.flac"))
    assert len(flacs) == 985, f"expected 985 flac files, found {len(flacs)}"
    verify()
    if UP.exists():
        shutil.rmtree(UP)
    for k, files in enumerate(split_by_size(flacs, args.parts), 1):
        d = UP / f"part{k}"
        d.mkdir(parents=True)
        for f in files:                   # flat folder: Kaggle CLI uploads files, not sub-folders
            os.link(f, d / f.name)
        if k == 1:
            for m in MANIFESTS:
                shutil.copy(SP / "manifests" / m, d / m)
            shutil.copy(ROOT / "src" / "spring_dataset.py", d / "spring_dataset.py")
            shutil.copy(ROOT / "results" / "spring_prep_stats.md", d / "README.md")
        meta = {"title": f"SPRING-INX Tamil R1 FLAC part {k} of {args.parts}",
                "id": f"{args.user}/{SLUG}-p{k}",
                "licenses": [{"name": "CC-BY-4.0"}],
                "subtitle": "SPRING Lab, IIT Madras. CC BY 4.0. Private copy for coursework."}
        (d / "dataset-metadata.json").write_text(json.dumps(meta, indent=2))
        size = sum(p.stat().st_size for p in d.iterdir()) / 1e9
        print(f"part{k}: {len(files)} flac, {size:.2f} GB -> {meta['id']}")
    print("next (owner): .venv/bin/python src/kaggle_upload_parts.py --user", args.user)


if __name__ == "__main__":
    main()
