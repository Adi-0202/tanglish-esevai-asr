# Instructions for AI coding agents (Codex and others) in this project

This file is the Codex equivalent of `CLAUDE.md`. Both say the same thing.

1. At the start of every session, read **`HANDOFF.md`** fully (the full guide for a new model), then `CONTEXT.md`
   (section 11 "Next actions" and the top of the session log), then `docs/decision_log.md`. Continue from "Next actions".
2. At the end of every session (or when the owner says "update context"), follow the checklist in `HANDOFF.md`
   section 11: update `CONTEXT.md` (status, phase checklist, next actions, open questions, session log entry, newest
   first), `ROADMAP.md` status marks, `docs/decision_log.md` for decisions, and `HANDOFF.md` if the big picture changed.
3. Git: **never add any AI as author or co-author. No `Co-Authored-By` lines, no "Generated with …" lines** in commit
   messages or PRs. Prefer to let the owner run `git commit` and `git push` themselves.
4. Never commit `Datasets/`, audio, checkpoints, PDFs, or private speaker data (see `.gitignore`).
5. Working plan = `project end to end plan/tn_e_sevai_tanglish_asr_solo_start_guide.md`. Scope and schedule in
   `CONTEXT.md` / `ROADMAP.md` override it where they differ (core scope, tight deadline).
6. Owner's machine: MacBook Air M5 (use `mps` for local Whisper inference; Python env `.venv`, Python 3.12). Training
   runs on Kaggle GPUs; write training code as Kaggle notebooks/scripts that checkpoint often and can resume.
7. Never touch the test split for tuning. Log every test run in `logs/test_access_log.md`.
8. Explain steps simply, *what* and *why* before doing them; the owner is a student who wants to learn while building.
9. Record **every** result or metric score in `results/result_metrics.md` (new entry R-xxx, newest first, plus a line
   in its index): what was run, on which data, the numbers, what they mean in plain words, where the raw files are,
   and a tag (REPORTABLE / DEV / CHECK / DATA). Copy numbers from saved files only.
