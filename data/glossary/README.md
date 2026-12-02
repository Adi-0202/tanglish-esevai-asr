# Glossary

**Use `glossary_v1.csv`** (241 words, checked on official sites 2026-12-01/02). **FROZEN 2026-12-02 (D-022)**: the 17 unseen words can never change; new words may only be added as `seen` with a decision-log entry. `glossary_v0.csv` is the old draft, kept only for history.

## Columns

| Column | Meaning |
|---|---|
| `word` | the exact spelling used in transcripts and cards |
| `type` | certificate / scheme / code / acronym / portal_word / tamil_word |
| `group` | A revenue certificates, B students, C identity & portal, D land / utilities / police / transport |
| `other_spellings` | other ways people or sites write it (official name goes here when it differs) |
| `status` | how well it is verified (below) |
| `evidence` | the exact text seen on the official page |
| `source_link`, `date_checked` | where and when |
| `role` | `seen`, `test_unseen` or `dev_unseen` (below) |

## Status values

| Status | Count | Meaning |
|---|---|---|
| `verified` | 146 | exact word seen on an official government page |
| `verified_variant` | 38 | the site writes it differently (official form in `evidence`); we keep the form people **say** |
| `generic` | 33 | everyday word (logout, username, UPI, error, …); no official source exists or is needed |
| `spoken_only` | 11 | not on any official page we could read, but people say it (VAO is verified; தாசில்தார், TC, IFSC code, NPCI, …) |
| `old_list_only` | 9 | only on the older official list `it.tn.gov.in/en/node/162`; police site was down (FIR, CSR) |
| `site_down` | 4 | official site unreachable on 2026-12-02 (expired certificate): மகளிர் உரிமைத் தொகை, SSP, post/pre matric scholarship |

## Service codes

Codes come from the **current** e-Sevai list https://tnesevai.tn.gov.in/Pages/EsevaiServiceList.aspx (page says last updated 10/04/2023). The older list (`esevai_services_official_2026-12-01.tsv`, from it.tn.gov.in) has codes that no longer exist (SWN-*, TNP-*, REV-501…703) and some changed meanings (REV-202, REV-205), so those were dropped.

## Roles: seen / test_unseen / dev_unseen

- `seen` (224 words): may appear in training cards and training audio.
- `test_unseen` (12 words): **never** in training. Only on special test cards. Measures: can the model write a civic word it was never trained on?
- `dev_unseen` (5 words): same idea, but in the dev set, so we can check this ability while tuning without touching test.

Linked pairs: a seen word may point to an unseen one (REV-108 = unemployment certificate, card mutation = PDS-502, family migration certificate = REV-107). Cards for a seen word must **not** name its unseen partner.
