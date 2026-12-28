# Instructions for Claude in this project

0. The owner switches between Claude and Codex. `HANDOFF.md` is the full guide for any new model; `AGENTS.md` (read by Codex) holds the same rules as this file. Keep all three in step.
1. At the start of every session, read `HANDOFF.md`, then `CONTEXT.md` fully, then `docs/decision_log.md`. Continue from "Next actions" in `CONTEXT.md`.
2. At the end of every session (or when the owner says "update context"), update `CONTEXT.md`: Current status, Phase checklist, Next actions, Open questions, and add a Session log entry (newest first). Log decisions in `docs/decision_log.md`.
3. Git: **never add Claude or any AI as author or co-author. No `Co-Authored-By` lines, no "Generated with Claude" lines** in commit messages or PRs. Prefer to let the owner run `git commit` and `git push` themselves.
4. Never commit `Datasets/`, audio, checkpoints, PDFs, or private speaker data (see `.gitignore`).
5. Working plan = `project end to end plan/tn_e_sevai_tanglish_asr_solo_start_guide.md`. Scope and schedule in `CONTEXT.md` override it where they differ (1-month deadline, core scope).
6. Owner's machine: MacBook Air M5 (use `mps` for local Whisper inference). Training runs on Kaggle GPUs; write training code as Kaggle notebooks/scripts that checkpoint often and can resume.
7. Never touch the test split for tuning. Log every test run in `logs/test_access_log.md`.
8. Explain steps simply; the owner is a student finishing fast.
9. Record **every** result or metric score in `results/result_metrics.md` (new entry R-xxx, newest first, plus a line in its index): what was run, on which data, the numbers, what they mean in plain words, where the raw files are, and a tag (REPORTABLE / DEV / CHECK / DATA). Copy numbers from saved files only.
