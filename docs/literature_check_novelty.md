# Literature check: is a "switch-aware loss" on top of LoRA novel? (2026-12-07)

**Question:** instead of plain LoRA, should we add our own method: give extra loss weight to English words,
switch points and Tamil endings after English (`OTP க்கு`)?

## Closest existing work

| Paper | What they weight | Model | Result vs plain loss |
|---|---|---|---|
| Ugan, Pham, Waibel, *Adapting Language Balance in Code-Switching Speech*, arXiv 2510.18724 (Oct 2025) | all embedded-language (Latin-script) tokens, weight 1.3 to 2 | Whisper large-v3-turbo | mixed; only weight 1.5 did not hurt overall WER; "needs careful adjustments"; weight 2 broke monolingual output |
| Nguyen et al., *Contrastive Training with LLM-generated Near-Misses for Robust CS ASR*, arXiv 2606.06985 (Jun 2026) | embedded-language spans **plus ±r tokens around each switch point** (weight 1.7 / 2.0) | **Whisper-Small + LoRA r=16** (our exact setup) | WER only −0.25 / −0.51; authors: weighting "yields only marginal improvements"; their gain comes from an added contrastive loss with Gemini-made near-misses |
| Liu et al., *Aligning Speech to Languages...*, arXiv 2403.05887 | per-language weights by token counts | Whisper-type | language balance |
| *Emphasizing Unseen Words*, arXiv 2302.09723 | loss scaled up on unseen / new words | E2E ASR | better recall of new words |
| *Keyword-aware cost function*, arXiv 2509.09197 | masked extra loss on rare / biased words | biasing model | better rare words |
| S. and B., *Parameter-efficient ASR for Tamil-English code-mixed speech using LoRA and QLoRA*, EURASIP 2026 (our base paper) | none (plain LoRA / QLoRA) | Whisper | LoRA-8 WER 30.26 %, QLoRA-8 31.27 % |

## Verdict

1. **"Upweight English words and switch points" is NOT new.** It was published twice, the second time on exactly
   Whisper-Small + LoRA. Claiming it as ours would be wrong, and a reviewer would catch it.
2. **It gives small gains** (about 0.3–0.5 WER) and is sensitive to the weight. Not worth a central claim.
3. **The only part not covered: Tamil endings after English** (`OTP க்கு`, `form அ`). Neither paper mentions
   suffixes, Tamil, Dravidian or agglutinative languages. This is a real but **small** extension, not a new method.
4. Building a new LoRA variant (new architecture) is a different kind of paper (many baselines, seeds, datasets)
   and does not fit 3 weeks.

## Recommendation

- **Keep plain LoRA** as the method (as the base paper does). P11 Stage 1 starts unchanged.
- Our novelty stays where it is strong and checkable: the e-Sevai dataset, the unseen-term test, and the
  Tanglish metrics (switch-word and **ending** error, which no paper above measures).
- **Optional, only if time after model C:** one Stage 2 ablation, "LoRA + weighted loss (Ugan et al. 2025;
  Nguyen et al. 2026) **extended to Tamil endings**", reported honestly as an application/extension, not as our
  invention. Expect a small or no gain.
- Cite 2510.18724 and 2606.06985 in related work either way (they also motivate our switch/ending metrics).

Sources read in full: arxiv.org/html/2510.18724, arxiv.org/html/2606.06985 (numbers to be re-checked from the
PDFs before citing). Others from search abstracts only.
