# Test access log

Every run on a **test** split (SPRING-INX `eval` or our custom test) gets one line here. Never tune on test.

| Date | Split | Model / checkpoint | Why | Result file |
|---|---|---|---|---|
| 2026-12-06 | SPRING test_heldout (all, 24 groups) | openai/whisper-small, zero-shot (model A) | P10 baseline, frozen decoding D-035; nothing tuned | results/scores/spring_test_heldout__A_whisper_small.summary.json |
| 2026-12-06 | SPRING test_300 (300 of test_heldout, seed 20261206) | openai/whisper-medium, zero-shot | P10 baseline (bigger-model reference) | results/scores/spring_test_300__whisper_medium.summary.json |
| 2026-12-06 | SPRING test_300 | openai/whisper-large-v3-turbo, zero-shot | P10 baseline (bigger-model reference) | results/scores/spring_test_300__whisper_large_v3_turbo.summary.json |
