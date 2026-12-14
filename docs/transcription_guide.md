# Transcription guide (writing rules) — v1.0 FROZEN (2026-12-02)

Status: **frozen v1.0 on 2026-12-02** after agreement round 1 (D-021). Any change from now on needs a decision-log entry.

These rules are used for: our transcripts (train, dev, test), the cards, and the glossary. `src/text_norm.py` checks them automatically (`check_rules`) and applies the same cleanup to SPRING-INX labels and to model output before scoring.

---

## 1. The rules (one table)

| # | Situation | Write like this | Not like this |
|---|---|---|---|
| R1 | Tamil word | Tamil script: `எப்படி` | `eppadi` |
| R2 | English word | Latin, **lowercase**: `certificate`, `portal`, `i` | `Certificate`, `சர்டிபிகேட்` |
| R3 | Acronym (official short form, said letter by letter **or** as a word) | Latin **capitals**: `OTP`, `CAN`, `TNPDS`, `TANGEDCO` | `otp`, `ஓடிபி`, `O.T.P` |
| R4 | English word / acronym / code followed by Tamil (an ending **or** a word) | **one space**: `portal ல`, `OTP ஏ வரல`, `upload பண்ணணும்` | `portalல`, `portal-ல` |
| R5 | Tamil ending after English | write the ending **as it was said** (spoken form), without the linking `ய`/`வ` sound: `form அ` (said "form-a"), `OTP ஏ` (said "OTP-ye"). **"and / also" ending (-um, -vum, -yum, -m) is always `உம்`**: `photo உம் signature உம்` | `form ஐ` when they said "form-a"; `OTP யே`; `photo வும்`, `number ம்` |
| R5b | "-nu" (quotative: "failed-nu varudhu") | `னு` (or `ன்னு` if the n is doubled) | `நு` |
| R6 | Numbers: amounts, counts, IDs, phone numbers, dates, codes | **digits**: `60 ரூபா`, `3 நாள்`. Phone numbers and IDs as **one block, no spaces**: `9876543210`. Number words inside fixed names stay words (`zero balance account`) | `அறுபது ரூபா`, `sixty`, `98765 43210` |
| R7 | Service codes and IDs | the **official format** (from the card / glossary), no spaces inside: `REV-103`, `TN-72024-13304`, `245/2B`. However the code was said (letter by letter, "one zero three" or "hundred and three", English or Tamil numbers), write the same official form. A spoken separator ("by", "slash", "bar", "stroke", "dash") is **not** written as a word: it becomes the `/` or `-` of the official form. "three seventy-one by seven C" → `371/7C` | `REV 103`, `R E V 103`, `371 by 7C`, `371 bar 7C` |
| R8 | Code / acronym + ending | `REV-103 க்கு`, `TNPDS ல` | `REV-103க்கு` |
| R9 | Tamil word with its own Tamil ending | one word: `வீட்டுக்கு`, `நாள்ல` | `வீட்டு க்கு` |
| R10 | English-origin word | Latin by default (`taluk office ல`, `bus ல`), even if said with a Tamil accent. Only words on the short **Tamil-script list** (section 3) stay in Tamil script | `ஆபீஸ்ல` |
| R11 | Tamil-origin names (schemes, portals, places, people) | Tamil script, spelled **exactly as in the glossary** (official spelling): `பட்டா`, `தமிழ் நிலம்`, `புதுமை பெண்`, `தமிழ் புதல்வன்`, `சென்னை` | `patta`, `Tamil Nilam` |
| R12 | Hesitation / filler (um, ம்ம், ஆஹ், அஹ்) | leave out | `ஆஹ் OTP வரல` |
| R13 | Cut-off part of a word, false start | leave out the broken part, keep the full word: `application status` | `appli application status` |
| R14 | Repeated full word | write it each time it was said: `வரல வரல` | (do not clean up) |
| R15 | Unclear word | `<unk>` (one per unclear word) | a guess |
| R16 | Accented English | the English word the speaker meant, correct spelling: `confirm` | `conform` |
| R17 | Spelling of English words | British/Indian spelling; **the glossary spelling always wins**: `licence`, `aadhaar`, `centre`, `acknowledgement` | `license`, `aadhar`, `center` |
| R18 | Punctuation | none (only `-` and `/` **inside** codes and words like `e-sevai`) | `,` `.` `?` |
| R19 | Write what was said | never copy the card text if the speaker said it differently | |
| R20 | Spoken Tamil word forms | write the form you **hear**: `பேரு` if the final "u" is heard, `பேர்` if not; `இப்ப` vs `இப்போ` by the final vowel. If you can't tell after 2 listens, use the shorter form (`பேர்`, `இப்ப`) | guessing the "proper" form |
| R21 | Two Tamil words said as one (sounds merge, no pause) | one word: `வாங்கப்பா` (said "vaangappa"). Two words only if both are fully said: `வாங்க அப்பா` | |

Short version: **Tamil in Tamil, English in lowercase Latin, acronyms in capitals, a space at every Tamil/English boundary, endings as spoken, numbers as digits, no punctuation.**

## 2. Twenty solved examples

"Heard" = what the speaker said (romanised here only so you can read it). "Write" = the correct transcript.

| # | Heard | Write | Rules |
|---|---|---|---|
| 1 | en CAN number-ku OTP varala | `என் CAN number க்கு OTP வரல` | R3 R4 |
| 2 | portal-la login panna mudiyala | `portal ல login பண்ண முடியல` | R2 R4 |
| 3 | income certificate-ku apply pannanum | `income certificate க்கு apply பண்ணணும்` | R4 |
| 4 | aadhaar card-oda xerox kondu vaanga | `aadhaar card ஓட xerox கொண்டு வாங்க` | R2 R4 |
| 5 | form-a fill panni upload pannunga | `form அ fill பண்ணி upload பண்ணுங்க` | R5 |
| 6 | OTP-ye varala sir | `OTP ஏ வரல sir` | R5 |
| 7 | community certificate-um nativity certificate-um venum | `community certificate உம் nativity certificate உம் வேணும்` | R5 |
| 8 | service code R E V one zero three | `service code REV-103` | R7 |
| 9 | fee sixty rupees thaan | `fee 60 rupees தான்` | R6 |
| 10 | arubathu roobaa kattunen | `60 ரூபா கட்டுனேன்` | R6 |
| 11 | application number T N seven two zero two four one three three zero four | `application number TN-72024-13304` | R7 |
| 12 | moonu naal-la certificate varum | `3 நாள்ல certificate வரும்` | R6 R9 |
| 13 | patta transfer-ku chitta extract venum | `பட்டா transfer க்கு சிட்டா extract வேணும்` | R11 R4 |
| 14 | Tamil Nilam site-la check pannunga | `தமிழ் நிலம் site ல check பண்ணுங்க` | R11 |
| 15 | Pudhumai Penn scheme-ku eligible-a | `புதுமை பெண் scheme க்கு eligible ஆ` | R11 R5 |
| 16 | umm... ennoda ration card-la name thappa irukku | `என்னோட ration card ல name தப்பா இருக்கு` | R12 |
| 17 | appli- application status pending-nu kaatuthu | `application status pending னு காட்டுது` | R13 R4 |
| 18 | antha [unclear] office-la kelunga | `அந்த <unk> office ல கேளுங்க` | R15 |
| 19 | naan already conform panniten | `நான் already confirm பண்ணிட்டேன்` | R16 |
| 20 | TNPDS website-la smart card status paakalaam | `TNPDS website ல smart card status பாக்கலாம்` | R3 R4 |

## 3. Short Tamil-script list (English-origin words always written in Tamil)

Keep this list short. When in doubt, use Latin.

`லாரி` · `டப்பா` · `ரூபா` (rupee said in Tamil; if said "rupees" in English, write `rupees`) · `சார்` is **not** on the list → `sir`

Add a word only with a decision-log entry.

## 4. Notes for SPRING-INX (Stage 1) and scoring

SPRING-INX labels follow almost the same style (space at boundary, spoken endings), but differ in four places. `src/text_norm.py` fixes the first three automatically for both labels and model output:

1. Punctuation and capitalised English (`Jeep`) → removed / lowercased (acronyms in capitals stay).
2. Fillers (`ஆஹ்`, `அஹ்`, `ம்ம்` …) → removed.
3. Linking sounds after English (`OTP யே` → `OTP ஏ`, `bike யா` → `bike ஆ`) and glued tokens (`roadல` → `road ல`).
4. **Numbers:** SPRING writes numbers as words (`four thousand`). We do **not** convert them (too error-prone). Our data uses digits. So Stage 2 must teach digits; number/ID accuracy is reported as a separate metric on our data only.

## 5. Agreement test (to freeze this guide)

**Round 1 (2026-12-02):** 20 clips, 13/20 lines identical, WER 3.9 % after normalizing (5.5 % before the tool fixes). Differences and the rule that settles them:

| Clip | Owner | Friend | Settled by |
|---|---|---|---|
| agr_02 | `failed நு` | `failed னு` | R5b → `னு` |
| agr_03 | `aadhar` | `aadhar` | both wrong, R17 → `aadhaar` |
| agr_05 | `photo வும் … signature வும்` | `photo வு … signature உ` | R5 → `உம்` if the m is heard; **owner re-listens** |
| agr_07 | `பேரு` | `பேர்` | R20; **owner re-listens** |
| agr_12 | `number வும்`, `வாங்க அப்பா` | `number ம்`, `வாங்கப்பா` | R5 → `உம்`; R21; **owner re-listens** |
| agr_13 | `இப்ப` | `இப்போ` | R20; **owner re-listens** |
| agr_14 | `taluk office` | `taluk ஆபீஸ்` | R10 → `office` |
| agr_16 | `98765 43210` | `98765 43210` | both wrong, R6 → `9876543210` |
| agr_19 | `licence` | `license` | R17 → `licence` |

**Resolution (owner's verdicts, 2026-12-02):** agreed answer key in `data/agreement_test/agreed.txt`. Against it: owner 0.0 % WER, friend 3.9 % WER (normalized). Friend's real differences: agr_05 (`உம்`), agr_07 (`பேரு`), agr_12 (`வாங்க அப்பா`), agr_13 (`இப்ப`), agr_14 (`office`). These rules are now explicit (R5, R10, R20, R21).

**Round 2 skipped** (D-021): the final human-agreement number comes from the friend's independent transcription of the **test** clips (P6), which is the number reported in the paper. Round-2 situations stay in `situations.md` as spares.


1. Owner records the 20 situations in `data/agreement_test/situations.md` on the phone (own words, about 10 s each).
2. Owner and friend each transcribe all 20 clips **independently**, using only this guide, into `data/agreement_test/owner.txt` and `data/agreement_test/friend.txt` (one line per clip, same order).
3. Run `.venv/bin/python src/compare_transcripts.py data/agreement_test/owner.txt data/agreement_test/friend.txt`. It prints every difference and the WER between the two.
4. For each difference: fix the rule (or add an example) so the right answer is clear. Repeat with fresh clips if WER > 5 %.
5. When you agree, set Status to **frozen v1.0** and add a decision-log entry.
