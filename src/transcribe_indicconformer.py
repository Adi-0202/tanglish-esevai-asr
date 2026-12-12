"""Transcribe a manifest with AI4Bharat IndicConformer-600M (zero-shot, Tamil) -> hypothesis TSV for src/score.py.

A strong Indian-language baseline that is NOT Whisper: a Conformer trained on 22 Indian languages, which writes
Tamil script only (no Latin letters). So it shows what a good monolingual-script model does with Tanglish:
English words come out in Tamil letters, which plain WER counts as wrong but relaxed WER / people may accept.

Model: ai4bharat/indic-conformer-600m-multilingual (MIT, gated on Hugging Face: accept the terms on the
model page once, with the same account as your HF token). Runs as ONNX, so CPU is fine (Mac or Kaggle);
on Kaggle with a GPU it uses onnxruntime-gpu if installed.

    pip install "onnxruntime==1.20.1" "onnx==1.20.1"        # Mac / CPU
    .venv/bin/python src/transcribe_indicconformer.py --manifest data/spring/manifests/dev_heldout.tsv \
        --audio-dir data/spring/flac --out results/hyp/spring_dev_heldout__indicconformer_rnnt.tsv --decoder rnnt

Same output format as transcribe.py (utt_id, hyp, sec_audio), resumable (ids already in --out are skipped).
If the manifest is a TEST set, log the run in logs/test_access_log.md first.
"""
import argparse
import csv
import time
from pathlib import Path

import torch
from transformers import AutoModel

from spring_dataset import load_clip, load_manifest

MODEL_ID = "ai4bharat/indic-conformer-600m-multilingual"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--manifest", required=True)
    ap.add_argument("--audio-dir", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--decoder", choices=["rnnt", "ctc"], default="rnnt")
    ap.add_argument("--lang", default="ta")
    ap.add_argument("--limit", type=int, default=0, help="only the first N utterances (0 = all)")
    a = ap.parse_args()

    rows = [r for r in load_manifest(a.manifest) if not r.get("drop_reason")]
    if a.limit:
        rows = rows[: a.limit]
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    done = set()
    if out.exists():
        done = {r["utt_id"] for r in csv.DictReader(open(out, encoding="utf-8"), delimiter="\t",
                                                     quoting=csv.QUOTE_NONE)}
    todo = [r for r in rows if r["utt_id"] not in done]
    print(f"{len(rows)} utterances, {len(done)} already done, {len(todo)} to go ({a.decoder})")
    if not todo:
        return

    model = AutoModel.from_pretrained(MODEL_ID, trust_remote_code=True)
    new_file = not out.exists()
    f = open(out, "a", encoding="utf-8", newline="")
    w = csv.writer(f, delimiter="\t", quoting=csv.QUOTE_NONE, escapechar="\\")
    if new_file:
        w.writerow(["utt_id", "hyp", "sec_audio"])
    t0, audio_s = time.time(), 0.0
    for i, r in enumerate(todo, 1):
        x = load_clip(r, a.audio_dir)
        audio_s += len(x) / 16000
        with torch.no_grad():
            h = model(torch.from_numpy(x).unsqueeze(0), a.lang, a.decoder)
        if isinstance(h, (list, tuple)):
            h = h[0] if h else ""
        w.writerow([r["utt_id"], " ".join(str(h).replace("\t", " ").split()), f"{len(x) / 16000:.2f}"])
        if i % 50 == 0 or i == len(todo):
            f.flush()
            el = time.time() - t0
            print(f"{i}/{len(todo)}  {el:.0f}s  real-time factor {el / audio_s:.3f}", flush=True)
    f.close()


if __name__ == "__main__":
    main()
