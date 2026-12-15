# Tanglish Speech Recognition for Tamil Nadu e-Sevai Services
### Solo-start guide: steps in order, with the bottlenecks and how to beat them

**Your situation:** you do the project alone. Other people only help create the dataset. So the work runs in **two lanes at the same time**:

- **Lane A (helpers): our own dataset.** You prepare it, helpers record and help transcribe.
- **Lane B (you): baselines and training on public data**, so you are not sitting idle while recordings come in.

After the dataset is ready, both lanes join and you finish the remaining steps.

---

## Quick answers to your questions

**Which model do we train?** A **pretrained Whisper** model (start with Whisper-Small). We never train from scratch: Whisper already knows Tamil and English from huge data, while training from scratch needs thousands of hours.

**Which data, in which order?**
1. **Stage 1:** fine-tune pretrained Whisper on a **subset of SPRING-INX** (general Tamil conversations, which already contain Tanglish, as your pasted lines show). This teaches Tamil + English mixing and our writing style.
2. **Stage 2:** continue fine-tuning on **our own e-Sevai dataset**. This teaches OTP, CAN, TNPDS, scheme names, codes, and numbers.

**Why do we need our own dataset?** SPRING-INX has everyday chat. It has almost no e-Sevai words (acronyms, scheme names, service codes). Our contribution is exactly that domain.

**On what basis do we create our dataset?** Three things (details in Step 4):
1. **What people ask:** about 15 real e-Sevai intents (apply, check status, OTP not coming, upload document, ...).
2. **Which words:** our glossary of 200+ civic words from official portals.
3. **Which speech patterns:** English word + Tamil ending, acronyms, numbers/IDs, mixed Tamil-English sentences, quiet and noisy rooms.

**Do not use MUCS 2021 as "Tamil-English" data.** The base paper lists it that way, but as far as I recall the MUCS 2021 code-switching tasks were Hindi-English and Bengali-English, and its Tamil data was Tamil only. Check before using. We do not need it.

---

## The order at a glance

```
PART A: START TODAY                     PART B: WHILE DATA IS BEING COLLECTED
 1 Set up workspace                      7  Prepare SPRING-INX
 2 Fix the writing rules                 8  Baselines on public data
 3 Build the glossary                    9  Stage 1 training
 4 Design the dataset                    10 Build the tools (code)
 5 Create the cards                      11 Transcribe incoming recordings
 6 Launch collection (helpers)
                                         PART C: AFTER DATA IS COLLECTED
                                         12 Freeze the data
                                         13 Baselines on our data
                                         14 Stage 2 training and ablations
                                         15 Path 1: cheat-sheet (biasing)
                                         16 Path 2: corrector
                                         17 Final evaluation and analysis
                                         18 Limitations and paper
```

## The 6 biggest bottlenecks (and where they are fixed)

| Bottleneck | Why it hurts | Where fixed |
|---|---|---|
| Writing about 600 cards alone | Slow, boring, easy to make errors | Step 5 (card generator + helper review) |
| Speakers not turning up / bad audio | Collection stalls | Step 6 |
| **Transcription workload (about 15 to 20 hours of typing)** | The biggest solo workload | Step 11 |
| Free GPU limits and disconnects | Training stops halfway | Step 1 and Step 9 |
| Scope too big for one person | Project never finishes | "If time runs short" at the end |
| Test data leaking into training | Fake results | Steps 4, 7, 12 |

---

# PART A: START TODAY

## Step 1: Set up your workspace

**What:** create the accounts, folders and tools you need for the whole project.

**How:**
- Accounts: Hugging Face (model downloads), Google Colab (Pro if you can afford it) and/or Kaggle (a second free GPU source; check current limits), Google Drive (storage), GitHub (code).
- Folders: `docs/` (rules, decisions), `data/` (glossary, audio, transcripts), `src/` (code), `results/` (score files), `logs/`.
- Create `docs/decision_log.md`. Every decision (date, what, why) goes here. This saves you hours later.
- Save your tool versions in `requirements.txt` (Python, PyTorch, transformers, peft, jiwer).
- Run pretrained **Whisper-Small** on 5 sample audio files and print the text. This proves your setup works.

**Bottleneck:** free GPUs disconnect and have time limits.
**Fix:** from the first training run, save a checkpoint to Google Drive every 500 steps and write a small "resume from last checkpoint" script. Keep all data on Drive, not on the temporary Colab disk.

**Done when:** Whisper-Small prints text for 5 files, and your folders and decision log exist.

---

## Step 2: Fix the writing rules for transcripts

**What:** agree on one fixed way to write every spoken sentence. You must do this **before helpers start**, because cards and transcripts both depend on it.

**Why:** Tanglish has no official spelling. If different people write differently, the model and the scores become meaningless.

| Situation | Write like this | Not like this |
|---|---|---|
| Tamil word | Tamil script: `எப்படி` | romanised *eppadi* |
| English word | Latin, lowercase: `certificate`, `portal` | Tamil letters *சர்டிபிகேட்* |
| Acronym | Latin capitals: `OTP`, `TNPDS`, `CAN` | *ஓடிபி*, *otp* |
| English word followed by Tamil (an ending **or** a word) | **always one space**: `portal ல`, `certificate க்கு`, `OTP ஏ வரல`, `upload பண்ணணும்`, `tunnel மாதிரி` | `portal-ல`, `portalல`, `upload-பண்ணணும்` |
| Numbers, fees, codes | digits: `60 ரூபா`, `REV-104`, `245/2B` | *அறுபது ரூபா* |
| Hesitation sounds (um, ம்ம்) | leave out | write them |
| Unclear word | `<unk>` | guess |
| English word with a Tamil accent | the English word the speaker meant, correctly spelled: `confirm` | how it sounds: *conform* |
| Punctuation | none | |

**Why one simple rule (space at every Tamil/English boundary):** this is exactly how SPRING-INX already writes it (`side ல`, `containers ல`). So Stage 1 and Stage 2 teach the model the same style, nothing in SPRING-INX has to be converted, and helpers never have to decide "is this an ending or a word?". We still find the endings later, for analysis only, using an ending list (Step 7).

**Starter list of endings (used for analysis, not for writing):** ல (in/at), க்கு / கு (to/for), ஐ (object), ஓட (with/of), ஏ (only), உம் (also), லாம் (and so on), ஆ (question; careful, can be a real word). We finalize this list from real data in Step 7.

**Extra rules:**
- **Never glue Tamil and English letters into one token.** Put a space at every boundary. No hyphen between English and Tamil.
- Codes keep their own inside hyphens and slashes (`REV-104`, `245/2B`). Acronym or code + ending: `TNPDS ல`, `REV-104 க்கு`.
- A Tamil word with its own Tamil ending stays one word (`வீட்டுக்கு`).
- Default for English-origin words is Latin. Keep a **short** list of everyday words always written in Tamil script (for example `லாரி`, `டப்பா`). When in doubt, use Latin.
- Write **what was said**, never copy the card text.

**Bottleneck:** two people write the same sentence differently.
**Fix:** write 20 solved examples in `docs/transcription_guide.md`. Give 20 fresh sentences to one helper; compare with yours. Fix the rules wherever you differ.

**Done when:** you and one helper write the same 20 sentences identically. Freeze the guide (any change later goes in the decision log).

---

## Step 3: Build the glossary (civic word list)

**What:** a spreadsheet of 200 to 300 e-Sevai words. It decides what we record, what we test, and what the model gets as a cheat sheet later.

**How:**
- Source: official TN e-Sevai / TNeGA and department portals. Four groups:
  - **A.** Revenue certificates (Community, Income, Nativity, First Graduate, Legal Heir)
  - **B.** Student schemes and scholarships
  - **C.** Identity and portal words (CAN, OTP, TNPDS, Aadhaar, acknowledgment slip)
  - **D.** Land, utilities, grievances (Patta, Chitta, FMB, TNEB, CMCHIS)
- Columns: `id`, `word` (exactly as written in transcripts), `type` (acronym / scheme / certificate / code / portal word / Tamil word), `group`, `other spellings`, `source link`, `date checked`, `role`.
- **Role column (very important):** mark **12 words `test_unseen`** and **5 words `dev_unseen`**. These must never appear in training audio, cards, or training text. Mix acronyms, Tamil-named schemes, and codes.

**Bottleneck:** finding enough good words, and the portal changing later.
**Fix:** time-box this to two days. Minimum 150 words is acceptable. Note source link and date for every entry. Ask a helper to double-check spellings against the portal.

**Done when:** glossary is checked and the 12 + 5 unseen words are written in the decision log. Never change them later.

---

## Step 4: Design the dataset (the "basis")

**What:** decide exactly what to record, how much, and from whom, **before** recording anything.

**Why:** if the same sentence or speaker appears in both training and testing, the test score is fake. A plan prevents this.

### 4.1 The three bases

**Basis 1: Intents (what people ask).** Use these 15 to start; add more if needed:

apply for a new certificate · check application status · download certificate · OTP not received · login / password problem · upload documents · pay fee · error message on portal · correct a detail · ask which documents are needed · ask how many days it takes · ask which office / whom to meet · register a complaint · link Aadhaar / mobile · re-apply after rejection

**Basis 2: Words.** Each card includes 3 to 4 glossary words (Step 3).

**Basis 3: Speech patterns we must capture:**

| Pattern | Target |
|---|---|
| Clips with English word + Tamil ending (`portal ல`) | at least 1 in 3 clips |
| Clips with an acronym (OTP, CAN, TNPDS) | at least 1 in 4 clips |
| Clips with a number, code, fee or date | at least 1 in 5 clips |
| Each seen glossary word | at least 5 times in training |
| Each intent | at least 40 clips overall |
| Quiet vs noisy rooms | about 65% quiet, 35% noisy (fan, corridor, canteen, bus stop) |

### 4.2 Size and split

| Item | Target | Minimum if helpers are slow |
|---|---|---|
| Speakers | 60 (30 male, 30 female), college students | 48 (32 / 8 / 8) |
| Clips per speaker | 20 (about 10 minutes) | 20 |
| Total clips | about 1,200 (3 to 4 hours) | about 960 |
| Split by **speaker** | **40 train / 10 dev / 10 test** | 32 / 8 / 8 |

- Assign every speaker to **one split before recording**. Each speaker gets cards only from their own split's pool.
- The 10 test speakers record two kinds: **140 clips normal content** (`test_main`) and **60 clips built to include the 12 unseen words** (`test_unseen`; each unseen word at least 8 times, from at least 4 speakers).
- The 5 **pilot** speakers (Step 6) count as dev speakers. Never as test.
- Collect per speaker, with consent: speaker ID (`SPK_001`), gender, age band, home district, phone type, room type. Used only to describe the group honestly.

**Bottleneck:** plan is too ambitious for the helpers you have.
**Fix:** start with the target. If by the end of Step 6 you have fewer than 20 confirmed speakers, switch to the minimum column and tell the team in the decision log.

**Done when:** every speaker (even a planned name list) has a split, and split counts and gender balance are right.

---

## Step 5: Create the cards (the "script" speakers receive)

**What:** short cards that make people speak natural Tanglish about e-Sevai. It is **not** a sentence to read.

**Why:** a full sentence to read gives robotic speech. English-only instructions make people speak pure Tamil or pure English. A card with a **Tanglish situation + required English words** gives natural mixed speech with Tamil endings on English words.

**Card formula: one intent + 3 to 4 glossary words + one question frame.**

**Type 1, keyword card:**
> **Words to use:** `CAN number`, `OTP`, `mobile number`
> **Situation:** உங்க friend CAN number create பண்ணும்போது OTP வரல. அவங்ககிட்ட என்ன பண்ணணும்னு சொல்லுங்க.
> **Instruction:** Say it in your own words, as you would to a friend. Use all the English words.

**Type 2, detail card** (numbers, codes, fees; use **dummy** values only):
> **Must say:** service code `REV-104`, application ID `TN-72024-13304`, fee `60`
> **Situation:** Helpline க்கு call பண்ணி, உங்க application status ஐ check பண்ண கேளுங்க.
> **Instruction:** Ask how to check the status and whether the fee is correct. Your own words.

Each speaker gets 10 of each type.

**Question frames that make speakers say "English word + ending":**

| Card asks | Ending produced | Example |
|---|---|---|
| Where do I do it? | ல | `portal ல` |
| For what / to whom? | க்கு | `certificate க்கு` |
| What do I carry / with what? | ஓட | `Aadhaar ஓட` |
| What do I submit / fill? | ஐ | `form ஐ` |
| Only this one fails | ஏ | `OTP ஏ வரல` |

**How to create about 600 cards fast (you cannot hand-write them all):**
1. Write about 25 situation templates yourself (one per intent × frame combination).
2. Give an LLM the template plus 4 glossary rows and ask for 10 variants in casual Tanglish. Do this per intent.
3. **Review every card yourself** (or have a Tamil-native helper review). LLM Tamil is often stiff or wrong. Delete or rewrite those.
4. Cards follow our writing rules (a space at every Tamil/English boundary).

**Pool sizes (each card used by about 2 speakers of the **same split**):**

| Pool | Cards |
|---|---|
| Train | about 400 |
| Dev | about 100 |
| Test main | about 70 |
| Test unseen | about 30 |

- Cards are **never shared** across splits; no near-copy situation across splits either.
- Unseen words appear **only** on `test_unseen` cards.

**Bottleneck:** writing and reviewing 600 cards is slow.
**Fix:** use the generator above. If still too slow, let each card be used by **4 speakers** (within the same split), which halves the pool.

**Done when:** four separate pools exist (`train/ dev/ test_main/ test_unseen/`); no card appears in two pools; grep proves unseen words are only in `test_unseen`; one helper tried 10 cards aloud and every one produced a natural sentence.

---

## Step 6: Launch collection (helpers take over)

**What:** set up a recorder, run a small pilot, hand over to helpers.

**How:**
1. **Recorder:** a simple web page (Gradio works) that shows the card, records, allows re-record, and saves audio + speaker ID + consent. Convert audio to 16 kHz mono wav: `ffmpeg -i in -ar 16000 -ac 1 -c:a pcm_s16le out.wav`. Keep originals untouched.
2. **Pilot:** 5 speakers (assigned to dev). Check: audio clear? Cards natural? Do at least about 1 in 3 clips have English + ending words? If not, rewrite the cards using the frames above.
3. **Helper sheet** (Appendix A). Give it to 2 or 3 helpers: one **coordinator** (schedules speakers, runs sessions), others help record. One session = consent, 2 practice clips, 20 real clips (13 quiet, 7 noisy).
4. **Automatic audio check** on every upload: reject clips under 1.5 s or over 30 s, heavy clipping, mostly silence.
5. **Daily 10-minute check by you:** how many speakers done, any bad audio, any card issues.

**Privacy rules:** no real names, Aadhaar, CAN, or phone numbers in audio. Cards contain only dummy numbers. Delete any clip with a real one. Anonymous speaker IDs only.

**Bottlenecks and fixes:**

| Bottleneck | Fix |
|---|---|
| Speakers do not show up | book in groups of 5 to 8 per session; always book 20% extra people |
| Noisy or low-quality audio | automatic check at upload + re-record on the spot |
| Helpers coach speakers or read the card out | helper sheet says "do not read the card; say it in your own words" |
| Same person recorded twice under different IDs | coordinator keeps one speaker sheet and checks it |
| Consent forgotten | recorder page blocks recording until consent is ticked |

**Done when:** pilot passed, helpers briefed, first 10 speakers uploaded and checked. Now collection runs by itself. Move to Part B.

---

# PART B: WHILE DATA IS BEING COLLECTED

## Step 7: Prepare SPRING-INX for Stage 1

**What:** take a subset of SPRING-INX Tamil, clean it lightly, and make sure its spacing follows our one rule: **a space at every Tamil/English boundary**. SPRING-INX already does this almost everywhere, so very little needs changing.

**Why:** the model learns the writing style it sees. SPRING-INX writes `side ல` with a space. Our own recordings use the same style (Step 2). So Stage 1 and Stage 2 teach the model the same thing, and you do not have to rewrite thousands of lines (which would add conversion mistakes).

**What your pasted lines show, and what we do:**

| SPRING-INX text | What we notice | What we do |
|---|---|---|
| `Conform சொல்லிருக்காங்க` | English word + Tamil word; "Conform" probably means "confirm" | keep as is (too many spelling slips to fix by hand) |
| `set பண்ணி இருபாங்க` | `பண்ணி` is a helper verb; `இருபாங்க` looks like a typing slip | keep |
| `side ல லாம் வந்துட்டு` | `ல` and `லாம்` are Tamil endings written as separate tokens | keep. This is the style we follow |
| `containers ல` | plural English + ending, with a space | keep |
| `lake view லாம்`, `color light setting லாம்` | English + ending `லாம்`, with a space | keep |
| `container லாரிக்கெல்லாம்` | `லாரி` is an English-origin word in Tamil script | keep; Stage 2 teaches our Latin-letters rule |
| `tunnel மாதிரி`, `ready ஆகல` | English + Tamil word | keep |
| `color ரு colorlight லாம்` | messy typing | keep; flag for review |
| `ஓ` | one-word line | drop lines with fewer than 2 words |

So Stage 1 and our own data follow the same spacing. The only real work is catching the few lines where Tamil and English letters are glued together or joined by a hyphen.

**How:**
1. Download from the IITM ASR dataset page. Check the licence on the page (a paper's appendix reports CC BY 4.0). Keep credit to SPRING-INX.
2. Use the dataset's official train/validation/test splits if they exist. Pick a **random subset of 20 to 30 hours** of the official train part (many speakers, fixed random seed). Keep a separate held-out set of about 500 utterances from the official test part for benchmarking.
3. Light cleaning: drop empty lines, lines under 2 words, clips over 30 s.
4. **Boundary check:** count tokens that mix Tamil and Latin letters (glued like `sideல`, or hyphenated like `side-ல`). Print 20 examples. If there are any, run `split_mixed` below on the whole subset so every boundary has a space.
5. **Ending list (for analysis only, not for rewriting):** run `ending_frequency` to see which Tamil tokens most often follow an English word. Save the real endings (the spoken forms, for example `அ` or `ஆ`) as the `ENDINGS` list in the decision log. We use it later to count and analyse English + ending words.
6. Search the subset for the 17 unseen words. There must be zero hits.

```python
import re
from collections import Counter

TA = "\u0b80-\u0bff"          # Tamil Unicode block

def split_mixed(text):
    """One rule: a space at every Tamil/English boundary. Codes like REV-104 and 245/2B are untouched."""
    text = re.sub(rf"([A-Za-z0-9/])-?(?=[{TA}])", r"\1 ", text)   # side-ல, sideல -> side ல
    text = re.sub(rf"([{TA}])-?(?=[A-Za-z])", r"\1 ", text)        # லside -> ல side
    return re.sub(r"\s+", " ", text).strip()

ENDINGS = {"ல", "க்கு", "கு", "ஐ", "ஓட", "உம்", "ஏ", "ஆ", "லாம்"}   # starter list; extend from the frequency check

def is_english(tok):
    return bool(re.fullmatch(r"[A-Za-z0-9/\-]+", tok)) and bool(re.search(r"[A-Za-z]", tok))

def has_tamil(tok):
    return any("\u0b80" <= ch <= "\u0bff" for ch in tok)

def ending_frequency(lines):                      # which Tamil tokens follow English words?
    c = Counter()
    for line in lines:
        toks = line.split()
        for a, b in zip(toks, toks[1:]):
            if is_english(a) and has_tamil(b):
                c[b] += 1
    return c.most_common(50)

def ending_positions(tokens):                     # analysis: endings that sit right after an English word
    return [i for i, t in enumerate(tokens) if i > 0 and t in ENDINGS and is_english(tokens[i - 1])]
```

**Bottlenecks and fixes:**

| Bottleneck | Fix |
|---|---|
| Large download and storage | download only the Tamil part and the subset you need; keep it on Drive |
| Spelling noise in transcripts | accept it, but report it; do not hand-fix thousands of lines |
| Some English written in Tamil script | leave as is; Stage 2 teaches our rule |
| A few glued or hyphenated forms | `split_mixed` fixes them; read 100 random lines afterwards to confirm |
| An ending counts as its own word in WER | expected and the same for every system, so comparisons stay fair |

**Done when:** you have a cleaned subset with a space at every Tamil/English boundary, an `ENDINGS` list in the decision log, and a held-out benchmark set.

---

## Step 8: Zero-shot baselines on public data

**What:** run models nobody has trained for us and record how they do. This is the "before" picture.

**How:** on the SPRING-INX held-out set (about 500 utterances; use 300 for the slow big models):

| Model | Purpose |
|---|---|
| Whisper-Small | small baseline |
| Whisper-Medium | bigger baseline |
| Whisper-Large-v3-Turbo | best large Whisper candidate |
| IndicConformer (AI4Bharat) | a non-Whisper contrast model |

Check exact model names and licences before use. Use the **same decoding settings** for all: language Tamil, task transcribe, beam size 5, length limit to stop repeating loops. Score with **one shared normalizer** (Step 10) and the same `split_mixed` function applied to both answer key and output.

Record: WER, CER, how often English words come out in Tamil letters, hallucinated or looping text, deleted words (IndicConformer may delete a lot).

**Bottlenecks and fixes:**

| Bottleneck | Fix |
|---|---|
| Medium/Turbo are slow on a T4 | use 300 utterances for them, fp16, batch inference |
| Output style differs (glued or hyphenated vs spaced, Latin vs Tamil letters) | apply `split_mixed` to both sides; also report a "relaxed" score that maps known Tamil-letter spellings of English words to Latin |
| Hallucination loops | cap output length, count them separately |

**Done when:** a baseline table exists and is saved in `results/`.

---

## Step 9: Stage 1 training (pretrained Whisper-Small on SPRING-INX)

**What:** fine-tune pretrained Whisper-Small on your cleaned SPRING-INX subset using LoRA.

**Why Whisper-Small:** it fits on a free T4 and trains fast, so you can run many experiments. Only the best settings are repeated later on Medium or Large-v3-Turbo.

**How:**
1. Load pretrained Whisper-Small with the language tag `ta` and task `transcribe` for training labels. Do not suppress English tokens.
2. Add LoRA adapters:

```python
from peft import LoraConfig, get_peft_model
cfg = LoraConfig(r=32, lora_alpha=64, lora_dropout=0.05,
                 target_modules=["q_proj", "k_proj", "v_proj", "out_proj"],
                 bias="none", use_dora=False)     # DoRA = use_dora=True (Stage 2 comparison)
model = get_peft_model(base_model, cfg)
```

3. Starting settings (adjust using the held-out SPRING-INX **dev** only): learning rate about 5e-4 (go down to 2e-4 if loss jumps), effective batch 16, fp16, warmup 500 steps, 3 to 5 epochs, evaluate every 500 steps on about 300 held-out dev utterances, early stopping on WER.
4. **Speed test first:** train on **10 hours** and note the time per epoch. Then decide whether to scale to 20 or 30 hours. If WER gain from 10 h to 30 h is small, stop at 10 or 20 h (this also becomes a useful "how much Stage 1 data" result).
5. After training, run the held-out benchmark and compare with the zero-shot Whisper-Small from Step 8.

**Bottlenecks and fixes:**

| Bottleneck | Fix |
|---|---|
| Session disconnects | checkpoint to Drive every 500 steps + resume script (Step 1) |
| Out of memory | smaller batch + more gradient accumulation; turn on gradient checkpointing |
| Training too slow | smaller subset first; shorter clips; fp16 |
| WER does not improve | check in order: (1) is the same normalizer used for scoring? (2) label or tokenization bug, (3) learning rate, (4) bad transcripts in subset |
| Model forgets general Tamil | LoRA already limits this; compare on the held-out set before and after |

**Done when:** the Stage-1 model beats zero-shot Whisper-Small on the SPRING-INX held-out set, and the checkpoint is saved on Drive.

---

## Step 10: Build the tools while you wait

**What:** write and test all code that Part C needs, using SPRING-INX as practice data.

| Tool | What it does | How to test |
|---|---|---|
| **Normalizer** | one shared cleaning function (Unicode NFC, remove zero-width characters, Tamil digits → normal digits, lowercase English, put a space at every Tamil/English boundary with `split_mixed`, remove punctuation **by Unicode category** but keep `-` and `/`) | 10 hand-checked sentences |
| **Scorer** | WER, CER, `split_mixed` on both sides, strict and relaxed modes | compare with a hand-computed example |
| **Civic-word metrics** | civic-word error, false insertions, acronym kept in Latin, ID exact match | tiny made-up examples |
| **Switch-point tagger** | tags words Tamil / English / number; marks switch-point words and the endings that sit right after an English word (using the `ENDINGS` list) | the pasted SPRING-INX lines |
| **Speaker-resampling test** | compares two systems (resample speakers 10,000 times) | fake data with a known difference |
| **Prompt data-preparation** | for Path 1 training: builds `prompt + transcript` with the prompt ignored in the loss | decode a prepared example back to text and check which part is masked |
| **Simple fixer** | replaces words with close glossary matches | made-up wrong acronyms |

**Warning:** never remove punctuation with the pattern `\w`. It deletes Tamil vowel signs (like `ா`). Use Unicode category checks.

**Bottleneck:** the prompt data-preparation step is the easiest place for a silent bug.
**Fix:** test it now, with a printed example, before you ever need it.

**Done when:** each tool has a passing test and is saved in `src/`.

---

## Step 11: Transcribe incoming recordings

**What:** write down exactly what each speaker said, following Step 2.

**Why:** the transcripts are our answer key. A wrong answer key makes every score wrong.

**How:**
- Priority order: **test → dev → train**.
- **Test clips: written from scratch by humans, no Whisper draft.** A model draft would copy the model's style into the answer key and give it an unfair advantage. You write them; one helper writes them again independently; you decide every difference.
- **Train and dev:** helpers correct a Whisper draft (faster). You check 10% of them.
- Compute the difference between two humans on the test set (as WER). This is the "human floor".
- Common mistakes: copying the card, English in Tamil letters, gluing Tamil and English together (`portalல`, `portal-ல`), "fixing" grammar, guessing unclear words (use `<unk>`).
- Keep a progress sheet: clip, who transcribed, who checked, status.

**Bottleneck:** this is your biggest workload. As a rough estimate, expect **15 to 20 hours** for about 3.5 hours of audio.
**Fix:** give helpers all train and dev transcription with Appendix B. Spend your own time only on test transcription and checking. Work in 30-minute daily blocks per speaker so it never becomes a pile.

**Done when:** all clips have transcripts, the test set is double-checked, and the human-floor number is saved.

---

# PART C: AFTER DATA IS COLLECTED

## Step 12: Freeze the data

**What:** turn everything into list files and run automatic leak checks.

**How:**
- One line per clip: ID, audio path, length, speaker, split, card ID, quiet/noisy, noise type, gender, device, transcript, list of glossary words.
- Add cleaned transcript from the shared normalizer.
- **Checks that must all pass:** no speaker in two splits; no card in two splits; no identical transcript across splits; no very-similar transcript between train and test (flag if more than 80% of letter-triples match); the 17 unseen words absent from train transcripts, train cards, and the SPRING-INX subset.
- Dataset statistics: hours, clips, speakers, words, English-word share, share with English+ending words, noise counts, top 30 glossary words.
- Save file hashes in the decision log.

**Bottleneck:** a leak found late means redoing experiments.
**Fix:** run the checks as soon as the first few speakers are transcribed, not only at the end.

**Done when:** all checks pass and manifests are frozen.

---

## Step 13: Baselines on our own data

**What:** test everything on our dev set, then on our test set **once**.

| System | What it tells us |
|---|---|
| Whisper-Small / Medium / Large-v3-Turbo / IndicConformer (zero-shot) | how much existing models fail on e-Sevai Tanglish |
| **Stage-1 model** (trained in Step 9, no Stage 2) | what SPRING-INX training alone gives |
| Best zero-shot + glossary prompt (no training) | does simple prompting already help? |
| Best zero-shot + simple glossary spelling-fix (no training) | cheap baseline for Path 2 |

Record WER, CER, civic-word errors, acronym errors, number/ID errors, English-in-Tamil-letters rate, invented text.

**Bottleneck:** if the Stage-1 model is already very good on our data, there is little room to improve.
**Fix:** then shift the paper's weight to the new dataset, the unseen-term test, and noise analysis. Tell no one it "failed"; it is a finding.

**Done when:** baseline table is saved.

---

## Step 14: Stage 2 training and comparisons

**What:** continue training the Stage-1 model on our `train` split.

**How:** lower learning rate (about 2e-4 or less), up to about 15 epochs, early stopping on `dev_main` (patience 3), check dev WER every epoch.

**Run these on Whisper-Small, 3 random seeds each:**

| Run | Question |
|---|---|
| Stage 2 only (no Stage 1) | how much does our data alone give? |
| Stage 1 + Stage 2, LoRA | the main model |
| Stage 1 + Stage 2, **DoRA** (`use_dora=True`) | is DoRA better than LoRA? |
| Our train data at 25 / 50 / 75 / 100% | is our dataset size enough? |

**Optional (only if time):** rank 8 / 16 / 32; with/without noise augmentation; repeat the best setting on Whisper-Medium or Large-v3-Turbo (1 seed).

After Stage 2, check general Tamil on the SPRING-INX held-out set (did it get worse?).

**Bottlenecks and fixes:**

| Bottleneck | Fix |
|---|---|
| Overfitting (train loss falls, dev loss rises) | smaller rank, early stopping, more augmentation (noise, speed 0.9 / 1.1) |
| 3 seeds × many runs cost too much GPU | 3 seeds only for the 3 headline runs; 1 seed for the rest |
| DoRA ≈ LoRA | normal; report "no significant difference" |
| No gain over Stage-1 model | check transcript quality, normalizer mismatch, learning rate |

**Done when:** the best Stage-2 model clearly beats the Stage-1 model and baselines on dev.

---

## Step 15: Path 1, the cheat-sheet (contextual biasing)

**What:** before the model listens, give it a short list of likely civic words as a text prompt, so it spells new words correctly **without retraining**.

**Why:** new schemes and codes appear all the time. Retraining each time is not practical.

**How:**
- **Limit the list to about 10 to 15 words.** Tamil text uses many tokens and the prompt space is small.
- Try these ways of choosing words:

| Name | What it does | Usable in real life? |
|---|---|---|
| No prompt | nothing | yes (reference) |
| **Oracle** | the exact words in the sentence + random extras | no (upper limit only) |
| **Category** | user picks a service group (A to D); we give its common words | yes |
| **Static** | same 10 to 15 popular words for every clip | yes (control) |
| **Two-pass** | decode once without prompt, find glossary words that look similar to the output, decode again with them | yes (slower) |

- **Train with prompts** (Stage 2 variant): give each training clip a prompt that is sometimes the right words plus random extras, sometimes only random extras, sometimes empty. This teaches the model to use the cheat sheet and **not** to copy words that were not said. Never put an unseen word in a training prompt.
- At test time the cheat-sheet glossary **includes** the 12 unseen words (as if new schemes were added to the portal). The model never trained on them.
- Tune the number of words and number of extras on `dev_unseen` only.

**Measure:** civic-word error (seen and unseen), **false insertions** (a glossary word written but not spoken), WER on clips with no civic word (to prove no harm), extra time.

**Bottlenecks and fixes:**

| Bottleneck | Fix |
|---|---|
| Prompt data-preparation bug | tested in Step 10; if it still fails, use prompting at inference only and say so |
| Model ignores the prompt | train with prompts (above) |
| Model writes prompt words that were not said | add "extras only" training prompts; reduce the number of words |
| Prompt too long | cap at 10 to 15 words; prefer Latin acronyms (cheaper than Tamil words) |

**Done when:** at least one realistic method (Category or Two-pass) beats No-prompt and Static on dev unseen words without a big rise in false insertions. If not, report honestly and continue.

---

## Step 16: Path 2, the corrector

**What:** take the model's top 5 guesses per clip and let a corrector choose or repair the final text using the glossary.

**Why:** typical errors are acronyms in Tamil letters (`டிஎன்பிடிஎஸ்` instead of `TNPDS`), misspelled civic words, and dropped endings. These are easy to repair when you know the list of valid words.

**How (build in this order):**
1. **Top 5 guesses:** beam search with 5 results. Remove duplicates after cleaning. Compute the **best-of-5 WER**: the best any corrector could ever do. If it is barely better than guess #1, say so.
2. **Simple fixer (no AI model):** replace a word with a close glossary match (spelling similarity + known Tamil-letter spellings of acronyms) when similar enough. Tune the threshold on dev. **This is essential.** If the AI corrector cannot beat it, we do not claim it.
3. **AI corrector (open-weight LLM, 4-bit):** give it the 5 guesses + the 10 to 15 retrieved glossary words; ask for JSON `{"corrected": "..."}`. First test on 50 dev sentences that it does not destroy Tamil; drop it if it does. Use 6 to 8 solved dev examples in the prompt. Temperature 0.
4. **Safety rules:** keep the model's first guess if the LLM changes too many letters, changes digits/IDs that no guess supports, or returns invalid JSON.

**Measure:**
- **Fix rate:** wrong civic words that became right.
- **Harm rate:** right sentences that became wrong. This is the key honesty check.
- Simple fixer vs AI corrector, with confidence ranges.
- Time and memory cost.

**Combined test:** best Path 1 system → top 5 guesses → best corrector. Compare Path 1 alone, Path 2 alone, both. Check whether they fix the same errors.

**Bottlenecks and fixes:**

| Bottleneck | Fix |
|---|---|
| Small LLMs write poor Tamil | edit limits + safety rules; fall back to the simple fixer |
| Top 5 guesses almost identical | report the best-of-5 number; then the corrector has little headroom |
| LLM runs slowly on a T4 | run it only on the dev/test sentences (a few hundred), 4-bit |

**Done when:** safety rules are tuned and the harm rate is acceptable on dev. If the AI corrector is no better than the simple fixer, use the simple fixer in the combined system.

---

## Step 17: Final evaluation and analysis

**Rules before running:**
- Write the planned comparisons in `decision_log.md` first.
- Run test **once per final system**; log every run in `logs/test_access_log.md`.
- Before scoring, apply the **same normalizer (including `split_mixed`)** to both answer key and model output, so `portal ல`, `portal-ல` and `portalல` all count the same.

**Analyses (required unless marked optional):**

| # | Analysis | Question |
|---|---|---|
| 1 | Dataset statistics | What exactly is in our data? |
| 2 | Human floor | How much do two humans disagree? |
| 3 | Baselines | How do existing models fail? |
| 4 | Main results (mean ± spread over 3 seeds) | How much better is our trained model? |
| 5 | Stage 1 helps? DoRA vs LoRA? Data-size curve | Which choices matter? |
| 6 | Civic words and acronyms | Are OTP/CAN/TNPDS right? How often does English come out in Tamil letters? |
| 7 | Seen vs unseen words | Does it work on new schemes? |
| 8 | Path 1 study | Which cheat-sheet method works? False insertions? |
| 9 | Path 2 study | AI corrector vs simple fixer; fix vs harm |
| 10 | Switch-point words and endings | Are words at Tamil/English boundaries worse? Is the English word right but the ending after it wrong or missing? (found with the `ENDINGS` list) |
| 11 | Noise | Quiet vs noisy; extra synthetic noise at 20/10/5 dB on test |
| 12 | Length / English share / numbers | Where does it get worse? (merge groups under 30 clips) |
| 13 | Manual error labels | Label about 150 errors from 3 key systems: language boundary, civic word/acronym, English stem + ending, sound confusion, number/ID, invented text, "answer key wrong" |
| 14 | Forgetting check | Did general Tamil get worse? |
| 15 | Speed and size | Trainable %, memory, delay per clip, extra delay of biasing and corrector |
| 16 *(optional)* | Gender split, mapping to service code | descriptive extras |

**Statistics:**
- Compare two systems with **speaker resampling**: draw the 10 test speakers with replacement 10,000 times, recompute WER for both, report the average difference and 95% range. Clips from one person are not independent, so this is required.
- Call a difference real only if the 95% range excludes zero **and** it is larger than the spread between seeds.
- Adjust for the number of planned comparisons (Holm correction). Planned comparisons: best trained vs best baseline; Stage 1 + 2 vs Stage 2 only; DoRA vs LoRA; best biasing vs no biasing (unseen words); AI corrector vs simple fixer; combined vs best single path.
- With only 10 test speakers the ranges will be wide. That is honest, not a bug.

**Bottleneck:** analysis work piles up at the end.
**Fix:** because the scripts were built in Step 10, you only run them. Keep every result in `results/*.csv`; every paper number must come from one.

**Done when:** every table and figure is produced by a saved script.

---

## Step 18: Limitations and writing the paper

**Limitations to write (and what to say):**

| Limitation | What we do | What we say |
|---|---|---|
| Small corpus (about 3 to 4 h, 60 speakers) | Stage 1 data, light training, early stopping, data-size curve, 3 seeds | "Small domain set; the curve shows [...]" |
| Young college speakers only | record region/device info; no dialect or age claims | "May not hold for older speakers or other dialects" |
| Speech elicited by cards, not real counters | natural situation cards, several card writers | "Not recorded in real e-Sevai centres" |
| Different phones and rooms | record device and room; separate quiet vs noisy | "Device effects not controlled" |
| Noise is not real counter noise | real noise + synthetic test | "Noise results are indicative" |
| Tanglish writing is subjective | strict guide, double checks, human floor | "Annotator disagreement limits the best possible WER" |
| SPRING-INX has spelling noise and some English in Tamil script | accept it; split glued forms by rule, checked on 100 lines | "Stage 1 transcripts are used as published, with boundary spacing normalized" |
| Train/test leakage | split planned before recording; automatic checks | "Splits are speaker- and card-disjoint" |
| Unseen words may sound like seen ones | list the nearest seen word for each | "Unseen means unseen in text, not necessarily in sound" |
| Small test set | speaker resampling, no tiny groups | "Subgroup results are descriptive" |
| Whisper invents or loops text | length limit, counts reported | "Invented-text counts reported" |
| Prompt space small; biasing can add wrong words | 10 to 15 words; false-insertion measure | "Biasing trades recall for false insertions" |
| Small LLMs weak in Tamil | simple-fixer baseline, safety rules, harm rate | "Compared with a non-LLM baseline" |
| Glossary changes over time | source and date per entry | "Glossary reflects the portal as of [date]" |
| Speed depends on hardware | report GPU and settings | "Not tested on kiosk hardware" |
| Privacy | consent, dummy numbers, anonymous IDs | "Audio released only for consenting speakers" |

**Paper sections:** Introduction → Related work (verify every citation from the original source) → Dataset (glossary, cards, writing rules, splits, agreement) → Methods (Stage 1/2, biasing, corrector) → Experiments → Results → Error analysis (switch-points, endings, manual labels, failure examples) → Discussion → Limitations → Conclusion.

**Claims we make:** (1) a new e-Sevai Tanglish speech set with a writing standard and an unseen-term test; (2) a benchmark of how existing models fail; (3) two-stage adaptation results (LoRA vs DoRA) with seed variance; (4) a cheat-sheet (biasing) study on seen and unseen words; (5) a corrector study against a non-LLM baseline, with fix and harm rates.

**Claims we do not make:** "works for all Tamil Nadu citizens", "ready for kiosks", "method X is better" without ranges, or any number chosen after looking at the test set.

**Done when:** every number in the paper traces to a result file.

---

## If time runs short: cut in this order

1. Whisper-Medium / Large-v3-Turbo repeat of the best setting
2. Rank sweeps and augmentation ablation
3. Optional analyses (gender, service-code mapping)
4. The AI corrector (keep the simple fixer as Path 2)
5. Reduce speakers to the minimum column in Step 4

**Never cut:** the unseen-word test, the writing rules, the leak checks, the simple-fixer baseline, speaker-resampling statistics, the limitations section. These are what make the paper trustworthy.

---

## Appendix A: One-page sheet for recording helpers

1. Each speaker is a college student who agreed to take part. Read the consent text aloud; they must tick the box on the recorder page.
2. Session: 2 practice clips, then 20 real clips in a quiet room (test speakers only: last 7 with real noise in the same building, D-050).
3. Show only the card on the screen. **Do not read it out and do not tell them what to say.** Ask: "Say it in your own words, the way you talk to a friend. Use all the English words on the card."
4. Hesitations and small mistakes are fine. Re-record only if there is a loud noise, silence, or the speaker used the wrong card.
5. Speakers must **not** say real names, Aadhaar, CAN or phone numbers. Use only the numbers on the card.
6. Log each speaker's ID, gender, age band, district, phone type, and room type on the speaker sheet.
7. Upload after the session. Check the green tick (automatic audio check passed). If it failed, re-record.
8. Never mix speakers: one ID per person, always.

## Appendix B: One-page sheet for transcription helpers

1. Write **what was said**, not what the card said.
2. Tamil words in **Tamil letters**. English words in **Latin letters, lowercase**. Acronyms in **capitals** (OTP, TNPDS).
3. Put **one space** between any English word and the Tamil that follows it, whether it is an ending (ல, க்கு, ஐ, ஓட, ஏ, உம், லாம்) or a word (பண்ணணும், ஆகல, மாதிரி): `portal ல`, `certificate க்கு`, `upload பண்ணணும்`.
4. Never glue Tamil and English letters together and never put a hyphen between them. Wrong: `portalல`, `portal-ல`. Codes keep their own hyphens: `REV-104`.
5. Numbers as digits: `60 ரூபா`, `REV-104`.
6. Leave out hesitation sounds (um, ம்ம்). Unclear word: `<unk>`.
7. English word with a Tamil accent: write the English word the speaker meant, correctly spelled.
8. No punctuation. Do not correct the speaker's grammar.
9. If you are not sure about a case, write it in the "questions" column. Do not invent a new rule.

---

*If a step does not work in your setting (GPU, time, people), write it in `docs/decision_log.md` and update this file. Do not work around it silently.*
