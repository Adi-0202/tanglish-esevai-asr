# All runs: one summary table

Generated 2026-12-14 from the saved files in `results/scores/`, `results/translit/summary.json` and `results/error_analysis/summary.json` (numbers copied, not retyped). Lower is better except English / acronym accuracy. Details and significance tests: R-005, R-007, R-011, R-014 to R-019 in `results/result_metrics.md`.

## 1. SPRING dev_heldout (2,029 clips, 26,769 words, beam-5): every system

| System | SPRING training data | WER | CER | WER no loops | WER translit | Lenient WER (spacing + close spelling forgiven) | sub / del / ins % | English word acc % | Acronym acc % | Switch-word err % | Ending err % | Civic err % | Loop % |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Whisper-Small zero-shot (A) | — | 111.92 | 86.74 | 86.37 | 110.05 | 104.30 | 64.50 / 21.37 / 26.06 | 0.46 | 1.39 | 93.35 | 99.67 | 100.00 | 16.17 |
| IndicConformer-600M RNNT zero-shot | — | 60.61 | 39.37 | 60.60 | 49.43 | 52.31 | 31.38 / 26.87 / 2.37 | 0.00 | 0.00 | 78.96 | 99.89 | 100.00 | 0.15 |
| IndicConformer-600M CTC zero-shot | — | 62.25 | 37.44 | 62.25 | 52.44 | 53.32 | 35.67 / 24.22 / 2.36 | 0.00 | 0.00 | 80.37 | 99.78 | 100.00 | 0.15 |
| Small + LoRA | 10 h | 51.07 | 23.33 | 47.99 | 50.42 | 36.97 | 36.47 / 6.48 / 8.12 | 71.28 | 30.56 | 40.33 | 50.50 | 50.00 | 1.28 |
| Small + LoRA | 25 h | 47.89 | 22.42 | 44.01 | 47.41 | 33.76 | 33.03 / 5.81 / 9.06 | 75.58 | 33.33 | 36.11 | 44.53 | 57.89 | 1.53 |
| Small + LoRA | 50 h | 41.78 | 18.82 | 40.79 | 41.35 | 28.62 | 30.46 / 5.19 / 6.13 | 77.32 | 36.11 | 33.20 | 40.44 | 47.37 | 0.59 |
| Small + LoRA | 100 h | 38.87 | 17.26 | 37.84 | 38.40 | 25.88 | 27.68 / 5.12 / 6.07 | 79.56 | 38.89 | 30.53 | 37.57 | 36.84 | 1.03 |
| **Small + LoRA = model B** | 208 h | 35.79 | 15.56 | 35.38 | 35.46 | 23.16 | 25.78 / 4.54 / 5.47 | 81.87 | 54.17 | 28.21 | 32.93 | 36.84 | 0.59 |
| Small full fine-tune | 208 h | 35.63 | 15.52 | 34.92 | 35.15 | 23.00 | 25.37 / 4.44 / 5.82 | 82.67 | 41.67 | 27.58 | 32.49 | 23.68 | 0.54 |
| Medium + LoRA | 208 h | 34.35 | 14.80 | 33.21 | 33.99 | 21.88 | 24.04 / 4.25 / 6.07 | 85.23 | 59.72 | 25.49 | 30.06 | 21.05 | 0.79 |
| **Turbo + LoRA** | 208 h | 33.65 | 13.97 | 33.26 | 33.32 | 20.85 | 24.12 / 4.29 / 5.24 | 84.70 | 48.61 | 25.53 | 28.84 | 26.32 | 0.59 |

## 2. Zero-shot Medium and Turbo (only scored on the 300-clip sets so far)

| System | Set | Clips | WER | CER | WER no loops | English word acc % | Loop % |
|---|---|---|---|---|---|---|---|
| Whisper-Small zero-shot | dev_300 | 300 | 109.60 | 76.91 | 84.96 | 1.08 | 15.00 |
| Whisper-Medium zero-shot | dev_300 | 300 | 102.58 | 74.05 | 78.12 | 0.69 | 16.67 |
| Whisper-Large-v3-Turbo zero-shot | dev_300 | 300 | 110.03 | 87.80 | 80.99 | 10.93 | 19.67 |
| Whisper-Small zero-shot | test_300 | 300 | 101.12 | 71.04 | 84.15 | 0.00 | 14.33 |
| Whisper-Medium zero-shot | test_300 | 300 | 94.96 | 61.34 | 76.33 | 2.88 | 11.00 |
| Whisper-Large-v3-Turbo zero-shot | test_300 | 300 | 101.15 | 70.37 | 81.39 | 3.85 | 19.67 |
| Whisper-Small zero-shot (A) | **test_heldout (main test)** | 2368 | 101.32 | 73.04 | 83.42 | 0.17 | 15.33 |

Test numbers here are zero-shot only (R-007, REPORTABLE). Trained models have not been run on test yet: that happens once, at the end.

## 3. Significance of the main comparisons (dev_heldout, bootstrap over 15 recording groups)

| Comparison | WER difference [95 % range] | Real? |
|---|---|---|
| A zero-shot -> B | −76.13 [−89.11, −63.13] | yes (R-011) |
| IndicConformer RNNT -> B | −24.82 [−36.52, −11.44] | yes (R-016) |
| B -> Small full fine-tune | −0.16 [−0.64, +0.47] | no: same (R-019) |
| B -> Medium + LoRA | −1.44 [−2.43, −0.17] | not after Holm (R-019) |
| B -> Turbo + LoRA | −2.14 [−2.81, −1.42] | yes (R-019) |
