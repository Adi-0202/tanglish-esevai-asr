# Rating guide: does the computer's text mean the same as what was said?

Thank you for helping. You will see sentences people spoke in Tanglish (Tamil + English).
For each one there is the **reference** (what a person typed after listening) and one
**output** (what a speech-to-text computer wrote). Give the output a **meaning** score from 1 to 5.

**Time:** about 2 hours in total. Take a break every 30–40 minutes. You can stop and continue later.

## How to do it

1. Open your copy of the sheet (Google Sheets or Excel). Each row has: `clip`, `item`,
   `reference`, `output`, `meaning`, `note`.
2. The same clip has 2–4 outputs, one per row. Read the reference, then score **each output on its own**.
3. Type one number 1–5 in `meaning`. Use `note` only if something is strange (optional).
4. Do not sort, delete or add rows. Do not change the `item` column.
5. Do not talk to the other raters about your scores until everyone is done.
6. Save as CSV and send it back. The file will be named `ratings_R1.csv`, `ratings_R2.csv`, ... (no names).

## The scale: think "would a reader understand the same thing?"

| Score | Meaning | Example (reference → output) |
|---|---|---|
| **5** | Same meaning. Only spelling, spacing, or spoken vs written form differ. | `இப்போ check up பண்ணனும்` → `இப்ப checkup பண்ணணும்` |
| **4** | Almost the same: a small word is missing or wrong, but the message is clearly the same. | `அது தான் sir நான் சொன்னேன்` → `அதுதான் நான் சொன்னேன்` |
| **3** | Main idea still there, but one important part is lost or wrong. | `நாளைக்கு office வாங்க` → `நாளைக்கு வாங்க` |
| **2** | A key word is wrong, so the meaning changes or is confusing (wrong name, number, place, service, yes/no). | `அந்த form கொடுங்க` → `இந்த phone கொடுங்க` |
| **1** | Meaning lost: wrong words, nonsense, repeated text, or empty. | `உங்க area ல` → `அங்க travel` / `சரி சரி சரி சரி ...` |

## Rules for tricky cases

- **Spelling does not matter, meaning does.** `இல்லை` and `இல்ல`, `aadhaar` and `aadhar`, `check up` and `checkup` are the same → can be 5.
- **English written in Tamil letters** (`போன்` for `phone`) is fine if it is clearly the same word → 4 or 5.
- **Small changes that change who / when / yes-no DO matter:** `அந்த` (that) vs `இந்த` (this), `வந்தேன்` (I came) vs `வருவேன்` (I will come), `இருக்கு` vs `இல்ல`.
  Score these by how much the sentence meaning changes (usually 3 or 2).
- **Fillers** (`ஆ`, `உம்`, `ஹம்`) missing or added: ignore them.
- **Extra repeated text** at the end of a good output: 2 or 3 depending on how much junk.
- **The reference itself may have a typo.** If the output is the correct spelling of what the reference clearly meant, give 5.
- If you cannot decide between two scores, pick the lower one only if a real reader would be confused.

## Before you start: 10 practice rows

Do the first 10 rows, then check with the coordinator that you understood the scale.
Practice rows are not counted differently, but this avoids redoing everything later.
