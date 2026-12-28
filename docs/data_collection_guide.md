# Data collection guide (P3) — for the owner and the friend

Read this once fully before your first session. Keep it open during sessions.
Short version for collectors (phone-friendly PDF): `docs/collector_guide.html` → `docs/Data_Collection_Guide.pdf` (PDF not in git; the rebuild command is at the top of the HTML file). Change both when a rule changes.
Goal: **60 speakers** (target), **48 speakers minimum** (core). Each speaker = one session of 25–30 minutes, 20 clips.

---

## 1. Why we do it this way (2-minute read)

- We are building a test that must be **honest**. If a person's voice is in training and also in testing, the model just remembers that voice, and the test score is fake. So **every speaker is fixed to one split** (train, dev or test) in `data/speaker_sheet.csv` **before** we record them. Never change a speaker's split.
- Speakers get **situation cards**, not sentences to read. Reading aloud gives robotic speech. A situation + some English words gives natural Tanglish ("`portal ல` upload பண்ணணும்").
- Each speaker gets only cards of their own split (`data/cards/assignment.csv`). Test cards contain 12 special **unseen words** that the model never sees in training; this measures whether it can handle new civic words.
- Both of us record speakers in **every** split, men and women, with the same recorder and the same cards. Then differences in results cannot be blamed on "who recorded".

## 2. Numbers

| | Core (must) | Stretch (if possible) | Total |
|---|---|---|---|
| Train speakers | 32 (16 M, 16 F) | 8 | 40 |
| Dev speakers | 8 (4 M, 4 F) | 2 | 10 |
| Test speakers | 8 (4 M, 4 F) | 2 | 10 |
| **All** | **48** | 12 | **60** |
| Owner records | 24 | 6 | 30 |
| Friend records | 24 | 6 | 30 |

- Per speaker: 2 practice clips (thrown away) + **20 real clips**, about 10 s each → **about 3.5 min of speech**, session **25–30 min**.
- **Train and dev speakers: all 20 clips in a quiet room. Test speakers only: clips 1–13 quiet, clips 14–20 with real noise in the same building** (fan on full, open window or door, corridor). Nobody travels to a far place. Noise for the other speakers is added later by software (D-050). This is printed on each card list and shown in the recorder.

## 3. Who is who

- **Use the recorder app (D-032).** Four collectors log in (Aditya = owner, Ashwin, Divya, Vivethasri). The dashboard shows all 60 **slots** in recording order; any collector may take any open slot. A slot fixes split + gender: e.g. `SPK_003 · test · F` = "one female test speaker here". Once you save a speaker's details, the slot is yours (others see it locked).
- The speaker's name and phone are typed **only** into the app's details form (stored in the private dataset, never in git). Never write names anywhere else. (`data/speaker_sheet.csv` keeps the fixed slot plan; its old owner/friend `collector` column is no longer used.)
- **Recording order** (`record_order` column): pilot (5 dev speakers) → test → rest of dev → train → stretch. Test comes early because test cannot be cut if time runs out; train can.

**Who can be a speaker:** college students, 18 or older, who speak Tamil and use English words naturally. Each person only once (one person = one ID forever). Do not record any of the four collectors (we all know the cards and the unseen words).

## 4. Before the session

1. Pick the next free slot in your rows (lowest `record_order`). Match the gender.
2. Book the person; book 20 % extra people, because some will not come.
3. Open the speaker's card list: `data/cards/speakers/SPK_xxx.md` (or the recorder app, P5).
4. Check: phone/laptop charged, recorder working, quiet room found. Test speaker: also pick the noise for clips 14–20 (fan, open window, corridor).

## 5. The session, step by step (25–30 min)

| Step | Time | What you do |
|---|---|---|
| 1. Consent | 3 min | Read the consent text (section 6) aloud. The speaker ticks the boxes in the recorder. **No consent = no recording.** |
| 2. Explain | 2 min | Say the instruction in section 7. Do **not** show example answers, unless the speaker is stuck: then open "Need an idea?" and ask them to say it their own way (D-042). |
| 3. Practice | 3 min | 2 practice cards. Listen once; check volume (not too quiet, not distorted). Practice clips are not data. |
| 4. Quiet clips (1–20; test speakers 1–13) | 18 min (test: 12) | One card at a time: speaker reads silently, thinks 5–10 s, then speaks. Next card. |
| 5. Test speakers only: add noise | 2 min | Turn the fan to full, open the window or door, or step into the corridor. |
| 6. Test speakers only: noisy clips 14–20 | 6 min | Same as above. The speaker must still be clearly understandable. Write the noise used in the details form. |
| 7. Finish | 2 min | Thank them. Fill the speaker sheet (section 9). |

### Rules during recording

- **Do not read the card aloud.** Do not tell them what to say. Do not correct their Tamil or English.
- Say only: "உங்க சொந்த வார்த்தைகள்ல, friend கிட்ட பேசுற மாதிரி சொல்லுங்க. card ல இருக்குற English words எல்லாம் use பண்ணுங்க."
- On detail cards they must say the code / number / fee shown in **Must say**, exactly as written.
- Hesitations, "ம்ம்", small mistakes are **fine** (real people talk like this).
- **Re-record only if:** loud noise over the speech, long silence, they read the card word by word, they used the wrong card, or the audio is cut off.
- Clip length: aim for 5–15 s. Under 2 s or over 30 s → re-record.

### Saying codes, acronyms and survey numbers

Any natural way of saying a code is fine. The transcript is the same either way (transcription guide R3, R7), and the variety helps the model.

| On the card | Common ways to say it | Transcript |
|---|---|---|
| TANGEDCO | "tan-jed-co" (as a word, most common), or letter by letter | `TANGEDCO` |
| REV-103 | "R E V one zero three", "R E V one-oh-three", "R E V hundred and three" | `REV-103` |
| TNPDS, OTP, CAN, VAO, CSC | letter by letter | `TNPDS`, `OTP` … |
| PAN card | "pan card" (as a word) | `PAN card` |
| DOB | "D O B", or "date of birth" | what was said: `DOB` or `date of birth` |
| RI | "R I", or "revenue inspector" | what was said |
| 371/7C (survey number) | "three seventy-one **by** seven C" (most common), "three seven one by seven C", "… slash …", "… bar …", or Tamil numbers ("முன்னூத்தி எழுபத்தி ஒண்ணு by ஏழு C") | `371/7C` |

- **Other speakers:** do not coach or correct how they say a code. Only the code itself must be right (e.g. 103, not 104); a wrong code → re-record.
- **The owner's own clips:** use your natural way, and vary it a little across clips (e.g. "one zero three" sometimes, "one-oh-three" other times).
- Say letters clearly with a tiny gap ("R . E . V"), but not slowly like spelling. Say "C" in "7C" clearly, since "7C" and "70" can sound alike.
- A Tamil ending after a code is fine: "REV-103 க்கு apply பண்ணணும்".

### Background noise to record (collectors only, once)

This is used to add noise to the quiet clips by software. No speaker is needed.

- Record **3–5 minutes** of plain background sound in each of 4 or more places: canteen, corridor, bus stop or road, fan, and an e-Sevai centre if they allow it.
- Do not talk, and stay away from anyone whose words can be made out. If a conversation is clear, record again.
- Make **two separate recordings per kind of place** (different day or different spot): one is only for training, the other only for testing. Never use the same recording for both.
- Name them like `noise_canteen_train.wav` and `noise_canteen_test.wav`, and keep them in `data/private/noise/` (not in git).

## 6. Consent text (read aloud; the speaker ticks)

> **Tamil:** இது ஒரு college project. Tamil உம் English உம் கலந்து பேசுறத (Tanglish) புரிஞ்சுக்குற ஒரு speech recognition system உருவாக்குறோம். நீங்க 20 சின்ன situation களுக்கு உங்க சொந்த வார்த்தைகள்ல பேசுவீங்க, அது record ஆகும். உங்க பேரு, phone number தனியா ஒரு private file ல மட்டும் இருக்கும் (project team மட்டும் பார்க்க முடியும், யாருக்கும் share பண்ண மாட்டோம்); recording கூட ஒரு number (SPK_xxx) மட்டும் தான் இருக்கும். உங்க real Aadhaar, phone number, பேரு எதுவும் சொல்லாதீங்க; card ல இருக்குற dummy number மட்டும் சொல்லுங்க. எப்போ வேணாலும் நிறுத்தலாம், உங்க recording ஐ delete பண்ண சொல்லலாம்.
>
> **English:** This is a college research project on recognising Tamil-English (Tanglish) speech. You will answer 20 short situations in your own words, and your voice will be recorded. Your name and phone number are kept in a separate private file that only the project team can open and that is never published or shared; the recordings carry only an ID (SPK_xxx). Do not say any real Aadhaar, phone number or name; use only the dummy numbers on the cards. You can stop at any time and ask us to delete your recordings.
>
> ☐ **(required)** I agree that my recordings are used for this research project and its paper.
> ☐ **(optional)** I agree that my recordings may be shared publicly as part of a research dataset (anonymous).

Write `consent_research = yes` and `consent_release = yes/no` in the speaker sheet.

## 7. What to say to the speaker (explanation)

> "ஒவ்வொரு card லயும் ஒரு situation இருக்கும். அதை மனசுக்குள்ள படிச்சுட்டு, நீங்க உங்க friend கிட்ட பேசுற மாதிரி சொல்லுங்க. card ல இருக்குற English words எல்லாம் use பண்ணுங்க. 'Must say' ல இருக்குற number, code ஐ அப்படியே சொல்லுங்க. தப்பா பேசுனாலும் பரவால்ல, natural ஆ இருந்தா போதும்."

## 8. Privacy (never break these)

- No real names, Aadhaar, CAN, phone numbers in audio. If a speaker says one by mistake, **re-record that clip** and delete the bad one.
- Real names only in `data/private/` (git-ignored). Audio files are git-ignored too (`*.wav`, `*.m4a`, ...).
- Never share audio on WhatsApp groups / social media. Transfer by cable or a private drive folder shared only between us.

## 9. After the session

The recorder app saves all of this automatically (details form + clips). The owner downloads it any time from the dashboard (Speakers CSV / Clips CSV / All audio) and saves it under `data/private/`. The table below is what those fields mean (the same columns as the old manual sheet):

| Column | Example |
|---|---|
| status | `recorded` (later `checked` after the audio check) |
| consent_research / consent_release | `yes` / `no` |
| session_date | `2026-12-06` |
| age_band | `18-20`, `21-23`, `24+` |
| home_district | `Madurai` (district only) |
| phone_model | device used for recording, e.g. `laptop mic`, `Redmi Note 12` |
| quiet_room / noisy_place | `hostel room` / `fan on full` (noise used; test speakers only) |
| notes | anything unusual |

Then run the check (it prints counts per split and any problem):

```
.venv/bin/python src/make_speaker_sheet.py --check
```

**If a booked person never comes:** keep the slot `planned` and book someone else for the **same slot** (same split, same gender). **If a person drops out after recording**, set `status = dropped`; their audio is not used.

## 10. Daily 10-minute check (owner)

- How many speakers done per split (the `--check` output)?
- Listen to 2 random clips of each new speaker: clear? natural? English words used?
- Any card that confused people → note the template ID; fix it in `data/cards/card_spec.yaml` **only for speakers not yet recorded**, and log it in `docs/decision_log.md`.

## 11. Files you will use

| File | What |
|---|---|
| `data/speaker_sheet.csv` | 60 slots: split, collector, gender, status (in git, no names) |
| `data/private/speakers.csv` | real names and phones (never in git) |
| `data/cards/speakers/SPK_xxx.md` | the 20 cards of one speaker, in order, with room (quiet/noisy) |
| `data/cards/assignment.csv` | same information for all speakers (used by the recorder) |
| `data/cards/review/*.md` | all cards per pool, for the owner's review |
| `data/cards/card_spec.yaml` | the templates; edit here, then run `src/make_cards.py` |
