"""P13 step 1: build the folder that goes to Kaggle for Stage 2 (our e-Sevai data: TRAIN + DEV only, never test).

    .venv/bin/python src/p13_prepare.py --dryrun            # now: clips recorded so far, model-B drafts as labels
    .venv/bin/python src/p13_prepare.py                     # after `p7_freeze.py --freeze`: the real frozen data
    add  --noise DIR   to pack the TRAIN noise recordings (D-050; never the test noise files)

Output (private, never in git):
    data/private/p13_upload/          esevai_train.tsv, esevai_train_50pct.tsv, esevai_train_25pct.tsv, esevai_dev.tsv,
    data/private/p13_upload_dryrun/   audio/<clip>.flac, noise_train/*, dataset-metadata.json, README.md
Manifests have the SPRING columns (start 0, end = length), so src/train_stage1.py reads them unchanged.
The 25 % / 50 % files hold whole train speakers (nested: 25 % inside 50 %, M/F balanced, fixed seed): the data-size curve.

DRY RUN = pipeline test only. Its labels are model B's own drafts, not human transcripts, so no number from it is ever
reported (tag CHECK at most). Its manifests are named esevai_dryrun_*.tsv so they can never be mixed up with the real ones.

Upload as a PRIVATE Kaggle dataset (owner runs it; first time `create`, later `version`):
    kaggle datasets create  -p data/private/p13_upload_dryrun
    kaggle datasets version -p data/private/p13_upload_dryrun -m "more speakers"
"""
import argparse
import csv
import json
import random
import shutil
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

import p6_prepare as p6
from text_norm import normalize

ROOT = Path(__file__).resolve().parents[1]
FROZEN = ROOT / "data/private/frozen"
KAGGLE_USER = "adityasuresh1010"
COLS = ["utt_id", "wav_id", "start", "end", "dur", "n_tokens", "drop_reason", "text", "split", "speaker", "gender",
        "room", "label_source"]
MAX_SEC, MAX_TOK = 30.0, 440
SEED = 20261228
FRACS = (50, 25)


def speaker_sheet():
    return {r["speaker_id"]: r for r in p6._csv(ROOT / "data/speaker_sheet.csv")}


def dryrun_rows(tok):
    """Train/dev clips on this Mac with a model-B draft of their newest take. Test speakers are skipped."""
    sheet, drafts = speaker_sheet(), p6.load_drafts()
    rows, skipped = [], []
    for c in p6.load_clips().values():
        if c["split"] not in ("train", "dev"):
            continue
        d = drafts.get((c["id"], c["rec"]))
        if not d:
            skipped.append(f"{c['id']}: no draft for its newest take (run src/p6_prepare.py)")
            continue
        text = normalize(d["draft"])
        x, sr = sf.read(c["wav"], dtype="int16")
        assert sr == 16000 and x.ndim == 1, c["id"]
        rows.append({"utt_id": c["id"], "wav_id": c["id"], "speaker": c["speaker"], "split": c["split"],
                     "gender": sheet[c["speaker"]]["gender"], "room": c["room"], "text": text,
                     "label_source": "model_B_draft", "_audio": x})
    return rows, skipped


def frozen_rows():
    """The frozen train/dev files from P7 (human transcripts)."""
    if not (FROZEN / "hashes.json").exists():
        sys.exit("nothing is frozen yet: finish P6, then run src/p7_freeze.py --freeze (or use --dryrun now)")
    rows = []
    for split in ("train", "dev"):
        for r in p6._csv(FROZEN / f"{split}.tsv", "\t"):
            x, sr = sf.read(FROZEN / "audio" / f"{r['wav_id']}.flac", dtype="int16")
            assert sr == 16000 and x.ndim == 1, r["wav_id"]
            rows.append({**r, "label_source": "typed", "_audio": x})
    return rows, []


def subsets(train_rows):
    """Nested whole-speaker subsets, M/F balanced: {50: set of speakers, 25: smaller set inside it}."""
    by_g = {}
    for spk, g in sorted({(r["speaker"], r["gender"]) for r in train_rows}):
        by_g.setdefault(g, []).append(spk)
    rng = random.Random(SEED)
    for spks in by_g.values():
        rng.shuffle(spks)                     # one fixed order; a smaller subset is a prefix of a bigger one
    return {f: {s for spks in by_g.values() for s in spks[:max(1, round(len(spks) * f / 100))]} for f in FRACS}


def write(rows, out, prefix, noise_dir, dryrun):
    if out.exists():
        shutil.rmtree(out)
    (out / "audio").mkdir(parents=True)
    for r in rows:
        sf.write(out / "audio" / f"{r['wav_id']}.flac", r["_audio"], 16000, subtype="PCM_16")

    def dump(name, rs):
        with open(out / f"{prefix}{name}.tsv", "w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, COLS, delimiter="\t", extrasaction="ignore")
            w.writeheader()
            w.writerows(rs)
        return len(rs)

    train = [r for r in rows if r["split"] == "train"]
    dev = [r for r in rows if r["split"] == "dev"]
    assert not {r["speaker"] for r in train} & {r["speaker"] for r in dev}, "a speaker is in train and dev"
    counts = {"train": dump("train", train), "dev": dump("dev", dev)}
    for f, spks in subsets(train).items():
        counts[f"train_{f}pct"] = dump(f"train_{f}pct", [r for r in train if r["speaker"] in spks])
    n_noise = 0
    if noise_dir:
        (out / "noise_train").mkdir()
        for p in sorted(Path(noise_dir).rglob("*")):
            if p.suffix.lower() in (".wav", ".flac"):
                shutil.copy(p, out / "noise_train" / p.name)
                n_noise += 1
        if not n_noise:
            sys.exit(f"no wav/flac files in {noise_dir}")
    name = "tanglish-esevai-p13" + ("-dryrun" if dryrun else "")
    (out / "dataset-metadata.json").write_text(json.dumps(
        {"title": name, "id": f"{KAGGLE_USER}/{name}", "licenses": [{"name": "other"}]}, indent=1))
    spk = lambda rs: len({r["speaker"] for r in rs})
    hours = lambda rs: sum(float(r["dur"]) for r in rs) / 3600
    lines = [f"# {name} (private)", "",
             "DRY RUN: labels are model-B drafts, not human transcripts. Pipeline test only; never report its numbers."
             if dryrun else "Frozen e-Sevai data (P7), human transcripts. Train + dev only; test is not in this dataset.",
             "", "| File | Clips | Speakers | Hours |", "|---|---|---|---|"]
    for k in counts:
        rs = {"train": train, "dev": dev}.get(k) or [r for r in train if r["speaker"] in subsets(train)[int(k[6:-3])]]
        lines.append(f"| {prefix}{k}.tsv | {len(rs)} | {spk(rs)} | {hours(rs):.2f} |")
    lines += ["", f"Noise files for training: {n_noise}"]
    (out / "README.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    print(f"\nfolder: {out.relative_to(ROOT)}\nupload (private): kaggle datasets create -p {out.relative_to(ROOT)}"
          f"   (later: kaggle datasets version -p {out.relative_to(ROOT)} -m \"update\")")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dryrun", action="store_true", help="recordings so far + model-B drafts (pipeline test only)")
    ap.add_argument("--noise", default="", help="folder with TRAIN noise recordings (wav/flac)")
    ap.add_argument("--out", default="")
    a = ap.parse_args()
    from transformers import WhisperTokenizerFast
    tok = WhisperTokenizerFast.from_pretrained("openai/whisper-small", language="ta", task="transcribe")
    rows, skipped = dryrun_rows(tok) if a.dryrun else frozen_rows()
    keep = []
    for r in rows:
        dur = len(r["_audio"]) / 16000
        n_tok = len(tok(r["text"]).input_ids)
        if not r["text"]:
            skipped.append(f"{r['utt_id']}: empty text")
        elif dur > MAX_SEC or n_tok > MAX_TOK:
            skipped.append(f"{r['utt_id']}: too long ({dur:.1f} s, {n_tok} tokens)")
        else:
            keep.append({**r, "start": "0.000", "end": f"{dur:.6f}", "dur": f"{dur:.3f}", "n_tokens": n_tok,
                         "drop_reason": ""})
    for s in skipped:
        print("left out:", s)
    if not keep:
        sys.exit("no clips to pack")
    out = Path(a.out) if a.out else ROOT / ("data/private/p13_upload_dryrun" if a.dryrun else "data/private/p13_upload")
    write(keep, out, "esevai_dryrun_" if a.dryrun else "esevai_", a.noise, a.dryrun)


if __name__ == "__main__":
    main()
