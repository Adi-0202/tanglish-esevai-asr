# Decision log

One line per decision. Never delete; if a decision changes, add a new entry that refers to the old one.

| ID | Date | Decision | Why |
|---|---|---|---|
| D-001 | 2026-12-01 | Use pretrained Whisper-Small + LoRA; no training from scratch | Whisper already knows Tamil and English; fits a free T4 |
| D-002 | 2026-12-01 | Stage 1 = SPRING-INX Tamil (subset of train), select on SPRING-INX dev; Stage 2 = custom e-Sevai train, select on custom dev; test only at the end | Only public Tanglish source; clean separation of tuning and testing |
| D-003 | 2026-12-01 | Do not use MUCS 2021 | Its code-switching pairs are Hindi-English and Bengali-English; Tamil part is monolingual |
| D-004 | 2026-12-01 | Use base paper's method but do not cite/compare its code-mixed numbers as Tamil-English | Base paper mislabels MUCS 2021 as Tamil-English |
| D-005 | 2026-12-01 | Writing rule: one space at every Tamil/English boundary (`portal ல`), English lowercase Latin, acronyms capitals, digits, no punctuation, `<unk>` | Matches SPRING-INX style, so Stage 1 and Stage 2 teach the same format |
| D-006 | 2026-12-01 | Owner transcribes all clips; friend independently transcribes test clips; test typed by hand, train/dev from Whisper draft | Gives a human-agreement number; draft would bias the answer key |
| D-007 | 2026-12-01 | Both collectors record speakers in all three splits, same recorder and cards | Avoid mixing up collector/equipment with gender |
| D-008 | 2026-12-01 | Git commits by owner only; no AI co-author lines | Owner's instruction |
| D-009 | 2026-12-01 | Local env = `.venv` with Python 3.12 (not system 3.15); exact versions in `requirements.lock.txt` | PyTorch/ML packages lag new Python versions; pinned versions make runs repeatable |
| D-010 | 2026-12-01 | Smoke tests and any local checks use SPRING `dev`, never `eval` | Keep the test split untouched for tuning (CLAUDE.md rule 7) |
| D-011 | 2026-12-01 | P8 will drop SPRING clips whose text length does not fit duration (chars/sec filter, thresholds set on train) | About 1.5 % of segments have mismatched text (e.g. swapped on overlapping turns); these would teach wrong labels |
