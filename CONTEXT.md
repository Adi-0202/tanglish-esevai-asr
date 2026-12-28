# PROJECT CONTEXT: read this first in every session

> **Rule for every session (human or Claude):**
> 1. Read this file top to bottom before doing anything.
> 2. Work only on the "Next actions" list unless the owner says otherwise.
> 3. At the end of the session, update: **Current status**, **Phase checklist**, **Next actions**, **Open questions**, and add one entry to **Session log** (newest at the top). Also update the phase status marks in `ROADMAP.md` (the step-by-step guide anyone can follow).
> 4. Any decision (what, why, date) also goes into `docs/decision_log.md`.
> 5. Git: commits are made by the owner only. **Never add Claude/AI as author or co-author** (no `Co-Authored-By` lines).

Last updated: 2026-12-28 night (audit fixes + R-035 re-score committed and pushed, last code commit addc34b; 18 of 48 speakers recorded; next = recording)

> **New model?** Read `HANDOFF.md` first: the full guide to the project, rules, file map, progress and what is pending.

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
| Collectors | Aditya (owner/admin), Ashwin, Divya, Vivethasri: each has a recorder login and records speakers (D-032) |

## 3. Files and folders (local root: `D drive/Sem-6 project/Speech processing/`)

| Path | What |
|---|---|
| `CONTEXT.md` | this file: status, plan, next steps |
| `docs/decision_log.md` | every decision with date and reason |
| `results/result_metrics.md` | **every result and metric score**, with plain explanation (R-xxx entries, CLAUDE.md rule 9) |
| `docs/analysis_plan.md` | **every analysis for the paper** (SPRING: corpus stats, zero-shot, Stage 1, error analysis; our data: audio/transcript stats, human floor, comparisons, civic metrics, error analysis; statistics) |
| `project end to end plan/tn_e_sevai_tanglish_asr_solo_start_guide.md` | **main step-by-step guide (Steps 1 to 18)**. Our working plan |
| `project end to end plan/tn_e_sevai_tanglish_asr_master_blueprint.md.pdf` | long 14-week team blueprint (40 pages). Reference only; the solo guide replaces it |
| `speech processing ref and base paper/custom dataset/2*monolingual+mucs2021+custom everyday convo.pdf` | **BASE PAPER** (to be confirmed by owner): S. and B., "Parameter-efficient ASR for Tamil-English code-mixed speech using LoRA and QLoRA", EURASIP J. Audio, Speech, Music Proc. 2026:37 |
| `speech processing ref and base paper/Spring IGX/added custom dataset/healthcare.pdf` | Vaishnavi, Subramanian, Bharathi, Neural Computing & Applications 2026: SPRING-INX (200 h) + **only 200 custom medical recordings**. Closest precedent for our "public + small domain set" design |
| `speech processing ref and base paper/Spring IGX/pos asr iitm.pdf` | Mudi et al., IITM 2026: PoS-wise ASR error analysis on SPRING-INX; confirms SPRING-INX licence = **CC BY 4.0** |
| `speech processing ref and base paper/custom dataset/agriculture.pdf` | Dash et al. 2025, generative-AI multilingual ASR (related work only) |
| `speech processing ref and base paper/custom dataset/Educational Technology ... nlp.pdf` | Bharathi et al. 2026, multitask Tamil ASR/TTS (related work only) |
| `Datasets/SPRING_INX_Tamil_R1.tar.gz` | SPRING-INX Tamil original download, kept **compressed** (20 GB; checked complete 2026-12-14, all 1,003 files match). The extracted WAV folder was removed to save space; the FLAC copy in `data/spring/flac/` is what we use. Old P8 scripts (`spring_prepare.py`, `spring_to_flac.py`, `spring_kaggle_package.py`, `smoke_test_whisper.py`) need it extracted first: `tar -xzf SPRING_INX_Tamil_R1.tar.gz` inside `Datasets/`. **Never commit to git** |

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
6. All collectors (4 logins, D-032) record speakers in **every** split (train, dev, test) with the same recorder and cards, so recorder and gender are not mixed up.
7. Git: owner's own GitHub account; Claude is never a contributor.
8. **Audit fixes (2026-12-28, D-061 to D-063, fixed before any e-Sevai result):** recorder never overwrites its online tables; typing files backed up; format-fair WER and civic core (headline) next to strict scores; exact per-speaker sign-flip test with a fixed 3-test confirmatory family (B vs C-small, A vs B, D vs C-small; WER); blind dev check typed by the friend; agreement from text saved before "final" opened the clip; C-small-nonoise required; record more train speakers on phones; fixer knows only seen words; consent text now matches storage (v2); SpecAugment not used.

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
- Full list of analyses (both datasets, in order of work): `docs/analysis_plan.md`.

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
- [x] **P1 Writing rules** (Step 2): `docs/transcription_guide.md` with 20 solved examples; agreement test with friend; freeze
- [x] **P2 Glossary** (Step 3): 150 to 300 civic words with source + date; pick 12 `test_unseen` + 5 `dev_unseen`; freeze
- [x] **P3 Dataset design** (Step 4): 60 slots (48 core minimum) in `data/speaker_sheet.csv`; `docs/data_collection_guide.md` (D-027)
- [x] **P4 Cards** (Step 5): 600 cards, leak checks pass (`results/card_checks.md`, D-028/029); in use since recording started
- [~] **P5 Recorder + collection** (Step 6): recorder live on Render (D-032, D-033); **18 of 48 core speakers recorded and checked** (dev 7/8, train 11/32, test 0/8; SPK_045 added 2026-12-28, R-036); background noise files not recorded yet
- [~] **P6 Transcription** (Step 11): typing page + model-B drafts built (`src/transcribe_app.py`, `src/p6_prepare.py`); 345 drafts ready, **0 typed**; test typed by ear by owner and friend separately
- [~] **P7 Freeze data** (Step 12): script built (`src/p7_freeze.py`); runs after typing

**Lane B: models (runs in parallel with Lane A)**
- [x] **P8 SPRING-INX prep** (Step 7): cut clips from `segments`, 16 kHz mono; light cleaning; subset 10 h first; held-out test list; boundary check; ending list
- [x] **P9 Tools** (Step 10): `src/score.py` + `asr_metrics.py` (WER/CER strict+relaxed, civic, acronym, number, switch, ending, hallucination), `bootstrap.py`, `tanglish_tags.py`, `transcribe.py`; tests `src/test_p9.py` pass (D-034, D-035). A1 SPRING corpus stats done (`results/spring_corpus_stats.md`)
- [x] **P10 Zero-shot baselines** (Step 8): ✅ 2026-12-07. Dev R-005, **test R-007 (REPORTABLE)**: Small on test_heldout WER 101.32 / CER 73.04; test_300 Medium 94.96 / 61.34, Turbo 101.15 / 70.37 (only Medium's CER gain is significant)
- [x] **P11 Stage 1 training** (Step 9, done 2026-12-08): train_full, single clips, 3 epochs (D-040/041); model B dev_heldout WER **35.79** vs 111.92 zero-shot (R-010, R-011). Adapter in HF `Adi-0202/tanglish-s1-train-full-single`

**After collection**
All tools below are **built and tested**; none has run on real e-Sevai data yet (owner rule: no Kaggle until 48 core speakers).
- [ ] **P12 Baselines on our dev** (Step 13): `notebooks/p12_esevai_baselines.ipynb` built (+ fixer and prompt variants)
- [ ] **P13 Stage 2 + model D + data-size curve** (Step 14): `notebooks/p13_stage2.ipynb`, `src/p13_prepare.py` built (D-055)
- [ ] **P14 extras** (Steps 15, 16): spelling fixer `src/glossary_fix.py` (D-056, R-031) and glossary prompt `src/glossary_prompt.py` (D-059) built
- [ ] **P15 Final test, once**: noisy test copies `src/p15_noisy_test.py` built (D-057)
- [ ] **P16 Analysis**: `src/p16_dataset.py`, `src/p16_results.py`, `src/p16_error_sheet.py` built (D-058)
- [ ] **P17 Wrap-up**: demo `src/demo_app.py`, release + model cards `src/p17_release.py` (D-060) built; paper not planned here

## 10. Current status

**2026-12-28 (night): everything is committed and pushed** (`4805575` audit fixes D-061 to D-064 + R-033/R-034; `addc34b` re-score R-035 + scorer fixes D-065). Render redeploys the safer recorder with the v2 consent text from the push. All SPRING dev score files carry the new columns (WER_fair, fair number/code exact, civic core); old numbers unchanged except IndicConformer CTC relaxed (R-035). All 15 test suites pass. Corrected-consent message sent to the 24 earlier speakers. Nothing to rerun on Kaggle: model B and every Stage 1 result stand (the trainer fixes apply to Stage 2 runs only). **Only data work is left:** record, type, freeze, then Kaggle.

**2026-12-28 (end of day):** **All code for P6-P17 is built, tested and pushed** (last commit `69271ad`). What is left needs the data or is the paper. Stage 1 finished (B = Small+LoRA, dev_heldout WER 35.79; Turbo+LoRA 33.65). Recordings: 17 of 48 core speakers done and checked (dev 7/8: SPK_012-018; train 10/32: 021-024, 029-034; **test 0/8**). Transcripts typed: 0 (345 model-B drafts ready). No Kaggle runs until 48 core speakers (owner rule). Older status below is history.

**P0, P1, P2 done** (guide v1.0, glossary v1 + unseen words frozen, commit `9c81d49`). **P8 done: SPRING on Kaggle (`adityasuresh1010/spring-inx-tamil-flac`).** `ROADMAP.md` = step-by-step guide for the whole project.

- Size: **target 60 speakers, minimum 48** (D-027). Speaker sheet: 60 slots, first 48 = complete core 32/8/8. Cards: 600 (train 400, dev 100, test_main 70, test_unseen 30), all leak checks pass.
- **SPRING finding:** official splits are by utterance, not recording (all 985 recordings in train+dev, 804 in eval) → our own recording-disjoint held-out sets (D-025).
- P8 outputs (`data/spring/`, git-ignored): 985 FLAC files (11 GB, verified identical to WAV); manifests: train_pool 208.1 h, dev_heldout 3.7 h (dev_300 for quick checks), **test_heldout 5.5 h = main SPRING test**, eval_official 5.0 h, nested train_10h/25h/50h/100h/full. Stats: `results/spring_prep_stats.md`.
- Whisper tokens: median 87 per clip, 11.8 tokens/s (95th pct 18.1) → packing to 30 s must also cap at 440 tokens.
- Stage 1 plan: as much SPRING as possible, target all 208 h (D-024); speed test on 10 h first.

## 11. Next actions (in order)

**After the audit (2026-12-28, late), do these first:**
- ✅ Audit fixes and R-035 committed and pushed (2026-12-28). Owner: open the recorder once and check the consent text shows version 2 (Render redeploy).
- Owner: ask sir about ethics clearance (left for later). Done 2026-12-28: corrected-consent message sent to the 24 speakers who saw the old wording.
- Collectors: record the remaining **train** speakers on **phones** where possible (D-061: P7 warns if fewer than 1 in 3 train speakers used a phone).
- Friend (never saw the dev cards or drafts): after test typing, do the **Blind dev check** on the typing page (about 40 dev clips), then `src/blind_dev_check.py` -> CHECK entry.
- The typing page now backs itself up (local + private HF dataset) on start, every 30 min and on exit.

**Now (2026-12-28, end of day), in order — all code is built, only data work is left:**
1. Owner + collectors: record the **8 test speakers** first (phones; clips 14-20 in real noise), then SPK_011, then the remaining train speakers (22 more to reach 32).
2. Owner: record background noise files, separate sets for training and for test (D-050, `docs/data_collection_guide.md` section 5).
3. Model, after each new train/dev speaker: `src/p6_prepare.py` then `src/check_speaker.py SPK_xxx` -> CHECK entry in `results/result_metrics.md` (never for test speakers).
4. Owner types train/dev daily in the typing page (`src/transcribe_app.py`); owner and friend type test clips separately by ear.
5. At 48 speakers typed: `src/p7_freeze.py` (STOP 0, TO DO 0) -> `--freeze`; `src/glossary_prompt.py` (real prompt list); commit + push; then Kaggle: P13 dry run, P12, P13 real runs (ROADMAP order).

**Earlier (2026-12-28):** ✅ P13 built (`src/p13_prepare.py`, `notebooks/p13_stage2.ipynb`, Stage 2 options in `src/train_stage1.py`; D-055). **Owner decision (2026-12-28): no Kaggle runs (not even the dry run) until at least the 48 core speakers are recorded**; then upload the P13 data and run the notebook. Until then: only building and planning (no GPU). Recording priority unchanged: 8 test speakers first. Built since: glossary fixer (D-056), P12 notebook, P15 noisy test copies (D-057), P16 analysis scripts (D-058), demo page (P17).

**Earlier (2026-12-25):** full plan from finished dataset to project end = `ROADMAP.md` P12-P17 (paper excluded; dates and items marked "proposed" wait for the owner's OK). First: (a) owner records the 8 test speakers next, on phones; (b) ✅ P6 typing tool built (ROADMAP P6): owner types the finished speakers; ✅ P7 freeze script built (run it after every typing day); next to build: the P13 Stage 2 notebook. Older items below are history.

0. **Now (2026-12-14), before own data arrives:** Stage 2 from both B and Turbo (D-049). Model side: build the P13 Stage 2 notebook (start from a Stage 1 adapter, train on e-Sevai train, pick by e-Sevai dev, forgetting check on SPRING) and test it on pilot clips; build the recorder-export -> manifest + model-B draft tool for P6. Owner side: recordings, card review, recorder deploy.

1. ✅ SPRING uploaded (2026-12-03): private Kaggle dataset `adityasuresh1010/spring-inx-tamil-flac` (985 FLAC + 10 manifests + loader + README, status ready). Last P8 check: a Kaggle notebook reads one clip by offset (done inside the P11 notebook).
2. P4 finish: owner reviews `data/cards/review/TEMPLATES_REVIEW.md` (one entry per template) (fix templates in `card_spec.yaml`, re-run `src/make_cards.py`); friend tries 10 cards aloud; then cards frozen. Owner + friend read `docs/data_collection_guide.md` and start booking speakers (pilot first).
2b. P5: recorder v2 built and tested locally (phone + laptop view, fake-mic pipeline test). The HF Space was paused (free CPU quota), so the app runs on **Render** (D-033); storage stays the private HF dataset. **Owner: deploy it** with `docs/recorder_deploy.md` (commit + push `app/recorder`, Render web service: Docker, root `app/recorder`, Singapore, Free, 4 env vars incl. `RECORDER_USERS` and `SESSION_SECRET`), then a real mic check on each person's phone/laptop, then pilot (5 dev speakers). First Docker build happens on Render (no Docker on the Mac): if it fails, send the build log.
3. ✅ P9 tools + A1 SPRING stats (2026-12-06). **P10 notebook ready:** `notebooks/p10_zero_shot_baselines.ipynb` (clones the public GitHub repo; tested locally on 4 dev clips). Owner: commit + push, upload notebook to Kaggle (GPU, Internet on, add SPRING dataset), run with `RUN_TEST = False` (dev), send `p10_results.zip`. Then log test runs in `logs/test_access_log.md` and run with `RUN_TEST = True`. Record every number in `results/result_metrics.md` (CLAUDE.md rule 9).
   - **2026-12-06 dev run done** (R-005, D-036 WER_no_loop diagnostic). Test runs logged in `logs/test_access_log.md`. Next: owner commits + pushes, on Kaggle sets `RUN_DEV = False`, `RUN_TEST = True`, runs (≈1.5–2 h), puts zip in `Kaggle_results/` → record as REPORTABLE, then P11 (Stage 1 training notebook).
   - **2026-12-07 P10 test done** (R-007 REPORTABLE). **Next: P11 Stage 1 training notebook** (Whisper-Small + LoRA on SPRING train, Kaggle, checkpoint + resume; speed test on train_10h first per D-024).
4b. **SLT-Eval paper prep (no GPU, while runs finish):** ✅ error analysis (R-015). ✅ rating tools (D-045): `src/rating_sheet.py`, `src/metric_agreement.py`, `docs/rating_guide.md` (tested on fake ratings only). Rating itself after own recordings (~100 SPRING + ~100 e-Sevai dev clips, 2-3 raters); find the raters now. Next: ✅ IndicConformer zero-shot baseline (R-016, Mac CPU, 30 min). ✅ transliteration-aware WER (R-017, D-047). Next: ACL paper skeleton (only in gaps; core = recordings + Stage 2). Ask sir: is SLT-Eval the main target or a backup?
4a. **Now (D-043):** commit + push. Account 1: data curve, Small LoRA, `TRAIN_SET` 10h (`RUN_TAG="3ep"`), 25h, 50h, 100h: `MODE="train"` then `"evaluate"` each. Accounts 2-3: `MODE="speedtest"` for (medium, lora), (turbo, lora), (small, full), then train on train_full, then evaluate. Send each zip renamed.
4. ✅ **P11 done (R-011).** Was: on Kaggle set `MODE="train"`, `TRAIN_SET="train_full.tsv"`, `PACK=False`, `EPOCHS=3` (D-041, ~10.8 h; if PAUSED, re-run cell 4 to resume), send `p11_results.zip`; then `MODE="evaluate"` (beam-5 on dev_heldout) -> model B. Earlier: owner commits + pushes; on Kaggle: add secret `HF_TOKEN` (HF write token), attach SPRING datasets, GPU T4, Internet on; run notebook with `MODE = "speedtest"` (~15 min), send `p11_results.zip`. Then choose train size + packing, run `MODE = "train"` (re-run to resume), then `MODE = "evaluate"` (dev only).

## 12. Open questions for the owner
- **Ethics clearance (D-063):** does the college need an ethics / IRB approval for recording people? Owner left this for later; ask sir before the paper and note the answer there.
- ✅ **Consent wording (D-063):** the 24 speakers recorded before 2026-12-28 got a short message with the corrected wording and the offer to delete (2026-12-28). If anyone asks for deletion: remove their rows/clips from the private HF dataset and mark them `dropped` in `data/speaker_sheet.csv`.
- Licence for the public dataset and adapters (needed only at P17 release): e.g. CC BY 4.0 (anyone, with credit) or CC BY-NC 4.0 (no commercial use). Ask sir if the college has a rule.
- SLT-Eval 2027 (deadline 2027-01-22): main target or backup? (ask sir)
- **Parked (do last, only if time):** Stage 2 ablation with weighted loss on English / switch points / Tamil endings (D-037, `docs/literature_check_novelty.md`). Cite as extension of arXiv 2510.18724 + 2606.06985.

- Weekly Kaggle GPU quota (Settings page) and which GPU is offered (T4 x2 or P100).
- Friend agrees to type the test clips independently (200 clips ≈ 6 h at 60 speakers; 160 ≈ 5 h at 48)?
- Owner review of card templates: any Tamil that sounds unnatural? (`data/cards/review/*.md`)

## 12b. One-month schedule (minimum-to-recommended size, core scope): ORIGINAL PLAN, kept as history

The dates below have passed; the live plan is "Next actions" above and `ROADMAP.md`.

| Week | Lane A (dataset) | Lane B (models) |
|---|---|---|
| 1 (Dec 1-7) | P0 setup, P1 writing rules, P2 glossary, P3 speaker sheet, P4 cards, P5 recorder + pilot (5 dev speakers). **Hand recorder + cards to friend by Dec 7** | P8 cut SPRING subset, upload to Kaggle; P9 normalizer + scorer; model A on SPRING test |
| 2 (Dec 8-14) | Record test speakers (8) then dev; type test transcripts by hand as they arrive | P11 Stage 1 on Kaggle (10 h speed test, then decide 10/20 h) = model B |
| 3 (Dec 15-21) | Record train speakers; correct Whisper drafts for dev/train; friend re-types test | B on SPRING test; A and B on custom dev; Whisper-Medium/Turbo zero-shot |
| 4 (Dec 22-31) | P7 freeze + leak checks + stats | P13 Stage 2 = model C, model D, data-size curve, final test once, table + paper draft |

Scope cuts for 1 month: no DoRA, 1 seed (3 seeds only for model C if time), no LLM corrector; Path 1 only as a cheap inference-time glossary prompt if time is left.

## 13. Session log (newest first)

- **2026-12-28 (late night, SPK_045 checked, R-036):** 20/20 usable, all must-say values right, nothing to redo; first speaker on consent v2. Speaker read the example sentences almost word for word (mean similarity 0.76): collectors should tell speakers to rephrase. Closest voice SPK_018 (2.48) but different collector, district and device. Example sentences written for SPK_025 (`data/cards/examples/SPK_025_examples.md`). 18 of 48 done; still no test speaker.

- **2026-12-28 (night, wrap-up):** committed `addc34b` and pushed both commits (the saved GitHub login on the Mac is expired; the owner pushed `4805575`, the model pushed `addc34b` with a token the owner gave once, not stored). CONTEXT / HANDOFF updated so Claude or Codex can continue: next = recording (test speakers first).
- **2026-12-28 (night, re-score R-035 / D-065):** owner sent a corrected-consent message to the 24 earlier speakers (ethics question left for later). Re-scored all 11 SPRING dev outputs on the Mac with the new metrics (no model run, test not touched): every old number identical except IndicConformer CTC relaxed (a run-to-run wobble from set order, ஐடி = ID/IT; fixed, D-065); fair view now splits `forty-five` before digits (D-065). R-019 comparisons redone with the exact p: only Turbo beats B (p 0.0004, Holm 0.0021) under WER and WER_fair. Tests: all suites pass.

- **2026-12-28 (independent audit + fixes, D-061 to D-064):** owner asked for a read-only subagent with no project background to list the project's mistakes; it found 17 confirmed + 9 suspected issues. Fixed in 4 groups, each re-checked by a fresh read-only reviewer: (1) recorder can no longer overwrite its online tables (restore-or-refuse, merge before every upload, deletes pushed at once; `app/recorder/test_restore.py`) and transcripts are backed up (`src/backup_transcripts.py`); (2) format-fair WER / number / civic-core scores, civic core as the headline, exact sign-flip test with a fixed 3-test family, seed mean, blind dev check (friend only, no card hints), agreement from text saved before "final" opened the clip, C-small-nonoise required, device-mix warning; (3) consent wording v2 + `consent_version`, freeze with `dropped` / `partial` speakers, SpecAugment docs corrected, grad-accumulation leftover dropped (+ guard), training noise seeded, fixer knows only seen words (`--scope all` = labelled upper bound), requirements + lock; (4) SPRING speaker-overlap check (R-033: no clear sign; "recording-disjoint, not proven speaker-disjoint"), decoding-cap check (R-034), written limitations. Nothing committed yet.

- **2026-12-28 (SPK_034 checked, R-032):** 20/20 usable, nothing to redo. `src/check_speaker.py --voices` added (does one person appear under two numbers?): none found in 17 speakers. 17 of 48 done; still no test speaker. Not committed. Example sentences written for SPK_035, SPK_036 and SPK_045 (`data/cards/examples/`).

- **2026-12-28 (wrap-up of the build day):** everything built today is committed and pushed: P13 notebook (6d16806), glossary fixer (83acde8), P12 notebook (82313b6), P15 noisy test copies (9d61939), P16 analysis scripts (862f918), demo page (85b2ab7), glossary prompt + release package (69271ad). Phase checklist and next actions rewritten: **no code is left to build before the data**; next is recording (test speakers first), noise files, typing, freeze, then Kaggle. No new results.

- **2026-12-28 (last code pieces, D-059, D-060):** glossary prompt: `src/glossary_prompt.py` (15 seen civic words most said in frozen train transcripts; `--preview` from train cards), `src/transcribe.py --prompt-file` (off by default, earlier results unchanged; checked on Mac: works, prompt not copied into output), `__prompt` runs in the P12 and P13 notebooks, switch in the demo; `src/test_glossary_prompt.py` ALL OK. Release: `src/p17_release.py` `dataset` (consenting speakers only, public fields only, frozen-hash check, long-number check against the card, licence required) and `model-card` (numbers from saved summaries); `src/test_p17.py` ALL OK on made-up data. **All code is built; everything left needs the recorded data, or is the paper.** Open question added: licence.

- **2026-12-28 (demo page, P17):** `src/demo_app.py` + `src/demo_app.html`, local only (http://127.0.0.1:8770). Speak (max 30 s), upload a file, or pick one of our dev clips (never test or train); A, B, C transcribe one after another with the frozen decoding; text in our writing style, civic words (seen / never in training), codes and numbers coloured; glossary fixer as a switch; with a known sentence: word errors, civic words right, codes right. C (and C-turbo, D) show "not trained yet" until their adapters are on HF. Tried on a dev clip (A, B ran on mps; C message shown) and on raw audio; `src/test_demo_app.py` ALL OK. No result recorded (demo check only).

- **2026-12-28 (P16 analysis scripts, D-058):** `src/p16_dataset.py` (dataset description: size, speakers, audio, language vs SPRING, civic words, card use + example copying; writes per-clip info), `src/p16_results.py` (`table` with civic seen/unseen, codes, acronyms, switch points, endings, loops + "all codes right" task view; `compare` = paired speaker bootstrap + Holm; `breakdown`; `fixed` = what Stage 2 fixed / broke by word type; `noise`), `src/p16_error_sheet.py` (blind sheet of ~150 error pieces from A/B/C, `tally`, worked examples). `src/test_p16.py` on made-up score files: ALL OK. Checked on SPRING dev score files: table numbers equal the saved summaries (B WER 35.79, English accuracy 81.87, ending error 32.93); outputs went to a temp folder, nothing reported. `p16_dataset.py --preview` on the 16 recorded speakers works (draft labels, never reported). Nothing big left to build before the data.

- **2026-12-28 (noisy test copies, D-057):** `src/p15_noisy_test.py` builds the private P15 test package (all test clips; quiet clips clean + test noise at 20/10/5 dB; real-noise clips) with one fixed noise stretch per clip; mixing moved to `src/noise_mix.py` (shared with training). `src/test_p15.py` on made-up audio: SNR of saved files exact, repeatable, same stretch at every level, no clipping, refuses train noise / changed or unfrozen test / existing output. Trainer re-checked with noise. No real test data read. Next to build: P16 analysis scripts.

- **2026-12-28 (P12 notebook):** `notebooks/p12_esevai_baselines.ipynb`: A, Medium, Turbo, IndicConformer RNNT (zero-shot) + B, Turbo+SPRING (Stage 1; optional IndicConformer CTC, Medium+SPRING) on our dev, frozen decoding, scored per speaker, plus the same outputs after the glossary fixer with helped/hurt counts; one failing system does not stop the rest; re-run skips finished ones. Simulated on the Mac (3 dry-run dev clips; A, B, IndicConformer): all steps and the zip work. No result recorded (pipeline check). Next to build: noisy test copies script, P16 analysis scripts.

- **2026-12-28 (glossary fixer, D-056, R-031):** `src/glossary_fix.py` + `src/test_glossary_fix.py` (P14). Fixes near-miss codes (`PDF 502` -> PDS-502) and civic words (`EW certificate` -> EWS certificate), never adds missing words. SPRING dev_heldout, 6 systems: 0 changes (no invented civic words); drafts: 79 proposed changes. Two rules tightened from dev evidence (`tension`->`pension`, `fee 120`->`REV-120`). Real fix/harm rate waits for typed e-Sevai dev. Next to build (no GPU): P12 zero-shot notebook (Medium, Turbo, IndicConformer on our dev), noisy test copies script, P16 analysis scripts.

- **2026-12-28 (P13 built, D-055):** Stage 2 options added to `src/train_stage1.py` (`--init-adapter` from a Stage 1 LoRA, `--noise-dir` mixing on train clips only, `--eval-every 0` = one dev check per epoch); `src/p13_prepare.py` packs train + dev (never test) for Kaggle with nested 25/50 % speaker subsets; `--dryrun` uses model-B drafts as labels (320 clips, 16 speakers, 60 MB in `data/private/p13_upload_dryrun/`). `notebooks/p13_stage2.ipynb`: runs C-small / C-turbo / D / C-small-50 / -25 / -nonoise; modes baseline / speedtest / train / evaluate (+ SPRING forgetting check). Tested on the Mac: B and Turbo adapters load from HF, noise hits the asked SNR exactly, D path and the old Stage 1 path work, resume guard blocks mixing runs, a simulated Kaggle session ran train -> evaluate -> zip and baseline. No result recorded: only pipeline checks on 3-6 clips with draft labels.

- **2026-12-28 (handoff for Claude + Codex, D-054):** owner now works in T3 Code and switches models. New `HANDOFF.md` (full guide: project, rules, file map, external storage, progress step by step, current state, pending work with gates, expected outcome, pitfalls, end-of-session checklist) and `AGENTS.md` (Codex's copy of the CLAUDE.md rules). Claude memory notes (explain each step, record results, SPK_031 keep) copied into HANDOFF.md so Codex sees them. Fixed stale header/status here and the HF-Space wording in ROADMAP P5. No new results.

- **2026-12-27 (SPK_033 checked, R-030):** 20/20 usable, nothing to redo. Rough voice comparison: no two speaker numbers sound like the same person. New `src/check_speaker.py` (run after `src/p6_prepare.py`; `--pieces` for doubtful clips; refuses test speakers). 16 speakers have 20 clips (7 dev, 9 train); no test speaker yet.
- **2026-12-27 (SPK_016, 021, 024, 031 checked, R-029):** 80/80 usable; SPK_016 clip 20 and SPK_021 clip 8 were redone the same evening and are right now. Listen: SPK_024 clips 5 (EMP-503) and 6 (TN-67535-12569), SPK_031 clip 3 (REV-104). **SPK_031 note (owner, 2026-12-27): keep all 20 clips as they are, no redo needed; phone-like sound is known; type clip 3 as spoken.** 15 speakers have 20 clips (dev 012-018; train 021-024, 029-032), all checked; no test speaker yet.
- **2026-12-27 (SPK_023 checked, R-028):** 20/20 usable after clips 13, 14 and 17 were redone; nothing left to do. Example sentences for SPK_023 in `data/cards/examples/SPK_023_examples.md`. SPK_022/031: keep for now, redo at the end only if time allows.
- **2026-12-25 (roadmap):** ROADMAP.md P12-P17 written: gates, runs, extras, final test list, analyses, time plan. 
- **2026-12-25 (P6 tool):** `src/p6_prepare.py` (fetch + model-B drafts), `src/transcribe_app.py` + `.html` (typing page), tests `src/test_p6.py`, `src/test_p6_app.py` (D-051). No real transcripts typed yet.
- **2026-12-26 (SPK_015 checked, R-025):** 20/20 usable, nothing to redo. SPK_032 checked (R-026): 20/20 usable, no held-out word heard. SPK_022 checked (R-027): words fine, but telephone-like narrow sound, as in all 3 of vivethasri's speakers (014, 022, 031). Before that collector records more: fix the mic, one test clip, check. Redoing 022/031 is preferred if easy; otherwise keep them. SPK_032's device is entered as Android phone but it was a Mac (owner to confirm and correct). SPK_031 not redone yet (Bluetooth-type sound on all 20). Some card stories do not fit their service (e.g. DV05-09): offered the owner a check of unrecorded cards.
- **2026-12-25 (glossary coverage, R-024):** all 241 words are on the cards; 185 on the 160 clips recorded so far (SPK_031 now has 20 clips). `src/glossary_coverage.py` re-counts at any time.
- **2026-12-25 (P7 script + new typing page):** `src/p7_freeze.py`, `src/test_p7.py` (D-052); typing page restyled like the recorder, `final` mode for test differences (D-053). First check run: STOP 0, 49 TO DO lines (nothing typed yet). Open: keep the typing page on the Mac or put it online (owner decides).

- **2026-12-25 (recordings check):** 7 speakers complete (dev 012, 013, 014, 017, 018; train 029, 030), 140 clips. New five checked (R-023): all usable. To redo: SPK_018 clip 17 (103/9B heard, card 313/9B) and still SPK_012 clip 8. SPK_014 and the first 3 clips of SPK_031 have Bluetooth-type sound: disconnect Bluetooth and restart 031. SPK_011 and SPK_021 are registered without clips. No test speaker recorded yet.

- **2026-12-19 (pilot check):** SPK_012 (dev) checked (R-021): audio good on 20/20, cards right; clip 8 probably says 53/67 instead of 53/6A (owner listens, re-records). Examples used as a base in about 9 clips: open them only when stuck. SPK_013 (dev, R-022): all 20 usable, must-say 10/10, but the laptop removes background sound, so clips 14-20 (labelled noisy) are not really noisy. Open: make test speakers record on a phone.

- **2026-12-15 (noise plan, D-050):** Train/dev speakers record all 20 clips quiet; only test speakers do clips 14-20 with real noise in the same building (56 core clips). Other noise is added by software (train in Stage 2; test at 20/10/5 dB). Card lists, recorder, collection guide, analysis plan updated; cards and order unchanged. Owner: push + redeploy recorder, record background noise (guide section 5), separate files for train and test. P13 must include noise mixing.

- **2026-12-14 (all-runs table):** `results/all_runs_summary.md` = every system and metric in one table; translit + lenient WER added for the three new models (R-020). Stage 1 GPU work complete except optional zero-shot Medium/Turbo on dev_heldout and the final test runs (end only).

- **2026-12-14 (comparison evaluated):** Official dev_heldout (beam-5) numbers (R-019): Turbo+LoRA **33.65** WER / 13.97 CER, Medium+LoRA 34.35, Small full fine-tune 35.63, B 35.79. Only Turbo beats B for sure (−2.14 [−2.81, −1.42], Holm p < 0.001); full fine-tune = LoRA on Small. Full fine-tune HF repo cleaned (69.6 GB old copies deleted); Medium/Turbo best adapters uploaded to HF from Kaggle outputs. Open: which Stage 1 model starts Stage 2 (B or Turbo).

- **2026-12-14 (comparison runs trained):** Small full fine-tune, Medium+LoRA (lr 1e-4) and Turbo+LoRA all DONE (R-018). Best greedy dev_300 WER: Medium 33.28, Turbo 33.52, Small full 35.07 vs B 37.86. Private HF storage full (~75 GB from the full fine-tune repo), so Medium/Turbo session-2 checkpoints (incl. best) were not uploaded. Notebook evaluate cell now also takes the best checkpoint from an attached Kaggle notebook output. Next: find the best checkpoints, run `MODE="evaluate"` for all three (dev_heldout, beam-5).

- **2026-12-14 (saying codes):** Pronunciation table for codes, acronyms and survey numbers (TANGEDCO, REV-103, 371/7C with "by"/"slash"/"bar") added to `docs/data_collection_guide.md`; R7 in `docs/transcription_guide.md` now says a spoken separator becomes `/` or `-`, never a word (D-048). Speakers are not coached.

- **2026-12-12 (WER_translit):** transliteration-aware WER built (D-047, R-017): English written in Tamil letters counts as right if it sounds the same. IndicConformer 60.61 -> 49.43 (11.2 points only script), model B 35.79 -> 35.46 (B still clearly best). Matcher 42/43 on fresh word pairs; added to the rating-study metrics. Does not change the writing rule or headline WER.

- **2026-12-12 (IndicConformer):** IndicConformer-600M zero-shot on SPRING dev, run on the Mac CPU (RTF 0.07, no Kaggle needed): WER 60.61 (RNNT) / 62.25 (CTC), vs Whisper-Small zero-shot 111.92 and model B 35.79 (R-016). English words 0 % right: all written in Tamil letters, which WER and our relaxed WER both count as wrong -> need a transliteration-aware metric. Kaggle notebook `notebooks/p10b_indicconformer.ipynb` kept for test runs. Mac HF token was invalid; owner logged in again.

- **2026-12-12 (rating tools):** Human rating study tools built and fixed in advance (D-045): sheet builder (100 SPRING dev clips x 5 models incl. IndicConformer (D-046) -> ~471 items, ~2.5 h per rater; optional, only if time permits), scorer (rater agreement, metric-vs-human correlation with bootstrap and test vs WER, pair accuracy, system table), rater guide. Tested with fake ratings only (no real result yet). Next: metrics in place; build the real sheet once e-Sevai dev clips exist; IndicConformer baseline; paper skeleton.

- **2026-12-12 (SLT-Eval + error analysis):** Target venue option: SLT-Eval 2027 workshop (COLING 2027, deadline 2027-01-22, ACL format, anonymous, 8 or 4 pages; theme "beyond proxy metrics"). Fits if framed as an evaluation paper + small human rating study (SPRING + e-Sevai clips, after own recordings). Error analysis done (R-015, `src/error_analysis.py`): for model B 32 % of word errors are close spellings, 3 % spacing; WER 35.79 -> 23.16 if forgiven; spelling share grows 7 % -> 32 % with more training; SPRING refs write 1,887 word pairs both split and joined. Small full fine-tune running on account 1 (~12-17 GPU h, 2 sessions).

- **2026-12-09 (data curve):** Small LoRA on 10/25/50/100 h done on account 1 (R-014): dev_heldout WER 51.07 / 47.89 / 41.78 / 38.87, 208 h 35.79; steady ~3 WER per doubling, not saturated. Account 1 is free -> next: Small full fine-tune (D-043).

- **2026-12-09 (comparison session 1):** Medium+LoRA lr 5e-4 diverged at step ~1,125 (R-013) -> restart with lr 1e-4, `RUN_TAG="lr1e-4"`, plus divergence guard in the trainer (D-044). Turbo+LoRA healthy (43.49 at step 4,494), continue its sessions.

- **2026-12-08 (comparison setup):** D-043 study planned (models/methods on 208 h + Small data-size curve). `train_stage1.py` got `--model` / `--method lora|full`, a guard against resuming a different model/method, and `export_merged.py` handles any base or a full fine-tune. Notebook cell 2: `MODEL`, `METHOD`, `RUN_TAG`; OOM fallback in train. Mac tests passed for Small full fine-tune (train, resume, export), Small LoRA unchanged, guard works; Medium/Turbo not tested locally (download too slow) -> Kaggle speed test is their first test.

- **2026-12-08 (P11 evaluate):** model B on dev_heldout, beam-5 (R-011): WER 111.92 -> **35.79**, CER 86.74 -> 15.56 (p < 0.0001); English words 0.5 -> 82 % right, loops 16 -> 0.6 %. P11 done. Next: P13 Stage 2 (own e-Sevai recordings) once enough clips are recorded.

- **2026-12-08 (P11 full train):** train_full, single, 3 epochs, 10.5 h, DONE (R-010): greedy dev_300 WER 49.84 -> **37.86**, flat over the last two checks (no more training needed). Next: `MODE="evaluate"` -> model B on dev_heldout (beam-5).

- **2026-12-07 (card examples):** every card now has an example sentence in the recorder ("Need an idea?", hidden while recording; D-042, leakage risk noted). `src/make_examples.py` + `data/cards/examples.yaml` -> `data/cards/examples.tsv`; recorder tested locally (desktop + mobile). Needs commit + push for Render.

- **2026-12-07 (P11 safety check):** 10 h runs, 5 epochs, packed vs single (R-009 DEV): dev_300 greedy WER ~110 -> **50.20 single** / 52.04 packed, both peak at ~3.7 epochs. Decision D-040: full run on train_full, single clips; epochs 3 (D-041). Zips moved from `results/` to `Kaggle_results/` (not in git).

- **2026-12-07 (card word fit):** owner recording SPK_011 found card words that don't fit the situation. `make_cards.py` now re-picks only the extra words (`refit`, `word_fit` rules + per-template `fit_words`, D-039); card IDs, situations, numbers and assignment unchanged, all checks pass; recorder data rebuilt (needs commit + push so Render redeploys). Example sentences for SPK_011: `data/cards/examples/SPK_011_examples.md`. Safety-check training (10 h packed vs single) running on Kaggle.

- **2026-12-07 (P11 build):** literature check on weighted-loss novelty (`docs/literature_check_novelty.md`, D-037: plain LoRA, idea parked). Stage 1 trainer with packing, HF-checkpoint resume, time limit, speed test (D-038); notebook `p11_stage1_training.ipynb`. Mac tests passed.

- **2026-12-07 (P10 test):** Kaggle test run (commit 177296a) unzipped to `Kaggle_results/p10_test/`, re-scored locally (identical WER), test_300 IDs match. R-007 recorded with bootstrap + Holm. P10 complete.

- **2026-12-06 (P10 dev):** Kaggle dev run (1.5 h, T4) unzipped to `Kaggle_results/p10_v1/` (git-ignored), re-scored locally (identical WER). R-005 recorded. Added `WER_no_loop` diagnostic (D-036), `RUN_DEV` flag in the notebook, test-run lines in the test access log.

### Session 8: 2026-12-06 (Claude Code)
- Recorder deployed path: HF Space paused (free CPU quota) → moved to Render (D-033); code pushed (`c5a3f60`). Recordings page + delete added before that.
- `docs/analysis_plan.md`: every analysis for both datasets (corpus stats, baselines, comparisons, civic metrics, error analysis, statistics, scope).
- P9 done: normalizer fixes (zero-width chars, Tamil digits), `asr_metrics.py`, `score.py`, `bootstrap.py`, `tanglish_tags.py`, `transcribe.py`, tests pass; metric definitions frozen (D-035), ENDINGS list (D-034).
- A1 SPRING stats (train_pool): 14.6 % English words, 56 % of utterances contain English, CMI 12.0 (22.9 on mixed), 2.7 switches/utt; numbers almost never written as digits. **Domain gap: only 84 of 241 glossary terms (35 %) and 10 of 35 acronyms ever occur in 208 h; no unseen term occurs.**
- `results/result_metrics.md` created (R-000…R-004); rule 9 in CLAUDE.md: every result recorded there. P10 Kaggle notebook built and tested locally.
- Dev peek (40 dev_300 clips, Mac, not a reported number): zero-shot Whisper-Small WER ~109 %, writes formal written Tamil (இருக்கிறது for இருக்கு), 0 English words right.

### Session 7: 2026-12-05 (Claude Code)
- Owner rejected the Gradio recorder UI. Rebuilt `app/recorder/` as FastAPI + custom HTML/CSS/JS (`static/`), Docker Space (`Dockerfile`, README `sdk: docker`) (D-032).
- Features: 4 logins (aditya admin, ashwin, divya, vivethasri); dashboard of 60 slots in record order with progress, filters, sections (pilot/test/dev/train/stretch); details form (name, phone, college, district, age, device, rooms, notes, gender confirm, consent); mic check + practice (not saved); recorder with level meter, timer, playback, check & save, save-anyway, clip strip; owner exports speakers CSV, clips CSV, audio zip.
- Added 🎵 Recordings page: every speaker + clips with players; delete clip (collector/owner), delete speaker (owner only, type ID to confirm); deletes also remove files from the private dataset; `meta/deletions.jsonl` log.
- Tested: server API in Python (logins, permissions, validation, audio check, WAV 16 kHz, exports, play/delete) and the full flow in the browser at phone and laptop size with a generated-tone mic. Not tested: a real microphone, the Docker build, HF sync (needs the owner's Space).

### Session 6: 2026-12-03 (Claude Code)
- SPRING uploaded to Kaggle (`adityasuresh1010/spring-inx-tamil-flac`, 997 files verified). Fallback 6-part resumable upload + live progress script added. P8 done.
- Re-checked all six SPRING Kaldi files: consistent; utt2spk has no speaker info (each utterance = own speaker).
- P3: owner targets 60 speakers, minimum 48 (D-027). `src/make_speaker_sheet.py` → `data/speaker_sheet.csv` (60 slots) + `data/private/speakers.csv`. `docs/data_collection_guide.md`.
- P4: `data/cards/card_spec.yaml` (38 train / 10 dev / 14 test templates + 30 hand-written test_unseen cards), `src/make_cards.py` → 600 cards, assignment of 20 cards per speaker, per-speaker sheets, review files, checks (D-028).
- Cards checked by two agents (template realism; facts on official TN sites) and fixed: topic tags, current codes only, word groups split, 8 unseen cards corrected (D-029). Owner's point accepted: speakers rephrase, so review only checks 'words fit / situation possible'.

- P5: web recorder `app/recorder/` (Gradio 6; login per collector, consent gate, practice + mic test, 20 cards, audio check → 16 kHz mono WAV, resume, re-record); storage local + private HF dataset via CommitScheduler; tested in Python (save/resume/reject) and in the browser at phone and laptop size. Deploy guide `docs/recorder_deploy.md` (D-031). Fixed: Tamil-script topic உழவர் பாதுகாப்பு திட்டம்; glossary `பட்டா transfer` / `பட்டா appeal` (D-030).

### Session 5: 2026-12-02 (Claude Code)
- Decided 48 speakers (D-023). Wrote `ROADMAP.md`.
- P8: found SPRING splits share recordings; built recording-disjoint held-out dev/test, cleaning filters, nested subsets (`src/spring_prepare.py`), FLAC packaging (`src/spring_to_flac.py`, verified), loader (`src/spring_dataset.py`), Kaggle packager. D-024 to D-026.

### Session 4b: 2026-12-02 (Claude Code)
- EMIS full form confirmed (emis.tnschools.gov.in). Owner approved: unseen words + glossary v1 frozen (D-022). Committed and pushed.
- Owner resolved round-1 differences → `agreed.txt` (owner 0.0 %, friend 3.9 %). Guide frozen v1.0; round 2 skipped (D-021).

### Session 4: 2026-12-02 (Claude Code)
- Agreement round 1 compared (WER 5.5 % → 3.9 % after tool fixes); guide v0.2 with R5b, R20, R21 and spelling list.
- Glossary verified on official sites (e-Sevai portal, eservices, tnreginet, tnpds, cmchis, tnebltd, tnsta, tnsocialwelfare, tnskill, umis, emis, digilocker) → glossary_v1 (241 rows, evidence per row). Found old code list outdated; CAN = Citizen Access Number.
- Unseen set updated (D-019). Decisions D-017 to D-020.

### Session 3: 2026-12-01 (Claude Code)
- P1 draft: transcription guide v0.1, `text_norm.py` (normalize + rule checker), `compare_transcripts.py`, 20 agreement situations.
- P2 draft: glossary v0 (222 rows) from the official e-Sevai service list + scheme/portal words; proposed unseen sets.
- Analysed SPRING label style; decisions D-012 to D-016. Added phone audio types to `.gitignore`.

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
