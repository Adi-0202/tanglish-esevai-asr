# PROJECT CONTEXT: read this first in every session

> **Rule for every session (human or Claude):**
> 1. Read this file top to bottom before doing anything.
> 2. Work only on the "Next actions" list unless the owner says otherwise.
> 3. At the end of the session, update: **Current status**, **Phase checklist**, **Next actions**, **Open questions**, and add one entry to **Session log** (newest at the top).
> 4. Any decision (what, why, date) also goes into `docs/decision_log.md`.
> 5. Git: commits are made by the owner only. **Never add Claude/AI as author or co-author** (no `Co-Authored-By` lines).

Last updated: 2026-12-01 (session 2, Claude Code)

---

## 1. Project in one paragraph

**Title (working):** Domain-adapted Tamil-English (Tanglish) speech recognition for Tamil Nadu e-Sevai services.
Fine-tune pretrained **Whisper-Small** in two stages: **Stage 1** on public SPRING-INX Tamil (general Tanglish conversation), **Stage 2** on our own small **e-Sevai Tanglish dataset** (civic words: OTP, CAN, TNPDS, Patta, scheme names, codes, numbers). Main claim: our dataset makes the model much better on e-Sevai speech (model B to model C on the custom test set) without hurting general Tamil. Extras if time allows: glossary prompting (Path 1) and a glossary spelling-fixer (Path 2).

**Goal of the owner:** finish as fast as possible, with an honest, publishable result.

## 2. People

| Who | Role |
|---|---|
| Owner (Aditya) | does the whole project: code, training, glossary, cards, transcription, paper |
| Friend (female) | co-records speakers, double-transcribes the test set, checks writing rules |

## 3. Files and folders (local root: `D drive/Sem-6 project/Speech processing/`)

| Path | What |
|---|---|
| `CONTEXT.md` | this file: status, plan, next steps |
| `docs/decision_log.md` | every decision with date and reason |
| `project end to end plan/tn_e_sevai_tanglish_asr_solo_start_guide.md` | **main step-by-step guide (Steps 1 to 18)**. Our working plan |
| `project end to end plan/tn_e_sevai_tanglish_asr_master_blueprint.md.pdf` | long 14-week team blueprint (40 pages). Reference only; the solo guide replaces it |
| `speech processing ref and base paper/custom dataset/2*monolingual+mucs2021+custom everyday convo.pdf` | **BASE PAPER** (to be confirmed by owner): S. and B., "Parameter-efficient ASR for Tamil-English code-mixed speech using LoRA and QLoRA", EURASIP J. Audio, Speech, Music Proc. 2026:37 |
| `speech processing ref and base paper/Spring IGX/added custom dataset/healthcare.pdf` | Vaishnavi, Subramanian, Bharathi, Neural Computing & Applications 2026: SPRING-INX (200 h) + **only 200 custom medical recordings**. Closest precedent for our "public + small domain set" design |
| `speech processing ref and base paper/Spring IGX/pos asr iitm.pdf` | Mudi et al., IITM 2026: PoS-wise ASR error analysis on SPRING-INX; confirms SPRING-INX licence = **CC BY 4.0** |
| `speech processing ref and base paper/custom dataset/agriculture.pdf` | Dash et al. 2025, generative-AI multilingual ASR (related work only) |
| `speech processing ref and base paper/custom dataset/Educational Technology ... nlp.pdf` | Bharathi et al. 2026, multitask Tamil ASR/TTS (related work only) |
| `Datasets/SPRING_INX_Tamil_R1/` | SPRING-INX Tamil, already downloaded (about 30.5 GB). **Never commit to git** |

Planned folders (created in Phase 0): `docs/`, `data/` (glossary, cards, manifests; audio stays out of git), `src/`, `notebooks/`, `results/`, `logs/`.

## 4. Facts already checked

**SPRING-INX Tamil R1 (local copy), Kaldi format:**

| Split | Utterances | Hours | Avg length |
|---|---|---|---|
| train | 94,281 | 200.7 | 7.7 s |
| dev | 9,471 | 20.0 | 7.6 s |
| eval (= test) | 2,391 | 5.1 | 7.7 s |

- `Audio/` has 985 long session wav files; utterances are defined by `segments` (utt_id, wav_id, start, end). We must **cut clips from `segments`** before training.
- `text` has punctuation (`,` `.` `'`) and English written as `Jeep trip ல`: our space-at-boundary style already matches. Some Tamil words glued (`இந்தமாதிரி`); we keep them.
- Licence CC BY 4.0 (credit SPRING Lab, IIT Madras).

**Base paper (LoRA/QLoRA paper):**
- Custom Tamil-English corpus: 1,034 utterances, 10 h, recorded in public places. Combined with "MUCS 2021 Tamil-English" (25 h).
- **Error in base paper:** MUCS 2021 code-switching pairs are Hindi-English and Bengali-English; its Tamil data is monolingual (from the Interspeech 2018 low-resource challenge). There is no Tanglish in MUCS. So: use the base paper's **method**, but **do not cite or compare its code-mixed numbers** as Tamil-English.
- Their results: zero-shot Whisper WER 32.4 %; Whisper-Medium + LoRA r=16 (q,k,v,out_proj) WER 25.9 %; QLoRA 26.2 %.
- Public Tanglish speech is scarce, so SPRING-INX is our only Stage 1 source. This makes our dataset more valuable.

## 5. Key decisions so far (details in `docs/decision_log.md`)

1. Model: pretrained Whisper-Small + LoRA. No training from scratch.
2. Stage 1 = SPRING-INX (subset of train, 10 to 30 h, choose by speed test); model selection on SPRING-INX dev. Stage 2 = our train; selection on our dev. Test only at the end.
3. No MUCS, no other datasets.
4. Writing rule: Tamil in Tamil script, English in lowercase Latin, acronyms in capitals, **one space at every Tamil/English boundary** (`portal ல`), numbers as digits, no punctuation, `<unk>` for unclear.
5. Owner transcribes everything; friend independently transcribes the **test** clips (human agreement number). Test clips are typed by hand (no Whisper draft). Train/dev: correct a Whisper draft (3 to 4 times faster).
6. Both owner and friend record speakers in **every** split (train, dev, test) with the same recorder and cards, so recorder and gender are not mixed up.
7. Git: owner's own GitHub account; Claude is never a contributor.

## 6. Evaluation plan (the main results table)

| Model | SPRING-INX test (public) | Custom test (e-Sevai) |
|---|---|---|
| A. Raw Whisper-Small | general baseline | civic baseline |
| B. A + Stage 1 | should improve a lot | smaller gain (domain gap) |
| C. B + Stage 2 | stays close to B (forgetting check) | **should be best: main result** |
| D. A + Stage 2 only (no Stage 1) | | was Stage 1 needed? |
| Raw Whisper-Medium, Large-v3-Turbo | | do we need training at all? |

- A to B (SPRING test): Stage 1 worked. A to B (custom): how far general Tanglish gets on e-Sevai. **B to C (custom): value of our dataset = main claim.** B to C (SPRING): did Stage 2 hurt general Tamil?
- SPRING-INX column + models A, B can be done **now**, during collection. Custom column after collection. Pilot clips belong to dev (early peek only).
- Metrics: WER, CER, civic-word error, acronym-in-Latin rate, number/ID exact match. Same normalizer for reference and output. Speaker-resampling 95 % ranges.

## 7. Dataset size (honest answer)

| Level | Speakers (train/dev/test) | Clips | Audio | Owner hours (approx.) |
|---|---|---|---|---|
| **Minimum** | 30 (18 / 4 / 8) | about 600 | about 1.7 h | 35 to 45 |
| **Recommended** | 48 (32 / 8 / 8) | about 960 | about 2.7 h | 50 to 65 |
| Ideal | 60 (40 / 10 / 10) | about 1,200 | about 3.3 h | 60 to 85 |

- 20 clips per speaker, about 10 s each. Test always balanced by gender and recorded by both collectors.
- Why the minimum works: Stage 1 (200 h SPRING-INX available) already teaches sound and Tanglish; our data mainly teaches **civic words and spelling**, which needs word coverage (each seen glossary word at least 5 times in train), not many hours. Precedent: the healthcare paper used only 200 custom clips on top of SPRING-INX.
- What sets the floor: the **test set**. With fewer than 8 test speakers the confidence ranges become too wide to claim anything.
- Strategy: record **pilot (dev) first, then test speakers, then train**. If time runs out, only train shrinks, and the 25/50/75/100 % data-size curve shows whether more data would have helped.

## 8. Time estimates (rough, for about 1,200 clips; scale down for smaller sizes)

| Task | Who | Hours |
|---|---|---|
| Glossary | owner | 8 to 12 |
| Writing rules + agreement test | both | 3 to 4 |
| Cards (generator + review) | owner | 8 to 12 |
| Recorder tool + pilot | owner | 8 to 12 |
| Recording sessions (about 30 min per speaker incl. consent, practice, re-records) | both | about 15 each |
| Transcribing all clips | owner | 15 to 25 |
| Friend re-transcribes test | friend | 3 to 4 |
| Data files, leak checks, statistics | owner | 4 to 6 |

Calendar: about 5 to 7 weeks at 15 h/week for the full size. Transcription overlaps recording.

**Known limitations to report:** test labels come from one annotator if the friend can't double-check; both collectors recruit from their own circles (similar speakers); college-age speakers only; cards, not real counters.

## 9. Phase checklist (maps to solo guide steps)

Legend: [ ] not started, [~] in progress, [x] done

**Lane A: our dataset**
- [x] **P0 Setup** (Step 1): context files, git + GitHub, folders, Python env, Whisper-Small runs on 5 SPRING clips (done 2026-12-01)
- [ ] **P1 Writing rules** (Step 2): `docs/transcription_guide.md` with 20 solved examples; agreement test with friend; freeze
- [ ] **P2 Glossary** (Step 3): 150 to 300 civic words with source + date; pick 12 `test_unseen` + 5 `dev_unseen`; freeze
- [ ] **P3 Dataset design** (Step 4): choose size (min / recommended / ideal); speaker sheet with split + collector + gender
- [ ] **P4 Cards** (Step 5): templates, generator, review; separate pools train / dev / test_main / test_unseen; grep leak check
- [ ] **P5 Recorder + pilot + collection** (Step 6): Gradio recorder with consent + audio check; pilot 5 dev speakers; then record
- [ ] **P6 Transcription** (Step 11): test by hand (both), dev/train via Whisper draft; progress sheet; human-agreement WER
- [ ] **P7 Freeze data** (Step 12): manifests, leak checks, statistics, hashes

**Lane B: models (runs in parallel with Lane A)**
- [ ] **P8 SPRING-INX prep** (Step 7): cut clips from `segments`, 16 kHz mono; light cleaning; subset 10 h first; held-out test list; boundary check; ending list
- [ ] **P9 Tools** (Step 10): normalizer, scorer (WER/CER), civic-word metrics, speaker resampling
- [ ] **P10 Zero-shot baselines** (Step 8): Whisper-Small / Medium / Large-v3-Turbo on SPRING test
- [ ] **P11 Stage 1 training** (Step 9): LoRA on SPRING subset, checkpoints to Drive, model B

**After collection**
- [ ] **P12 Baselines on custom dev/test** (Step 13)
- [ ] **P13 Stage 2 + model D + data-size curve** (Step 14)
- [ ] **P14 (optional) Path 1 glossary prompt, Path 2 spelling fixer** (Steps 15, 16)
- [ ] **P15 Final evaluation, analysis, paper** (Steps 17, 18)

## 10. Current status

**P0 done.** Git repo is on GitHub (`Adi-0202/tanglish-esevai-asr`, 1 commit pushed). Folders `data/ src/ notebooks/ results/ logs/` created. Local env: `.venv` with **Python 3.12** (system `python3` is 3.15, too new for PyTorch, so always use `.venv/bin/python`); torch 2.15, transformers 5.24, peft 0.22; MPS works. Versions pinned in `requirements.lock.txt`. `src/smoke_test_whisper.py` cuts clips from `segments` (no ffmpeg needed: SPRING audio is already 16 kHz mono wav) and runs Whisper-Small on 5 **dev** clips: it works, about 0.5 to 8 s per clip on MPS.

Findings from the smoke test:
- Raw Whisper-Small writes formal Tamil (`செய்கிறாய்` for spoken `பண்ற`) and English words in Tamil script; it also **loops** on some clips (repeats `விட்டு`). Need `no_repeat_ngram_size` / length cap and a loop counter in P10.
- **Some SPRING segments have the wrong text** (e.g. dev `utt…048` is 0.7 s with a long sentence; the next clip `utt…050` is 8.3 s with text `ஆஹ்`, so text and times look swapped on overlapping turns). By a chars-per-second check: train 221 too-fast + 1,216 too-slow (of 94,281, about 1.5 %); dev 13 + 122. P8 will drop these with a chars/sec filter.
- `logs/test_access_log.md` created (empty).

## 11. Next actions (in order)

1. Owner: commit and push the P0 files (`CLAUDE.md`, `CONTEXT.md`, `requirements*.txt`, `src/`, folders, `logs/`).
2. P1 + P2 together: `docs/transcription_guide.md` (20 solved examples) and glossary v0 (target 150 words, time-box 2 days).
3. P8 in parallel: script to cut a 10 h SPRING-INX train subset + 300-utt dev list + 500-utt test list from `segments`, with the chars/sec filter; upload as a private Kaggle dataset.
4. P9: normalizer (strip punctuation, same as writing rules) + WER/CER scorer.

## 12. Open questions for the owner

- Is the friend available to also double-transcribe the 160 test clips (about 3 hours)?
- Final dataset size: aim recommended (48 speakers), accept minimum (30). Decide at end of week 1 based on confirmed speakers.
- Kaggle account ready, with phone verification (needed for GPU)?

## 12b. One-month schedule (minimum-to-recommended size, core scope)

| Week | Lane A (dataset) | Lane B (models) |
|---|---|---|
| 1 (Dec 1-7) | P0 setup, P1 writing rules, P2 glossary, P3 speaker sheet, P4 cards, P5 recorder + pilot (5 dev speakers). **Hand recorder + cards to friend by Dec 7** | P8 cut SPRING subset, upload to Kaggle; P9 normalizer + scorer; model A on SPRING test |
| 2 (Dec 8-14) | Record test speakers (8) then dev; type test transcripts by hand as they arrive | P11 Stage 1 on Kaggle (10 h speed test, then decide 10/20 h) = model B |
| 3 (Dec 15-21) | Record train speakers; correct Whisper drafts for dev/train; friend re-types test | B on SPRING test; A and B on custom dev; Whisper-Medium/Turbo zero-shot |
| 4 (Dec 22-31) | P7 freeze + leak checks + stats | P13 Stage 2 = model C, model D, data-size curve, final test once, table + paper draft |

Scope cuts for 1 month: no DoRA, 1 seed (3 seeds only for model C if time), no LLM corrector; Path 1 only as a cheap inference-time glossary prompt if time is left.

## 13. Session log (newest first)

### Session 2: 2026-12-01 (Claude Code)
- P0 done: folders, `requirements.txt` + `requirements.lock.txt`, `.venv` (Python 3.12), `logs/test_access_log.md`, `src/smoke_test_whisper.py`.
- Whisper-Small runs on 5 SPRING dev clips on MPS. Found looping outputs and some misaligned SPRING segments (about 1.5 %), to filter in P8.

### Session 1b: 2026-12-01
- Owner confirmed base paper, hardware (M5 Air + Kaggle), 1-month deadline, friend collects via our recorder.
- Added `CLAUDE.md` (auto-read by Claude Code) and the one-month schedule.

### Session 1: 2026-12-01
- Read: solo start guide (Steps 1 to 18), master blueprint (14-week plan), 5 papers, SPRING-INX metadata.
- Found: SPRING-INX already local (train 200.7 h / dev 20 h / eval 5.1 h), needs segment cutting. Base paper identified (to confirm). MUCS error in base paper confirmed against its own text.
- Created: `CONTEXT.md`, `docs/decision_log.md`, `.gitignore`.
- Next: owner answers open questions; git setup; Phase 0.
