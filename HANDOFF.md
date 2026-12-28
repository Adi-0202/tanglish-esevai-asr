# HANDOFF: how any AI model (Claude, Codex, …) continues this project

> **You are a new model joining a running project.** Read this file first, fully. It tells you what the project is,
> the rules you must follow, where everything lives, what is done, what is pending, and how to end your session.
> It is a map: the detailed truth lives in the files it points to. If this file and those files ever disagree,
> **the newest dated entry in `CONTEXT.md` / `docs/decision_log.md` / `results/result_metrics.md` wins**, and you fix this file.

Snapshot date of this handoff: **2026-12-28**. Owner works in T3 Code and switches between Claude and Codex models.

---

## 0. Your first 10 minutes (reading order)

| # | Read | Why |
|---|---|---|
| 1 | this file | the whole picture |
| 2 | `CONTEXT.md` section 11 "Next actions" + section 13 "Session log" (top 5 entries) | what happened last and what is next |
| 3 | `docs/decision_log.md` (D-001 … D-057) | every decision with its reason; never contradict one without writing a new D-entry |
| 4 | `ROADMAP.md` P12–P17 | the plan from finished dataset to end of project |
| 5 | `results/result_metrics.md` index (top table) | every number we have, R-000 … R-036 |
| 6 | only when the task needs it: `docs/transcription_guide.md` (writing rules), `docs/analysis_plan.md` (all paper analyses), `docs/data_collection_guide.md`, `docs/recorder_deploy.md` | details |

Then say to the owner, in 3–5 lines: where we are, what you propose to do next, and why. Wait for an OK on anything big.

---

## 1. The project in plain words

**Title (working):** Domain-adapted Tamil-English (Tanglish) speech recognition for Tamil Nadu e-Sevai services.

- **Problem:** people at Tamil Nadu e-Sevai (government service) centres speak Tanglish full of civic words
  (OTP, CAN, TNPDS, பட்டா, scheme names, service codes like REV-103, survey numbers like 371/7C). Normal speech
  recognizers fail on this (zero-shot Whisper-Small WER ≈ 101–112 %).
- **Method:** fine-tune pretrained **Whisper** with **LoRA** in two stages:
  - **Stage 1** on public **SPRING-INX Tamil** (≈ 208 h general Tanglish conversation, CC BY 4.0, IIT Madras) → model **B**. ✅ done.
  - **Stage 2** on **our own small e-Sevai Tanglish dataset** (recorded by us, 48–60 speakers × 20 clips) → model **C**. ⬜ not started (data still being recorded).
- **Main claim of the paper:** our dataset makes the model much better on e-Sevai speech (**B → C on our test set**)
  without hurting general Tamil (**B → C on SPRING test** = forgetting check). Plus: does it generalize to civic
  words never seen in training (17 frozen "unseen" words)?
- **Owner:** Aditya, a student, working mostly solo, finishing fast. Possible paper venue: SLT-Eval 2027 workshop
  (deadline 2027-01-22) — not yet confirmed with the guide ("sir").

### The main result table (the whole project exists to fill this)

| Model | SPRING test (held-out recordings) | Our e-Sevai test |
|---|---|---|
| A raw Whisper-Small | ✅ WER 101.32 (R-007) | ⬜ |
| B = A + Stage 1 (SPRING) | ⬜ (final test, end only) | ⬜ |
| Turbo + Stage 1 | ⬜ | ⬜ |
| C-small = B + Stage 2 | ⬜ forgetting check | ⬜ **main result** |
| C-turbo = Turbo+S1 + Stage 2 | ⬜ | ⬜ |
| D = A + Stage 2 only | | ⬜ (was Stage 1 needed?) |
| Medium, Turbo, IndicConformer zero-shot | partly (R-007, R-016) | ⬜ |

---

## 2. Rules you must follow (non-negotiable)

These come from `CLAUDE.md` (Claude reads it), `AGENTS.md` (Codex reads it) and the owner's stated preferences.

1. **Explain simply, before acting.** The owner is a student who wants to *learn while building*: before each step say
   in plain words *what* we do, *why*, and how it fits the pipeline. Explain new terms (LoRA, WER, packing…) the first time.
2. **Git:** never add any AI as author or co-author. **No `Co-Authored-By` lines, no "Generated with …" lines**, in commits
   or PRs. Prefer to let the owner run `git commit` / `git push` themselves (suggest the message).
3. **Never commit** `Datasets/`, audio, checkpoints, PDFs, `data/private/`, `data/spring/`, `Kaggle_results/` (see `.gitignore`).
4. **Never touch the test split for tuning.** Any run on a test split (SPRING `test_heldout`/`test_300`/`eval`, or our test
   speakers SPK_001–010) is logged first in `logs/test_access_log.md`. Final test runs happen **once, at the end** (P15).
   `src/check_speaker.py` refuses test speakers on purpose.
5. **Record every result** in `results/result_metrics.md`: new entry R-xxx (newest first) + one line in its index table:
   what was run, on which data, the numbers, what they mean in plain words, where raw files are, and a tag
   (REPORTABLE / DEV / CHECK / DATA). **Copy numbers from saved files only, never from memory.**
6. **Decisions** go in `docs/decision_log.md` (next free ID: **D-066**). Never delete an entry; a change is a new entry that refers to the old one.
7. **Frozen things — do not change:** writing rules v1.0 (`docs/transcription_guide.md`, D-021), glossary v1 + the 17
   unseen words (D-022), metric definitions and decoding (D-035: language `ta`, beam 5, max 225 tokens), cards of
   already-recorded speakers (D-028).
8. **Hardware:** owner's Mac = MacBook Air M5 → use `mps` for local Whisper inference. **Training runs on Kaggle GPUs**
   (T4); training code must be Kaggle notebooks/scripts that **checkpoint often and can resume** (HF private repo).
9. **Scope:** working plan = `project end to end plan/tn_e_sevai_tanglish_asr_solo_start_guide.md` (Steps 1–18), but
   `CONTEXT.md` / `ROADMAP.md` override it (1-month core scope; DoRA and LLM corrector are cut).
10. **Privacy:** speaker names/phones live only in `data/private/` (git-ignored). Never put them in code, commits, logs or external requests.
11. **Speaker-specific notes from the owner (don't re-raise):** SPK_031 (train) is **kept as is** — narrow phone-like
    sound is known; clip 3 is typed *as spoken* (sounds like "RGV 104", card says REV-104). SPK_022 likewise kept;
    redo only at the very end if time allows.

---

## 3. Where everything lives

### 3.1 In this repo (local root: `D drive/Sem-6 project/Speech processing/`)

| Path | What |
|---|---|
| `HANDOFF.md` | this file |
| `AGENTS.md` / `CLAUDE.md` | short rule files auto-read by Codex / Claude; both point here |
| `CONTEXT.md` | live status, phase checklist, next actions, open questions, session log (newest first) |
| `ROADMAP.md` | step-by-step guide for every phase P0–P17 (what / how / output / done-when) |
| `docs/decision_log.md` | D-001 … D-057 |
| `results/result_metrics.md` | every number, R-000 … R-036 |
| `results/all_runs_summary.md` | one table with every Stage 1 system × every metric (SPRING dev) |
| `results/scores/*.summary.json` | the saved score files the numbers are copied from |
| `logs/test_access_log.md` | every test-split run |
| `docs/transcription_guide.md` | the writing rules (frozen v1.0): Tamil script for Tamil, lowercase Latin for English, CAPS acronyms, one space at every Tamil/English boundary (`portal ல`), digits, no punctuation, `<unk>` |
| `docs/analysis_plan.md` | every analysis planned for the paper (Part A SPRING, Part B our data, Part C statistics) |
| `docs/data_collection_guide.md`, `docs/collector_guide.html` | how collectors run a session; how to say codes (D-048) |
| `docs/recorder_deploy.md` | how the recorder is deployed (Render) |
| `docs/rating_guide.md`, `docs/literature_check_novelty.md` | optional human rating study; novelty check |
| `data/glossary/glossary_v1.csv` | 241 civic words with official evidence; `role` column marks seen / test_unseen / dev_unseen |
| `data/cards/` | 600 situation cards (`cards.tsv`), who gets which (`assignment.csv`), per-speaker sheets, examples |
| `data/speaker_sheet.csv` | 60 speaker slots (IDs only). Core 48 = test SPK_001–008, dev SPK_011–018, train 32 slots; 12 stretch |
| `app/recorder/` | web recorder (FastAPI + HTML/JS, Docker) used by 4 collectors |
| `src/` | all code (see 3.3) |
| `notebooks/` | Kaggle notebooks: `p10_zero_shot_baselines`, `p10b_indicconformer`, `p11_stage1_training`, `p12_esevai_baselines`, `p13_stage2` |

**Git-ignored, local only:** `Datasets/` (SPRING tar.gz, 20 GB), `data/spring/` (FLAC + manifests), `data/private/`
(recordings, speaker names, transcripts, drafts, P7 report), `Kaggle_results/` (raw Kaggle output zips), `.venv/`.

### 3.2 Outside the repo

| Where | What |
|---|---|
| GitHub `Adi-0202/tanglish-esevai-asr` | this repo (Kaggle notebooks clone it) |
| Kaggle dataset `adityasuresh1010/spring-inx-tamil-flac` (private) | SPRING FLAC + manifests + loader for training |
| HF model `Adi-0202/tanglish-s1-train-full-single` (private) | **model B** adapter (Whisper-Small + LoRA, 208 h) |
| HF model `Adi-0202/tanglish-s1-train-full-single-turbo` / `…-medium-lr1e-4` / `…-fullft` | other Stage 1 models; `best/` folders hold the chosen checkpoints (see R-018/R-019) |
| HF dataset `Adi-0202/tanglish-esevai-audio` (private) | **all our recordings** (the recorder pushes here every 2 min) |
| Render web service (Docker, root `app/recorder`) | the live recorder; auto-deploys from GitHub `main`; sleeps when idle |
| Kaggle: 3 team accounts | GPU time; Kaggle secret `HF_TOKEN` needed in notebooks |

### 3.3 Code map (`src/`, one line each; run from repo root with `.venv/bin/python src/<file>.py`)

- **Text + metrics (P1, P9):** `text_norm.py` (normalize + rule check, used everywhere), `asr_metrics.py` + `score.py`
  (WER/CER strict+relaxed, civic, acronym, number/code, switch, ending, loop; D-061: WER_fair, number fair, civic core
  + civic core fair), `bootstrap.py` (speaker-resampling 95 % range + exact sign-flip p + Holm, D-061),
  `tanglish_tags.py`, `translit_match.py` + `score_translit.py` (WER_translit), `error_analysis.py`, `compare_transcripts.py`.
- **SPRING (P8):** `spring_prepare.py`, `spring_to_flac.py`, `spring_dataset.py` (read clip by offset), `spring_kaggle_package.py`,
  `spring_corpus_stats.py`, `make_subset.py`, `kaggle_upload_parts.py`, `kaggle_upload_progress.py`,
  `spring_overlap_check.py` (possible speaker overlap in the held-out sets, D-064, R-033), `cap_check.py` (references /
  outputs at the 225-token decoding cap, D-064, R-034).
- **Models:** `transcribe.py` (frozen decoding, any Whisper/adapter), `transcribe_indicconformer.py`, `train_stage1.py`
  (LoRA or full FT, `--model`, resume from HF, divergence guard), `export_merged.py`, `smoke_test_whisper.py`.
- **Our dataset:** `make_speaker_sheet.py`, `make_cards.py`, `make_examples.py`, `build_recorder.py`, `glossary_coverage.py`,
  `check_speaker.py` (listen-free check of one speaker's clips), `p6_prepare.py` (fetch recordings + model-B drafts),
  `p13_prepare.py` (Stage 2 data folder for Kaggle; `--dryrun` = draft labels),
  `transcribe_app.py` + `transcribe_app.html` (typing page, http://127.0.0.1:8765; "Blind dev check" for the friend,
  agreement = text from before "final" opened the clip, D-061/D-062), `blind_dev_check.py` (how much dev references lean
  toward B), `backup_transcripts.py` (local + private-HF backup of the typing files; runs by itself from the typing page),
  `p7_freeze.py` (leak checks + freeze; speaker status `dropped` / `partial`, device-mix and balance warnings, D-063).
- **Recorder (`app/recorder/`):** refuses to start if its tables cannot be restored, merges online rows before every
  upload (D-061); test `app/recorder/test_restore.py`.
- **P15:** `p15_noisy_test.py` (test package + noisy copies at 20/10/5 dB, D-057; mixing in `noise_mix.py`), test `test_p15.py`.
- **P16:** `p16_dataset.py` (dataset description; `--preview` on recordings so far), `p16_results.py` (table / compare / breakdown / fixed / noise from `results/scores/*.utts.tsv` -> `results/p16/`), `p16_error_sheet.py` (blind error sheet, tally, worked examples; D-058), test `test_p16.py`.
- **P14 prompt:** `glossary_prompt.py` (15 civic words from frozen train transcripts -> `data/glossary/prompt_v1.txt`; `--preview` from cards, D-059), used by `transcribe.py --prompt-file`; test `test_glossary_prompt.py`.
- **P17 release:** `p17_release.py` (`dataset` = public package of consenting speakers with privacy checks; `model-card` from saved scores; D-060), test `test_p17.py`.
- **P17:** `demo_app.py` + `demo_app.html` (local demo, http://127.0.0.1:8770; systems A, B, C by default, `--systems A B T` etc.; only dev clips offered), test `test_demo_app.py`.
- **P14 extras:** `glossary_fix.py` (glossary spelling-fixer, D-056; `--ref` gives helped/hurt), test `test_glossary_fix.py`.
- **Rating study (optional):** `rating_sheet.py`, `metric_agreement.py`.
- **Tests:** `test_p9.py`, `test_p6.py`, `test_p6_app.py`, `test_p6_blind.py`, `test_p7.py`, `test_p7_dropped.py`,
  `test_d061_metrics.py`, `test_backup_transcripts.py`, `app/recorder/test_restore.py` (+ the P14-P17 tests above) — run them
  after touching the related code.

---

## 4. Environment

- Local: `.venv` with **Python 3.12** (not the system Python). Install: `python3.12 -m venv .venv && .venv/bin/pip install -r requirements.txt`; exact versions in `requirements.lock.txt`.
- Mac inference: device `mps`. IndicConformer runs on CPU (fast enough).
- HF login is needed locally for `p6_prepare.py` (private dataset + adapter). If a 401 appears, the owner re-logs in.
- Kaggle: GPU T4, Internet on, attach the SPRING dataset, secret `HF_TOKEN`. Notebooks clone the GitHub repo, so **code must be pushed before a Kaggle run**.

---

## 5. What has been done, step by step (the story so far)

Phases: Lane A = our dataset, Lane B = models. ✅ done · 🔄 in progress · ⬜ not started.

| Phase | Status | What happened (details: ROADMAP + decision IDs + R-IDs) |
|---|---|---|
| P0 Setup | ✅ 12-01 | folders, `.venv`, Whisper-Small runs on SPRING clips on MPS |
| P1 Writing rules | ✅ 12-02 | guide v1.0 frozen; owner–friend agreement test WER 3.9 % (D-020, D-021) |
| P2 Glossary | ✅ 12-02 | 241 words verified on official TN portals; 12 test_unseen + 5 dev_unseen words frozen (D-017…D-022) |
| P3 Dataset design | ✅ 12-03 | 60 slots, minimum 48 core (32/8/8, M/F balanced) (D-027) |
| P4 Cards | ✅ in use | 600 cards, leak checks pass (D-028, D-029, D-039); example sentence per card (D-042). Owner's template review was never formally closed, but recording has started, so cards of recorded speakers are effectively frozen |
| P5 Recorder + collection | 🔄 | recorder on Render, 4 logins (D-032, D-033). Noise plan: train/dev all quiet; test clips 14–20 in real noise (D-050) |
| P6 Transcription | 🔄 tool ready | typing page + model-B drafts built (D-051, D-053). **No transcript typed yet.** 345 drafts made |
| P7 Freeze | 🔄 script ready | `p7_freeze.py` (D-052); last run: STOP 0, everything else TO DO |
| P8 SPRING prep | ✅ 12-03 | found official splits share recordings → own recording-disjoint dev_heldout (3.7 h) / test_heldout (5.5 h); cleaned 208 h train; FLAC on Kaggle (D-024…D-026) |
| P9 Scoring tools | ✅ 12-06 | metrics frozen before any test run (D-034, D-035, D-036) |
| P10 Zero-shot baselines | ✅ 12-07 | SPRING test: Small WER 101.32 / CER 73.04 (R-007 REPORTABLE) |
| P11 Stage 1 = model B | ✅ 12-08 | Small+LoRA on 208 h, 3 epochs: dev_heldout WER **111.92 → 35.79**, CER 86.74 → 15.56 (R-010, R-011) |
| Stage 1 extras | ✅ 12-14 | data curve 10/25/50/100/208 h = 51.1/47.9/41.8/38.9/35.8 (R-014); comparison on 208 h: **Turbo+LoRA 33.65** (only one clearly better than B), Medium+LoRA 34.35, Small full FT 35.63 = same as LoRA (R-018, R-019, D-043, D-044); IndicConformer zero-shot 60.61 (R-016); error analysis (R-015); WER_translit (R-017, D-047); rating-study tools (D-045, D-046) |
| Decision for Stage 2 | ✅ 12-14 | Stage 2 starts from **both B and Turbo+LoRA** → C-small and C-turbo (D-049) |
| Speaker checks | ✅ ongoing | every finished speaker checked with `check_speaker.py` before typing (R-021 … R-030, R-032) |

---

## 6. Where we are right now (2026-12-28)

**Recordings (core 48):** **17 of 48 done**, each with 20 clips, all checked usable.
- dev 7 / 8: SPK_012–018 done; **SPK_011 not recorded**.
- train 10 / 32: SPK_021, 022, 023, 024, 029, 030, 031, 032, 033, 034.
- **test 0 / 8: SPK_001–008 not recorded** ← most important gap (the test set sets the floor of the whole study).
- Known audio issue: collector *vivethasri*'s 3 speakers (014, 022, 031) have narrow, phone/Bluetooth-like sound (R-027). Before they record again: Bluetooth off, one test clip, check.

**Transcripts:** 0 typed. Model-B drafts exist for train/dev (`data/private/transcripts/drafts.jsonl`).

**Models:** Stage 1 is finished (B and Turbo+LoRA on HF). Stage 2 code built and tested on the Mac (2026-12-28, D-055): `src/p13_prepare.py`, `notebooks/p13_stage2.ipynb`, Stage 2 options in `src/train_stage1.py`. Kaggle dry run not done yet.

**Uncommitted work in git:** run `git status` (this file is not updated for every change).

---

## 7. What is pending, in order

### 7.1 Immediately (now → early January)

| # | Who | Task | How |
|---|---|---|---|
| 1 | owner | ✅ all work committed and pushed (last: `addc34b`, 2026-12-28: audit fixes D-061–D-065, re-score R-035) | — |
| 2 | owner + collectors | **record the 8 test speakers** (phones, clips 14–20 in real noise), then SPK_011, then train | recorder on Render |
| 3 | owner | record background noise files (separate files for train and test) for software noise mixing (D-050) | `docs/data_collection_guide.md` section 5 |
| 4 | model | after each new speaker: `p6_prepare.py` then `check_speaker.py SPK_xxx` → new R-entry (CHECK) | test speakers: do **not** run check_speaker (it refuses) |
| 5 | owner (+ friend for test) | type transcripts daily in the typing page; friend types test clips independently | `transcribe_app.py`; status `--status` |
| 6 | owner (+ model reads the zip) | ✅ P13 notebook built (D-055). **Owner rule: no Kaggle runs until the 48 core speakers are recorded.** Then: `src/p13_prepare.py --dryrun`, upload `data/private/p13_upload_dryrun` as a private Kaggle dataset, run `notebooks/p13_stage2.ipynb` with `DRYRUN = True`, `RUN = "C-small"`: baseline → speedtest → train → evaluate; check `p13_results.zip` | dry-run numbers use draft labels: never report them |
| 7 | model | ✅ glossary spelling-fixer built (D-056, R-031). ✅ P12 notebook and ✅ P15 noisy test copies (D-057) built. ✅ P16 analysis scripts built (D-058). ✅ Demo page built (P17; C shows once P13 has run). ✅ Glossary prompt (D-059) and ✅ release package + model cards (D-060) built. **All code is built**; what is left needs the data (record, type, freeze, run, label) or is the paper | ROADMAP "Still to build" |

### 7.2 After recording + typing (P7 → P17), with gates

```
record → P6 type → P7 freeze → P12 baselines on our dev → P13 Stage 2 (pick on dev) → P14 extras (pick on dev)
       → LOCK (write final systems in decision log) → P15 final test ONCE → P16 analysis → P17 demo + wrap-up
```

- **Gate 1 (before P13):** `p7_freeze.py` shows STOP 0 and TO DO 0, then `--freeze`.
- **Gate 2 (before P15):** final systems, settings and planned comparisons written as a D-entry. Nothing is tuned after that.
- **P12:** A, Medium, Turbo, IndicConformer zero-shot + B + Turbo+LoRA on **our dev** → "before" numbers.
- **P13 runs:** C-small (3 seeds if GPU allows), C-turbo, D (Whisper-Small + Stage 2 only), C-small with 25 % / 50 % of train speakers (data curve), optional no-noise ablation. Recipe guess: lr ≈ 2e-4, up to ~15 epochs, dev check each epoch, stop after 3 without gain. If C forgets SPRING: mix some SPRING clips in, or average B and C weights.
- **P14 extras:** (1) glossary spelling-fixer (report fix rate *and* harm rate), (2) glossary prompt (report false insertions). DoRA and LLM corrector are cut.
- **P15 final test:** our test (all systems), our quiet test clips + software noise at 20/10/5 dB (A, B, C-small, C-turbo), SPRING test_heldout (B, Turbo+S1, C-small, C-turbo). Log each in `logs/test_access_log.md`; record as REPORTABLE.
- **P16 analysis:** dataset description; human floor (owner vs friend on test); main table with 95 % ranges + Holm; civic words seen vs unseen; noise; switch points + Tamil endings; data curve + forgetting; ~150 hand-labelled errors; speed/memory. Cheap extras: example-copying check (D-042 risk), per-speaker WER, by device, what Stage 2 fixed, "all codes right" task view.
- **P17:** local demo page (speak → transcript with civic words highlighted, A/B/C side by side), dataset package (only speakers who consented to release), model card, clean repo, final `CONTEXT.md`. Then the paper (not planned here).

### 7.3 Proposed calendar (if SLT-Eval 2027-01-22 is the target)

| Dates | Data | Models |
|---|---|---|
| Dec 28 – Jan 5 | test speakers first, then SPK_011, then train; type daily | P13 notebook + dry run; fixer |
| Jan 6 – 9 | finish typing, friend's test copy, P7 freeze | P12 on dev |
| Jan 10 – 13 | spot checks | P13 runs, P14 fixer |
| Jan 14 – 15 | | lock, P15 final test |
| Jan 16 – 18 | label 150 errors | P16 analysis, P17 demo |

**If time runs short:** keep all 8 test speakers and at least 18 train speakers (30-speaker minimum). Cut train first, never test.

---

## 8. Expected outcome (what "finished" looks like)

1. **A new dataset:** ~48–60 speakers × 20 clips (≈ 2.7–3.3 h) of e-Sevai Tanglish, speaker-disjoint train/dev/test,
   double-typed test set with a human-agreement number, 17 held-out civic words, small real-noise test subset.
2. **Models:** B (SPRING-only) → C (SPRING + our data) for Whisper-Small and Turbo, plus D. Expected: big drop in
   WER and civic-word error on our test from B → C; little change on SPRING test; data curve showing whether more
   recordings would still help; honest numbers on unseen words (the glossary fixer and prompt know only seen
   words by design, D-059 / D-063, so unseen words show what training alone gives).
3. **Evaluation contributions:** Tanglish-specific metrics (civic word, acronym in Latin, code/number exact, switch-point
   and Tamil-ending error, WER_translit), significance tests, optional human rating study.
4. **Deliverables:** results table + analyses in `results/`, demo page, model + data cards, clean repo, then the paper.

Known limitations to state honestly: college-age speakers from collectors' circles; cards instead of real counters;
example sentences may cause semi-read speech (D-042); most noise results are simulated (D-050); one annotator for
train/dev.

---

## 9. Key numbers cheat sheet (all from `results/result_metrics.md`)

| What | Number | Source |
|---|---|---|
| SPRING clean train / dev_heldout / test_heldout | 208.1 h / 3.7 h / 5.5 h | R-000 |
| Glossary terms ever in SPRING train | 84 / 241 (35 %) — the domain gap | R-003 |
| Zero-shot Whisper-Small, SPRING test_heldout | WER 101.32, CER 73.04 | R-007 (REPORTABLE) |
| Model B, SPRING dev_heldout | WER 35.79, CER 15.56 (from 111.92 / 86.74) | R-011 (DEV) |
| Turbo+LoRA / Medium+LoRA / Small full FT, dev_heldout | 33.65 / 34.35 / 35.63 | R-019 (DEV) |
| IndicConformer RNNT zero-shot, dev_heldout | 60.61 (49.43 translit) | R-016, R-017 |
| Data curve 10→208 h | 51.07 → 35.79, ~3 WER per doubling | R-014 |

---

## 10. Pitfalls already found (don't rediscover them)

- SPRING official splits share recordings → always use our `dev_heldout` / `test_heldout`, not official dev/eval.
- Zero-shot Whisper loops (15–20 % of outputs); that's why `WER_no_loop` exists as a diagnostic only (D-036).
- Medium+LoRA diverges at lr 5e-4 → use 1e-4; the trainer has a divergence guard (D-044).
- Private HF storage can fill up (full fine-tune repo hit ~75 GB) → upload only `best/` + `last/`, delete old copies.
- Kaggle notebooks clone GitHub → unpushed code = old code on Kaggle.
- Pushing from the model's shell: the Mac's saved GitHub login (gh / keychain) is expired, so `git push` there fails with "could not read Username". Let the owner push from Terminal (or run `gh auth login`); never write a token into the repo, the remote URL or git config.
- Relaxed scoring once depended on Python set order (ஐடி = ID or IT); fixed by sorting (D-065). Any new map built from a set must iterate in sorted order, or scores change between runs.
- Render's disk is wiped on sleep → all recordings live in the HF dataset, never only on Render.
- A re-recorded clip needs its transcript typed again (transcript belongs to a take, D-051).
- Test clips: no model draft, no card hints; settle differences only as the `final` user (D-053).
- `அடங்கலைன்னா` in SPRING clip SHA1P_utt00012643 is a verb, not the unseen word அடங்கல் (reviewed exception, D-052).

---

## 11. How to end every session (checklist)

1. `CONTEXT.md`: update "Last updated", section 9 phase checklist, section 10 current status, section 11 next actions,
   section 12 open questions, and add a **Session log** entry at the top of section 13 (date, what was done, which R/D IDs).
2. `ROADMAP.md`: update status marks (✅ 🔄 ⬜) and the recordings line.
3. `docs/decision_log.md`: any new decision (next ID D-066).
4. `results/result_metrics.md`: any new number (next ID R-037), with the index line.
5. `logs/test_access_log.md`: any test-split run.
6. Update section 6 ("Where we are right now") and 7 of **this file** if the big picture changed.
7. Tell the owner what to commit (suggested message, no AI attribution) and what they must do next.

---

## 12. Open questions for the owner

- Is SLT-Eval 2027 (deadline 2027-01-22) the main target or a backup? (ask sir)
- Will the friend type all test clips independently (≈ 5–6 h)?
- Typing page stays on the Mac or goes online?
- SPK_032's device is entered as Android phone but was a Mac — owner to confirm and correct.
- Licence for the public dataset and adapters (only at P17 release): CC BY 4.0 or CC BY-NC 4.0? Ask sir.
- Parked, only if time: Stage 2 ablation with weighted loss on English / switch points / Tamil endings (D-037).
