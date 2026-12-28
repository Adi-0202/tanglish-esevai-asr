# Analysis plan (what we measure, and why)

Written 2026-12-06. This file lists **every analysis** for the paper, for both datasets. It expands Step 17 of the
solo guide and section 6 of `CONTEXT.md`. Exact metric definitions go into `docs/decision_log.md` **before** the first
test run (rule: decide how to measure before seeing test numbers).

**Why more than fine-tuning:** "we trained and WER went down" is not a paper. A credible result needs:
1. a clear description of the data,
2. fair baselines and controlled comparisons (one change at a time),
3. metrics that measure what matters for e-Sevai (civic words, acronyms, numbers), not only WER,
4. error analysis that explains *where* and *why* the model fails,
5. statistics that show a difference is not luck.

Every number in the paper must come from a saved script and a CSV in `results/`.

---

## 0. Ground rules

| Rule | Why |
|---|---|
| One shared **normalizer** for reference and output (NFC, zero-width removed, Tamil digits → digits, lowercase English, `split_mixed` = space at every Tamil/English boundary, punctuation removed by Unicode category, keep `-` and `/`) | otherwise `portal ல` vs `portalல` counts as an error |
| Same decoding for all Whisper models: language `ta`, task transcribe, beam 5, max length cap | fair comparison |
| Tune anything (decoding, LR, epochs) only on **dev** sets | test numbers stay honest |
| Each **test** set (SPRING `test_heldout`, our test) is run once per final system and logged in `logs/test_access_log.md` | no silent re-tries |
| Report **strict** and **relaxed** scores (relaxed maps known Tamil-letter spellings of English words to Latin, e.g. `ஓடிபி` → `OTP`) | Whisper often writes English in Tamil letters; relaxed shows whether the model heard it right |

---

## Part A: SPRING-INX (public data, can run now while we record)

### A1. Corpus description (from manifests + transcripts, no GPU)
| Analysis | Output | Question |
|---|---|---|
| Hours, utterances, clip-length histogram, per split | `results/spring_stats.csv` + figure | what is in Stage 1 data (already partly in `results/spring_prep_stats.md`) |
| Speaking rate (characters/s, words/s) | histogram | how fast is conversational Tamil here |
| **English share per utterance** (share of Latin-script words) | histogram + mean | how much code-mixing is in SPRING |
| **Code-Mixing Index (CMI)** per utterance (standard measure of how evenly two languages are mixed; verify the original citation before writing) | mean, % of utterances with any English | compare with our data later (A1 vs B1) |
| **Switch points** per utterance (Tamil ↔ English changes) | mean, histogram | how often the model must switch language |
| English word + Tamil ending (`side ல`, `phone க்கு`) frequency, using the `ENDINGS` list | top-30 table | a Tanglish-specific pattern; also finalizes the `ENDINGS` list (Step 7) |
| Top English words in SPRING vs our glossary (overlap) | overlap % | **domain gap**: how many e-Sevai civic words SPRING never contains (motivates our dataset) |

### A2. Zero-shot baselines (Kaggle GPU) = "before" picture (P10, Step 8)
| System | Set | Purpose |
|---|---|---|
| Whisper-Small (model A) | `dev_heldout` (decoding checks), then `test_heldout` once | baseline for Stage 1 |
| Whisper-Medium, Whisper-Large-v3-Turbo | `dev_300`, then a 300-utterance test subset (slow models) | do bigger models already solve it? |
| IndicConformer (optional; check name and licence) | same | non-Whisper contrast |

Measure: WER, CER (strict + relaxed), English-in-Tamil-letters rate, hallucination/looping rate, deletion rate,
speed (real-time factor).

### A3. Stage 1 training (P11, Step 9) = model B
| Analysis | Question |
|---|---|
| Speed test on `train_10h`: packed (short clips joined into 30 s windows, ≤ 440 tokens) vs unpacked, time per epoch | can we afford more data on Kaggle? |
| Training curves: train loss, dev WER every N steps on `dev_300` | is it learning, overfitting, or broken? |
| **Data-size curve**: 10 h → 25 h → (50/100/208 h as budget allows), each scored on `dev_heldout` | how much public data is enough? (D-024) |
| Model B vs A on `test_heldout` | Stage 1 worked |

### A4. Analyses on SPRING outputs (after A and B exist)
| Analysis | Question |
|---|---|
| WER on switch-point words vs other words | are Tamil/English boundaries the hard part? |
| English stem right but ending wrong/missing (`side ல` → `side`) | ending errors, a Tanglish-specific failure |
| Errors by clip length, speaking rate, English share | where does it get worse? (merge groups < 30 clips) |
| Left vs Right channel of a call (optional) | does recording side matter? |
| Part-of-speech error breakdown (optional; see Mudi et al. 2026 in `CONTEXT.md`) | which word types fail |
| **Forgetting check** (later): model C (after our Stage 2) on `test_heldout` vs model B | did our e-Sevai training hurt general Tamil? |

---

## Part B: our e-Sevai dataset (after recording and transcription)

### B1. Dataset description (Dataset section of the paper)
From the **audio** (`.wav`):
| Analysis | Question |
|---|---|
| Total hours, clip length distribution, clips per speaker, per split / gender / room | what we built |
| Speaking rate | speed differences between speakers |
| Loudness and estimated **SNR**, quiet vs noisy clips (test speakers) | proves the real-noise clips really are noisier |
| Recorder warnings (quiet, distorted, silence; "saved anyway") per split | audio quality summary |
| Pitch range by gender (optional) | descriptive only |
| Device type (phone / laptop) per split | recording-condition balance |

Spectrograms are used only as **example figures** (e.g. a noisy clip that failed), not as an analysis of their own.

From the **transcripts**:
| Analysis | Question |
|---|---|
| English share, **CMI**, switch points (same scripts as A1) | is it real Tanglish; how does it compare with SPRING? |
| English + Tamil ending frequency | same pattern as SPRING or different? |
| Civic-word coverage: seen vs unseen words, acronyms, codes, numbers per split | test is fair (no leaks; `results/card_checks.md`) |
| How speakers rephrased the cards: share of "words to use" actually spoken | did speakers follow the cards? |
| Speakers: age band, district, gender per split (from the recorder export, no names) | speaker diversity |

### B2. Human agreement ("floor")
Owner and friend type the **test** clips independently → WER/CER between the two human transcripts.
If humans disagree on X %, no model can be expected to be better than about X %.
Each typist's text is the version saved **before "final" first opened the clip** (D-061), so no edit made after
seeing the other text counts (`transcribe_app.py --export-test`).

**Blind dev check (D-061):** train/dev references come from correcting model-B drafts, test references are typed by
ear. About 1 in 4 dev clips are also typed by ear (no draft, no card, no card hints) by someone who never saw the
dev cards or drafts (default: the friend, `BLIND_TYPISTS`); once that person opens a clip's draft, the blind text is
locked and only versions saved before that count.
`src/blind_dev_check.py` reports (a) agreement between the two versions and (b) how much lower B's WER is against the
draft-based reference than against the by-ear one (= how much dev numbers favour B). Reported in the paper; it
explains any gap between dev and test.

### B3. Baselines on our data (P12, Step 13)
| System | Question |
|---|---|
| Whisper-Small / Medium / Large-v3-Turbo zero-shot | do existing models handle e-Sevai Tanglish? |
| Model B (Stage 1 only) | what general Tanglish training alone gives |
| Best zero-shot + glossary prompt (optional, no training) | does a simple prompt already help? |

### B4. Main comparisons (P13, Step 14)
| Comparison | Question |
|---|---|
| A → B (custom test) | how far SPRING alone gets on e-Sevai |
| **B → C (custom test)** | **value of our dataset: the main claim** |
| D = A + Stage 2 only (no SPRING) vs C | was Stage 1 needed? |
| **C-small-nonoise (required, D-061)** vs B and vs C-small | B → C-nonoise = value of the data alone; C-nonoise → C = value of the added noise |
| C vs B on SPRING `test_heldout` | forgetting check (A4) |
| Data-size curve on our train set: 25 / 50 / 100 % of speakers | would more recording still help? |

### B5. Metrics beyond WER (all systems)
| Metric | What it checks |
|---|---|
| WER, CER (strict + relaxed) | overall; CER is fairer for long Tamil words |
| **WER_fair, number/code exact fair (D-061)** | same after ignoring writing style on both sides (number words vs digits, code hyphens/spaces, case); shows how much of a gain is "learned our format" |
| **Civic-word error rate: core (headline, D-061)** | codes, acronyms, certificates, schemes, Tamil civic words (glossary types code/acronym/certificate/scheme/tamil_word) right? |
| Civic-word error rate, full list | also everyday portal words (upload, print, fee ...) |
| **False insertions** | glossary word written but not spoken |
| **Acronym kept in Latin** | `TNPDS`, not `டிஎன்பிடிஎஸ்` |
| **Number / service-code exact match** | `REV-202`, token numbers, amounts |
| Hallucination / looping rate | invented text |

### B5b. Human rating study: which metric agrees with people? (D-045, SLT-Eval paper)
Raters score the meaning of model outputs 1-5 (`docs/rating_guide.md`). Sheet `src/rating_sheet.py` (SPRING dev now, e-Sevai dev after recording), analysis `src/metric_agreement.py`: rater agreement (Krippendorff alpha), Kendall tau-b / Spearman of every metric vs mean human score with bootstrap ranges and a paired test against WER, within-clip pair accuracy, system-level table. Metric list fixed before ratings (D-045).

### B6. Error analysis (why it fails)
| Analysis | Question |
|---|---|
| **Seen vs unseen** civic words (30 unseen-word cards) | does it generalize to new schemes? |
| **Added noise (main robustness test, D-050):** the quiet test clips, clean vs the same clips with test-only noise at 20 / 10 / 5 dB | robustness; same sentences, so the WER change comes from the noise alone |
| **Real noise (small check):** test speakers' clips 14–20 vs their clips 1–13 (56 vs 104 clips, core) | does the added-noise result point the same way as real noise? Different sentences and few clips, so it is supporting evidence only |
| Switch-point words, English + ending errors (same as A4) | Tanglish-specific failures |
| By clip length, English share, presence of numbers | where it gets worse |
| By device (phone/laptop), gender (descriptive, optional) | fairness / conditions; **on dev, by device is required (D-061, exploratory)**: B → C is partly a device change, since test is on phones |
| **Manual error labels**: ~150 errors from 3 key systems (A, B, C) labelled as language boundary, civic word/acronym, English stem + ending, sound confusion, number/ID, invented text, "answer key wrong" | turns numbers into explanations |
| 5–10 worked examples (reference vs A vs B vs C) | readable failure examples for the paper |

### B7. Cost
Trainable parameters (%), GPU memory, training time, decoding delay per clip.

---

## Part C: statistics (both datasets)

| Method | Why |
|---|---|
| **Speaker resampling (bootstrap)**: draw test speakers (or SPRING recording groups) with replacement 10,000 times, recompute both systems' WER, report mean difference + 95 % range | clips from one person are not independent |
| **Exact sign-flip test** per speaker (D-061): swap A/B inside each speaker in all 2^speakers ways; p = share at least as extreme | the bootstrap p can read 0 with 8 speakers; the exact test cannot (smallest p = 2/256 = 0.0078) |
| A difference is "real" only if the bootstrap 95 % range excludes 0 AND the Holm-adjusted exact p < 0.05 (and it is larger than the seed spread, when there are several seeds) | avoid claiming noise |
| **Holm correction** over a small fixed family | with 8 speakers Holm can only pass with ≤ 6 tests (6 × 0.0078 = 0.047) |
| **Confirmatory family on our test (fixed, D-061): 3 tests, WER only:** B vs C-small (main claim), A vs B, D vs C-small. One call: `p16_results.py compare --set esevai_test --pairs 'B:C-small_seed*' A_whisper_small:B 'D_seed0:C-small_seed*' --metrics wer` (`_seed*` = mean of all C-small seeds) | decided before seeing test results |
| **What this means in advance (8 speakers, 3 tests):** B vs C-small can pass only if C-small wins for all 8 speakers, or for 7 with the one exception being the smallest difference (p = 2/256 or 4/256 < 0.05/3). Said now so it is not explained away later | honest power statement |
| Exploratory (reported with exact p, labelled "exploratory", no claim): every other metric (WER_fair, civic core, CER ...), C-nonoise comparisons, best trained vs best zero-shot, noise conditions; on SPRING: A vs B and C vs B (forgetting; many recording groups, so these are well powered and use their own Holm family) | still shown, but not used for the main claims |
| C-small with several seeds: the mean of the seeds is reported; one seed: seed 0 (D-061) | no picking the best seed after seeing test |

With 8–10 test speakers the ranges will be wide. That is honest, not a bug; say so in Limitations.

**Limitations to state (D-061):** 8 test speakers; dev references are draft-based (size of the lean measured by the
blind dev check); some dev clips were re-recorded when model B or IndicConformer missed a code, so dev audio itself
leans toward clear codes; the owner wrote the cards and can technically open any typist's text (agreement relies on
procedure and the "before final" rule); train is mostly laptops while test is phones (device breakdown on dev).
D-064 adds: SPRING held-out sets are recording-disjoint, not proven speaker-disjoint (R-033: no clear sign
either way, only one unshared group to compare); "unseen" = not in our training data (Whisper's pre-training may contain the
words); D is a fresh LoRA on the Stage 2 recipe (show its dev curve); dev was reused for several choices, so only
the single test run (P15) supports claims; prompt results on fine-tuned models are exploratory.

---

## Scope (1-month deadline)

| Required | Cut / optional |
|---|---|
| A1, A2 (Small + Medium/Turbo), A3 (10 h speed test + data-size points we can afford), A4 basics; B1–B7; Part C | DoRA, 3 seeds per model (only C if time), LLM corrector, IndicConformer, POS breakdown, pitch analysis; glossary prompt only if time |

## Order of work

| When | What |
|---|---|
| **Now (while recording)** | P9 tools (normalizer, scorer, civic metrics, switch-point tagger, bootstrap) → A1 corpus stats → A2 zero-shot on SPRING → A3 Stage 1 (model B) |
| As clips arrive | B1 audio stats on the recorder export; transcription (P6) |
| After freeze (P7) | B2 human floor, B3 baselines, B4 Stage 2 (C, D, data-size), B5–B6, Part C, paper tables |
