"""P17 demo page (runs only on this Mac): speak -> what each system wrote, side by side, civic words and codes marked.

    .venv/bin/python src/demo_app.py                    # then open http://127.0.0.1:8770
    .venv/bin/python src/demo_app.py --systems A B T    # pick systems (keys below); default A B C
    .venv/bin/python src/demo_app.py --check            # load every system once and transcribe one silent second

Three ways in: record from the microphone (max 30 s, one Whisper window), upload an audio file, or pick one of OUR DEV
clips (with its typed reference, if typed). Test clips are never offered (they stay untouched until P15) and train clips
are not offered either (a model would look better on sentences it was trained on).
Every system decodes exactly like the evaluation (D-035: ta, transcribe, beam 5, max 225 new tokens). The text is shown in
our writing style (same tidy step as the P6 drafts), with the glossary spelling-fixer (P14, D-056) and the glossary
prompt (P14, D-059: 15 civic words given to Whisper before it listens) as switches.
With a reference, word errors are counted with the same scorer as the results (src/asr_metrics.py).
A system whose adapter is not on Hugging Face yet (C before P13) shows "not available" and the others still run.
"""
import argparse
import base64
import csv
import re
import threading
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
PORT = 8770
STYLE = ROOT / "app/recorder/static/style.css"
SR, MAX_S = 16000, 30
SMALL, TURBO = "openai/whisper-small", "openai/whisper-large-v3-turbo"
# key: (name on the page, what it is, base model, LoRA adapter "hf-repo:subfolder" or None)
SYSTEMS = {
    "A": ("A: Whisper-Small", "no training (zero-shot)", SMALL, None),
    "B": ("B: + SPRING", "Small + LoRA on 208 h SPRING Tamil (Stage 1)", SMALL, "Adi-0202/tanglish-s1-train-full-single:best"),
    "C": ("C: + e-Sevai", "B + our e-Sevai recordings (Stage 2)", SMALL, "Adi-0202/tanglish-s2-c-small-seed0:best"),
    "T": ("Turbo + SPRING", "Large-v3-Turbo + LoRA on SPRING (Stage 1)", TURBO, "Adi-0202/tanglish-s1-train-full-single-turbo:best"),
    "CT": ("C-turbo", "Turbo + SPRING + e-Sevai (Stage 2)", TURBO, "Adi-0202/tanglish-s2-c-turbo-seed0:best"),
    "D": ("D: Small + e-Sevai only", "no SPRING step", SMALL, "Adi-0202/tanglish-s2-d-seed0:best"),
}
PROMPTS = [ROOT / "data/glossary/prompt_v1.txt", ROOT / "data/private/p14/prompt_preview.txt"]   # P14 (D-059)
CODE = re.compile(r"^[A-Za-z]{2,5}-\d{3}$|^[A-Za-z]{2,4}-\d{4,}(-\d+)*$")
LOCK = threading.Lock()


# ------------------------------------------------------------------ models
class Models:
    """Loads each system on first use and keeps it (Small ~1 GB each in float32; fine on the Mac)."""

    def __init__(self, keys):
        self.keys, self.cache, self.errors, self.procs = keys, {}, {}, {}
        import torch
        self.torch = torch
        self.dev = "cuda" if torch.cuda.is_available() else "mps" if torch.backends.mps.is_available() else "cpu"

    def get(self, key):
        if key in self.cache or key in self.errors:
            return self.cache.get(key)
        _, _, base, adapter = SYSTEMS[key]
        from transformers import WhisperForConditionalGeneration, WhisperProcessor
        try:
            model = WhisperForConditionalGeneration.from_pretrained(base)
            if adapter:
                from peft import PeftModel
                from train_stage1 import fetch_adapter
                model = PeftModel.from_pretrained(model, fetch_adapter(adapter)).merge_and_unload()
            model.generation_config.forced_decoder_ids = None
            if base not in self.procs:
                self.procs[base] = WhisperProcessor.from_pretrained(base)
            self.cache[key] = model.to(self.dev).eval()
        except Exception as e:                       # e.g. C before P13: adapter not on HF yet
            if "RepositoryNotFound" in type(e).__name__ or "404" in str(e):
                self.errors[key] = f"not trained yet: adapter {adapter} is not on Hugging Face"
            else:
                self.errors[key] = f"not available ({type(e).__name__}: {str(e).splitlines()[0][:160]})"
            print(f"{key}: {self.errors[key]}")
        return self.cache.get(key)

    def transcribe(self, key, audio, prompt=None):
        from transcribe import BEAMS, LANG, MAX_NEW, TASK
        model = self.get(key)
        if model is None:
            return {"error": self.errors[key]}
        proc = self.procs[SYSTEMS[key][2]]
        extra = {"prompt_ids": proc.get_prompt_ids(prompt, return_tensors="pt").to(self.dev)} if prompt else {}
        t0 = time.time()
        feats = proc(audio, sampling_rate=SR, return_tensors="pt").input_features.to(self.dev)
        with self.torch.no_grad():
            ids = model.generate(feats, language=LANG, task=TASK, num_beams=BEAMS, max_new_tokens=MAX_NEW, **extra)
        return {"raw": proc.batch_decode(ids, skip_special_tokens=True)[0].strip(), "sec": round(time.time() - t0, 2)}


# ------------------------------------------------------------------ text
class Marker:
    """Our writing style + word kinds for colouring: civic (seen / unseen), code, number, English, Tamil."""

    def __init__(self):
        from asr_metrics import Glossary
        from glossary_fix import Fixer
        self.gl, self.fixer = Glossary(), Fixer()
        with open(ROOT / "data/glossary/glossary_v1.csv", encoding="utf-8") as f:
            self.gtype = {r["id"]: r["type"] for r in csv.DictReader(f)}

    def tidy(self, raw):
        from p6_prepare import tidy_draft
        return tidy_draft(raw)

    def words(self, text, ref=None):
        from asr_metrics import prep
        from tanglish_tags import tag
        toks = prep(text)
        out = [{"w": t, "kind": tag(t), "term": ""} for t in toks]
        for i, t in enumerate(toks):
            if CODE.match(t):
                out[i]["kind"] = "code"
        for s, e, gid, role in self.gl.find(toks):
            for i in range(s, e):
                out[i]["kind"] = "code" if self.gtype.get(gid) == "code" else "civic"
                out[i]["term"] = "unseen" if role != "seen" else "seen"
        if ref is not None:
            for i, ok in enumerate(hyp_hits(prep(ref), toks)):
                out[i]["ok"] = ok
        return out

    def score(self, ref, hyp):
        from asr_metrics import Scorer
        r = Scorer.for_refs([ref]).utterance(ref, hyp)
        return {k: r[k] for k in ("n_words", "word_err", "civic_all_n", "civic_all_err", "n_num", "num_hit", "loop")}


def hyp_hits(ref, hyp):
    """For each output word: does it match a reference word in the alignment?"""
    if not ref or not hyp:
        return [False] * len(hyp)
    import jiwer
    ok = [False] * len(hyp)
    for ch in jiwer.process_words(" ".join(ref), " ".join(hyp)).alignments[0]:
        if ch.type == "equal":
            for k in range(ch.hyp_start_idx, ch.hyp_end_idx):
                ok[k] = True
    return ok


# ------------------------------------------------------------------ dev clips
def dev_clips():
    """Our dev clips on this Mac, with the newest typed text as reference (None if not typed yet). Never test/train."""
    import p6_prepare as p6
    from transcribe_app import load_typed
    typed = load_typed()
    out = []
    for c in p6.load_clips().values():
        if c["split"] != "dev":
            continue
        rows = typed.get((c["id"], c["rec"]), {})
        ref = rows.get("final") or (list(rows.values())[-1] if rows else None)
        out.append({"id": c["id"], "speaker": c["speaker"], "dur": c["dur"], "topic": c["card"]["topic"],
                    "room": c["room"], "ref": ref["text"] if ref else None, "wav": c["wav"]})
    return out


def glossary_prompt():
    """The fixed prompt (after the freeze) or the preview from the train cards; None if neither exists."""
    p = next((p for p in PROMPTS if p.exists()), None)
    return (p.read_text(encoding="utf-8").strip(), "preview" in p.name) if p else (None, False)


def read_audio(path):
    import soundfile as sf
    x, sr = sf.read(path, dtype="float32", always_2d=True)
    x = x.mean(1)
    if sr != SR:
        import soxr
        x = soxr.resample(x, sr, SR)
    return x


# ------------------------------------------------------------------ server
def make_app(keys, port=PORT):
    from fastapi import FastAPI, HTTPException, Request
    from fastapi.responses import FileResponse, JSONResponse
    app = FastAPI()
    hosts = {f"127.0.0.1:{port}", f"localhost:{port}"}
    models, marker = Models(keys), Marker()

    @app.middleware("http")
    async def local_only(request: Request, call_next):
        if request.headers.get("host") not in hosts:
            return JSONResponse({"detail": "local use only"}, 403)
        if request.method == "POST" and "application/json" not in request.headers.get("content-type", ""):
            return JSONResponse({"detail": "json only"}, 415)
        resp = await call_next(request)
        resp.headers["Cache-Control"] = "no-store"
        return resp

    @app.get("/")
    def page():
        return FileResponse(Path(__file__).with_name("demo_app.html"))

    @app.get("/style.css")
    def style():
        return FileResponse(STYLE)

    @app.get("/api/systems")
    def systems():
        return [{"key": k, "name": SYSTEMS[k][0], "what": SYSTEMS[k][1]} for k in keys]

    @app.get("/api/prompt")
    def prompt():
        text, preview = glossary_prompt()
        return {"text": text, "preview": preview}

    @app.get("/api/clips")
    def clips():
        return [{k: v for k, v in c.items() if k != "wav"} for c in dev_clips()]

    def clip_by_id(cid):
        c = next((c for c in dev_clips() if c["id"] == cid), None)
        if not c:
            raise HTTPException(404, "not one of our dev clips")
        return c

    @app.get("/api/audio/{cid}")
    def audio(cid: str):
        return FileResponse(clip_by_id(cid)["wav"], media_type="audio/wav")

    def run(key, audio, ref, fix, prompt):
        out = {"key": key, **models.transcribe(key, audio, prompt)}
        if "raw" in out:
            text = marker.tidy(out["raw"])
            changes = []
            if fix:
                text, changes = marker.fixer.fix(text)
            out.update(text=text, changes=[f"{a} → {b}" for a, b in changes], words=marker.words(text, ref))
            if ref:
                out["score"] = marker.score(ref, text)
        return out

    @app.post("/api/transcribe")
    async def transcribe(req: Request):
        body = await req.json()
        key, fix = body.get("system"), bool(body.get("fix"))
        prompt = glossary_prompt()[0] if body.get("prompt") else None
        if key not in keys:
            raise HTTPException(400, "unknown system")
        ref = (body.get("ref") or "").strip() or None
        if body.get("clip"):
            c = clip_by_id(body["clip"])
            audio, ref = read_audio(c["wav"]), ref or c["ref"]
        else:
            try:
                pcm = np.frombuffer(base64.b64decode(body.get("pcm16", "")), dtype="<i2")
            except Exception:
                raise HTTPException(400, "pcm16: base64 of 16 kHz mono 16-bit samples")
            audio = pcm.astype(np.float32) / 32768
        if not 0.3 * SR <= len(audio) <= (MAX_S + 0.5) * SR:
            raise HTTPException(400, f"audio must be 0.3-{MAX_S} s (got {len(audio) / SR:.1f} s)")
        with LOCK:                                     # one model at a time on the GPU
            out = run(key, audio, ref, fix, prompt)
        out["ref_words"] = marker.words(ref) if ref else None
        return out

    return app


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--systems", nargs="+", default=["A", "B", "C"], choices=list(SYSTEMS))
    ap.add_argument("--port", type=int, default=PORT)
    ap.add_argument("--check", action="store_true", help="load every system and decode one silent second, then exit")
    a = ap.parse_args()
    if a.check:
        m = Models(a.systems)
        for k in a.systems:
            print(k, m.transcribe(k, np.zeros(SR, dtype=np.float32)))
        return
    import uvicorn
    print(f"open http://127.0.0.1:{a.port}  (systems: {', '.join(a.systems)}; each loads on first use)")
    uvicorn.run(make_app(a.systems, a.port), host="127.0.0.1", port=a.port, log_level="warning")


if __name__ == "__main__":
    main()
