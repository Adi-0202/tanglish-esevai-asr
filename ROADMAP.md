# ROADMAP: Tanglish e-Sevai ASR, step by step

How to read this: do the phases in order (Lane A and Lane B run in parallel). Each phase says **what**, **how** (files and commands), **output**, and **done when**. Status: ✅ done, 🔄 in progress, ⬜ not started. Detailed status and history: `CONTEXT.md`; reasons for every choice: `docs/decision_log.md`.

All commands run from the project root with the local env: `.venv/bin/python …` (Python 3.12, Apple MPS). Training runs on Kaggle GPUs.

---

## Overview

```
Lane A (our data)  P1 rules → P2 glossary → P3 design → P4 cards → P5 record → P6 transcribe → P7 freeze
Lane B (models)    P8 SPRING prep → P9 scorer → P10 zero-shot baselines → P11 Stage 1 (model B)
After both         P12 baselines on our data → P13 Stage 2 (model C, D) → P15 final test + paper
```

Main result table (the whole project exists to fill this):

| Model | SPRING test (held-out recordings) | Our e-Sevai test |
|---|---|---|
| A raw Whisper-Small | | |
| B = A + Stage 1 (SPRING) | | |
| C = B + Stage 2 (our data) | (forgetting check) | **main result** |
| D = A + Stage 2 only | | (was Stage 1 needed?) |

---

## P0 Setup ✅
- **What:** folders, Python env, smoke test.
- **How:** `python3.12 -m venv .venv && .venv/bin/pip install -r requirements.txt`; `.venv/bin/python src/smoke_test_whisper.py --n 5`.
- **Output:** `.venv/`, `requirements.lock.txt`, `src/smoke_test_whisper.py`.
- **Done when:** Whisper-Small prints text for 5 SPRING dev clips.

## P1 Writing rules ✅ (frozen v1.0, D-021)
- **What:** one fixed way to write Tanglish.
- **How:** `docs/transcription_guide.md` (21 rules, 20 examples). Checker: `src/text_norm.py` (`check_rules`, `normalize`). Agreement test: `src/compare_transcripts.py A.txt B.txt`.
- **Output:** guide v1.0; `data/agreement_test/agreed.txt` (owner 0.0 %, friend 3.9 % WER).

## P2 Glossary ✅ (frozen, D-022)
- **What:** civic word list with official proof.
- **How:** official portals (e-Sevai service list, eservices, tnreginet, tnpds, …); every row has `status`, `evidence`, `source_link`.
- **Output:** `data/glossary/glossary_v1.csv` (241 words; 12 `test_unseen`, 5 `dev_unseen`). See `data/glossary/README.md`.

## P3 Dataset design ✅ (D-027)
- **What:** decide exactly who records what, before recording (no voice in two splits).
- **Size: target 60 speakers (40 train / 10 dev / 10 test, 30 M / 30 F), guaranteed minimum 48 (32/8/8).** The first 48 slots (`core`) are complete on their own; 12 `stretch` slots only if people are available.
- **Who records whom:** 4 collectors (Aditya, Ashwin, Divya, Vivethasri) pick any open slot in the recorder dashboard; the app records who collected each speaker (D-032). Same recorder, same cards.
- **Per speaker:** 2 practice + 20 clips × ~10 s ≈ 3.5 min of speech; session 25–30 min. All clips in a quiet room; only test speakers do clips 14–20 with real noise in the same building (D-050).
- **Test speakers:** 14 `test_main` + 6 `test_unseen` cards.
- **Order:** pilot (5 dev) → test → rest of dev → train → stretch.
- **How:** `.venv/bin/python src/make_speaker_sheet.py` (creates the sheet once; `--check` validates counts, gender, consent at any time).
- **Output:** `data/speaker_sheet.csv` (IDs only, in git), `data/private/speakers.csv` (real names, never in git), **`docs/data_collection_guide.md`** (session script, consent text, privacy, what to fill in).

## P4 Cards 🔄 (D-028)
- **What:** short situation cards that make people speak natural Tanglish (not sentences to read).
- **Card = situation + topic (the service) + 2 glossary words (+ dummy code/number/fee on detail cards).** 10 keyword + 10 detail cards per speaker.
- **How:** templates in `data/cards/card_spec.yaml` (separate templates per pool; test_unseen cards hand-written) → `.venv/bin/python src/make_cards.py` fills them with the least-used glossary words, assigns 20 cards per speaker and runs the checks.
- **Pools:** train 400, dev 100, test_main 70, test_unseen 30 (each card used by 2 speakers of the same split).
- **Checks** (`results/card_checks.md`): templates and texts disjoint by pool; unseen words only in their pool (also absent from SPRING train); every speaker 20 distinct cards of their own split; 220/224 seen words ≥ 5 training uses; each test_unseen word on ≥ 5 core test speakers; 68 % of clips have an acronym/code, 60 % a number. Realism + fact check on official sites done (D-029): only current service codes, no paid/print-only topics on apply cards.
- **Output:** `data/cards/cards.tsv`, `assignment.csv`, `review/<pool>.md`, `speakers/SPK_xxx.md`.
- **Done when:** owner skimmed `review/TEMPLATES_REVIEW.md` (only: can the words fit? is it possible?), friend tried 10 cards aloud, cards frozen.

## P5 Recorder + pilot + collection 🔄 (D-031, D-032)
- **What:** web recorder for phones and laptops (FastAPI + custom UI): 4 logins (Aditya = owner, Ashwin, Divya, Vivethasri) → dashboard of all 60 slots in recording order → open a slot → speaker details + consent (blocks recording without it) → mic check + practice (not saved) → the speaker's 20 cards (quiet 1–13, noisy 14–20) → record → automatic audio check → save. Resume at the first unsaved clip; re-record replaces a clip. Recordings page: play every speaker's clips, delete a clip (collector/owner) or a whole speaker (owner). Owner downloads: speakers CSV, clips CSV, all audio (.zip of WAV).
- **Audio check** (`app/recorder/audio_check.py`): converts to **16 kHz mono 16-bit WAV**; rejects < 1.5 s, > 30 s, no speech; warns on quiet, distorted, much silence ("Save anyway" possible).
- **Where it runs:** Hugging Face **Docker** Space (free, HTTPS so phone mics work); clips pushed every 2 min to a **private** HF dataset; local laptop mode as fallback.
- **How:** `src/build_recorder.py` (copies cards/assignment/speaker slots, no names) → owner deploys with `docs/recorder_deploy.md`.
- **Pilot:** 5 dev speakers; check audio, card naturalness; then test → dev → train.
- **Done when:** Space running, pilot passed, all speakers recorded and checked.

## P6 Transcription ⬜
- **Owner:** all clips (1,200 at 60 speakers; 960 at 48). Test (200 / 160) typed **by hand**, no model draft (≈ 1.5–2 min per clip ≈ 6 / 5 h). Train + dev (1,000 / 800) by **correcting a draft from model B** (≈ 0.8 min per clip ≈ 13 / 11 h).
- **Friend:** the test clips (200 / 160), by hand, **independently** (≈ 6 / 5 h). Gives the human-agreement number for the paper.
- **Tools:** `check_rules` on every line; `compare_transcripts.py` for owner vs friend on test.

## P7 Freeze our data ⬜
- Manifests, speaker-disjoint check, unseen-word leak check, statistics, file hashes. After this nothing changes.

---

## P8 SPRING-INX prep ✅ (D-024, D-025)
- **Finding:** official SPRING splits are by utterance, not recording (all 985 recordings are in train **and** dev; 804 also in eval). So we hold out **whole recordings** for our own dev and test.
- **How:**
  1. `src/spring_to_flac.py`: session wavs → lossless FLAC (half the size) for Kaggle. Clips are read by offset at training time (no 100k tiny files).
  2. `src/spring_prepare.py`: normalize every label (`text_norm.normalize`), drop bad clips, pick held-out recording groups, nested subsets.
- **Cleaning filters:** empty after normalizing (filler-only), < 0.5 s, text too long or too short for the audio (chars per second; misaligned segments), > 440 Whisper tokens.
- **Output:** `data/spring/manifests/*.tsv` (git-ignored), stats in `results/spring_prep_stats.md`:
  train_pool 208.1 h · dev_heldout 3.7 h · **test_heldout 5.5 h (main SPRING test)** · eval_official 5.0 h (comparison only) · nested train_10h ⊂ 25h ⊂ 50h ⊂ 100h ⊂ full.
- **Then:** upload as a **private** Kaggle dataset (owner runs it): `kaggle datasets create -p data/spring/kaggle_upload_full -t` → `adityasuresh1010/spring-inx-tamil-flac` (done 2026-12-03; ~12 GB at ~1 GB/h). If a slow connection keeps breaking it: `src/kaggle_upload_parts.py` uploads 6 parts of 2 GB, resumable. Progress: `src/kaggle_upload_progress.py`.
- **Done when:** dataset visible on Kaggle and a notebook can read one clip by offset.

Full list of analyses for the paper: `docs/analysis_plan.md`.

## P9 Tools ✅ (D-034, D-035)
- `src/score.py` (+ `src/asr_metrics.py`): WER/CER strict + relaxed, civic-word error (seen/unseen), false insertions, acronym-in-Latin, English-in-Tamil-letters, number/code exact, switch-word and ending errors, loop/hallucination flags. Writes `results/scores/<name>.summary.json` + per-utterance rows.
- `src/bootstrap.py`: paired speaker-resampling 95 % ranges + Holm. `src/tanglish_tags.py`: Tamil/English/number tags, switch points, endings, CMI.
- `src/transcribe.py`: same decoding for every model (`ta`, beam 5, 225 tokens), resumable, works on Mac (mps) and Kaggle.
- Tests: `src/test_p9.py` (hand-checked examples). A1 SPRING corpus description: `results/spring_corpus_stats.md`.

## P10 Zero-shot baselines ✅ (2026-12-07, R-005 dev, R-007 test)
- Notebook: `notebooks/p10_zero_shot_baselines.ipynb` (Small on full dev/test_heldout; Medium + Large-v3-Turbo on dev_300 / fixed test_300 from `src/make_subset.py`). Dev first; test only after logging.
- Whisper-Small / Medium / Large-v3-Turbo, language `ta`, beam 5, repetition guard. Small on full test_heldout; Medium/Turbo on 500 utterances. Log every test run in `logs/test_access_log.md`.

## P11 Stage 1 training (model B) ✅ (2026-12-08, R-010 train, R-011 dev: WER 111.9 -> 35.8)
- Whisper-Small + LoRA (r 32, q/k/v/out_proj), fp16, SpecAugment, checkpoint every 500 steps, resume script.
- **Speed test first on train_10h** (also packed vs unpacked: packing several clips into one 30 s window makes each step use the full 30 s Whisper input, about 3× faster per hour of audio).
- **Plan (D-024): use as much SPRING as the GPU budget allows, ideally train_full (208 h).** Train on 25 h too if time allows → "how much Stage 1 data" curve.
- Select checkpoints on dev_heldout only.

## P12–P15 ⬜
- P12 A and B on our dev/test. P13 Stage 2 on our train → model C; model D; data-size curve (25/50/75/100 % of our train). P14 optional glossary prompt. P15 final test once, tables, paper.

---

## Preprocessing summary (what we do and why)

| Step | Where | Why |
|---|---|---|
| Cut utterances from long recordings by `segments` offsets | loader (P8/P11) | SPRING ships long sessions |
| 16 kHz mono check | P8 | Whisper input format (SPRING already is) |
| Text normalization (punctuation, case, fillers, glued words, linking sounds, spelling map) | `text_norm.py` | same style in Stage 1, Stage 2 and scoring |
| Filter empty / too short / misaligned / too many tokens | `spring_prepare.py` | bad labels teach wrong things; Whisper max 448 tokens |
| Recording-disjoint held-out dev/test | `spring_prepare.py` | honest test (official split shares voices) |
| Lossless FLAC packaging | `spring_to_flac.py` | half the upload size, no quality loss |
| SpecAugment (time/frequency masking) | training (P11, P13) | standard, cheap regularizer for ASR fine-tuning |
| Packing short clips into 30 s windows | training (P11), test it first | Whisper always pads to 30 s; packing wastes less GPU |
| Speed perturbation 0.9/1.1; background-noise mixing (D-050: now the only noise in training) | Stage 2; speed perturbation only if time | our data is small; makes it robust to fan/corridor noise |
| Not done: silence trimming, loudness normalization, denoising | | Whisper's log-mel features are normalized already; denoising can remove speech detail |
