"""Turn a Stage 1 checkpoint into a normal model folder (for src/transcribe.py --model).

LoRA checkpoint (has adapter_config.json): merged into its base model (small / medium / turbo, read from the adapter).
Full fine-tune checkpoint (has config.json): saved as is (training files dropped).

    python src/export_merged.py --adapter /kaggle/working/stage1/best --out /kaggle/working/model_B
"""
import argparse
import json
from pathlib import Path

from transformers import WhisperForConditionalGeneration, WhisperProcessor

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--adapter", required=True, help="checkpoint folder (out/best)")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    ck = Path(a.adapter)
    if (ck / "adapter_config.json").exists():
        from peft import PeftModel
        base = json.loads((ck / "adapter_config.json").read_text())["base_model_name_or_path"]
        model = WhisperForConditionalGeneration.from_pretrained(base)
        model = PeftModel.from_pretrained(model, ck).merge_and_unload()
    else:
        base = json.loads((ck / "state.json").read_text())["args"]["model"]
        model = WhisperForConditionalGeneration.from_pretrained(ck)
    model.generation_config.forced_decoder_ids = None
    model.config.use_cache = True
    model.save_pretrained(a.out)
    WhisperProcessor.from_pretrained(base).save_pretrained(a.out)
    print(f"model saved to {a.out} (base {base})")
