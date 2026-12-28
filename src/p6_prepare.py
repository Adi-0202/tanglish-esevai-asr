"""P6 step 1: get new recordings from the private HF dataset and make model-B drafts for typing.

    .venv/bin/python src/p6_prepare.py                 # fetch new audio, then draft new train/dev clips
    .venv/bin/python src/p6_prepare.py --no-fetch      # only draft what is already on this Mac
    .venv/bin/python src/p6_prepare.py --no-draft      # only fetch
Then type:  .venv/bin/python src/transcribe_app.py

Rules built in:
- TEST clips never get a draft (they are typed by ear). The split comes from data/speaker_sheet.csv, not from the recording.
- A draft belongs to one take. If a clip is recorded again, it gets a new draft.
- Drafts are only a starting point: `tidy_draft` writes numbers and codes in our format (R6, R7) from what the MODEL heard,
  never from the card, so a speaker's wrong code stays visible.
Everything is saved under data/private/ (never in git).
"""
import argparse
import csv
import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REC = ROOT / "data/private/recordings"
TRANS = Path(os.environ.get("P6_DIR", ROOT / "data/private/transcripts"))
REPO = "Adi-0202/tanglish-esevai-audio"
BASE, ADAPTER = "openai/whisper-small", "Adi-0202/tanglish-s1-train-full-single"
DRAFT_SPLITS = {"train", "dev"}

UNITS = {w: str(i) for i, w in enumerate("zero one two three four five six seven eight nine".split())}
TEENS = {w: str(i + 10) for i, w in enumerate(
    "ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split())}
TENS = {w: str(i) for i, w in enumerate("twenty thirty forty fifty sixty seventy eighty ninety".split(), 2)}
SCALES = {"hundred": 100, "thousand": 1000, "lakh": 100000, "lakhs": 100000}
REPEAT = {"double": 2, "triple": 3}
SEPARATORS = {"by", "slash", "bar", "stroke"}
CODE_PREFIXES = {"REV", "IGR", "PDS", "EMP", "CSC", "CSS", "COC", "COT", "TEB", "DPH"}


def _concat(words):
    """['two','fifty'] -> '250', ['eighty','five'] -> '85', ['double','four'] -> '44'."""
    out, i = "", 0
    while i < len(words):
        w = words[i]
        nxt = words[i + 1] if i + 1 < len(words) else ""
        if w in REPEAT and nxt in UNITS:
            out, i = out + UNITS[nxt] * REPEAT[w], i + 2
        elif w in TENS:
            unit = nxt in UNITS and nxt != "zero"
            out, i = out + TENS[w] + (UNITS[nxt] if unit else "0"), i + (2 if unit else 1)
        else:
            out, i = out + (UNITS.get(w) or TEENS.get(w) or ""), i + 1
    return out


def _number(words):
    """A run of English number words -> digits."""
    if not any(w in SCALES for w in words):
        return _concat(words)
    total, part = 0, []
    for w in words:
        if w in SCALES:
            total, part = total + int(_concat(part) or 1) * SCALES[w], []
        else:
            part.append(w)
    return str(total + int(_concat(part) or 0))


def tidy_draft(text):
    """Model text -> our writing style. Number words become digits; codes, IDs and survey numbers get their format."""
    from text_norm import normalize
    toks, out, i = normalize(text).split(), [], 0
    num = UNITS.keys() | TEENS.keys() | TENS.keys() | SCALES.keys()
    while i < len(toks):                                             # number words -> digits
        j = i
        while j < len(toks) and (toks[j] in num or (toks[j] in REPEAT and j + 1 < len(toks) and toks[j + 1] in UNITS)):
            j += 1
        if j > i and toks[j:j + 1] != ["balance"]:                   # "zero balance account" stays (R6)
            out.append(_number(toks[i:j]))
            i = j
        else:
            out.append(toks[i])
            i += 1
    toks, out, i = out, [], 0
    while i < len(toks):                                             # "r e v" -> "REV"
        j = i
        while j < len(toks) and re.fullmatch(r"[A-Za-z]", toks[j]):
            j += 1
        if j - i >= 2:
            out.append("".join(toks[i:j]).upper())
            i = j
        else:
            out.append(toks[i])
            i += 1
    toks, out, i = out, [], 0
    while i < len(toks):
        t, nxt = toks[i], toks[i + 1] if i + 1 < len(toks) else ""
        third = toks[i + 2] if i + 2 < len(toks) else ""
        if t.upper() in CODE_PREFIXES and re.fullmatch(r"\d{3}", nxt):               # REV 103
            out.append(f"{t.upper()}-{nxt}")
            i += 2
        elif t.upper() == "TN" and re.fullmatch(r"\d{6,}", nxt):                     # TN 72024 13304
            out.append(f"TN-{nxt[:5]}-{nxt[5:]}")
            i += 2
        elif t.isdigit() and nxt in SEPARATORS and third.isdigit():                  # 53 by 6 a
            letter = toks[i + 3] if i + 3 < len(toks) else ""
            has = bool(re.fullmatch(r"[A-Za-z]", letter))
            out.append(f"{t}/{third}{letter.upper() if has else ''}")
            i += 4 if has else 3
        elif t == "a" and nxt == "register":                                         # glossary name
            out.append("a-register")
            i += 2
        else:
            out.append(t)
            i += 1
    return " ".join(out)


def _jsonl(path):
    if not Path(path).exists():
        return []
    return [json.loads(line) for line in open(path, encoding="utf-8") if line.strip()]


def _csv(path, delim=","):
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f, delimiter=delim))


def rec_key(r):
    return f"{r['take']}|{r['time']}"


def load_clips():
    """Newest take of every recorded clip whose audio is on this Mac, in typing order: test, dev, train."""
    split = {r["speaker_id"]: r["split"] for r in _csv(ROOT / "data/speaker_sheet.csv")}
    cards = {r["card_id"]: r for r in _csv(ROOT / "data/cards/cards.tsv", "\t")}
    newest = {(r["speaker_id"], int(r["clip_no"])): r for r in _jsonl(REC / "meta/clips.jsonl")}
    out = {}
    order = {"test": 0, "dev": 1, "train": 2}
    for (spk, n), r in sorted(newest.items(), key=lambda kv: (order[split[kv[0][0]]], kv[0])):
        wav = REC / "audio" / spk / f"{spk}_{n:02d}.wav"
        if r["split"] != split[spk]:
            sys.exit(f"{spk}: recording says split {r['split']}, speaker sheet says {split[spk]}. Fix this first.")
        if wav.exists():
            out[f"{spk}_{n:02d}"] = {"id": f"{spk}_{n:02d}", "speaker": spk, "clip_no": n, "split": split[spk],
                                     "rec": rec_key(r), "wav": wav, "dur": r["dur"], "room": r["room"],
                                     "card": cards[r["card_id"]]}
    return out


def load_drafts():
    return {(d["id"], d["rec"]): d for d in _jsonl(TRANS / "drafts.jsonl")}


def fetch():
    from huggingface_hub import snapshot_download
    print("getting new recordings (names and phone numbers are not downloaded) ...")
    snapshot_download(REPO, repo_type="dataset", local_dir=REC, allow_patterns=["meta/*", "audio/*"])


def draft(limit, batch):
    clips = load_clips()
    have = load_drafts()
    todo = [c for c in clips.values() if c["split"] in DRAFT_SPLITS and (c["id"], c["rec"]) not in have]
    todo = todo[:limit] if limit else todo
    n_test = sum(c["split"] == "test" for c in clips.values())
    print(f"{len(clips)} clips on this Mac, {n_test} test (no draft, typed by ear), {len(todo)} drafts to make")
    if not todo:
        return
    import soundfile as sf
    import torch
    from huggingface_hub import snapshot_download
    from peft import PeftModel
    from transformers import WhisperForConditionalGeneration, WhisperProcessor

    from transcribe import BEAMS, LANG, MAX_NEW, TASK
    dev = "cuda" if torch.cuda.is_available() else "mps" if torch.backends.mps.is_available() else "cpu"
    adapter = Path(snapshot_download(ADAPTER, allow_patterns=["best/adapter*"])) / "best"
    model = PeftModel.from_pretrained(WhisperForConditionalGeneration.from_pretrained(BASE), adapter)
    model = model.merge_and_unload().to(dev).eval()
    model.generation_config.forced_decoder_ids = None
    proc = WhisperProcessor.from_pretrained(BASE)
    TRANS.mkdir(parents=True, exist_ok=True)
    with open(TRANS / "drafts.jsonl", "a", encoding="utf-8") as f:
        for i in range(0, len(todo), batch):
            part = todo[i:i + batch]
            assert all(c["split"] in DRAFT_SPLITS for c in part), "test clips must never be drafted"
            audio = [sf.read(c["wav"], dtype="float32")[0] for c in part]
            feats = proc(audio, sampling_rate=16000, return_tensors="pt").input_features.to(dev)
            with torch.no_grad():
                ids = model.generate(feats, language=LANG, task=TASK, num_beams=BEAMS, max_new_tokens=MAX_NEW)
            for c, h in zip(part, proc.batch_decode(ids, skip_special_tokens=True)):
                f.write(json.dumps({"id": c["id"], "rec": c["rec"], "raw": h.strip(), "draft": tidy_draft(h),
                                    "model": "B"}, ensure_ascii=False) + "\n")
            f.flush()
            print(f"  {i + len(part)}/{len(todo)} drafts", flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--no-fetch", action="store_true")
    ap.add_argument("--no-draft", action="store_true")
    ap.add_argument("--limit", type=int, default=0, help="only the first N drafts (0 = all)")
    ap.add_argument("--batch", type=int, default=4)
    a = ap.parse_args()
    if not a.no_fetch:
        fetch()
    if not a.no_draft:
        draft(a.limit, a.batch)
