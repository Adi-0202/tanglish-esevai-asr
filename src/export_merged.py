"""Merge a trained LoRA adapter into Whisper-Small and save a normal model folder (for src/transcribe.py --model).

    python src/export_merged.py --adapter /kaggle/working/stage1/best --out /kaggle/working/model_B
"""
import argparse

import torch
from peft import PeftModel
from transformers import WhisperForConditionalGeneration, WhisperProcessor

BASE = "openai/whisper-small"

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--adapter", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    model = WhisperForConditionalGeneration.from_pretrained(BASE)
    model = PeftModel.from_pretrained(model, a.adapter).merge_and_unload()
    model.generation_config.forced_decoder_ids = None
    model.config.use_cache = True
    model.save_pretrained(a.out)
    WhisperProcessor.from_pretrained(BASE).save_pretrained(a.out)
    print("merged model saved to", a.out)
