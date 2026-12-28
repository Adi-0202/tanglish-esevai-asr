# Result metrics log

**Every result and metric score of the project is recorded here**, newest first, each with: what we did, on what
data, the numbers, what they mean, and where the raw files are. Only numbers written here (copied from a saved
file in `results/`) go into the paper.

Status tags:
- **REPORTABLE**: a final number that can go into the paper.
- **DEV**: dev-set number, used to choose settings; may appear in the paper as a dev result.
- **CHECK**: a quick sanity check on a small sample; never quoted in the paper.
- **DATA**: a description of a dataset (counts, statistics).

---

## How to read the metrics

| Metric | Meaning | Good is |
|---|---|---|
| **WER** (word error rate) | (substituted + deleted + inserted words) / words in the reference. Can exceed 100 % when the model adds many words | lower |
| **CER** (character error rate) | same, on characters (Unicode code points, spaces included). Fairer for long Tamil words | lower |
| **strict** | our writing rules exactly (Tamil in Tamil script, English in lowercase Latin, acronyms in capitals) | |
| **relaxed** | also accepts English written in Tamil letters (`டிஎன்பிடிஎஸ்` = TNPDS) and ignores upper/lower case | lower |
| sub / del / ins % | which kind of mistakes: wrong word / missing word / extra word | lower |
| English word accuracy | share of English words in the reference that the model got exactly right | higher |
| English in Tamil letters % | English words the model heard right but wrote in Tamil letters | lower |
| acronym in Latin accuracy | acronyms (OTP, CAN, TNPDS) right and in capital Latin letters | higher |
| number / code exact | numbers and codes (60, REV-103) exactly right | higher |
| civic-word error (seen / unseen) | e-Sevai glossary terms not fully right; *unseen* = words never in training | lower |
| false insertions /100 utts | glossary words written that were never said | lower |
| switch-word error | error on words right where Tamil ↔ English changes | lower |
| ending error | Tamil endings after English (`OTP க்கு`) wrong or missing | lower |
| loop % / runaway % | output repeating itself / far longer than the speech (hallucination) | lower |
| CMI (Code-Mixing Index) | how mixed a sentence is: 0 = one language, 50 = even mix | description |
| 95 % range (bootstrap) | range of the difference between two systems when speakers are re-drawn 10,000 times; if it excludes 0 the difference is real | |

Exact definitions: `src/asr_metrics.py` (frozen as D-035).

---

## Index

| ID | Date | Experiment | Data | Key number | Tag |
|---|---|---|---|---|---|
| R-036 | 2026-12-28 | **Check of SPK_045** (train, Android phone, collector vivethasri) + voice comparison of all 18 speakers | 20 clips, 5.5 min | 20/20 usable, right cards, must-say right in 10/10, no held-out word heard; nothing to redo. Speaker read the example sentences almost word for word (mean similarity 0.76). Closest voice: SPK_018 (dev), 2.48, but different collector, district and device | CHECK |
| R-035 | 2026-12-28 | **Re-score of all SPRING dev outputs with the new metrics** (WER_fair, fair number/code exact, civic core; D-061/D-062) + R-019 comparisons with the exact p (D-065 scorer fixes) | SPRING dev_heldout, 11 systems, saved outputs (no new decoding) | all old numbers unchanged except IndicConformer CTC relaxed (62.08 -> 62.09, a run-to-run wobble now fixed); WER_fair: B 35.87, Turbo 33.71; only Turbo beats B (exact p 0.0004, Holm 0.0021) under WER and WER_fair | DEV |
| R-034 | 2026-12-28 | **Decoding-cap check** (audit Group 4, D-064) | SPRING dev_heldout (4 systems) + test_heldout (A), saved outputs | refs over 225 tokens: dev 12, test 40; outputs at the cap: A 24.2 % dev / 24.5 % test (runaway loops), B 10 h 1.6 %, B 0.8 %, Turbo+SPRING 0.8 % | CHECK |
| R-033 | 2026-12-28 | **SPRING held-out: possible speaker overlap** (audit Group 4) | SPRING dev_heldout, 15 groups, saved scores of 4 systems | no speaker labels in SPRING; 10 of 11 SHA1P groups share an s-id with train; trained models only 2-5 points better on them and only 1 group is not shared: no clear sign; say "recording-disjoint, not proven speaker-disjoint" | CHECK |
| R-032 | 2026-12-28 | **Check of SPK_034** (train) + voice comparison of all 17 speakers | 20 clips, 4.3 min | 20/20 usable, right cards, must-say right in 10/10, no held-out word heard; no two speaker numbers sound like the same person (closest: 018 and 034, 2.76) | CHECK |
| R-031 | 2026-12-28 | **Glossary spelling-fixer checks** (P14, D-056): harm on general Tanglish + what it would change in the drafts | SPRING dev_heldout outputs of 6 systems (2,029 utts each); 325 model-B drafts (train/dev) | SPRING: 0 changes in 12,174 utterances (before the single-word 0.90 rule: 1 change on B, `tension` -> `pension`, hurt); drafts: 79 changes (27 codes, 52 words) | CHECK |
| R-030 | 2026-12-27 | **Check of SPK_033** (train) + voice comparison of all 16 speakers | 20 clips, 4.5 min | 20/20 usable, right cards, must-say right in 10/10, no held-out word heard; no two speaker numbers sound like the same person | CHECK |
| R-029 | 2026-12-27 | **Check of SPK_016** (dev), **021, 024** (train) and the rest of **031** (train) | 80 clips, 18.3 min | 80/80 usable and on the right card after SPK_016 clip 20 and SPK_021 clip 8 were re-recorded; must-say confirmed in 38/40, 2 more to listen to (024 clips 5 and 6); no held-out word in the train speakers | CHECK |
| R-028 | 2026-12-27 | **Check of SPK_023** (train, MacBook): audio quality, card match, must-say values, held-out words | 20 clips, 4.3 min | 20/20 on the right card, no held-out word heard; must-say right in 10/10 after clip 17 was re-recorded (13 and 14 redone too); speech is soft (-28.2 to -34.7 dB) | CHECK |
| R-027 | 2026-12-26 | **Check of SPK_022** (train) + microphone comparison of all 11 speakers | 20 clips, 5.2 min | right cards, must-say right in 10/10, no held-out word heard; but nothing above ~3.7 kHz: same narrow sound in all 3 speakers of collector vivethasri (014, 022, 031), in none of the other 8 | CHECK |
| R-026 | 2026-12-26 | **Check of SPK_032** (train, MacBook): audio quality, card match, must-say values, held-out words | 20 clips, 4.6 min | 20/20 usable, right cards; must-say right in 10/10; no held-out word heard; speech is soft (-28.9 to -37.4 dB) | CHECK |
| R-025 | 2026-12-26 | **Check of SPK_015** (dev, MacBook): audio quality, card match, must-say values | 20 clips, 3.1 min | 20/20 usable, right cards; must-say right in 10/10; held-out words heard in all 8 clips that ask for them; speech is soft (-30.5 to -36.1 dB) | CHECK |
| R-024 | 2026-12-25 | **Glossary coverage**: words on all cards, and on the cards recorded so far | 1,200 planned clips; 160 recorded (dev 100, train 60) | all 241/241 words are on cards; recorded cards have 185/241 so far; train cards 131/224 seen words | DATA |
| R-023 | 2026-12-25 | **Check of 5 new speakers** (dev 014, 017, 018; train 029, 030) plus the first 3 clips of 031 | 100 clips, 20.5 min (+3) | 100/100 usable, right cards; must-say right in 49/50, SPK_018 clip 17 sounds like 103/9B instead of 313/9B; SPK_014 and SPK_031 have a Bluetooth-type narrow sound | CHECK |
| R-022 | 2026-12-19 | **Pilot check of SPK_013** (dev, laptop mic): audio quality, card match, must-say values | 20 clips, 5.8 min | 20/20 usable, must-say right in 10/10; the laptop removes background sound, so its 7 clips labelled noisy are in fact silent behind the voice | CHECK |
| R-021 | 2026-12-19 | **Pilot check of SPK_012** (dev, first own recordings): audio quality, card match, must-say values | 20 clips, 4.9 min | 20/20 pass the audio check, right cards; must-say right in 9 of the 10 clips that have one; clip 8 sounds like 53/67 instead of 53/6A (owner to listen) | CHECK |
| R-020 | 2026-12-14 | **WER_translit + lenient WER for Small full FT, Medium, Turbo** (Mac re-scoring) + one all-runs table `results/all_runs_summary.md` | dev_heldout outputs (no new decoding) | Turbo WER 33.65 -> translit 33.32, lenient 20.85; ranking unchanged under every metric | DEV |
| R-019 | 2026-12-14 | **Model/method comparison, official dev numbers** (beam-5): Small full fine-tune, Medium+LoRA, Turbo+LoRA vs model B | dev_heldout (2,029 utts) | WER: Turbo **33.65**, Medium 34.35, Small full 35.63, B 35.79. Only Turbo beats B for sure (−2.14 [−2.81, −1.42]); full fine-tune = LoRA | DEV |
| R-018 | 2026-12-14 | **Model/method comparison training (D-043)**: Small full fine-tune, Medium+LoRA (lr 1e-4), Turbo+LoRA, all on train_full, 3 epochs | dev_300, greedy (checkpoint choice only) | best greedy dev WER: Medium 33.28, Turbo 33.52, Small full 35.07 vs Small+LoRA (B) 37.86; official dev_heldout numbers still to come | DEV |
| R-017 | 2026-12-12 | **Transliteration-aware WER** (English in Tamil letters counts as right), all dev systems re-scored (Mac) | dev_heldout outputs (no new decoding) | IndicConformer RNNT 60.61 -> 49.43 (11.2 points are only script); B 35.79 -> 35.46; matcher 42/43 on fresh word pairs | DEV |
| R-016 | 2026-12-12 | **IndicConformer-600M zero-shot** (RNNT + CTC), Mac CPU | dev_heldout (2,029 utts) | WER 60.61 (RNNT) / 62.25 (CTC) vs Whisper-Small zero-shot 111.92 and model B 35.79; English words 0 % right (all written in Tamil letters) | DEV |
| R-015 | 2026-12-12 | **Error analysis**: what kind of word errors, model B and the data curve (Mac, CPU) | dev_heldout outputs (no new decoding) | B: 32 % of errors are close spellings, 3 % spacing; WER 35.79 -> 23.16 if both forgiven; spelling share grows 7 % -> 32 % as training grows | DEV |
| R-014 | 2026-12-09 | **Data-size curve**, Small + LoRA, 10/25/50/100/208 h, beam-5 (Kaggle T4) | train SPRING subsets; dev_heldout | WER 51.07 / 47.89 / 41.78 / 38.87 / 35.79 (zero-shot 111.92); every doubling from 25 h on significant | DEV |
| R-013 | 2026-12-09 | Stage 1 comparison session 1: Medium + LoRA (lr 5e-4) **diverged**; Turbo + LoRA healthy | train_full; dev_300 greedy | Medium WER ~100 after loss jump at step 1,125; Turbo 43.49 at step 4,494 (Small 44.07) | DEV |
| R-012 | 2026-12-08 | Speed test Medium / Turbo + LoRA (Kaggle T4, batch 4 x 4) | SPRING train_10h, 60 steps | 19.8 / 15.9 h audio per GPU h; 3 epochs of 208 h = 31.5 / 39.1 GPU h | CHECK |
| R-011 | 2026-12-08 | **Model B (Stage 1 LoRA) vs zero-shot Small**, beam-5 (Kaggle T4) | SPRING dev_heldout (2,029 utts) | WER 111.92 -> **35.79**, CER 86.74 -> **15.56**, both p < 0.0001 | DEV |
| R-010 | 2026-12-08 | P11 full Stage 1 training, train_full single clips, 3 epochs (Kaggle T4, 10.5 h) | train SPRING train_full; dev_300 greedy | best dev WER **37.86** (CER 16.14), flat over the last 2 checks | DEV |
| R-009 | 2026-12-07 | P11 safety check: 10 h LoRA training, packed vs single, 5 epochs (Kaggle T4) | train SPRING train_10h; dev_300 greedy | best dev WER 52.04 packed vs **50.20 single** (zero-shot ~110) | DEV |
| R-008 | 2026-12-07 | P11 training speed test, packed vs single clips (Kaggle T4) | SPRING train_10h, 60 steps each | packed 129.5 vs single 49.6 h audio per GPU hour | CHECK |
| R-007 | 2026-12-07 | **P10 zero-shot baselines on SPRING test** (Small / Medium / Turbo, Kaggle T4) | SPRING test_heldout, test_300 | WER 101.3 (Small, full test); 95.0 Medium, 101.2 Turbo on test_300 | REPORTABLE |
| R-005 | 2026-12-06 | P10 zero-shot Whisper Small / Medium / Turbo (Kaggle T4) | SPRING dev_heldout, dev_300 | WER 109.6 / 102.6 / 110.0 on dev_300 | DEV |
| R-004 | 2026-12-06 | Zero-shot Whisper-Small, first 40 dev clips (Mac) | SPRING dev_300 (first 40) | WER 109.5 % | CHECK |
| R-003 | 2026-12-06 | Domain gap: e-Sevai glossary in SPRING | SPRING train_pool 208 h | 84 / 241 terms ever occur | DATA |
| R-002 | 2026-12-06 | SPRING code-mixing description (A1) | SPRING train_pool, dev_heldout | 14.6 % English words, CMI 12.0 | DATA |
| R-001 | 2026-12-03 | Card coverage and leak checks (P4) | 600 cards, 60 speakers | 220/224 seen words used ≥ 5× | DATA |
| R-000 | 2026-12-02 | SPRING cleaning and splits (P8) | SPRING-INX Tamil R1 | 222.1 h kept of 225.7 h | DATA |

---

## R-036 · Check of SPK_045 (train) + voice comparison of all 18 speakers · CHECK

- **Date:** 2026-12-28 · **Where:** Mac. `src/p6_prepare.py` (fetch + model-B drafts), `src/check_speaker.py SPK_045`, `--pieces SPK_045_15`, `--voices`. Recorded 2026-12-28 by collector vivethasri on an Android phone, quiet room, consent version 2 (first speaker on the new consent text).
- **Audio:** 20 clips, 327.9 s; loudness -22.5 to -17.2 dB (good, louder than most speakers); "hi" -24 to -20 (normal, no narrow phone/Bluetooth sound, unlike vivethasri's earlier speakers 014/022/031). Clip 07 is take 2.
- **Cards:** card_ok in 20/20. No held-out (dev/test unseen) word heard.
- **Must-say values (10 clips):** all right. Clip 02: service number 6698916156 and TEB-601; 03: token 47, EMP-504; 05: fee 200, service charge 60; 06: year 2004; 07: COT-602, fee 60; 08: REV-106, fee 60; 13: COC-401, 4550 ரூபா; 14: REV-205, 5 மாசம்; 15: REV-101 and TN-77081-52588 (B heard one "eight" too many; IndicConformer and the short-piece check hear 7 7 0 8 1 5 2 5 8 8 = right); 18: 1000 ரூபா. Card codes not on the must-say list are also said (REV-103, REV-201, REV-205, REV-119).
- **Example copying:** word-level similarity between model B's output and the example sentence of each clip (`data/cards/examples/SPK_045_examples.md`): mean **0.76**, 19 of 20 clips >= 0.6 (B's own errors pull this down, so the real overlap is higher): the speaker read the examples almost word for word, though the helper says "say it your own way". Train speaker, so no test leak; the speech is less spontaneous. Keep the clips; tell collectors to let speakers rephrase.
- **Voices (`--voices`, 18 speakers):** own halves 0.26; nearest SPK_018 (dev) 2.48, just under the rough 2.5 line, then SPK_032 3.82. Not the same person by the records: SPK_018 = collector divya, Coimbatore, Windows laptop (2026-12-24); SPK_045 = collector vivethasri, outside TN, Android phone (2026-12-28); both female with high pitch (250 / 274 Hz). Owner may confirm with the collectors. Distances shift as speakers are added (018-034 was 2.76 in R-032, 2.44 now).
- **Result:** 20/20 usable, nothing to redo.
- **Files:** recordings and drafts in `data/private/` (not in git).

## R-035 · Re-score of all SPRING dev outputs with the new metrics + exact-p comparisons · DEV

- **Date:** 2026-12-28 · **Where:** Mac CPU, about 1 min per system. `src/score.py` on the saved outputs `results/hyp/spring_dev_heldout__*.tsv` (11 systems, 2,029 utts each); comparisons with `src/bootstrap.py` `compare()` (10,000 draws, seed 0, exact sign-flip p, Holm over the same 6 pairs as R-019). No model was run, nothing on Kaggle. **Dev only; the SPRING test file (A) was not re-scored** (that waits for the final test run, rule 7).
- **Why:** the D-061/D-062 metrics (WER_fair, fair number/code exact, civic core) existed only in code; old score files did not have them.
- **Check first:** re-scored into a trial folder and compared every old number and every old per-clip cell with the saved files. 10 of 11 systems were identical. IndicConformer CTC differed on 4 clips: two acronyms share a Tamil spelling (ஐடி = ID or IT) and the code picked whichever came first in a Python set, so the result changed between runs. **Fixed (D-065):** acronyms are now read in alphabetical order; three runs with different hash seeds now give identical files.
- **Second fix found (D-065):** the fair view turned "two forty-five" into `2 fortyfive` but "two forty five" into `245`. Hyphenated English number words are now split first, so both give `245`.
- **Old numbers that changed (CTC only, R-016 table):** relaxed WER 62.08 -> **62.09**, English in Tamil letters 0.69 -> **0.63** %, acronym in any script 22.22 -> **16.67** % (1 of about 18 acronyms). Everything else in R-001 to R-034 is unchanged.

| System | WER | WER_fair | number/code exact, fair % |
|---|---|---|---|
| A, Whisper-Small zero-shot | 111.92 | 111.41 | 28.8 |
| B 10 h (3 ep) | 51.07 | 51.26 | 72.27 |
| B 25 h | 47.89 | 48.10 | 78.40 |
| B 50 h | 41.78 | 41.82 | 80.00 |
| B 100 h | 38.87 | 38.80 | 84.80 |
| **B, Small + LoRA 208 h** | **35.79** | **35.87** | 85.60 |
| Small full fine-tune | 35.63 | 35.72 | 86.40 |
| Medium + LoRA | 34.35 | 34.48 | 89.33 |
| **Turbo + LoRA** | **33.65** | **33.71** | 85.87 |
| IndicConformer RNNT | 60.61 | 60.32 | 0.0 |
| IndicConformer CTC | 62.25 | 62.00 | 0.27 |

Comparisons (B - A, negative = second system better; 15 recording groups; Holm over the 6 pairs):

| Pair | WER diff [95 % range] | exact p / Holm | WER_fair diff [95 % range] | exact p / Holm |
|---|---|---|---|---|
| B -> Small full FT | -0.16 [-0.64, +0.47] | 0.6368 / 0.6368 | -0.15 [-0.69, +0.54] | 0.6942 / 0.6942 |
| B -> Medium | -1.44 [-2.43, -0.17] | 0.0664 / 0.2656 | -1.39 [-2.43, -0.07] | 0.0826 / 0.3306 |
| **B -> Turbo** | **-2.14 [-2.81, -1.42]** | **0.0004 / 0.0021** | **-2.17 [-2.84, -1.43]** | **0.0004 / 0.0021** |
| Medium -> Turbo | -0.70 [-1.80, +0.19] | 0.1722 / 0.3968 | -0.78 [-1.87, +0.14] | 0.1389 / 0.4166 |
| Small full FT -> Medium | -1.27 [-2.51, +0.16] | 0.1323 / 0.3968 | -1.24 [-2.51, +0.24] | 0.1517 / 0.4166 |
| **Small full FT -> Turbo** | **-1.97 [-3.12, -1.14]** | **0.0002 / 0.0011** | **-2.01 [-3.19, -1.14]** | **0.0002 / 0.0011** |

**What it means (plain words):**
- **R-019's conclusions stand under both metrics:** only Turbo is surely better than B (and than the Small full fine-tune). Medium vs B: the range excludes 0, but the exact p after Holm is 0.27, so it is not a sure difference (R-019 said the same with the old p).
- **WER_fair hardly moves on SPRING (within ±0.5 points).** It makes fewer errors (B: 9,517 vs 9,581) but also has fewer words, because spoken numbers merge into one token ("two forty five" -> `245`), so the percentage can go up a little. The 12 B clips that got worse are real model mistakes where neighbouring numbers join differently (e.g. "four to" heard as "four two" -> `42`).
- **Fair number/code exact is the useful new number:** B gets 85.6 % of the reference's numbers right in some written form, Turbo 85.9, Medium 89.3; IndicConformer almost 0 (it writes numbers in Tamil words that our fair view does not map, e.g. நானூத்தி). Strict number/code exact stays empty on SPRING (its references have no codes).
- **Civic core is meaningless on SPRING:** only 1 core glossary term occurs in all 2,029 clips. These columns are for the e-Sevai recordings.
- Old exact-p note: R-019 printed the bootstrap p (e.g. 0.0 for B -> Turbo); the exact p is 0.0004. Ranges and WERs are the same.
- **Files:** `results/scores/spring_dev_heldout__*.summary.json` (in git) and `.utts.tsv` (not in git), now with the new columns; comparisons `results/model_comparison/bootstrap_dev_heldout_exact.json` (the R-019 file `bootstrap_dev_heldout.json` is kept as it was).

## R-034 · Decoding-cap check (audit Group 4, D-064) · CHECK
- **Date:** 2026-12-28 · **Where:** Mac, no model run; `src/cap_check.py` (Whisper tokenizer) on saved outputs in `results/hyp/`.
- **Why:** frozen decoding (D-035) stops after 225 new tokens; a longer reference can never be fully right, and outputs that reach the cap are cut or runaway.
- **References longer than 225 tokens:** SPRING dev_heldout 12 of 2,029 (max 255); test_heldout 40 of 2,368 (max 277). Their end is cut for every system (some deletions always).
- **Outputs that reached the cap (>= 220 tokens):** dev_heldout: A zero-shot 491 (24.2 %), B 10 h 32 (1.6 %), B full 17 (0.8 %), Turbo + SPRING 16 (0.8 %). test_heldout: A 580 (24.5 %).
- **What it means:** the cap matters mainly for zero-shot A, whose runaway loops it cuts (already counted as loop/runaway); for trained models it touches under 2 % of clips. State the 12/40 long references in Limitations. Our e-Sevai clips are short (<= 30 s); P7 lists any reference over 200 tokens.
- **Files:** `results/cap_check__spring_dev_heldout.md/.json`, `results/cap_check__spring_test_heldout.md/.json`.

## R-033 · SPRING held-out: possible speaker overlap (audit Group 4) · CHECK
- **Date:** 2026-12-28 · **Where:** Mac, no model run; `src/spring_overlap_check.py` on saved per-clip scores (`results/scores/spring_dev_heldout__*.utts.tsv`). Second version after review: s-ids compared as numbers, table split by sub-corpus.
- **Why:** SPRING-INX's `utt2spk` maps each utterance to itself, so the corpus has no speaker labels. Our held-out sets (D-025) are disjoint by recording; names look like `<kind>_r<NNN>_s<NNN>`. If `s<NNN>` is a person, held-out speakers may also be in train. (s-ids repeat across many r-sessions, so they may be session numbers instead.)
- **Groups:** dev_heldout 15 = SHA1P shared 10, SHA1P not shared 1, CRESC not shared 1, IN (no s-id) 3. test_heldout 24 = SHA1P shared 17, SHA1P not shared 3, CRESC not shared 1, IN 3.
- **WER on dev_heldout, SHA1P shared / SHA1P not shared (1 group):** A zero-shot 103.89 / 70.25 · B 10 h 45.91 / 50.88 · B full 30.55 / 32.29 · Turbo + SPRING 28.63 / 30.53. (CRESC 1 group: A 138.72, B 66.85; IN 3 groups: A 138.16, B 47.03.)
- **What it means:** compare the trained models with themselves (A's shared-group WER is inflated by its runaway loops, R-034, so "gain over A" misleads): B full 30.55 vs 32.29, Turbo + SPRING 28.63 vs 30.53, B 10 h 45.91 vs 50.88: only 2-5 points better on the possibly shared groups, and the not-shared side is ONE group. No clear sign either way. Paper: the SPRING held-out sets are recording-disjoint, not proven speaker-disjoint; the main claims rest on our own speaker-disjoint test.
- **Files:** `results/spring_overlap_check__spring_dev_heldout.md/.json`, `results/spring_overlap_check__spring_test_heldout.md/.json` (group counts; only A has saved test scores).

## R-032 · Check of SPK_034 (train) and voice comparison · CHECK
- **Date:** 2026-12-28 · **Where:** Mac; `src/check_speaker.py` (recorder's audio check, model B beam 5, IndicConformer RNNT) on all 20 clips; clips 1, 8 and 19 heard again in short pieces with IndicConformer (its full text was empty for 8 and 19). No human transcripts yet, so no WER.
- **Audio:** 259.7 s, all labelled quiet, no warnings. Speech -24.7 to -30.3 dB. 4-5.5 kHz at -17 to -28 dB relative to 300-3000 Hz, so not a Bluetooth-type sound.
- **Content:** all 20 clips on their planned cards. Must-say values agree with at least one model in 10/10 clips that have one; in clip 1 the "E" of TEB-601 is weak (heard "T B six not one"). No held-out word found.
- **Small differences from the card:** clip 7 "deserted women pension"; clip 19 sounds like "certificate for loss of education", without "records".
- **Voice comparison (`--voices`, all 17 speakers):** two halves of one speaker differ by 0.21-0.72; the closest two speaker numbers are SPK_018 (dev) and SPK_034 (train), 2.76, pitch 250 and 232 Hz; next 013 and 018, 2.82. Rough check, not a speaker-recognition model.
- **What it means:** all 20 clips can be kept for training; nothing to redo.
- **Files:** audio in `data/private/recordings/` (not in git).

## R-031 · Glossary spelling-fixer checks (P14) · CHECK
- **Date:** 2026-12-28 · **Where:** Mac, no GPU; `src/glossary_fix.py` (rules D-056), tests `src/test_glossary_fix.py` (14 fixes, 17 must-not-change cases, all OK).
- **What it is:** after a model writes its text, the fixer puts near-miss civic words and service codes back into their glossary spelling (`PDF 502` -> `PDS-502`, `RIV 108` -> `REV-108`, `EW certificate` -> `EWS certificate`, `free receipt` -> `fee receipt`). It never adds a missing word or ending (`approve`, `district`, `transaction` stay).
- **Harm check (SPRING dev_heldout, 6 systems: zero-shot Small, 10 h, B, Small full FT, Medium, Turbo; 2,029 utterances each):** **0 utterances changed** with the final rules. Before the single-word rule was tightened to 0.90, it changed 1 utterance on model B (`tension` -> `pension`), which made it worse; the rule was changed because of that dev result. Meaning: on everyday Tanglish (where civic words are rare) the fixer does not invent civic words.
- **Drafts (325 model-B drafts of train/dev clips, no human reference yet):** 79 proposed changes, 27 codes and 52 words. Read by eye: almost all look right; known doubtful ones: `heat certificate` -> `death certificate` (speaker said "bonafide certificate"), `CIN number` -> `CAN number`. While building, `fee 120` -> `REV-120` was caught and blocked (D-056).
- **Not yet known:** the real fix rate and harm rate on e-Sevai speech. That needs typed dev transcripts (P6); then run `src/glossary_fix.py --hyp <B on esevai dev> --out ... --ref <esevai dev manifest>` and score both files with `src/score.py` (civic-word error, unseen-term error, WER).
- **Files:** `results/glossary_fix/summary.json`; fixed hypotheses `results/hyp/spring_dev_heldout__*__fix.tsv` (not in git).
- **Update 2026-12-28 (D-063, fixer now knows only `seen` glossary words + train-card codes):** re-run on the same 6 SPRING dev_heldout systems: still **0 of 2,029 utterances changed** for each. Drafts (now 345, more speakers than above, so not comparable): 82 proposed changes, 25 codes and 57 words. The example `PDF 502 -> PDS-502` above no longer happens (PDS-502 is held out); `PDF 501 -> PDS-501` is the current example.

## R-030 · Check of SPK_033 (train) and voice comparison · CHECK
- **Date:** 2026-12-27 · **Where:** Mac; `src/check_speaker.py` (recorder's audio check, model B beam 5, IndicConformer RNNT) on all 20 clips. No human transcripts yet, so no WER.
- **Audio:** 267.9 s, all labelled quiet, no warnings. Speech -27.6 to -29.9 dB, very even. 4-5.5 kHz at -23 to -31 dB relative to 300-3000 Hz, so not a Bluetooth-type sound.
- **Content:** all 20 clips on their planned cards. Must-say values agree with at least one model in 10/10 clips that have one. No held-out word found.
- **Voice comparison:** done because clip 20 has almost the same words as the first, wrong take of SPK_016 clip 20 (dev). Simple measure: distance between average voice shapes (16 MFCCs, 100-3600 Hz) and median pitch. Two halves of the same speaker differ by 0.2-0.7; the closest two different speaker numbers (013 and 018) differ by 2.8; SPK_016 and SPK_033 by 18.0 (pitch 116 and 221 Hz).
- **What it means:** all 20 clips can be kept for training. No sign that one person recorded under two numbers. This is a rough check, not a speaker-recognition model; microphones differ between collectors.
- **Files:** audio in `data/private/recordings/` (not in git).

## R-029 · Check of SPK_016 (dev), SPK_021, SPK_024 and SPK_031 (train) · CHECK
- **Date:** 2026-12-27 · **Where:** Mac; recorder's audio check, model B (beam 5) and IndicConformer RNNT on all 80 clips; 7 doubtful clips heard again in short pieces with IndicConformer. No human transcripts yet, so no WER.
- **Audio (all labelled quiet, no warnings):**

| Speaker | Length | Speech level | 4-5.5 kHz rel. to 300-3000 Hz |
|---|---|---|---|
| SPK_016 | 278.5 s | -25.6 to -29.7 dB | -21 to -29 dB |
| SPK_021 | 277.8 s | -24.7 to -32.2 dB | -21 to -33 dB |
| SPK_024 | 282.2 s | -22.3 to -29.1 dB | -17 to -28 dB |
| SPK_031 | 261.1 s | -20.4 to -30.0 dB | -44 to -72 dB (narrow, known from R-027) |

- **SPK_016:** clip 20 is wrong. Card DV04-05 (certified copy, சிட்டா, survey number 169/2A), but both models hear a birth certificate with birth year 2006, which is the subject of train card TR27-03. Must be re-recorded. Must-say confirmed in the other 9 clips that have one. Held-out dev words heard by at least one model: EMIS (clips 2, 7), a-register (3, 13), unemployment certificate (6, 15); PDS-502 (19) as "five not two"; TANGEDCO (8) only roughly.
- **SPK_021:** must-say confirmed in 9/10; clip 8 (329/6C) heard as "by six-innu", the C is not certain.
- **SPK_024:** must-say confirmed in 8/10; clip 5 (EMP-503) heard as "E P five zero three"; clip 6 (TN-67535-12569) heard with different digits (6 7 3 5 1 2 5 6 9 and 6 7 3 5 3 5 1 2 5 6 9). Clips 5, 6 and 9 use written-style Tamil ("போடப்பட்டுள்ளது", "என்னிடம் உள்ளது").
- **SPK_031:** must-say confirmed in 10/10; clip 3 sounds like "RGB/RGV 104" instead of REV-104 (not a must-say value).
- **Held-out words (D-022):** none found in the three train speakers.
- **Redone the same evening:** SPK_016 clip 20 (11.2 s, -25.0 dB) now has survey number 169/2A, certified copy and சிட்டா, so its must-say count is 10/10; SPK_021 clip 8 (17.8 s, -27.2 dB) now "three twenty-nine bar six C" and IGR-401 in both models, also 10/10. The lengths and levels in the table are from before the redo.
- **What it means:** all 80 clips are usable. For the doubtful codes the typed text must follow what is said, not the card.
- **Files:** audio in `data/private/recordings/` (not in git).

## R-028 · Check of SPK_023 (train) · CHECK
- **Date:** 2026-12-27 · **Where:** Mac; recorder's audio check, model B (beam 5) and IndicConformer RNNT on all 20 clips; clips 16 and 17 heard again in short pieces with IndicConformer. No human transcripts yet, so no WER.
- **Audio (with the new takes):** 258.9 s, all labelled quiet, no warnings. Speech -28.2 to -34.7 dB: soft, but above the warning limit of -38. 4-5.5 kHz at -17 to -26 dB relative to 300-3000 Hz, so not a Bluetooth-type sound.
- **Content:** all 20 clips on their planned cards. Must-say values agree with at least one model in 10/10 clips that have one.
- **Redone the same day (take 2):** clip 17, first take heard as "fourteen bar sixty" by both models, now "one four bar six D" by both; clip 13, now "agricultural"; clip 14, now "residence certificate" and "DOB" (IndicConformer).
- **Held-out words (D-022):** none found in either model's text.
- **What it means:** all 20 clips can be kept for training, nothing to redo.
- **Files:** audio in `data/private/recordings/` (not in git).

## R-027 · Check of SPK_022 (train) and microphone comparison · CHECK
- **Date:** 2026-12-26 · **Where:** Mac; recorder's audio check, model B (beam 5) and IndicConformer RNNT on all 20 clips. No human transcripts yet, so no WER.
- **Content:** all 20 clips on their planned cards; must-say values agree with at least one model in 10/10 clips that have one; no held-out word found in either model's text.
- **Audio:** 309.2 s, no warnings, good loudness (-19.8 to -24.7 dB). **Narrow sound on all 20 clips:** 4-5.5 kHz at -45 to -72 dB relative to 300-3000 Hz.
- **Comparison (loudest 40 % of frames, average per speaker, 4-4.5 kHz relative to 300-3000 Hz):** SPK_014 -49, SPK_022 -50, SPK_031 -51; the other eight speakers -7 to -25. The three have one collector (vivethasri, Windows); SPK_014 is entered as AirPods, 022 and 031 as built-in laptop mic.
- **What it means:** the sound is cut at about telephone quality. The likely cause is a Bluetooth earphone still chosen as the microphone, but a setting of that laptop is also possible (not confirmed). The words are still understandable, so the clips are usable as phone-like speech; new recordings on that setup should wait until one test clip is checked.
- **Also seen:** SPK_032 is entered as "Android phone", but its clips came from a Mac browser.
- **Files:** audio in `data/private/recordings/` (not in git).

## R-026 · Check of SPK_032 (train) · CHECK
- **Date:** 2026-12-26 · **Where:** Mac; recorder's audio check, model B (beam 5) and IndicConformer RNNT on all 20 clips. No human transcripts yet, so no WER.
- **Audio:** 278.3 s, all labelled quiet, no warnings. Speech -28.9 to -37.4 dB: soft, clips 13 to 18 are close to the warning limit of -38. 4-5.5 kHz at -16 to -26 dB relative to 300-3000 Hz, so not a Bluetooth-type sound.
- **Content:** all 20 clips on their planned cards. Must-say values agree with at least one model in 10/10 clips that have one (clip 9, 318/8A, was re-heard in short pieces).
- **Held-out words (D-022):** none found in either model's text. The typed text will be checked again by `src/p7_freeze.py`.
- **Small differences from the card:** clip 15 has no "village"; clip 3 sounds like "resident certificate", clip 18 like "deserted women".
- **What it means:** all 20 clips can be kept for training, nothing to redo.
- **Files:** audio in `data/private/recordings/` (not in git).

## R-025 · Check of SPK_015 (dev) · CHECK
- **Date:** 2026-12-26 · **Where:** Mac; recorder's audio check on all 20 clips, model B (beam 5) on all 20, IndicConformer RNNT on 10 doubtful clips. No human transcripts yet, so no WER.
- **Audio:** 187.6 s (4.3 to 16.0 s per clip), all labelled quiet, no warnings. Speech -30.5 to -36.1 dB: soft, the warning limit is -38. High sounds are present (4-5.5 kHz at -16 to -23 dB relative to 300-3000 Hz, measured on clips 1-19), so not a Bluetooth-type sound.
- **Content:** all 20 clips on their planned cards. Must-say values agree with at least one model in 10/10 clips that have one.
- **Held-out dev words:** a-register, EMIS and unemployment certificate (2 clips each), PDS-502 and TANGEDCO (1 each) all heard by at least one model.
- **Card words not heard:** RI (clip 1), hostel (clip 6), sub registrar office (clip 20); these are optional words. Clip 9: both models hear "desert" instead of "deserted"; clip 1: both hear "EW" instead of "EWS". The owner listened (2026-12-26): both are said correctly, so these are model errors.
- **What it means:** all 20 clips can be kept, nothing to redo.
- **Files:** audio in `data/private/recordings/` (not in git).

## R-024 · Glossary coverage of the cards and of the clips recorded so far · DATA
- **Date:** 2026-12-25 · **Script:** `src/glossary_coverage.py` (word counts as covered when it is in the card's words, must-say value or situation).
- **Planned:** all 60 speakers 241/241 words; 48 core speakers 241/241; core train clips 224/224 seen words, 204 of them on 5+ clips.
- **Recorded so far (160 clips, 8 speakers):** 185/241 words on the cards (180/224 seen, 5/5 dev_unseen, 0/12 test_unseen because no test speaker has recorded). Train clips only: 131/224 seen words, 11 on 5+ clips.
- **Heard in the audio (model B drafts, nothing typed yet, rough):** 127 different words exactly, 160 with close spellings. Of the words listed on those cards, 51 % found exactly, 66 % with close spellings. A miss can be the speaker skipping the word or the model misspelling it; only typing tells which.
- **What it means:** the design uses every glossary word; the missing 56 come with the remaining speakers. The 17 held-out words are absent from train on purpose (D-022).
- **Files:** `results/glossary_coverage.md`.

## R-023 · Check of SPK_014, 017, 018, 029, 030 (and 031, first 3 clips) · CHECK
- **Date:** 2026-12-25 · **Where:** Mac; `audio_check.py` limits on all 103 clips, model B (beam 5) on all, IndicConformer on 31 doubtful clips. No human transcripts yet, so no WER. No test speakers involved.
- **Data:** 014: 310.0 s, 017: 213.1 s, 018: 234.7 s, 029: 217.6 s, 030: 252.2 s (total 1227.6 s, 5.6 to 21.8 s per clip); 031: 3 clips, 39.9 s, session still open. All labelled quiet.
- **Audio:** no warnings on any clip, no distortion; speech -23 to -31 dB.
- **Content:** all clips on their assigned cards. Must-say values agree with at least one model in 49 of the 50 clips that have one. **SPK_018 clip 17:** card says 313/9B, both models hear "one zero three by nine B" (103/9B).
- **Narrow sound:** SPK_014 (AirPods) and SPK_031 have almost nothing above 4 kHz (-51 to -53 dB at 4-5.5 kHz relative to 300-3000 Hz; the other speakers -8 to -32). This is what a Bluetooth mic gives. SPK_031 is entered as "Windows laptop (built-in mic)", but its sound matches the AirPods pattern (inferred, not confirmed).
- **What it means:** all five complete speakers can be kept. One take to redo (018 clip 17). SPK_014 stays as a phone-call-like speaker; more Bluetooth recordings should be avoided, since the high sounds (s, sh, f) are lost for good.
- **Files:** audio and tables in `data/private/recordings/` (not in git).

## R-022 · Pilot check of SPK_013 (dev) · CHECK
- **Date:** 2026-12-19 · **Where:** Mac; `audio_check.py` on the saved files, model B (beam 5) and IndicConformer RNNT on all 20 clips. No human transcripts yet, so no WER.
- **Data:** 20 clips, 348.4 s (12.0 to 25.2 s each), Windows laptop with built-in mic. Clips 1-13 labelled quiet, 14-20 noisy (old rule, before D-050). Dev speaker; test not touched.
- **Content:** all clips on their assigned cards; must-say values right in all 10 clips that have one. IndicConformer dropped the start of clips 3, 8, 14 and gave nothing for clip 11; model B transcribed all of them, so this is the model, not the audio.
- **Audio:** no warnings, no distortion; speech -26 to -31 dB (about 9 dB lower than SPK_012, above the -38 limit).
- **Background is removed by the laptop:** average level in the pauses is -58 to -81 dB (SPK_012's phone: -44 to -52), and up to 32 % of 20 ms frames are almost digital silence (phone: at most 1 %). The recorder asks the browser not to do this, so it probably happens in the laptop's own sound driver. Clips 14-20 have pauses of -73 to -81 dB: **do not count them as noisy data.**
- **What it means:** the clips are fine to keep. Real-noise clips for test speakers must come from a device that keeps the background (a phone did).
- **Files:** audio and tables in `data/private/recordings/` (not in git).

## R-021 · Pilot check of SPK_012 (dev) · CHECK
- **Date:** 2026-12-19 · **Where:** Mac; `app/recorder/audio_check.py` re-run on the saved files, model B (beam 5) on all clips, IndicConformer on parts of clips 3, 6, 8, 9, 10. No human transcripts yet, so no WER.
- **Data:** 20 clips, 291.7 s (10.8 to 22.9 s each), all quiet room. Dev speaker; test not touched.
- **Audio:** 16 kHz, no warnings on any clip; speech -17 to -22 dB, rough speech-to-background gap 21 to 33 dB, at most 0.01 % samples at full scale. Clips 7 and 18 end while the voice is still loud.
- **Content:** every clip is on its assigned card. Must-say values agree with the model output except **clip 8**: card says 53/6A, both models hear "53 slash 6 7" (both hear "two A" correctly in clip 10). Clip 3 says "verify" where the card word is "approved" (not a must-say).
- **What it means:** the recording setup works; only clip 8 needs listening and probably one new take. About 9 clips use details that appear only in the "Need an idea?" example (D-042 risk), though in the speaker's own wording (judged by eye).
- **Files:** audio and tables in `data/private/recordings/` (not in git).

## R-020 · Extra metrics for the three new Stage 1 models + all-runs table · DEV
- **Date:** 2026-12-14 · **Where:** Mac CPU, `src/score_translit.py` (R-017 rules) and `src/error_analysis.py` (R-015 rules), with the three R-019 systems added. Older systems re-scored too; their numbers are unchanged.
- **Data:** the R-019 dev_heldout outputs (no new decoding). Test untouched.

| System | WER | WER_translit | WER spacing forgiven | Lenient WER (spacing + close spelling) | Close-spelling share of errors % |
|---|---|---|---|---|---|
| Small full FT 208h | 35.63 | 35.15 | 34.63 | 23.0 | 32.7 |
| Medium+LoRA 208h | 34.35 | 33.99 | 33.18 | 21.88 | 32.9 |
| Turbo+LoRA 208h | 33.65 | 33.32 | 32.56 | 20.85 | 34.8 |

**What it means:**
- Writing English in Tamil letters is not an issue for any trained model (translit changes WER by only 0.3–0.5 points).
- About a third of every trained model's errors are close spellings (32.7–34.8 %), the same as B: bigger models do not fix the spelling style of the references.
- The ranking (Turbo < Medium < Small full ≈ B) is the same under WER, CER, WER_translit and lenient WER.
- **All-runs table:** `results/all_runs_summary.md` collects every system and metric in one place (built from the saved files).

- **Files:** `results/translit/summary.json`, `results/error_analysis/summary.json` (in git); `results/translit/rewrites_*.tsv`, `results/error_analysis/*.tsv` (not in git).

## R-019 · Model/method comparison on SPRING dev_heldout (official dev numbers, D-043) · DEV
- **Date:** 2026-12-14 · **Where:** Kaggle Tesla T4, three accounts, code `e8295f4` (`MODE="evaluate"`). Test not touched.
- **Models:** best checkpoint of each R-018 run (Small full fine-tune step 13,482; Medium+LoRA step 13,482; Turbo+LoRA step 17,976), merged (`src/export_merged.py`). **Decoding:** frozen D-035 (beam 5), same as A and B.
- **Data:** all of SPRING `dev_heldout` (2,029 utts, 26,769 words, 15 recording groups).

| Metric | B: Small + LoRA | Small full fine-tune | Medium + LoRA | **Turbo + LoRA** |
|---|---|---|---|---|
| WER | 35.79 | 35.63 | 34.35 | **33.65** |
| CER | 15.56 | 15.52 | 14.80 | **13.97** |
| WER without loop/runaway (diag.) | 35.38 | 34.92 | **33.21** | 33.26 |
| sub / del / ins % | 25.78 / 4.54 / 5.47 | 25.37 / 4.44 / 5.82 | 24.04 / 4.25 / 6.07 | 24.12 / 4.29 / 5.24 |
| English word accuracy | 81.87 | 82.67 | **85.23** | 84.70 |
| Acronym accuracy (Latin) | 54.17 | 41.67 | **59.72** | 48.61 |
| Switch-word error | 28.21 | 27.58 | **25.49** | 25.53 |
| Ending error | 32.93 | 32.49 | 30.06 | **28.84** |
| Civic-term error (38 terms) | 36.84 | 23.68 | **21.05** | 26.32 |
| Loop % / runaway % | 0.59 / 0.05 | 0.54 / 0.15 | 0.79 / 0.20 | 0.59 / 0.15 |

Significance (paired bootstrap over 15 recording groups, 10,000 draws; Holm over these 6 comparisons per metric; negative = second system better):

| Comparison | WER diff [95 % range] | p (Holm) | CER diff [95 % range] | p (Holm) |
|---|---|---|---|---|
| B -> Small full | −0.16 [−0.64, +0.47] | 0.53 (0.53) | −0.04 [−0.44, +0.40] | 0.81 (0.81) |
| B -> Medium | −1.44 [−2.43, −0.17] | 0.031 (0.12) | −0.76 [−1.28, −0.14] | 0.019 (0.057) |
| B -> **Turbo** | **−2.14 [−2.81, −1.42]** | <0.001 (<0.001) | **−1.58 [−2.25, −1.05]** | <0.001 (<0.001) |
| Medium -> Turbo | −0.70 [−1.80, +0.19] | 0.13 (0.26) | −0.82 [−1.61, −0.17] | 0.014 (0.054) |
| Small full -> Medium | −1.27 [−2.51, +0.16] | 0.082 (0.25) | −0.72 [−1.58, +0.20] | 0.12 (0.23) |
| Small full -> Turbo | −1.97 [−3.12, −1.14] | <0.001 (<0.001) | −1.54 [−2.54, −0.83] | <0.001 (<0.001) |

**What it means:**
- **Turbo is the best Stage 1 model:** WER 35.79 -> 33.65, CER 15.56 -> 13.97 vs B, and this holds after the Holm correction. That is about 6 % fewer word errors and 10 % fewer character errors.
- **Medium is a bit better than B** (−1.44 WER), but not certain once we correct for doing 6 comparisons. Medium vs Turbo: no clear winner on WER.
- **LoRA loses nothing vs full fine-tuning** on Small (35.79 vs 35.63, no real difference), while saving a lot of storage (a ~75 MB adapter vs ~3 GB per checkpoint) and fitting bigger models on a T4.
- Bigger models gain only ~1.5–2 WER points: most remaining errors are the spelling/spacing kind from R-015, not lack of model size.
- Small details (acronyms 38–72 cases, civic terms 38) jump around between models; too few items to read much into.
- The Holm family here is the 6 comparisons in this table, chosen after D-043 but before seeing these numbers; the planned "best trained vs best zero-shot" comparison is unchanged.

- **Files:** `results/scores/spring_dev_heldout__S1_s1_train_full_single_{fullft,medium_lr1e-4,turbo}.summary.json` (Kaggle scorer), bootstrap `results/model_comparison/bootstrap_dev_heldout.json`; raw zips `Kaggle_results/p11_eval_{finetune,medium,turbo}/` (not in git); hyp `results/hyp/` and `.utts.tsv` (not in git).

## R-018 · Model/method comparison: training runs on train_full (D-043) · DEV
- **Date:** 2026-12-14 (zips) · **Where:** Kaggle Tesla T4, three accounts; code `d3ca604` (full fine-tune), `fe3dcc0` (Medium, Turbo; trainer unchanged) · **Script:** `src/train_stage1.py` via `notebooks/p11_stage1_training.ipynb` (`MODE="train"`), all status DONE.
- **Setup:** same as model B (R-010) except the one thing compared: train `train_full` (95,860 clips, 208.06 h), single clips, 3 epochs = 17,976 steps, effective batch 16, warmup 500, seed 20261207. Checks on `dev_300` with **greedy** decoding every 2,247 steps; best check kept. Test untouched.

| Run | Model / method | lr | Batch | Sec/step (T4) | Best greedy dev_300 WER (step) | CER at best | Last check WER |
|---|---|---|---|---|---|---|---|
| B (R-010, for comparison) | Small + LoRA r32 | 5e-4 | 8 x 2 | – | 37.86 (17,976) | 16.14 | 37.86 |
| `s1_train_full_single_fullft` | Small, **full fine-tune** | 1e-5 | 8 x 2 | 2.09 | **35.07** (13,482) | 15.11 | 35.31 |
| `s1_train_full_single_medium_lr1e-4` | **Medium** + LoRA r32 | 1e-4 (D-044) | 4 x 4 | 6.40 | **33.28** (13,482) | 13.88 | 33.61 |
| `s1_train_full_single_turbo` | **Large-v3-Turbo** + LoRA r32 | 5e-4 | 4 x 4 | 8.08 | **33.52** (17,976) | 13.59 | 33.52 |

Full fine-tune dev checks (all saved): 43.04, 39.10, 38.60, 36.62, 36.17, **35.07**, 35.26, 35.31. Medium (only the last session's history was saved): 33.28, 33.56, 33.61. Turbo (last session): 36.64, 34.69, **33.52**.

**What it means:**
- All three beat model B on the quick greedy check: Medium −4.6 WER, Turbo −4.3, Small full fine-tune −2.8. Bigger models help a bit; full fine-tuning of Small also helps over LoRA.
- Medium and full fine-tune peaked at step 13,482 (epoch 2.3) and got slightly worse after (start of over-fitting). Turbo was still improving at the very end.
- Costs per step on a T4: Medium is about 3x and Turbo about 4x slower than Small full fine-tuning.
- These are **greedy dev_300** numbers, only for picking the checkpoint. The official comparison needs `MODE="evaluate"` (beam-5 on dev_heldout, same as B's 35.79).
- **Checkpoint storage problem:** the private HF storage filled up (the full fine-tune repo used ~75 GB), so Medium and Turbo checkpoints from their last session were not uploaded. HF has only their session-1 `last` (about step 12,900 / 13,350). Their best checkpoints (Medium step 13,482, Turbo step 17,976) were downloaded from the Kaggle notebook outputs and uploaded to `best/` in their HF repos on 2026-12-14 (step and file sizes checked) after the full fine-tune repo's old checkpoint copies (69.6 GB) were deleted.

- **Files:** `Kaggle_results/p11_results_{finetune,medium,turbo}/` (`history.jsonl`, `best_state.json`, `last_state.json`, `DONE`, `info.json`; not in git). Checkpoints: HF repos `Adi-0202/tanglish-s1-train-full-single-fullft` (best + last), `…-medium-lr1e-4` and `…-turbo` (session-1 last only); Medium/Turbo `best/` uploaded by hand from the Kaggle outputs.

## R-017 · Transliteration-aware WER: how much error is only the writing system? · DEV

- **Date:** 2026-12-12 · **Where:** Mac CPU, seconds. Code `src/translit_match.py` (matcher), `src/score_translit.py` (re-scoring), D-047. No new decoding: reads saved `results/scores/spring_dev_heldout__*.utts.tsv`. Dev only; test untouched.
- **Method:** a hypothesis word in the other script counts as right when (1) the normal alignment already pairs it with the reference word (inside a run of errors), (2) both have the same rough *sound key* (consonant classes, vowels dropped: `school` = `ஸ்கூல்` = SKL), (3) about the same number of syllables (Tamil may add one: `card` -> `கார்டு`), (4) the Tamil word is not on a short hand-checked list of native Tamil words that sound like English ones (`சரி` ~ sir, `அந்த` ~ and, `மேல` ~ male; 42 words). Acronyms are also matched letter by letter (`OTP` = `ஓடிபி`). A Tamil word may cover an English word plus its ending (`school க்கு` = `ஸ்கூலுக்கு`). When the reference word is Tamil and the output English, the key must have >= 3 sounds.
- **Checks of the matcher (by Claude, not people):** 60/60 word pairs used while writing the rules; **42/43 fresh pairs** written before testing (miss: `receipt` / `ரசீது`, a different word). Random English-vs-Tamil word pairs from different clips: 0.34 % match by accident (before the native-word list; many of those were real, e.g. `bus`/`பஸ்`). Spot check of 50 random accepted matches before the last 5 native words were added: IndicConformer about 48/50 look right, model B about 43/50 (wrong ones: native words like `புது` ~ food, `பார்த்து` ~ part, now on the list). So WER_translit is slightly too kind, by a few tenths of a point at most.

| System | WER | WER_translit | points that are only script | English words right % | English right, translit % | matches (ref English / ref Tamil) |
|---|---|---|---|---|---|---|
| Whisper-Small zero-shot | 111.92 | 110.05 | 1.88 | 0.5 | 7.2 | 499 / 0 |
| IndicConformer RNNT | 60.61 | 49.43 | 11.18 | 0.0 | 39.2 | 2678 / 0 |
| IndicConformer CTC | 62.25 | 52.44 | 9.81 | 0.0 | 34.4 | 2351 / 0 |
| Small+LoRA 10h | 51.07 | 50.42 | 0.65 | 71.3 | 73.0 | 121 / 31 |
| Small+LoRA 25h | 47.89 | 47.41 | 0.49 | 75.6 | 76.8 | 81 / 38 |
| Small+LoRA 50h | 41.78 | 41.35 | 0.43 | 77.3 | 78.4 | 74 / 32 |
| Small+LoRA 100h | 38.87 | 38.40 | 0.47 | 79.6 | 80.7 | 75 / 33 |
| B (Small+LoRA 208h) | 35.79 | 35.46 | 0.33 | 81.9 | 82.5 | 45 / 34 |

**What it means (in plain words):**
- **IndicConformer: 11.2 of its 60.6 WER points are only the writing system.** It heard many English words right (`hello`, `insurance`, `bank`, `good morning`) but wrote them in Tamil letters. With this metric its English accuracy goes from 0 % to 39 %; WER 60.6 -> 49.4. Plain WER hides this.
- **Our Whisper models are almost not affected** (B: 35.79 -> 35.46): they already write English in Latin letters, as our writing rule asks. About half of B's few matches are the reverse case: SPRING's reference wrote the English word in Tamil letters (`கொரோனா`, `ஹோட்டல்`) and B wrote it in English, i.e. B was right and the reference broke the rule.
- So model B still beats IndicConformer clearly (35.5 vs 49.4) even when script is forgiven: B's advantage is real hearing, not only script.
- Zero-shot Whisper gains only 1.9 points: its problem is not script but loops and wrong words.
- WER_translit is now one of the metrics in the human rating study (D-045/D-047); the ratings will show whether people agree with it more than with WER.
- **Files:** `results/translit/summary.json`; every accepted match per system in `results/translit/rewrites_*.tsv` (not in git).

## R-016 · IndicConformer-600M zero-shot on SPRING dev (a strong non-Whisper Indian baseline) · DEV

- **Date:** 2026-12-12 · **Where:** Mac (M5, CPU, ONNX runtime 1.20.1), code `src/transcribe_indicconformer.py` (uncommitted at run time, committed with this entry). Model `ai4bharat/indic-conformer-600m-multilingual` (gated, MIT), language `ta`, no training on our data. Real-time factor 0.072 (RNNT, 16 min) / 0.063 (CTC, 14 min).
- **Data:** SPRING `dev_heldout` (2,029 utts, 26,769 words). Scored with `src/score.py` (same scorer as every other row). Test untouched.

| Metric | Whisper-Small zero-shot (R-005) | IndicConformer RNNT | IndicConformer CTC | Model B, Small + LoRA 208 h (R-011) |
|---|---|---|---|---|
| WER | 111.92 | **60.61** | 62.25 | 35.79 |
| CER | 86.74 | 39.37 | 37.44 | 15.56 |
| WER without loops | 86.37 | 60.60 | 62.25 | 35.38 |
| relaxed WER | 111.92 | 60.37 | 62.08 | 35.77 |
| sub / del / ins % | 64.5 / 21.37 / 26.06 | 31.38 / **26.87** / 2.37 | 35.67 / 24.22 / 2.36 | 25.78 / 4.54 / 5.47 |
| English words right % | 0.46 | **0.0** | 0.0 | 81.87 |
| English in Tamil letters % | 0.01 | 0.87 | 0.69 | 0.06 |
| switch-word error | 93.35 | 78.96 | 80.37 | 28.21 |
| non-switch word error | 80.55 | 43.54 | 45.35 | 31.82 |
| Tamil ending after English, error | 99.67 | 99.89 | 99.78 | 32.93 |
| loop % | 16.17 | 0.15 | 0.15 | 0.59 |

_Note (2026-12-28, R-035 / D-065): after the scorer stopped depending on set order, CTC's relaxed WER is 62.09, English in Tamil letters 0.63 % and acronym-any-script 16.67 %; all other numbers in this table are unchanged._

Paired bootstrap over recording groups (15 units, `src/bootstrap.py`): IndicConformer RNNT vs Whisper-Small zero-shot −51.31 WER [−65.84, −39.37], p < 0.001; model B vs IndicConformer RNNT −24.82 [−36.52, −11.44], p < 0.001.
Error types (`src/error_analysis.py`, R-015 rules), RNNT: deleted 39.1 % of errors, wrong language 18.6 %, close spelling 12.4 %, English 11.4 %, other 14.9 %; WER 52.31 with spacing and close spellings forgiven.

**What it means (in plain words):**
- **A ready-made Indian ASR model is far better than zero-shot Whisper on Tanglish** (61 vs 112 WER): it does not loop and knows spoken Tamil well (non-switch word error 44 vs 81).
- **But it gets 0 % of English words "right", because it writes every English word in Tamil letters** (`school` -> `ஸ்கூல்`, `rate` -> `ரேட்`, `weight` -> `வெயிட்`). A reader would understand many of these, yet WER counts them all as errors, and so does our relaxed WER, which only knows acronyms and a small word list. So **our relaxed metric is too narrow**: a metric that matches English written in Tamil letters (transliteration-aware) is needed. Strong evidence for the SLT-Eval paper: the writing system, not the hearing, drives a big part of this model's WER.
- It also **drops many words** (27 % deletions, mostly short fillers like `ஆ` but also content words).
- Fine-tuning Whisper on SPRING (model B) is still clearly better (36 vs 61), on every Tanglish metric.
- **Files:** `results/scores/spring_dev_heldout__indicconformer_{rnnt,ctc}.summary.json`; hyp `results/hyp/` and `.utts.tsv` (not in git); error types in `results/error_analysis/summary.json`, examples `examples_indicconformer.tsv` (not in git).

## R-015 · Error analysis: which word errors are real, and which are spelling / spacing noise · DEV

- **Date:** 2026-12-12 · **Where:** Mac, CPU, 1 s. Code `src/error_analysis.py`. No new decoding: reads the saved per-utterance scores (`results/scores/spring_dev_heldout__*.utts.tsv`, normalised text) of zero-shot Small (R-005), the data-curve models and model B (R-014, R-011). Dev only; test untouched.
- **Method:** every run of wrong words between two correct words (up to 3 words; longer runs are split word by word) gets one type. The types add up exactly to the WER.
  - *spacing*: same letters, only the spaces differ (`வச்சு தான்` -> `வச்சுதான்`, `check up` -> `checkup`)
  - *close spelling*: letters differ by at most 30 % (`இப்போ` -> `இப்ப`, `இல்லை` -> `இல்ல`, `மத்தவங்கலுக்கு` -> `மத்தவங்களுக்கு`). Can be harmless (spoken vs written form, reference typo) **or** a real change (`அந்த` -> `இந்த`, `தரும்` -> `தருவோம்`): an upper bound for "harmless".
  - *wrong language*: a Tamil word came out as an English word or the reverse (`சேவல்` -> `travel`): real error
  - *english*: an English reference word is wrong; *deleted* / *inserted*; *other*: a different word

| Model | WER | spacing forgiven | + close spelling forgiven | spacing % | close spelling % | wrong language % | english % | deleted % | inserted % | other % |
|---|---|---|---|---|---|---|---|---|---|---|
| zero-shot | 111.92 | 111.79 | 104.30 | 0.1 | 6.7 | 15.3 | 3.1 | 17.4 | 22.6 | 34.6 |
| 10 h | 51.07 | 50.49 | 36.97 | 1.1 | 26.5 | 6.6 | 9.2 | 7.4 | 11.2 | 38.0 |
| 25 h | 47.89 | 47.25 | 33.76 | 1.3 | 28.2 | 5.9 | 8.9 | 6.9 | 13.8 | 35.0 |
| 50 h | 41.78 | 40.92 | 28.62 | 2.1 | 29.4 | 6.0 | 9.9 | 6.7 | 9.1 | 36.8 |
| 100 h | 38.87 | 37.82 | 25.88 | 2.7 | 30.7 | 5.4 | 9.4 | 7.2 | 9.7 | 34.9 |
| B (208 h) | 35.79 | 34.75 | 23.16 | 2.9 | 32.4 | 5.2 | 9.2 | 6.6 | 8.5 | 35.2 |

(% columns = share of all word errors.)

Model B by clip length (WER, ref words): 0–2 s 37.1 (928), 2–4 s 42.6 (2,387), 4–8 s 40.8 (5,046), 8–15 s 33.4 (17,245), 15 s+ 35.0 (1,163). By recording kind: CRESC_C 66.9 (1,418), IN 47.0 (5,333), SHA1P_C 31.6 (9,621), SHA1P_M 29.6 (10,397).

Reference noise in SPRING itself (train_pool text): **1,887 word pairs are written both split and joined** (63,646 split vs 59,591 joined occurrences), e.g. `மட்டும் தான்` 532x vs `மட்டும்தான்` 593x, `அது தான்` 231x vs `அதுதான்` 503x. Likely reference typos (ref word seen <= 2x in 208 h, model's word >= 20x, close spelling): 136 cases, 0.51 WER points for B (a lower bound; e.g. `னல்லா` for `நல்லா`).

**What it means (in plain words):**
- **About a third of model B's "errors" are spelling-level differences**, mostly spoken vs written forms of the same Tamil word, which SPRING writes inconsistently. Forgiving them takes WER from 35.8 to 23.2. Some of these are real meaning changes, so the true "harmless" share is somewhere below that; the human rating study is what will settle it.
- **The better the model, the more of its WER is spelling noise** (7 % of errors at zero-shot -> 32 % at 208 h). So WER increasingly measures disagreement about spelling, not understanding: the core argument for the SLT-Eval paper.
- Even the references disagree with themselves on spacing for 1,887 common word pairs, so a perfect model cannot reach 0 WER on SPRING.
- The really wrong part (other + wrong language + deleted + inserted + english) is still about 2/3 of errors, i.e. about 23 WER points for B.
- Spontaneous conversation (CRESC_C, 67 WER) is far harder than read/prompted speech (~30); very short clips are harder than long ones.
- **Files:** `results/error_analysis/summary.json` (all numbers above), `examples_B.tsv` (up to 40 examples per type) and `top_subs_B.tsv` (most common single-word swaps); the two `.tsv` files are not in git, like the other per-utterance files.

## R-014 · Data-size curve: Whisper-Small + LoRA trained on 10 / 25 / 50 / 100 / 208 h of SPRING · DEV
- **Date:** 2026-12-09 · **Where:** Kaggle Tesla T4 (account 1), training code `da83d7f`, evaluation code `da83d7f` (100 h: `3d0eedf`, same scoring). All runs status DONE, no divergence.
- **Recipe (identical for every point, D-043):** Whisper-Small + LoRA r=32, lr 5e-4, single clips, 3 epochs, batch 8 x 2, best greedy dev_300 checkpoint, then frozen beam-5 decoding (D-035) on all of `dev_heldout` (2,029 utts). 10 h re-run with 3 epochs (`RUN_TAG="3ep"`); 208 h = model B (R-011); 0 h = zero-shot (R-005). Test untouched.

| Train data | WER | CER | English word acc | Acronym acc | Switch err | Non-switch err | Ending err | Civic err | Loop % | Best dev_300 greedy WER |
|---|---|---|---|---|---|---|---|---|---|---|
| 0 h (zero-shot) | 111.92 | 86.74 | 0.46 | 1.39 | 93.35 | 80.55 | 99.67 | 100.0 | 16.17 | – |
| 10 h | 51.07 | 23.33 | 71.28 | 30.56 | 40.33 | 44.82 | 50.50 | 50.00 | 1.28 | 48.87 |
| 25 h | 47.89 | 22.42 | 75.58 | 33.33 | 36.11 | 40.77 | 44.53 | 57.89 | 1.53 | 45.14 |
| 50 h | 41.78 | 18.82 | 77.32 | 36.11 | 33.20 | 37.38 | 40.44 | 47.37 | 0.59 | 41.94 |
| 100 h | 38.87 | 17.26 | 79.56 | 38.89 | 30.53 | 34.41 | 37.57 | 36.84 | 1.03 | 38.70 |
| **208 h** | **35.79** | **15.56** | **81.87** | **54.17** | **28.21** | **31.82** | **32.93** | 36.84 | 0.59 | 37.86 |

Each step vs the next smaller set (paired bootstrap over 15 recording groups, `src/bootstrap.py`):

| Step | WER change [95 % range], p | CER change [95 % range], p |
|---|---|---|
| 10 -> 25 h | −3.18 [−6.38, +0.06], p 0.054 (**not significant**) | −0.91 [−2.80, +1.06], p 0.33 (not significant) |
| 25 -> 50 h | −6.12 [−10.50, −2.90], p < 0.001 | −3.60 [−6.34, −1.36], p < 0.001 |
| 50 -> 100 h | −2.91 [−3.91, −1.83], p < 0.001 | −1.57 [−2.38, −0.86], p < 0.001 |
| 100 -> 208 h | −3.07 [−4.02, −2.12], p < 0.001 | −1.70 [−2.61, −0.91], p < 0.001 |

**What it means:**
- **The first 10 hours do most of the work:** WER 112 -> 51. Whisper already knows Tamil and English; a little Tanglish data teaches the style (English in Latin script, spoken Tamil, no loops).
- **After that, more data keeps helping steadily and has not stopped at 208 h:** every doubling from 25 h on gives a real ~3 WER gain (about 3 points per doubling). So more Tanglish data would still help; SPRING is not "too much".
- 10 -> 25 h is not a clear gain (within noise).
- English-word accuracy, switch error and ending error all improve with every step; acronyms jump most at the last step (39 -> 54 %).
- Civic-term error (only 38 terms in dev) is noisy; Stage 2 targets it.

- **Files:** `results/scores/spring_dev_heldout__B_s1_train_{10h_single_3ep,25h_single,50h_single,100h_single}.summary.json` (re-scored on Mac from the Kaggle hyps; identical to Kaggle's), raw zips `Kaggle_results/data curve/`, unzipped `Kaggle_results/data_curve/` (not in git).

## R-013 · Stage 1 comparison, session 1: Medium + LoRA diverged; Turbo + LoRA on track · DEV
- **Date:** 2026-12-09 · **Where:** Kaggle Tesla T4 (accounts 2 and 3), code `da83d7f`, `MODE="train"`, train_full, single clips, batch 4 x 4, lr 5e-4, 3 epochs planned (17,976 steps). Each session stopped at the 11 h limit (PAUSED).
- **Data:** train SPRING `train_full`; dev checks on `dev_300`, greedy. Test untouched.

| Run | Step | Dev WER | Dev CER | Train loss (25-step mean) |
|---|---|---|---|---|
| Medium | 2,247 | 100.91 | 188.57 | loss 0.37 at step 1,100, then **1.18 at 1,125, 5.82 at 1,200** |
| Medium | 4,494 | 101.89 | 82.26 | ~2.1 |
| Medium | 6,741 | 99.38 | 76.91 | ~1.78 |
| Turbo | 2,247 | 48.94 | 20.61 | 0.46 |
| Turbo | 4,494 | **43.49** | 18.45 | ~0.39 |
| *Small (model B, R-010) for reference* | *4,494* | *44.07* | *19.78* | |

**What it means:**
- **Medium diverged at step ~1,125:** it was learning well (loss 0.37, lower than Small at that point), then the loss jumped ~15x and never recovered; outputs became loops / single words. Learning rate 5e-4 is too high for Medium. This run is discarded (not a result); restart with lr 1e-4 (D-044).
- **Turbo is healthy:** after 4,494 steps it matches Small at the same step (43.49 vs 44.07). Slower than the speed test suggested: 4,650 steps in 11 h, so ~3 more sessions to finish.

- **Files:** `Kaggle_results/p11_results_medium_session1/`, `Kaggle_results/p11_results_turbo_session1/` (history.jsonl, state files; not in git).

## R-012 · Speed test: Medium + LoRA and Large-v3-Turbo + LoRA on T4 · CHECK
- **Date:** 2026-12-08 · **Where:** Kaggle Tesla T4 (accounts 2 and 3), code `da83d7f`, `MODE="speedtest"` (60 steps, first 5 not timed), single clips, train_10h. Batch 8 x 2 ran out of memory; 4 x 4 (same effective batch 16) worked.
- **Source:** printed notebook output pasted by the owner (no zip yet).

| Model + LoRA | s/step | h audio per GPU h | 1 epoch of 208 h | 3 epochs |
|---|---|---|---|---|
| Small (R-008 repeat, 8 x 2) | 2.23 | 55.17 | 3.8 GPU h | ~11.3 GPU h |
| Medium (4 x 4) | 6.22 | 19.81 | 10.5 GPU h | 31.5 GPU h |
| Turbo (4 x 4) | 7.72 | 15.95 | 13.0 GPU h | 39.1 GPU h |

**What it means:** Medium trains ~2.8x slower than Small and Turbo ~3.5x slower (Turbo's encoder is as big as Large). 3 epochs on 208 h needs 3 Kaggle sessions for Medium and 4 for Turbo, i.e. more than one account's weekly GPU quota (30 h), so each finishes in the second week.

## R-011 · Model B (Stage 1 LoRA on SPRING) vs zero-shot Whisper-Small on SPRING dev_heldout · DEV
- **Date:** 2026-12-08 · **Where:** Kaggle Tesla T4, code `ef60f52` (`MODE="evaluate"`; zip named `p11_results_test.zip` but it scored **dev_heldout only**, test not touched)
- **Model B:** best adapter of R-010 (step 17,976) merged into Whisper-Small (`src/export_merged.py`). **Decoding:** frozen D-035 (`ta`, transcribe, beam 5, max 225 tokens), same as baseline A (R-005).
- **Data:** all of SPRING `dev_heldout` (2,029 utts, 26,769 words, 15 recording groups).

| Metric | A: Whisper-Small zero-shot | **B: Stage 1 LoRA** |
|---|---|---|
| WER | 111.92 | **35.79** |
| CER | 86.74 | **15.56** |
| WER relaxed / CER relaxed | 111.92 / 86.74 | 35.77 / 15.51 |
| sub / del / ins % | 64.50 / 21.37 / 26.06 | 25.78 / 4.54 / 5.47 |
| English word accuracy | 0.46 | **81.87** |
| Acronym accuracy (Latin / any script) | 1.39 / 1.39 | 54.17 / 58.33 |
| Switch-word error / non-switch error | 93.35 / 80.55 | **28.21** / 31.82 |
| Ending error (Tamil ending after English) | 99.67 | **32.93** |
| Ending error with stem right | 0.11 | 18.12 |
| Civic-term error (38 terms, all seen) | 100.0 | 36.84 |
| Loop % / runaway % | 16.17 / 7.20 | **0.59 / 0.05** |
| WER without loop/runaway (diag., D-036) | 86.37 (1,701 utts) | 35.38 (2,017 utts) |

Significance (paired bootstrap over 15 recording groups, `src/bootstrap.py`): B − A WER **−76.13** [−89.11, −63.13], p < 0.0001; CER **−71.19** [−89.61, −52.39], p < 0.0001. Both real.

**What it means:**
- **Stage 1 works: WER 112 -> 36 (about 3x fewer errors), CER 87 -> 16.** This is the main Stage 1 result (dev). The test number comes once at the end.
- **The Tanglish problems are mostly fixed:** English words go from almost never right (0.5 %) to 82 % right; errors at language switches drop from 93 to 28 %; the Tamil ending after an English word from 100 % wrong to 33 %.
- **Looping is gone** (16 % -> 0.6 %), so almost all remaining errors are real recognition errors, not hallucinations.
- Beam-5 on full dev_heldout (35.79) is a bit better than the greedy dev_300 check (37.86, R-010), as expected.
- Weak spots for Stage 2: acronyms (54 % right) and civic terms (37 % error); the e-Sevai recordings target exactly these.

- **Files:** `results/scores/spring_dev_heldout__B_s1_train_full_single.summary.json` (re-scored on Mac from the Kaggle hyp; WER/CER identical to Kaggle's), raw zip `Kaggle_results/p11_eval/` (not in git); hyp `results/hyp/` and `.utts.tsv` (not in git).

## R-010 · P11 full Stage 1 training (model B candidate): train_full, single clips, 3 epochs · DEV
- **Date:** 2026-12-08 · **Where:** Kaggle Tesla T4, code `595b8d4`, one session (10.51 h, status DONE) · **Script:** `src/train_stage1.py` via `notebooks/p11_stage1_training.ipynb` (`MODE="train"`)
- **Setup:** Whisper-Small + LoRA r=32 / alpha 64, lr 5e-4 (warmup 500, linear decay to 0), batch 8 x 2, 3 epochs = 17,976 steps (D-040, D-041), seed 20261207.
- **Data:** train on SPRING `train_full` (95,860 clips, 208.06 h); model checks on `dev_300` with **greedy** decoding every 2,247 steps. Test untouched.

| Step | Epoch | Dev WER | Dev CER | Mean train loss (since last check) |
|---|---|---|---|---|
| 2,247 | 0.4 | 49.84 | 22.80 | 0.474 |
| 4,494 | 0.8 | 44.07 | 19.78 | 0.369 |
| 6,741 | 1.1 | 42.35 | 18.02 | 0.338 |
| 8,988 | 1.5 | 40.68 | 17.73 | 0.297 |
| 11,235 | 1.9 | 39.75 | 16.54 | 0.284 |
| 13,482 | 2.3 | 38.17 | 16.31 | 0.243 |
| 15,729 | 2.6 | 37.88 | **15.74** | 0.226 |
| **17,976** | **3.0** | **37.86** | 16.14 | 0.213 |

**What it means:**
- **Full data helps a lot:** best greedy dev WER 37.86 vs 50.20 with 10 h (R-009) and ~110 zero-shot (R-005, beam-5).
- **The model has stopped improving, so no more training is needed.** The last check is "best" only by 0.02 WER (37.88 -> 37.86), well inside the noise of 300 utterances, and CER got slightly worse (15.74 -> 16.14). Gains per check shrank: -5.8, -1.7, -1.7, -0.9, -1.6, -0.3, -0.02. Train loss still falls (drops at each new epoch = starting to memorise), dev doesn't.
- The best checkpoint (step 17,976) becomes **model B**; its official dev number comes from `MODE="evaluate"` (beam-5, dev_heldout).

- **Files:** `Kaggle_results/p11_fulltrain/` (`history.jsonl`, `best_state.json`, `last_state.json`, `DONE`, `info.json`; not in git). Adapter in private HF repo `Adi-0202/tanglish-s1-train-full-single`.

## R-009 · P11 safety check: 10 h training, packed vs single clips, 5 epochs · DEV
- **Date:** 2026-12-07 · **Where:** Kaggle Tesla T4 (two accounts in parallel), code `3a07ad6` · **Script:** `src/train_stage1.py` via `notebooks/p11_stage1_training.ipynb` (`MODE="train"`)
- **Setup:** Whisper-Small + LoRA r=32 / alpha 64, lr 5e-4, batch 8 x 2 (effective 16), 5 epochs, seed 20261207. Packed: 1,763 samples, 555 steps. Single: 4,656 clips, 1,455 steps.
- **Data:** train on SPRING `train_10h`; model checks on `dev_300` with **greedy** decoding (not the frozen beam-5; that comes in `MODE="evaluate"`). Test untouched.

Dev_300 greedy WER / CER at each check:

| Packed step (epoch) | WER | CER | | Single step (epoch) | WER | CER |
|---|---|---|---|---|---|---|
| 69 (0.6) | 65.96 | 31.88 | | 181 (0.6) | 58.22 | 27.15 |
| 138 (1.2) | 56.60 | 27.90 | | 362 (1.2) | 53.78 | 24.18 |
| 207 (1.9) | 53.16 | 23.81 | | 543 (1.9) | 53.76 | 24.60 |
| 276 (2.5) | 60.18 | 29.14 | | 724 (2.5) | 53.43 | 24.03 |
| 345 (3.1) | 53.31 | 23.66 | | 905 (3.1) | 50.27 | 22.75 |
| **414 (3.7)** | **52.04** | 22.96 | | **1086 (3.7)** | **50.20** | 23.36 |
| 483 (4.4) | 52.88 | 23.45 | | 1267 (4.4) | 50.68 | 22.62 |
| 555 (5.0, end) | 53.47 | 24.25 | | 1455 (5.0, end) | 50.39 | 22.65 |

Training loss (last logged): packed 0.158, single 0.134. Total run time incl. 9 dev checks: packed 0.68 h, single 1.17 h.

**What it means:**
- **Fine-tuning works, and fast:** only 10 h of SPRING takes dev WER from ~110 % (zero-shot Small, beam-5, R-005) to ~50 % (greedy). The decoding differs, so the exact gain is measured later with beam-5, but the size of the drop is clear.
- **Single clips beat packed by ~1.8 WER** (best 50.20 vs 52.04), and the single curve is smoother (packed jumped to 60.18 at epoch 2.5). Not tested for significance (300 utts, one seed); part of the gap may be that packed made 2.6x fewer updates.
- **Both peak at ~3.7 epochs, then flatten** (loss keeps falling, dev WER doesn't): on 10 h the model starts to memorise after ~4 passes. With all 208 h, each epoch is 20x more data, so 2–3 epochs is enough.
- Decision: full Stage 1 run uses **single clips** (D-040).

- **Files:** `Kaggle_results/p11_10h_packed/`, `Kaggle_results/p11_10h_single/` (`history.jsonl`, `best_state.json`, `last_state.json`, `info.json`; not in git). Adapters in private HF repos `Adi-0202/tanglish-s1-train-10h-{packed,single}`.

## R-008 · P11 training speed test: packed vs single clips · CHECK
- **Date:** 2026-12-07 · **Where:** Kaggle Tesla T4, code `3a07ad6` · **Script:** `src/train_stage1.py --speedtest 60`
- **Setup:** Whisper-Small + LoRA r=32 (7.08 M trainable params, 2.8 %), fp16, batch 8 x 2 accumulation (effective 16; batch 16 x 1 ran out of memory on the 15 GB T4). First 5 steps not timed.
- **Data:** SPRING `train_10h` (packed: 1,763 samples of <= 30 s; single: 4,656 clips). Dev/test not used.
- **Repeat (2026-12-07, code `595b8d4`, run by mistake with MODE still "speedtest"):** packed 2.43 s/step, 138.98 h audio per GPU hour; single 2.23 s/step, 55.17 h (data wait 0 %). Same picture as the first run. Source: notebook output `spring-speech-processing.ipynb` (owner's Downloads, not in git).

| Mode | s / step | Audio hours per GPU hour | Data waiting | 1 epoch of 10 h | 25 h | 50 h | 100 h | 208 h (full) |
|---|---|---|---|---|---|---|---|---|
| **Packed** | 2.61 | **129.5** | 0 % | 5 min | 12 min | 23 min | 46 min | **96 min** |
| Single clips | 2.48 | 49.6 | 0 % | 12 min | 30 min | 60 min | 121 min | 252 min |

Training loss after 60 steps: packed 0.60, single 0.63 (both falling; not a quality measure).

**What it means:** packing makes training **2.6x faster** at the same cost per step, because single clips (~8 s) waste most of
Whisper's fixed 30 s input on padding. With packing, **all 208 h of SPRING x 3 epochs takes ~4.8 GPU hours** (plus ~30–40 min
of dev checks), which fits in one Kaggle session and in the weekly quota. So D-024's target (train on all of SPRING) is affordable.
Loading audio is not a bottleneck (0 % waiting). Whether packing changes *accuracy* is not shown here.
- **Files:** `Kaggle_results/p11_speedtest/` (not in git): `speedtest_*/speedtest_*.json`, `history.jsonl`.

## R-007 · P10 zero-shot baselines on SPRING test (Small, Medium, Large-v3-Turbo) · REPORTABLE
- **Date:** 2026-12-07 · **Where:** Kaggle Tesla T4, code commit `177296a` (`RUN_DEV=False`, `RUN_TEST=True`) · logged in `logs/test_access_log.md` before running.
- **Data:** Small on all of `test_heldout` (2,368 utts, 24 recording groups, 5.5 h); all three on `test_300` (fixed 300 of test_heldout, seed 20261206; same IDs on Mac and Kaggle, checked). Nothing was tuned on these.
- **Settings:** frozen decoding (D-035): `ta`, transcribe, beam 5, max 225 new tokens; no training.

**Main baseline (paper row "Whisper-Small zero-shot", SPRING test column):** Small on full test_heldout:
**WER 101.32 %, CER 73.04 %** (relaxed 101.32 / 73.05), sub/del/ins 62.63 / 20.31 / 18.38, English word acc 0.17 %,
switch-word err 92.69 vs non-switch 78.79, ending err 100.0, loop 15.33 %, runaway 6.04 %, WER without loop/runaway 83.42
(2,002 utts; diagnostic, D-036). 69.1 min on T4 (RTF 0.21).

Same 300 test utterances (fair model comparison):

| Model | WER | WER relaxed | CER | sub / del / ins % | English word acc | switch err | non-switch err | ending err | loop % | runaway % | other script % | WER no-loop (diag.) | T4 min |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Small | 101.12 | 101.12 | 71.04 | 63.73 / 19.35 / 18.05 | 0.0 | 91.53 | 79.86 | 100.0 | 14.33 | 5.33 | 0.0 | 84.15 (257) | – |
| **Medium** | **94.96** | **94.96** | **61.34** | 54.69 / 19.95 / 20.32 | 2.88 | 86.90 | 69.98 | 99.15 | 11.0 | 5.33 | 0.0 | 76.33 (267) | 21.5 |
| Turbo | 101.15 | 101.15 | 70.37 | 62.97 / 19.82 / 18.35 | 3.85 | 92.31 | 79.17 | 100.0 | 19.67 | 5.0 | 4.0 | 81.39 (241) | 6.0 |

Significance (paired bootstrap over 24 recording groups, 10,000 draws, `src/bootstrap.py`), B − A with A = Small:

| Comparison | Metric | Difference | 95 % range | p | Holm (4 tests) |
|---|---|---|---|---|---|
| Medium − Small | CER | −9.70 | [−16.66, −3.59] | 0.0012 | **significant** (0.0048) |
| Medium − Small | WER | −6.16 | [−12.55, +0.66] | 0.0792 | not significant |
| Turbo − Small | CER | −0.67 | [−8.87, +10.55] | 0.8474 | not significant |
| Turbo − Small | WER | +0.02 | [−10.82, +15.36] | 0.9530 | not significant |

**What it means:**
- **This is the official "before" number:** off-the-shelf Whisper-Small gets WER ~101 % / CER ~73 % on held-out Tanglish speech. Every fine-tuned model must beat it on this same test.
- Test is a little easier than dev (WER 101 vs 110–112) but tells the same story: almost every English word is lost (0–4 % right), errors are worst at language switches, and the Tamil ending after an English word is essentially never right.
- **A bigger model does not solve it.** Medium (3× bigger) is better only on characters (CER −9.7, real); its WER gain is not statistically clear. Turbo (fastest, much bigger) is no better than Small. So the gap is a *data* problem (no Tanglish training), not a model-size problem; this justifies fine-tuning Small.
- 11–20 % of outputs still loop; without them WER would be ~76–84 % (diagnostic only).

- **Files:** `results/scores/spring_test_heldout__A_whisper_small.summary.json`, `spring_test_300__{A_whisper_small,whisper_medium,whisper_large_v3_turbo}.summary.json` (re-scored on Mac from the Kaggle outputs; WER identical to Kaggle's). Raw zip: `Kaggle_results/p10_test/` (not in git); hyps `results/hyp/` and `.utts.tsv` (not in git).

## R-005 · P10 zero-shot baselines on SPRING dev (Small, Medium, Large-v3-Turbo) · DEV
- **Date:** 2026-12-06 · **Where:** Kaggle, Tesla T4, code commit `09b950a` · **Notebook:** `notebooks/p10_zero_shot_baselines.ipynb`
- **Models:** `openai/whisper-small` (model A), `whisper-medium`, `whisper-large-v3-turbo`; no training.
- **Data:** Small on all of `dev_heldout` (2,029 utts); all three on `dev_300` (fixed 300-utt subset of dev_heldout, seed 20261206). Test untouched.
- **Settings:** frozen decoding (D-035): `ta`, transcribe, beam 5, max 225 new tokens.

Same 300 utterances (fair comparison):

| Model | WER | WER relaxed | CER | sub / del / ins % | English word acc | Eng. in Tamil letters % | switch-word err | non-switch err | ending err | loop % | runaway % | other script % | WER without loop/runaway (diag.) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Small | 109.60 | 109.60 | 76.91 | 63.88 / 20.22 / 25.50 | 1.08 | 0.0 | 92.01 | 79.27 | 99.22 | 15.0 | 8.0 | 0.0 | 84.96 (255 utts) |
| **Medium** | **102.58** | **102.55** | **74.05** | 58.61 / 19.67 / 24.30 | 0.69 | 0.1 | 90.25 | 70.96 | 100.0 | 16.67 | 7.0 | 0.0 | 78.12 (249 utts) |
| Turbo | 110.03 | 108.55 | 87.80 | 62.64 / 20.94 / 26.45 | **10.93** | 2.56 | 91.32 | 78.85 | 100.0 | 19.67 | 6.0 | 3.33 | 80.99 (241 utts) |

Small on the full dev_heldout (2,029 utts): **WER 111.92, CER 86.74**, relaxed 111.92, sub/del/ins 64.5 / 21.37 / 26.06,
English acc 0.46, switch err 93.35 vs non-switch 80.55, ending err 99.67, loop 16.17 %, runaway 7.2 %, WER without
loop/runaway 86.37 (1,701 utts).

Speed on T4: Small 60.2 min for 2,029 utts (real-time factor 0.27), Medium 19.6 min for 300 (0.557), Turbo 5.8 min for 300 (0.165).

**What it means:**
- **No off-the-shelf Whisper can do Tanglish.** All WERs are above 100 %: the models get most words wrong *and* add extra ones. Even the best (Medium) has CER 74 %: about 3 of every 4 characters wrong.
- **Bigger is only a little better.** Medium beats Small by ~7 WER points but is 2× slower; Turbo is fastest but not better overall. This is why we fine-tune the small model instead of using a big one.
- **English is the core failure.** Small and Medium get ~1 % of English words right (they turn them into Tamil-sounding words). Turbo gets 11 %, but often writes them in Tamil letters (`கண்டிஷன்`).
- **Errors are worst at language switches** (90–92 % vs 71–79 % elsewhere), and the Tamil ending after an English word is almost never right (99–100 %). This is exactly what the paper's Tanglish metrics are meant to show.
- **Hallucination is big:** 15–20 % of outputs loop (repeat a phrase), 6–8 % run far longer than the speech. These utterances cause ~40 % of all errors; without them WER would be ~78–86 %. The main WER still counts them (D-036: the no-loop WER is a diagnostic only).
- Short clips (1–2 words) give extreme WER because one hallucinated phrase is many inserted words.
- These are the "before" numbers. Stage 1 (SPRING fine-tuning, P11) must beat them.

- **Files:** `results/scores/spring_dev_heldout__A_whisper_small.summary.json`, `spring_dev_300__A_whisper_small.summary.json`, `spring_dev_300__whisper_medium.summary.json`, `spring_dev_300__whisper_large_v3_turbo.summary.json` (re-scored on Mac from the Kaggle outputs; WER identical to Kaggle). Raw Kaggle zip: `Kaggle_results/p10_v1/` (not in git); hypotheses `results/hyp/` and per-utterance `.utts.tsv` (not in git).

## R-004 · Zero-shot Whisper-Small on 40 SPRING dev clips · CHECK
- **Date:** 2026-12-06 · **Where:** MacBook (mps) · **Model:** `openai/whisper-small`, no training (model A)
- **Data:** first 40 utterances of `dev_300` (306 reference words). Dev only; test untouched.
- **Settings:** language `ta`, transcribe, beam 5, max 225 new tokens (`src/transcribe.py`); scored with `src/score.py --partial`.

| WER | CER | WER relaxed | sub % | del % | ins % | English word acc | switch-word err | non-switch err | loop % |
|---|---|---|---|---|---|---|---|---|---|
| 109.5 | 79.8 | 109.5 | 75.2 | 16.0 | 18.3 | 0.0 | 95.7 | 89.9 | 5.0 |

**What it means:** the pipeline (decode → score) works end to end. Untrained Whisper-Small almost completely fails on
conversational Tamil: it writes **formal written Tamil** (`இருக்கிறது`, `நாம்`) where people speak colloquially
(`இருக்கு`, `நம்ம`), and got **none** of the 27 English words right. Errors are high everywhere, slightly higher at
switch points (95.7 vs 89.9 %). Only 40 clips: a sanity check, not a result; the full dev/test numbers come from P10 (R-005+).
- **Files:** `results/scores/dev_check__A_whisper_small_first40.summary.json` (+ `.utts.tsv`, not in git), `results/hyp/A_whisper_small__spring_dev300_first40.tsv` (not in git).

## R-003 · Domain gap: e-Sevai glossary terms in SPRING · DATA
- **Date:** 2026-12-06 · **Script:** `src/spring_corpus_stats.py` · **Data:** SPRING `train_pool` (95,860 utterances, 208 h), exact spelling after normalization.

| Glossary terms ever occurring | Acronyms ever occurring | Total term occurrences in 208 h | Unseen (test/dev) terms occurring |
|---|---|---|---|
| **84 of 241 (35 %)** | **10 of 35** | 2,300 (mostly college, photo, website, payment, aadhaar) | **0** |

**What it means:** 65 % of the e-Sevai words never appear even once in 208 hours of public Tanglish, including all
certificate names (EWS, legal heir, nativity), pensions, and every REV service code. A model trained only on SPRING
cannot be expected to know them. This is the main motivation for our dataset. Also confirms the unseen-word test is
clean: no unseen word is in SPRING training data.
- **Files:** `results/spring_corpus_stats.md` (section "Domain gap").

## R-002 · SPRING code-mixing description (A1) · DATA
- **Date:** 2026-12-06 · **Script:** `src/spring_corpus_stats.py` · **Data:** cleaned transcripts, normalized.

| Measure | train_pool | dev_heldout |
|---|---|---|
| utterances / hours | 95,860 / 208.1 | 2,029 / 3.7 |
| words per second | 1.92 | 2.00 |
| English words (% of Tamil+English words) | 14.6 | 25.4 |
| utterances with any English | 56.2 % | 64.5 % |
| CMI (all utterances / mixed only) | 12.0 / 22.9 | 16.1 / 27.8 |
| language switches per utterance (all / mixed) | 2.7 / 5.2 | 3.5 / 6.0 |
| numbers written as digits (% of words) | 0.01 | 0.00 |
| Tamil endings right after English | 36,350 | 905 |

**What it means:** SPRING really is Tanglish (more than half of the sentences mix languages; ~5 switches in a mixed
sentence), so it is a good Stage 1 base. The most common endings after English are ஆ (10,265) and ல (9,888), then
க்கு. Numbers are almost never written as digits in SPRING, while our e-Sevai data is full of numbers and codes:
another gap our data must fill. dev_heldout is more mixed than train (25 % vs 15 % English words), so dev scores are
on a slightly harder mix.
- **Files:** `results/spring_corpus_stats.md`.

## R-001 · Card coverage and leak checks (P4) · DATA
- **Date:** 2026-12-03 · **Script:** `src/make_cards.py` · 600 cards (train 400, dev 100, test_main 70, test_unseen 30), each used by 2 speakers.
- Seen glossary words used ≥ 5 times in train clips: **214/224** (48 core speakers), **220/224** (all 60). *(First card version. After the later card fixes the current numbers are 204/224 and 217/224, see `results/card_checks.md`.)*
- Leak checks **PASS**: templates disjoint by pool, no shared situations, each unseen word only in its own pool, no unseen word in SPRING train_pool.

**What it means:** almost every civic word is practised often enough in training, and the test is clean.
- **Files:** `results/card_checks.md`.

## R-000 · SPRING-INX cleaning and splits (P8) · DATA
- **Date:** 2026-12-02 · **Script:** `src/spring_prepare.py` (seed 20261202).
- 106,143 utterances, 225.7 h → **kept 102,462 utterances, 222.1 h** (dropped: empty text 0.56 h, text too short for audio 2.94 h, too short 0.04 h, text too long 0.12 h).
- Recording-disjoint splits: **train_pool 208.1 h**, **dev_heldout 3.7 h** (15 groups), **test_heldout 5.5 h** (24 groups, main SPRING test), eval_official 5.0 h (comparison only).
- Whisper label length: median 87 tokens, 95th percentile 197, max 342.

**What it means:** official SPRING splits share recordings between train and test, so we made our own splits with no
recording in two sets; otherwise test scores would be inflated by voices the model has heard.
- **Files:** `results/spring_prep_stats.md`.
