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
- **Where it runs:** **Render** free Docker web service (D-033; the HF Space was paused for quota), HTTPS so phone mics work; clips pushed every 2 min to the **private** HF dataset `Adi-0202/tanglish-esevai-audio`; local laptop mode as fallback.
- **How:** `src/build_recorder.py` (copies cards/assignment/speaker slots, no names) → owner deploys with `docs/recorder_deploy.md`.
- **Pilot:** 5 dev speakers; check audio, card naturalness; then test → dev → train.
- **Done when:** Space running, pilot passed, all speakers recorded and checked.

## P6 Transcription 🔄 (tool ready 2026-12-25, D-051)
- **How, each day:** (1) `.venv/bin/python src/p6_prepare.py` gets new recordings and makes drafts (train/dev only). (2) `.venv/bin/python src/transcribe_app.py`, open http://127.0.0.1:8765, enter your name, type. (3) `.venv/bin/python src/transcribe_app.py --status` shows progress.
- **Human agreement on test:** `src/transcribe_app.py --export-test aditya friend`, then `src/compare_transcripts.py` on the two files. The page runs only on the owner's Mac, so the friend types there under their own name.
- **Settling test clips (D-053):** after both have typed, choose the name `final`; the differing words are marked.
- **Checks:** `src/test_p6.py`, `src/test_p6_app.py`. Transcripts live in `data/private/transcripts/` (never in git): back them up.
- **Owner:** all clips (1,200 at 60 speakers; 960 at 48). Test (200 / 160) typed **by hand**, no model draft (≈ 1.5–2 min per clip ≈ 6 / 5 h). Train + dev (1,000 / 800) by **correcting a draft from model B** (≈ 0.8 min per clip ≈ 13 / 11 h).
- **Friend:** the test clips (200 / 160), by hand, **independently** (≈ 6 / 5 h). Gives the human-agreement number for the paper.
- **Tools:** `check_rules` on every line; `compare_transcripts.py` for owner vs friend on test.

## P7 Freeze our data 🔄 (script ready 2026-12-25, D-052)
- **How:** `.venv/bin/python src/p7_freeze.py` checks at any time and lists STOP / TO DO / LOOK (full private report: `data/private/p7_report.md`). When both STOP and TO DO are 0: `--freeze`. Later: `--verify`. Leak tests: `src/test_p7.py`.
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
- Whisper-Small / Medium / Large-v3-Turbo, language `ta`, beam 5, repetition guard. Small on full test_heldout; Medium/Turbo on the fixed 300-utterance subsets (dev_300 / test_300). Log every test run in `logs/test_access_log.md`.

## P11 Stage 1 training (model B) ✅ (2026-12-08, R-010 train, R-011 dev: WER 111.9 -> 35.8)
- Whisper-Small + LoRA (r 32, q/k/v/out_proj), fp16, checkpoint every 500 steps, resume script. (No SpecAugment: it was planned but never switched on; D-063.)
- Speed test on train_10h (packed vs unpacked) was done; the full run used **single clips, no packing** (D-040).
- **Done (D-024, D-040, D-041): train_full (208 h), batch 8 × 2, 3 epochs** = model B; also 10 / 25 / 50 / 100 h points for the "how much Stage 1 data" curve.
- Select checkpoints on dev_heldout only.

## P12–P17: from the finished dataset to the end of the project ⬜

Expanded 2026-12-25. Paper writing is left out on purpose. Items marked **(proposed)** are extra ideas, not yet decisions.

### Order and gates

```
record -> P6 transcribe -> P7 freeze -> P12 baselines (dev) -> P13 Stage 2 (train, pick on dev)
       -> P14 extras (tuned on dev) -> LOCK everything -> P15 final test, once -> P16 analysis -> P17 wrap-up + demo
```

- **Gate 1, before P13:** all P7 leak checks pass.
- **Gate 2, before P15:** the list of final systems, their settings and the planned comparisons are in `docs/decision_log.md`. After that nothing is tuned.
- Transcribe while recording continues. Only the freeze needs everyone finished.

### Still to build (all built as of 2026-12-28)

| Tool | Phase | Can start now? |
|---|---|---|
| ✅ Recorder export -> model-B drafts (train/dev only) + typing page with rule check | P6 | built 2026-12-25 |
| ✅ Freeze script: manifests, leak checks, statistics, hashes | P7 | built 2026-12-25 |
| ✅ `notebooks/p13_stage2.ipynb` + Stage 2 options in the trainer (start from a Stage 1 adapter, noise mixing, one dev check per epoch) + `src/p13_prepare.py` (Kaggle data folder) | P13 | built 2026-12-28 (D-055); Kaggle dry run after the 48 core speakers |
| ✅ Glossary spelling-fixer `src/glossary_fix.py` (D-056, R-031) | P14 | built 2026-12-28; fix/harm on e-Sevai dev after P6 |
| ✅ P12 baselines notebook `notebooks/p12_esevai_baselines.ipynb` (zero-shot + Stage 1 on our dev, with and without fixer) | P12 | built 2026-12-28; runs after the 48 speakers + freeze |
| ✅ Noisy copies of the test clips (20 / 10 / 5 dB): `src/p15_noisy_test.py` + `src/test_p15.py` (D-057) | P15 | built 2026-12-28; run once at P15, after the lock and the test-noise recording |
| ✅ P16 analysis scripts: `src/p16_dataset.py` (dataset description + per-clip info), `src/p16_results.py` (main table, planned comparisons, breakdowns, what Stage 2 fixed, noise), `src/p16_error_sheet.py` (blind sheet for ~150 hand-labelled errors + worked examples), test `src/test_p16.py` (D-058) | P16 | built 2026-12-28; `p16_dataset.py --preview` works on recordings so far (never reported) |
| ✅ Glossary prompt `src/glossary_prompt.py` + `transcribe.py --prompt-file` + `__prompt` runs in the P12/P13 notebooks + switch in the demo (D-059), test `src/test_glossary_prompt.py` | P14 | built 2026-12-28; real list after the freeze |
| ✅ Release package + model cards `src/p17_release.py` (consenting speakers only, privacy checks, D-060), test `src/test_p17.py` | P17 | built 2026-12-28; run after P15/P16 |
| ✅ Demo page `src/demo_app.py` + `src/demo_app.html` (speak / upload / our dev clip -> A, B, C side by side, civic words + codes marked, optional fixer, word errors when the sentence is known), test `src/test_demo_app.py` | P17 | built 2026-12-28; A and B work now, C appears after P13 |

### P12 Baselines on our data
**How (built 2026-12-28):** `notebooks/p12_esevai_baselines.ipynb` on Kaggle, same e-Sevai dataset as P13 (`src/p13_prepare.py`). Runs A, Medium, Turbo, IndicConformer (zero-shot) and B, Turbo+SPRING (Stage 1) on our dev with the frozen decoding, scores each, and scores each again after the glossary fixer (`__fix`, helped/hurt counts). Re-run continues where it stopped. Send `p12_results.zip`; WER_translit afterwards on the Mac.
- **What:** run on our **dev** set: Whisper-Small (A), Medium, Turbo and IndicConformer without training; then the Stage 1 models B and Turbo+LoRA.
- **Why:** gives the "before" numbers. The gap between B and C is the main result.
- **Output:** dev table with WER, CER, civic-word error, acronym, number/code and looping rates.

### P13 Stage 2 training
**How (built 2026-12-28, D-055):**
1. `.venv/bin/python src/p13_prepare.py --dryrun` now (recordings so far, model-B drafts as labels; pipeline test only), or after the P7 freeze `src/p13_prepare.py --noise <train noise folder>`. Upload the printed folder as a **private** Kaggle dataset (`kaggle datasets create -p …`).
2. Kaggle: `notebooks/p13_stage2.ipynb`, set `RUN`, `SEED`, `DRYRUN`, then `MODE` = `baseline` (P12 number of the starting model) → `speedtest` → `train` (re-run to resume) → `evaluate` (beam-5 on our dev + forgetting check on SPRING dev_heldout). Send `p13_results.zip`.
Learning rate about 2e-4 or lower, up to about 15 epochs, dev check every epoch, stop after 3 checks without gain. Noise is mixed into train clips only.

| Run | Starts from | Train data | Question |
|---|---|---|---|
| **C-small** (3 seeds if GPU allows) | B | all | main result: does our dataset help? |
| **C-turbo** | Turbo + SPRING | all | does the gain hold for a stronger model? |
| **D** | raw Whisper-Small | all | was SPRING training needed? |
| C-small 25 % and 50 % | B | part of the speakers | would more recordings still help? |
| C-small without noise mixing **(required, D-061)** | B | all | separates the data effect (B → C-nonoise) from the added-noise effect (C-nonoise → C) |

- **Forgetting check:** each chosen C model on SPRING `dev_heldout` against its Stage 1 parent.
- **If C forgets SPRING (proposed):** mix some SPRING clips into Stage 2, or average the weights of B and C. Pick on dev.
- **GPU guess:** 640 train clips are about 40 steps per epoch, so roughly 1 h per Small run and 2-4 h for Turbo. Confirm with a speed test.

### P14 Extras (pick on dev; drop first if time is short)
1. **Glossary spelling-fixer (do this one first):** replaces near-miss words with the closest glossary term, e.g. `PDF 501` -> `PDS-501`. No GPU. Report the fix rate **and** the harm rate.
2. **Glossary prompt:** give the model 10-15 likely words before it listens. Report false insertions.
3. The AI corrector and DoRA stay cut (one-month scope).

**Why the fixer matters (D-063):** 17 words are kept out of training on purpose (D-022). The default fixer knows only **seen** words (and train-card codes), so it fixes spelling slips of words the model heard in training, and the unseen words show what training alone gives. A second, clearly labelled run `--scope all` also knows the held-out glossary words: the gap between the two = what a glossary that lists new schemes could add (an upper bound, since our glossary was built knowing the held-out words).

### P15 Final test (once)
**Test package:** `.venv/bin/python src/p15_noisy_test.py --noise <TEST noise folder>` (after the lock) builds `data/private/p15_upload/`: all test clips, quiet clips clean and with test noise at 20 / 10 / 5 dB (one fixed noise stretch per clip, same at every level), and the real-noise clips; upload as a private Kaggle dataset only then (D-057).
| Test set | Systems |
|---|---|
| Our test, all clips | A, Medium, Turbo, IndicConformer, B, Turbo+SPRING, C-small, C-small-nonoise, C-turbo, D, best extra from P14 |
| Our quiet test clips + noise at 20 / 10 / 5 dB | A, B, C-small, C-turbo |
| SPRING `test_heldout` | B, Turbo+SPRING, C-small, C-turbo (A is done, R-007) |

Every run goes in `logs/test_access_log.md` first, and every number in `results/result_metrics.md` as REPORTABLE.

### P16 Analysis (no more training; details in `docs/analysis_plan.md`)
**Core**
1. Dataset description: hours, speakers, devices, English share, switch points, compared with SPRING.
2. Human floor: owner vs friend on the test clips.
3. Main table with speaker-resampling 95 % ranges and Holm correction.
4. Civic words, acronyms, codes and numbers; **seen vs unseen** words.
5. Noise: clean vs 20 / 10 / 5 dB, and the small real-noise set.
6. Switch points and Tamil endings after English words.
7. Data-size curve and forgetting check.
8. About 150 errors from A, B and C labelled by hand, plus 5-10 worked examples.
9. Speed, memory and model size.

**How (scripts, D-058):** after the P7 freeze run `src/p16_dataset.py` (item 1; writes `results/dataset_description.md`
and the per-clip info `data/private/p16/clip_info.tsv`). After scoring, `src/p16_results.py`: `table` (items 3, 4, 6 +
"all codes right"), `compare --pairs` (95 % ranges + Holm over the planned pairs), `breakdown` (speaker, device, gender,
room, clip length, English share, example copying), `fixed --before B --after C` (what Stage 2 fixed and broke), `noise`
(item 5). Human floor (item 2) = `src/score.py` with the friend's typed text as the "system". Item 8:
`src/p16_error_sheet.py make` -> label `data/private/p16/error_sheet.tsv` -> `tally`; `examples` drafts worked examples.

**Extra (proposed, all cheap)**
- **Did speakers copy the example sentence?** Word overlap of each transcript with its card's example, and WER for low vs high overlap (risk noted in D-042).
- **Per-speaker WER:** is one difficult voice driving the average?
- **By device:** phone, laptop, Bluetooth (descriptive; few speakers per group).
- **What did Stage 2 fix?** Count words wrong in B and right in C, and the reverse, by word type.
- **Task view:** share of clips where *every* code and number is right. This is closer to what an e-Sevai operator needs than WER.
- **Human rating study** (D-045, D-046), only if raters are available.

### P17 Wrap-up
- **Demo (built 2026-12-28, `.venv/bin/python src/demo_app.py` -> http://127.0.0.1:8770):** a small local page: speak -> transcript -> civic words and codes highlighted, with A, B and C side by side. Useful for the viva.
- Dataset package: only speakers who agreed to public release, no names, with a data card. Model card for C.
- Clean repository, one command per table and figure, final `CONTEXT.md`.
- Then the paper (not planned here).

### Time plan (proposed; works back from the SLT-Eval deadline 2027-01-22, if sir confirms it)

| Dates | Recording and typing | Models |
|---|---|---|
| Dec 26 - Jan 5 | test speakers first, then dev, then train; type transcripts daily | build P6, P7, P13 tools; dry run |
| Jan 6 - 9 | finish typing, friend's test copy, freeze (P7) | P12 on dev |
| Jan 10 - 13 | manual spot checks | P13 runs, P14 fixer |
| Jan 14 - 15 | | lock, final test (P15) |
| Jan 16 - 18 | label 150 errors | P16 analysis, P17 demo |

**Recordings on 2026-12-25, core slots:** test 0 of 8, dev 5 of 8, train 2 of 32 (SPK_031 started). 41 left.
**If time runs short:** all 8 test speakers and at least 18 train speakers (the 30-speaker minimum in `CONTEXT.md` section 7). Cut train first, never test.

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
| ~~SpecAugment (time/frequency masking)~~ **not used (D-063)** | training (P11, P13) | model B was trained without it; Stage 2 keeps the same recipe so B → C changes one thing. Added noise (D-050) is the only augmentation |
| Packing short clips into 30 s windows | training (P11), test it first | Whisper always pads to 30 s; packing wastes less GPU |
| Speed perturbation 0.9/1.1; background-noise mixing (D-050: now the only noise in training) | Stage 2; speed perturbation only if time | our data is small; makes it robust to fan/corridor noise |
| Not done: silence trimming, loudness normalization, denoising | | Whisper's log-mel features are normalized already; denoising can remove speech detail |
