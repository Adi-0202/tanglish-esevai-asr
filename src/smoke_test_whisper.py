"""P0 smoke test: run pretrained Whisper-Small on a few SPRING-INX dev clips.

Cuts each clip from the long session wav using Kaldi `segments`, then prints
reference text and Whisper output. Uses the DEV split only (never eval/test).

Usage:
    .venv/bin/python src/smoke_test_whisper.py --n 5
"""
import argparse
import time
from pathlib import Path

import soundfile as sf
import torch
from transformers import WhisperForConditionalGeneration, WhisperProcessor

ROOT = Path(__file__).resolve().parents[1]
SPRING = ROOT / "Datasets" / "SPRING_INX_Tamil_R1"


def read_kaldi(path):
    out = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            k, _, v = line.partition(" ") if "\t" not in line else line.partition("\t")
            out[k] = v.strip()
    return out


def cut_clip(wav_path, start, end):
    info = sf.info(wav_path)
    a, b = int(start * info.samplerate), int(end * info.samplerate)
    audio, sr = sf.read(wav_path, start=a, stop=b, dtype="float32")
    assert sr == 16000, f"expected 16 kHz, got {sr}"
    return audio


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=5)
    ap.add_argument("--model", default="openai/whisper-small")
    args = ap.parse_args()

    split = SPRING / "dev"
    texts = read_kaldi(split / "text")
    segs = read_kaldi(split / "segments")
    wavs = read_kaldi(split / "wav.scp")

    device = "mps" if torch.backends.mps.is_available() else "cpu"
    processor = WhisperProcessor.from_pretrained(args.model)
    model = WhisperForConditionalGeneration.from_pretrained(args.model).to(device).eval()
    print(f"device={device} model={args.model}\n")

    utt_ids = sorted(segs)[: args.n]
    for utt in utt_ids:
        wav_id, start, end = segs[utt].split()
        wav_path = SPRING / "Audio" / f"{wav_id}.wav"
        if not wav_path.exists():  # fall back to wav.scp path
            wav_path = Path(wavs[wav_id].split()[-1])
        audio = cut_clip(wav_path, float(start), float(end))

        feats = processor(audio, sampling_rate=16000, return_tensors="pt").input_features.to(device)
        t0 = time.time()
        with torch.no_grad():
            ids = model.generate(feats, language="ta", task="transcribe", num_beams=5, max_new_tokens=200)
        hyp = processor.batch_decode(ids, skip_special_tokens=True)[0]
        print(f"[{utt}] {float(end) - float(start):.1f}s audio, {time.time() - t0:.1f}s decode")
        print(f"  REF: {texts.get(utt, '?')}")
        print(f"  HYP: {hyp}\n")


if __name__ == "__main__":
    main()
