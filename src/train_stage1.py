"""P11 Stage 1: fine-tune Whisper on SPRING-INX (works on Kaggle GPU and on the Mac for tiny tests).

--model: openai/whisper-small (default, model B), openai/whisper-medium, openai/whisper-large-v3-turbo (D-043).
--method: lora (default: adapter only) or full (all weights trained; checkpoints are whole models).

What it does
- Training data = a SPRING manifest (train_10h / train_25h / ... / train_full). Text = the cleaned `text` column.
- --pack: joins clips of the same recording into one window of <= 30 s and <= 430 label tokens
  (Whisper pads every input to 30 s anyway, so packing avoids paying for silence: ~2.6x fewer samples on train_10h).
- LoRA r=32, alpha=64, dropout 0.05 on q/k/v/out_proj of encoder and decoder (guide Step 9, D-001).
- fp16 mixed precision on CUDA, AdamW, linear warmup + linear decay.
- Every --eval-every steps: greedy WER/CER on dev (dev_300 by default); best adapter kept by dev WER (selection on dev only).
- Every --save-every steps: checkpoint `out/last` (adapter + optimizer + position in data), also pushed to a private
  Hugging Face repo if --hf-repo is given and HF_TOKEN is set. A new run with the same --out resumes automatically
  (from out/last, else --resume-from folder, else the HF repo).
- --time-limit-h: saves and stops cleanly before Kaggle's 12 h limit; just run again to continue.
- --speedtest N: train N steps only, print seconds/step and estimated hours per epoch; saves nothing.

Kaggle (see notebooks/p11_stage1_training.ipynb):
    python src/train_stage1.py --train train_10h.tsv --dev dev_300.tsv --audio-dir /kaggle/input --out /kaggle/working/stage1 --pack
Mac tiny test:
    .venv/bin/python src/train_stage1.py --train data/spring/manifests/train_10h.tsv --dev data/spring/manifests/dev_300.tsv \
        --audio-dir data/spring/flac --out /tmp/s1 --max-steps 4 --batch 2 --eval-every 2 --save-every 2 --eval-limit 4 --workers 0
Never pass a test manifest as --dev.

Stage 2 (P13, our e-Sevai data; see notebooks/p13_stage2.ipynb) uses the same script with:
- --init-adapter: start from a Stage 1 LoRA adapter (local folder, or "hf-repo:subfolder", e.g.
  "Adi-0202/tanglish-s1-train-full-single:best"); its LoRA weights keep training. Leave it out for model D.
- --noise-dir: background-noise files (wav/flac) mixed into TRAIN clips only, with probability --noise-prob at a
  random SNR between --snr-min and --snr-max dB (D-050). Dev checks are always on clean audio.
- --eval-every 0: one dev check (and checkpoint) per epoch; --patience 3 stops after 3 checks without gain.
"""
import argparse
import json
import math
import os
import random
import shutil
import time
from pathlib import Path

import jiwer
import numpy as np
import torch
from peft import LoraConfig, PeftModel, get_peft_model
from torch.utils.data import DataLoader, Dataset
from transformers import WhisperForConditionalGeneration, WhisperProcessor, get_linear_schedule_with_warmup

from spring_dataset import SR, load_clip, load_manifest
from text_norm import normalize

BASE = "openai/whisper-small"          # default --model
LANG, TASK = "ta", "transcribe"
MAX_SEC, MAX_LABEL_TOK, GAP_SEC = 30.0, 430, 0.3
PREFIX_TOK = 5          # n_tokens in the manifest counts <sot><ta><transcribe><notimestamps> ... <eot>


# ---------------------------------------------------------------- data
def make_items(rows, pack):
    """List of training samples; each sample = list of manifest rows (1 row unless packed)."""
    rows = [r for r in rows if not r.get("drop_reason")]
    if not pack:
        return [[r] for r in rows]
    rows = sorted(rows, key=lambda r: (r["wav_id"], float(r["start"])))
    items, cur, sec, tok = [], [], 0.0, 0
    for r in rows:
        d, t = float(r["dur"]), int(r["n_tokens"]) - PREFIX_TOK
        if cur and (r["wav_id"] != cur[-1]["wav_id"] or sec + GAP_SEC + d > MAX_SEC or tok + t > MAX_LABEL_TOK):
            items.append(cur)
            cur, sec, tok = [], 0.0, 0
        sec += d + (GAP_SEC if cur else 0.0)
        tok += t
        cur.append(r)
    if cur:
        items.append(cur)
    return items


def load_noise(noise_dir):
    """All noise files below noise_dir as 16 kHz mono float32 arrays (kept in memory; a few minutes of audio)."""
    import soundfile as sf
    out = []
    for p in sorted(Path(noise_dir).rglob("*")):
        if p.suffix.lower() not in (".wav", ".flac"):
            continue
        x, sr = sf.read(p, dtype="float32", always_2d=True)
        x = x.mean(axis=1)
        if sr != SR:
            import soxr
            x = soxr.resample(x, sr, SR).astype(np.float32)
        if len(x) >= SR and np.sqrt(np.mean(x ** 2)) > 1e-4:          # skip files shorter than 1 s or silent
            out.append(x)
    assert out, f"no usable noise files (wav/flac, >= 1 s) under {noise_dir}"
    return out


def mix_noise(speech, noise, snr_db, rng):
    """Add a random stretch of `noise` to `speech` at snr_db (speech power / noise power, whole clip)."""
    if len(noise) < len(speech):
        noise = np.tile(noise, len(speech) // len(noise) + 1)
    k = rng.integers(0, len(noise) - len(speech) + 1)
    n = noise[k:k + len(speech)]
    ps, pn = np.mean(speech ** 2), np.mean(n ** 2)
    if ps < 1e-10 or pn < 1e-10:
        return speech
    out = speech + n * np.sqrt(ps / (pn * 10 ** (snr_db / 10)))
    return np.clip(out, -1.0, 1.0).astype(np.float32)


class SpringSet(Dataset):
    def __init__(self, items, audio_dir, proc, noise=None, noise_prob=0.0, snr=(5.0, 20.0)):
        self.items, self.audio_dir, self.proc = items, str(audio_dir), proc
        self.noise, self.noise_prob, self.snr = noise or [], noise_prob, snr

    def __len__(self):
        return len(self.items)

    def __getitem__(self, i):
        rows = self.items[i]
        gap = np.zeros(int(GAP_SEC * SR), dtype=np.float32)
        parts = []
        for k, r in enumerate(rows):
            if k:
                parts.append(gap)
            parts.append(load_clip(r, self.audio_dir))
        audio = np.concatenate(parts)[: int(MAX_SEC * SR)]
        if self.noise and self.noise_prob > 0:
            rng = np.random.default_rng()               # fresh randomness per call, also inside DataLoader workers
            if rng.random() < self.noise_prob:
                audio = mix_noise(audio, self.noise[rng.integers(len(self.noise))], rng.uniform(*self.snr), rng)
        feats = self.proc.feature_extractor(audio, sampling_rate=SR, return_tensors="np").input_features[0]
        labels = self.proc.tokenizer(" ".join(r["text"] for r in rows)).input_ids
        if labels[0] == self.proc.tokenizer.convert_tokens_to_ids("<|startoftranscript|>"):
            labels = labels[1:]                     # the model adds <sot> itself when shifting labels right
        return {"input_features": feats, "labels": labels, "sec": len(audio) / SR}


def collate(batch):
    n = max(len(b["labels"]) for b in batch)
    labels = torch.full((len(batch), n), -100, dtype=torch.long)
    for i, b in enumerate(batch):
        labels[i, : len(b["labels"])] = torch.tensor(b["labels"])
    return {"input_features": torch.tensor(np.stack([b["input_features"] for b in batch])),
            "labels": labels, "sec": sum(b["sec"] for b in batch)}


# ---------------------------------------------------------------- eval
@torch.no_grad()
def evaluate(model, proc, dev_rows, audio_dir, dev, batch):
    model.eval()
    refs, hyps = [], []
    for i in range(0, len(dev_rows), batch):
        chunk = dev_rows[i:i + batch]
        feats = proc.feature_extractor([load_clip(r, audio_dir) for r in chunk], sampling_rate=SR,
                                       return_tensors="pt").input_features.to(dev)
        with torch.autocast("cuda", dtype=torch.float16, enabled=dev == "cuda"):
            ids = model.generate(input_features=feats, language=LANG, task=TASK, num_beams=1, max_new_tokens=225)
        hyps += [normalize(h) for h in proc.batch_decode(ids, skip_special_tokens=True)]
        refs += [normalize(r["text"]) for r in chunk]
    model.train()
    pairs = [(r, h) for r, h in zip(refs, hyps) if r]
    r, h = [p[0] for p in pairs], [p[1] for p in pairs]
    return {"dev_WER": round(100 * jiwer.wer(r, h), 2), "dev_CER": round(100 * jiwer.cer(r, h), 2),
            "dev_example": h[0][:120] if h else ""}


# ---------------------------------------------------------------- checkpoints
def hf_api(repo):
    if not repo or not os.environ.get("HF_TOKEN"):
        return None
    from huggingface_hub import HfApi
    api = HfApi(token=os.environ["HF_TOKEN"])
    api.create_repo(repo, private=True, exist_ok=True, repo_type="model")
    return api


def save_ckpt(path, model, opt, sched, scaler, state, api=None, repo=None):
    tmp = Path(str(path) + ".tmp")
    shutil.rmtree(tmp, ignore_errors=True)
    model.save_pretrained(tmp)
    torch.save({"opt": opt.state_dict(), "sched": sched.state_dict(),
                "scaler": scaler.state_dict() if scaler else None}, tmp / "train_state.pt")
    (tmp / "state.json").write_text(json.dumps(state, indent=1))
    shutil.rmtree(path, ignore_errors=True)
    tmp.rename(path)
    if api:
        try:
            api.upload_folder(repo_id=repo, folder_path=str(path), path_in_repo=Path(path).name,
                              commit_message=f"{Path(path).name} step {state['step']}")
        except Exception as e:                      # network hiccup must never kill training
            print("  (HF upload failed, kept locally:", e, ")")


def fetch_adapter(spec):
    """Local adapter folder, or 'hf-repo[:subfolder]' downloaded from Hugging Face -> local folder."""
    if Path(spec).is_dir():
        return Path(spec)
    repo, _, sub = spec.partition(":")
    from huggingface_hub import snapshot_download
    pat = [f"{sub}/adapter*"] if sub else ["adapter*"]
    root = Path(snapshot_download(repo, allow_patterns=pat, token=os.environ.get("HF_TOKEN")))
    path = root / sub if sub else root
    assert (path / "adapter_config.json").exists(), f"no LoRA adapter at {spec}"
    return path


def find_resume(out, resume_from, repo):
    last = Path(out) / "last"
    if (last / "state.json").exists():
        return last
    if resume_from and (Path(resume_from) / "last" / "state.json").exists():
        shutil.copytree(Path(resume_from), out, dirs_exist_ok=True)
        return last
    if repo and os.environ.get("HF_TOKEN"):
        from huggingface_hub import snapshot_download
        try:
            snapshot_download(repo, local_dir=out, token=os.environ["HF_TOKEN"])
            if (last / "state.json").exists():
                return last
        except Exception as e:
            print("no checkpoint on HF yet:", type(e).__name__)
    return None


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--train", required=True)
    ap.add_argument("--dev", required=True)
    ap.add_argument("--audio-dir", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--pack", action="store_true")
    ap.add_argument("--model", default=BASE, help="HF id: openai/whisper-small | -medium | -large-v3-turbo")
    ap.add_argument("--method", choices=["lora", "full"], default="lora", help="lora = adapter only; full = all weights")
    ap.add_argument("--epochs", type=float, default=3)
    ap.add_argument("--max-steps", type=int, default=0, help="stop after this many optimizer steps (0 = epochs)")
    ap.add_argument("--batch", type=int, default=16)
    ap.add_argument("--accum", type=int, default=1)
    ap.add_argument("--lr", type=float, default=5e-4)
    ap.add_argument("--warmup", type=int, default=500)
    ap.add_argument("--rank", type=int, default=32)
    ap.add_argument("--alpha", type=int, default=64)
    ap.add_argument("--eval-every", type=int, default=500)
    ap.add_argument("--save-every", type=int, default=250)
    ap.add_argument("--eval-limit", type=int, default=0)
    ap.add_argument("--eval-batch", type=int, default=16)
    ap.add_argument("--patience", type=int, default=0, help="stop after N evals without dev-WER gain (0 = off)")
    ap.add_argument("--time-limit-h", type=float, default=11.0)
    ap.add_argument("--hf-repo", default="")
    ap.add_argument("--resume-from", default="")
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--grad-ckpt", action="store_true")
    ap.add_argument("--seed", type=int, default=20261207)
    ap.add_argument("--speedtest", type=int, default=0)
    ap.add_argument("--diverge-x", type=float, default=4.0,
                    help="stop if two 25-step mean losses in a row exceed this x the lowest so far (0 = off)")
    ap.add_argument("--init-adapter", default="",
                    help="Stage 2: start from this Stage 1 LoRA adapter (folder or 'hf-repo:subfolder')")
    ap.add_argument("--noise-dir", default="", help="Stage 2: noise files mixed into train clips (D-050)")
    ap.add_argument("--noise-prob", type=float, default=0.5, help="share of train clips that get noise")
    ap.add_argument("--snr-min", type=float, default=5.0)
    ap.add_argument("--snr-max", type=float, default=20.0)
    a = ap.parse_args()
    if a.init_adapter and a.method != "lora":
        raise SystemExit("--init-adapter needs --method lora")
    t_start = time.time()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    random.seed(a.seed); np.random.seed(a.seed); torch.manual_seed(a.seed)

    dev = "cuda" if torch.cuda.is_available() else "mps" if torch.backends.mps.is_available() else "cpu"
    proc = WhisperProcessor.from_pretrained(a.model)
    proc.tokenizer.set_prefix_tokens(language=LANG, task=TASK, predict_timestamps=False)

    items = make_items(load_manifest(a.train), a.pack)
    noise = load_noise(a.noise_dir) if a.noise_dir else None
    if noise:
        print(f"noise mixing: {len(noise)} files, {sum(map(len, noise)) / SR / 60:.1f} min, "
              f"{100 * a.noise_prob:.0f} % of train clips at {a.snr_min:g}-{a.snr_max:g} dB SNR (dev stays clean)")
    data = SpringSet(items, a.audio_dir, proc, noise, a.noise_prob, (a.snr_min, a.snr_max))
    dev_rows = [r for r in load_manifest(a.dev) if not r.get("drop_reason")]
    if a.eval_limit:
        dev_rows = dev_rows[: a.eval_limit]
    hours = sum(float(r["dur"]) for it in items for r in it) / 3600
    steps_per_epoch = math.ceil(len(items) / (a.batch * a.accum))
    total = a.max_steps or math.ceil(a.epochs * steps_per_epoch)
    if a.speedtest:
        total = a.speedtest
    if a.eval_every <= 0:                    # Stage 2: one dev check + checkpoint per epoch
        a.eval_every = steps_per_epoch
        a.save_every = steps_per_epoch
    print(f"model {a.model} ({a.method}) | device {dev} | train {a.train}: {hours:.1f} h, {len(items)} samples ({'packed' if a.pack else 'single clips'}), "
          f"{steps_per_epoch} steps/epoch, {total} steps total | dev {len(dev_rows)} utts")

    resume = None if a.speedtest else find_resume(out, a.resume_from, a.hf_repo)
    if resume:      # never continue a checkpoint with a different model or method
        old = json.loads((Path(resume) / "state.json").read_text()).get("args", {})
        for k, default in (("model", BASE), ("method", "lora"), ("init_adapter", "")):
            if old.get(k, default) != getattr(a, k):
                raise SystemExit(f"checkpoint in {resume} was trained with {k}={old.get(k, default)}, "
                                 f"not {getattr(a, k)}: use another --out / HF repo")
    # full fine-tune resumes from the saved whole model; LoRA always starts from the original base weights
    model = WhisperForConditionalGeneration.from_pretrained(resume if (resume and a.method == "full") else a.model)
    model.config.use_cache = False
    model.generation_config.forced_decoder_ids = None
    if a.grad_ckpt:
        model.gradient_checkpointing_enable()
        model.enable_input_require_grads()
    if a.method == "full":
        n_all = sum(p.numel() for p in model.parameters())
        print(f"full fine-tune: trainable params {n_all:,} (100 %)")
    else:
        if resume:
            model = PeftModel.from_pretrained(model, resume, is_trainable=True)
        elif a.init_adapter:                 # Stage 2: keep training the Stage 1 adapter
            init = fetch_adapter(a.init_adapter)
            base = json.loads((init / "adapter_config.json").read_text())["base_model_name_or_path"]
            if base != a.model:
                raise SystemExit(f"adapter {a.init_adapter} was trained on {base}, not --model {a.model}")
            model = PeftModel.from_pretrained(model, init, is_trainable=True)
            print(f"Stage 2: starting from adapter {a.init_adapter}")
        else:
            model = get_peft_model(model, LoraConfig(r=a.rank, lora_alpha=a.alpha, lora_dropout=0.05, bias="none",
                                                     target_modules=["q_proj", "k_proj", "v_proj", "out_proj"]))
        model.print_trainable_parameters()
    model.to(dev).train()

    opt = torch.optim.AdamW([p for p in model.parameters() if p.requires_grad], lr=a.lr, weight_decay=0.01)
    sched = get_linear_schedule_with_warmup(opt, min(a.warmup, max(1, total // 10)), total)
    scaler = torch.amp.GradScaler("cuda") if dev == "cuda" else None
    state = {"step": 0, "epoch": 0, "pos": 0, "best_wer": None, "best_step": None, "bad_evals": 0, "min_loss": None,
             "args": vars(a), "train_hours": round(hours, 2), "samples": len(items)}
    if resume:
        ts = torch.load(Path(resume) / "train_state.pt", map_location=dev, weights_only=False)
        opt.load_state_dict(ts["opt"]); sched.load_state_dict(ts["sched"])
        if scaler and ts["scaler"]:
            scaler.load_state_dict(ts["scaler"])
        state.update({k: v for k, v in json.loads((Path(resume) / "state.json").read_text()).items() if k != "args"})
        print(f"RESUMED from {resume}: step {state['step']}, epoch {state['epoch']}, best dev WER {state['best_wer']}")
    api = None if a.speedtest else hf_api(a.hf_repo)
    log = open(out / "history.jsonl", "a")

    def checkpoint(name="last"):
        save_ckpt(out / name, model, opt, sched, scaler, state, api, a.hf_repo)

    run_loss, run_n, run_sec, t_last, wait = 0.0, 0, 0.0, time.time(), 0.0
    speed_t0, speed_sec, speed_wait = None, 0.0, 0.0
    last_log = state["step"]
    stop = None
    high = 0
    while state["step"] < total and not stop:
        g = torch.Generator().manual_seed(a.seed + state["epoch"])
        perm = torch.randperm(len(data), generator=g).tolist()[state["pos"]:]
        loader = DataLoader(torch.utils.data.Subset(data, perm), batch_size=a.batch, shuffle=False,
                            num_workers=a.workers, collate_fn=collate, pin_memory=dev == "cuda",
                            persistent_workers=False, prefetch_factor=4 if a.workers else None)
        micro = 0
        t_wait = time.time()
        for b in loader:
            w_ = time.time() - t_wait
            wait += w_
            if speed_t0:
                speed_wait += w_
            feats, labels = b["input_features"].to(dev, non_blocking=True), b["labels"].to(dev, non_blocking=True)
            with torch.autocast("cuda", dtype=torch.float16, enabled=dev == "cuda"):
                loss = model(input_features=feats, labels=labels).loss / a.accum
            (scaler.scale(loss) if scaler else loss).backward()
            run_loss += loss.item() * a.accum; run_n += 1; run_sec += b["sec"]
            if speed_t0:
                speed_sec += b["sec"]                     # every micro-batch counts (correct with --accum > 1)
            state["pos"] += len(labels)
            micro += 1
            if micro % a.accum == 0:
                if scaler:
                    scaler.unscale_(opt)
                torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
                (scaler.step(opt), scaler.update()) if scaler else opt.step()
                sched.step(); opt.zero_grad(set_to_none=True)
                state["step"] += 1
                s = state["step"]
                if a.speedtest and s == min(5, total):            # skip warm-up steps in the timing
                    speed_t0, speed_sec, speed_wait = time.time(), 0.0, 0.0
                if s % 25 == 0 or s == total:
                    el = time.time() - t_last
                    rec = {"step": s, "epoch": state["epoch"], "loss": round(run_loss / max(1, run_n), 4),
                           "lr": sched.get_last_lr()[0], "sec_per_step": round(el / max(1, s - last_log), 2),
                           "audio_h_per_gpu_h": round(run_sec / el, 1) if el else None,
                           "data_wait_%": round(100 * wait / el, 1) if el else None,
                           "elapsed_h": round((time.time() - t_start) / 3600, 2)}
                    print(json.dumps(rec), flush=True)
                    log.write(json.dumps(rec) + "\n"); log.flush()
                    # divergence guard (D-044): loss suddenly far above its best -> stop now, keep the last good checkpoint
                    if a.diverge_x and not a.speedtest and s >= 250:
                        ml = state.get("min_loss")
                        if ml is not None and rec["loss"] > a.diverge_x * ml:
                            high += 1
                            if high >= 2:
                                stop = (f"DIVERGED at step {s}: loss {rec['loss']} vs best {ml}; "
                                        f"lower --lr and start a new run (new --out / RUN_TAG)")
                        else:
                            high = 0
                            state["min_loss"] = rec["loss"] if ml is None else min(ml, rec["loss"])
                    run_loss, run_n, run_sec, t_last, wait, last_log = 0.0, 0, 0.0, time.time(), 0.0, s
                if stop and stop.startswith("DIVERGED"):
                    break
                if not a.speedtest and (s % a.eval_every == 0 or s == total):
                    t_e = time.time()
                    ev = evaluate(model, proc, dev_rows, a.audio_dir, dev, a.eval_batch)
                    better = state["best_wer"] is None or ev["dev_WER"] < state["best_wer"]
                    if better:
                        state.update(best_wer=ev["dev_WER"], best_step=s, bad_evals=0)
                    else:
                        state["bad_evals"] += 1
                    rec = {"step": s, **ev, "best": better, "eval_min": round((time.time() - t_e) / 60, 1)}
                    print("EVAL", json.dumps(rec, ensure_ascii=False), flush=True)
                    log.write(json.dumps(rec, ensure_ascii=False) + "\n"); log.flush()
                    if better:
                        checkpoint("best")
                    if a.patience and state["bad_evals"] >= a.patience:
                        stop = f"early stop: {a.patience} evals without dev-WER gain"
                    t_last = time.time()
                if not a.speedtest and (s % a.save_every == 0 or s == total or stop):
                    checkpoint("last")
                if s >= total or stop:
                    break
                if (time.time() - t_start) / 3600 > a.time_limit_h:
                    checkpoint("last")
                    stop = f"time limit {a.time_limit_h} h reached; run again with the same --out to continue"
                    break
            t_wait = time.time()
        else:
            state["epoch"] += 1; state["pos"] = 0          # finished a full pass over the data
            if not a.speedtest:
                checkpoint("last")

    if a.speedtest and speed_t0:
        el = time.time() - speed_t0
        n = total - min(5, total)
        sps = el / max(1, n)
        rate = speed_sec / el                               # audio seconds per GPU second
        print(f"\nSPEEDTEST {'packed' if a.pack else 'single'} batch {a.batch} x {a.accum}: {sps:.2f} s/step, "
              f"{rate * 1:.1f} h audio per GPU hour, data wait {100 * speed_wait / el:.0f} %")
        for h in (10, 25, 50, 100, 208):
            print(f"  one epoch of {h:>3} h  ~ {h / rate:.1f} GPU hours")
        json.dump({"pack": a.pack, "batch": a.batch, "accum": a.accum, "sec_per_step": round(sps, 3),
                   "audio_h_per_gpu_h": round(rate, 2), "data_wait_%": round(100 * speed_wait / el, 1)},
                  open(out / f"speedtest_{'packed' if a.pack else 'single'}.json", "w"), indent=1)
        return
    if stop and stop.startswith("DIVERGED"):
        (out / "DIVERGED").write_text(stop)
    else:
        (out / "DONE" if state["step"] >= total or (stop and stop.startswith("early")) else out / "PAUSED").write_text(
            stop or "finished")
    print("\n" + (stop or f"finished {state['step']} steps") + f" | best dev WER {state['best_wer']} at step {state['best_step']}")


if __name__ == "__main__":
    main()
