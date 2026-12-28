"""Transcribe a manifest with a Whisper model (zero-shot or fine-tuned) -> hypothesis TSV for src/score.py.

Same decoding for every model (fair comparison, D-035): language "ta", task "transcribe", beam 5,
max_new_tokens 225 (stops repeating loops; 95 % of SPRING labels are under 200 tokens).
Resumable: ids already in --out are skipped, results are appended batch by batch (Kaggle disconnects).

    # Mac (mps), 40 dev clips:
    .venv/bin/python src/transcribe.py --manifest data/spring/manifests/dev_300.tsv \
        --audio-dir data/spring/flac --out results/hyp/A_dev300.tsv --limit 40
    # Kaggle: --audio-dir /kaggle/input  (fp16 on GPU automatically)

Glossary prompt (P14, D-059): --prompt-file data/glossary/prompt_v1.txt gives Whisper the 15 civic words as previous
text (name the output ...__prompt). Off by default: every earlier result used no prompt.

If the manifest is a TEST set, log the run in logs/test_access_log.md first.
"""
import argparse
import csv
import time
from pathlib import Path

import torch
from transformers import WhisperForConditionalGeneration, WhisperProcessor

from spring_dataset import load_clip, load_manifest

LANG, TASK, BEAMS, MAX_NEW = "ta", "transcribe", 5, 225


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--manifest", required=True)
    ap.add_argument("--audio-dir", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--model", default="openai/whisper-small", help="HF id or local folder (fine-tuned)")
    ap.add_argument("--limit", type=int, default=0, help="only the first N utterances (0 = all)")
    ap.add_argument("--batch", type=int, default=8)
    ap.add_argument("--beams", type=int, default=BEAMS)
    ap.add_argument("--prompt-file", default=None, help="glossary prompt text (P14, D-059); default: no prompt")
    a = ap.parse_args()

    rows = [r for r in load_manifest(a.manifest) if not r.get("drop_reason")]
    if a.limit:
        rows = rows[: a.limit]
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    done = set()
    if out.exists():
        done = {r["utt_id"] for r in csv.DictReader(open(out, encoding="utf-8"), delimiter="\t")}
    todo = [r for r in rows if r["utt_id"] not in done]
    print(f"{len(rows)} utterances, {len(done)} already done, {len(todo)} to go")
    if not todo:
        return

    dev = "cuda" if torch.cuda.is_available() else "mps" if torch.backends.mps.is_available() else "cpu"
    dtype = torch.float16 if dev == "cuda" else torch.float32
    proc = WhisperProcessor.from_pretrained(a.model)
    model = WhisperForConditionalGeneration.from_pretrained(a.model, torch_dtype=dtype).to(dev).eval()
    prompt = {}
    if a.prompt_file:
        text = Path(a.prompt_file).read_text(encoding="utf-8").strip()
        prompt = {"prompt_ids": proc.get_prompt_ids(text, return_tensors="pt").to(dev)}
        print(f"glossary prompt ({prompt['prompt_ids'].shape[-1]} tokens): {text}")
    new_file = not out.exists()
    f = open(out, "a", encoding="utf-8", newline="")
    w = csv.writer(f, delimiter="\t", quoting=csv.QUOTE_NONE, escapechar="\\")
    if new_file:
        w.writerow(["utt_id", "hyp", "sec_audio"])
    t0, audio_s = time.time(), 0.0
    for i in range(0, len(todo), a.batch):
        chunk = todo[i:i + a.batch]
        audios = [load_clip(r, a.audio_dir) for r in chunk]
        audio_s += sum(len(x) for x in audios) / 16000
        feats = proc(audios, sampling_rate=16000, return_tensors="pt").input_features.to(dev, dtype)
        with torch.no_grad():
            ids = model.generate(feats, language=LANG, task=TASK, num_beams=a.beams, max_new_tokens=MAX_NEW, **prompt)
        hyps = proc.batch_decode(ids, skip_special_tokens=True)
        for r, h, x in zip(chunk, hyps, audios):
            w.writerow([r["utt_id"], " ".join(h.replace("\t", " ").split()), f"{len(x) / 16000:.2f}"])
        f.flush()
        el = time.time() - t0
        print(f"{i + len(chunk)}/{len(todo)}  {el:.0f}s  real-time factor {el / audio_s:.2f}", flush=True)
    f.close()


if __name__ == "__main__":
    main()
