"""P17 wrap-up: public dataset package (only speakers who agreed to release) and model cards (D-060).

  dataset     .venv/bin/python src/p17_release.py dataset --license cc-by-4.0 [--withdrawn SPK_031 ...] [--allow ID ...]
              -> data/private/p17_release/  (still private: the owner looks through it, then uploads it to Hugging Face)
  model-card  .venv/bin/python src/p17_release.py model-card --system C-small_seed0 \\
                  --repo Adi-0202/tanglish-s2-c-small-seed0 --base openai/whisper-small --license cc-by-4.0
              -> results/p17/model_card__C-small_seed0.md  (upload as README.md of the model repo)

Dataset rules (D-060):
- Built only from the P7 freeze; every file used is checked against data/private/frozen/hashes.json.
- A speaker is included only if the newest recorder record says consent_research AND consent_release are true, and
  the speaker is not in --withdrawn (anyone may ask to be removed at any time; then rebuild and re-upload).
- Public columns only: clip id, speaker number, split, duration, transcript, card id, room, gender, coarse device
  (phone / laptop / bluetooth), age band. Never: names, phone numbers, collector, dates, home district, phone model, notes.
- Number check: every transcript number with 6+ digits must come from that clip's card (the dummy numbers). Anything else
  stops the build until the owner has listened to it and passes it with --allow <clip id> (or fixes the transcript).
- The licence is the owner's choice (--license is required, no default).
Model card numbers are copied from results/scores/*.summary.json only (CLAUDE.md rule 9); a missing set is left out.
"""
import argparse
import collections
import csv
import hashlib
import json
import re
import shutil
import sys
from pathlib import Path

csv.field_size_limit(sys.maxsize)
ROOT = Path(__file__).resolve().parents[1]
FROZEN = ROOT / "data/private/frozen"
SPEAKERS = ROOT / "data/private/recordings/meta/speakers.jsonl"
CARDS = ROOT / "data/cards/cards.tsv"
GLOSSARY = ROOT / "data/glossary/glossary_v1.csv"
GUIDE = ROOT / "docs/transcription_guide.md"
OUT = ROOT / "data/private/p17_release"
SCORES = ROOT / "results/scores"
SPLITS = ("train", "dev", "test")
CLIP_COLS = ["utt_id", "speaker", "split", "dur", "text", "card_id", "room", "gender", "device"]
SPK_COLS = ["speaker", "split", "gender", "age_band", "device", "n_clips", "minutes"]
LONG_NUM = re.compile(r"\d[\d\- ]{4,}\d")


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def read_tsv(path):
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE))


def write_tsv(path, rows, cols):
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, cols, delimiter="\t", lineterminator="\n", extrasaction="ignore", quoting=csv.QUOTE_NONE,
                           escapechar="\\")
        w.writeheader()
        w.writerows(rows)


def consent(path=SPEAKERS):
    """speaker -> newest recorder record."""
    newest = {}
    if Path(path).exists():
        for line in open(path, encoding="utf-8"):
            if line.strip():
                r = json.loads(line)
                newest[r["speaker_id"]] = r
    return newest


def yes(v):
    return v is True or str(v).strip().lower() in ("true", "yes", "1")


def digits(s):
    return re.sub(r"\D", "", s)


def number_problems(rows, cards):
    """Clips with a long number that is not one of that card's dummy numbers."""
    bad = []
    for r in rows:
        card = cards.get(r["card_id"], {})
        allowed = digits(card.get("must_say", "") + " " + card.get("situation", ""))
        for m in LONG_NUM.finditer(r["text"]):
            d = digits(m.group())
            if len(d) >= 6 and d not in allowed:
                bad.append((r["utt_id"], m.group()))
    return bad


def build_dataset(a, frozen=FROZEN, speakers_file=SPEAKERS, out=None):
    frozen, out = Path(frozen), Path(out or a.out)
    hashes_path = frozen / "hashes.json"
    if not hashes_path.exists():
        sys.exit(f"{frozen} is not frozen (no hashes.json): run src/p7_freeze.py --freeze first")
    hashes = json.loads(hashes_path.read_text())
    for s in SPLITS:
        if hashes.get(f"{s}.tsv") != sha(frozen / f"{s}.tsv"):
            sys.exit(f"{s}.tsv differs from the frozen version: run src/p7_freeze.py --verify")
    if out.exists():
        sys.exit(f"{out} exists: move or delete it first (a release is always built fresh)")
    people = consent(speakers_file)
    cards = {r["card_id"]: r for r in read_tsv(CARDS)}
    rows = [r for s in SPLITS for r in read_tsv(frozen / f"{s}.tsv") if not r.get("drop_reason")]
    all_spk = sorted({r["speaker"] for r in rows})
    keep, left_out = [], {}
    for s in all_spk:
        p = people.get(s)
        if s in a.withdrawn:
            left_out[s] = "withdrawn"
        elif not p:
            left_out[s] = "no consent record"
        elif not yes(p.get("consent_research")):
            left_out[s] = "no research consent (should not be in the freeze!)"
        elif not yes(p.get("consent_release")):
            left_out[s] = "did not agree to public release"
        else:
            keep.append(s)
    rows = [r for r in rows if r["speaker"] in keep]
    bad = [(u, n) for u, n in number_problems(rows, cards) if u not in a.allow]
    if bad:
        print("STOP: numbers that are not dummy numbers from the card (listen; fix the transcript or pass --allow ID):")
        for u, n in bad:
            print(f"  {u}: {n}")
        sys.exit(1)
    (out / "audio").mkdir(parents=True)
    for r in rows:
        name = f"audio/{r['utt_id']}.flac"
        src = frozen / name
        if hashes.get(name) != sha(src):
            shutil.rmtree(out)
            sys.exit(f"{name} differs from the frozen version: run src/p7_freeze.py --verify")
        shutil.copy2(src, out / name)
    for s in SPLITS:
        write_tsv(out / f"{s}.tsv", [r for r in rows if r["split"] == s], CLIP_COLS)
    spk_rows = []
    for s in keep:
        rs = [r for r in rows if r["speaker"] == s]
        spk_rows.append({"speaker": s, "split": rs[0]["split"], "gender": rs[0]["gender"],
                         "age_band": people[s].get("age_band", ""), "device": rs[0]["device"], "n_clips": len(rs),
                         "minutes": round(sum(float(r["dur"]) for r in rs) / 60, 1)})
    write_tsv(out / "speakers.tsv", spk_rows, SPK_COLS)
    used = {r["card_id"] for r in rows}
    write_tsv(out / "cards.tsv", [c for c in cards.values() if c["card_id"] in used], list(next(iter(cards.values()))))
    shutil.copy2(GLOSSARY, out / "glossary.csv")
    shutil.copy2(GUIDE, out / "transcription_guide.md")
    files = {str(p.relative_to(out)): sha(p) for p in sorted(out.rglob("*")) if p.is_file()}
    (out / "checksums.json").write_text(json.dumps(files, indent=1))
    (out / "README.md").write_text(dataset_card(rows, spk_rows, left_out, a.license), encoding="utf-8")
    print(f"{len(rows)} clips, {len(keep)} speakers released; left out: {len(left_out)} "
          f"({dict(collections.Counter(left_out.values()))}) -> {out}")
    return out


def dataset_card(rows, spk_rows, left_out, license_):
    by = collections.defaultdict(list)
    for r in rows:
        by[r["split"]].append(r)
    spk = {s: [x for x in spk_rows if x["split"] == s] for s in SPLITS}
    lines = ["| Split | Clips | Speakers (F / M) | Hours |", "|---|---|---|---|"]
    for s in SPLITS:
        g = collections.Counter(x["gender"] for x in spk[s])
        lines.append(f"| {s} | {len(by[s])} | {len(spk[s])} ({g['F']} / {g['M']}) | "
                     f"{sum(float(r['dur']) for r in by[s]) / 3600:.2f} |")
    dev = collections.Counter(x["device"] or "?" for x in spk_rows)
    return f"""---
license: {license_}
language:
- ta
- en
task_categories:
- automatic-speech-recognition
pretty_name: Tanglish e-Sevai speech
size_categories:
- n<1K
---

# Tanglish e-Sevai speech

Short spoken requests in **Tanglish** (Tamil mixed with English) about Tamil Nadu **e-Sevai** government services:
certificates, Patta, EB bills, scheme names, application numbers and service codes. Each speaker answered 20 situation
cards in their own words; the clips were typed by hand following `transcription_guide.md` (frozen writing rules).

## Size

{chr(10).join(lines)}

Devices (speakers): {", ".join(f"{k} {v}" for k, v in sorted(dev.items()))}.
Splits are by speaker (no speaker in two splits); card templates are separate per split.
Only speakers who agreed to a public release are included ({len(left_out)} recorded speakers are not), so the split
sizes can be smaller than in the paper.

## Files

- `train.tsv`, `dev.tsv`, `test.tsv`: `{"`, `".join(CLIP_COLS)}`; audio in `audio/<utt_id>.flac` (16 kHz mono).
- `speakers.tsv`: `{"`, `".join(SPK_COLS)}`.
- `cards.tsv`: the situation card each clip answered (numbers on the cards are dummy numbers).
- `glossary.csv`: the civic word list (role `seen` / `dev_unseen` / `test_unseen`: words kept out of training cards to
  test new words). `transcription_guide.md`: how the text is written. `checksums.json`: SHA-256 of every file.

## Privacy and consent

Every speaker agreed to research use and, separately, to this public release. No names, phone numbers, dates, places
or collector names are included; speakers used only the dummy numbers printed on the cards, and every long number in
the transcripts was checked against the card. Speakers can ask to be removed at any time; the dataset is then rebuilt.

## Intended use

Training and testing speech recognition for code-mixed Tamil-English, especially civic words, codes and numbers.
Not for identifying speakers.

## Licence

`{license_}`
"""


# ------------------------------------------------------------------ model card
ROWS = [("WER %", "WER"), ("CER %", "CER"), ("civic word error %", "civic_err"),
        ("civic words never in training: error %", "civic_unseen_err"), ("codes and numbers exactly right %", "number_code_exact"),
        ("acronyms in Latin letters right %", "acronym_latin_acc"), ("English words right %", "english_word_acc"),
        ("false civic words per 100 clips", "false_ins_per_100_utts"), ("clips with a repeating loop %", "loop_%")]
SETS = [("esevai_test", "our e-Sevai test (speakers never seen)"), ("esevai_dev", "our e-Sevai dev"),
        ("spring_test_heldout", "SPRING-INX Tamil held-out test"), ("spring_dev_heldout", "SPRING-INX Tamil held-out dev")]


def model_card(a, scores=SCORES, out_dir=None):
    out_dir = Path(out_dir or ROOT / "results/p17")
    found = {}
    for s, _ in SETS:
        p = Path(scores) / f"{s}__{a.system}.summary.json"
        if p.exists():
            found[s] = json.loads(p.read_text())
    if not found:
        sys.exit(f"no results/scores/*__{a.system}.summary.json: score the system first")
    head = "| | " + " | ".join(n for s, n in SETS if s in found) + " |"
    lines = [head, "|---|" + "---|" * len(found)]
    for label, k in ROWS:
        vals = [found[s].get(k) for s, _ in SETS if s in found]
        if any(v is not None for v in vals):
            lines.append(f"| {label} | " + " | ".join("–" if v is None else f"{v}" for v in vals) + " |")
    clips = ", ".join(f"{n}: {found[s]['n_utts']} clips" for s, n in SETS if s in found)
    text = f"""---
license: {a.license}
language:
- ta
- en
base_model: {a.base}
library_name: peft
pipeline_tag: automatic-speech-recognition
tags:
- whisper
- lora
- code-switching
- tanglish
---

# {a.system}: Whisper + LoRA for Tanglish e-Sevai speech

LoRA adapter (rank 32, alpha 64, on q/k/v/out projections) for `{a.base}`. Trained in two stages: (1) about 208 hours of
SPRING-INX Tamil conversation, (2) our recorded Tanglish requests about Tamil Nadu e-Sevai services (with background
noise mixed into half of the training clips). Picked on our dev speakers; tested once on unseen speakers.

## Results

Decoding: language `ta`, task `transcribe`, beam 5, at most 225 new tokens. Lower is better for errors.
{clips}.

{chr(10).join(lines)}

Numbers are copied from the saved score files (`results/scores/*__{a.system}.summary.json`). 95 % ranges and the
comparisons with the starting models are in the paper.

## Use

```python
from peft import PeftModel
from transformers import WhisperForConditionalGeneration, WhisperProcessor
proc = WhisperProcessor.from_pretrained("{a.base}")
model = PeftModel.from_pretrained(WhisperForConditionalGeneration.from_pretrained("{a.base}"),
                                  "{a.repo}", subfolder="best").merge_and_unload()
ids = model.generate(proc(audio_16k, sampling_rate=16000, return_tensors="pt").input_features,
                     language="ta", task="transcribe", num_beams=5, max_new_tokens=225)
print(proc.batch_decode(ids, skip_special_tokens=True)[0])
```

## Limits

- Small recorded set (tens of speakers, mostly young adults); accents and ages outside it may do worse.
- Civic words, codes and numbers are its focus; general Tamil conversation is not better than the Stage 1 model.
- It can still write a civic word that was not said, and long numbers can come out split or partly wrong: check
  application numbers and codes before using them.
- Speech up to 30 s per call (one Whisper window).

## Licence

`{a.license}`
"""
    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / f"model_card__{a.system}.md"
    out.write_text(text, encoding="utf-8")
    print(f"sets found: {', '.join(found)} -> {out}")
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("dataset")
    d.add_argument("--license", required=True, help="owner's choice, e.g. cc-by-4.0 or cc-by-nc-4.0")
    d.add_argument("--withdrawn", nargs="*", default=[], help="speakers who asked to be removed")
    d.add_argument("--allow", nargs="*", default=[], help="clip ids whose long numbers the owner listened to and passed")
    d.add_argument("--out", default=str(OUT))
    m = sub.add_parser("model-card")
    m.add_argument("--system", required=True, help="score name, e.g. C-small_seed0")
    m.add_argument("--repo", required=True)
    m.add_argument("--base", required=True)
    m.add_argument("--license", required=True)
    a = ap.parse_args()
    build_dataset(a) if a.cmd == "dataset" else model_card(a)


if __name__ == "__main__":
    main()
