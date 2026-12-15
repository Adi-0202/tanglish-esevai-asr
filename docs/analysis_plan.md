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
| C vs B on SPRING `test_heldout` | forgetting check (A4) |
| Data-size curve on our train set: 25 / 50 / 100 % of speakers | would more recording still help? |

### B5. Metrics beyond WER (all systems)
| Metric | What it checks |
|---|---|
| WER, CER (strict + relaxed) | overall; CER is fairer for long Tamil words |
| **Civic-word error rate** | OTP, CAN, Patta, scheme names right? |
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
| By device (phone/laptop), gender (descriptive, optional) | fairness / conditions |
| **Manual error labels**: ~150 errors from 3 key systems (A, B, C) labelled as language boundary, civic word/acronym, English stem + ending, sound confusion, number/ID, invented text, "answer key wrong" | turns numbers into explanations |
| 5–10 worked examples (reference vs A vs B vs C) | readable failure examples for the paper |

### B7. Cost
Trainable parameters (%), GPU memory, training time, decoding delay per clip.

---

## Part C: statistics (both datasets)

| Method | Why |
|---|---|
| **Speaker resampling (bootstrap)**: draw test speakers (or SPRING recording groups) with replacement 10,000 times, recompute both systems' WER, report mean difference + 95 % range | clips from one person are not independent |
| A difference is "real" only if the 95 % range excludes 0 (and is larger than the seed spread, when there are several seeds) | avoid claiming noise |
| **Holm correction** over the planned comparisons | many comparisons raise the chance of a false win |
| Planned comparisons (fixed now): A vs B on SPRING; B vs C on custom; C vs D; C vs B on SPRING (forgetting); best trained vs best zero-shot; (optional) prompt vs no prompt on unseen words | decided before seeing test results |

With 8–10 test speakers the ranges will be wide. That is honest, not a bug; say so in Limitations.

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
