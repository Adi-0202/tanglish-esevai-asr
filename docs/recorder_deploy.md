# Recorder: how to put it online (owner does this once, ~20 min)

The recorder (`app/recorder/`) becomes one web link that works on **any phone or laptop browser** for all four of us
(Aditya, Ashwin, Divya, Vivethasri).

```
phone/laptop browser ──HTTPS──> Render web service (Docker: FastAPI app + web page, free)
                                      │ every 2 min
                                      ▼
                        PRIVATE Hugging Face dataset (audio + tables)
```

**Why this setup**
- Phones only allow the microphone on **HTTPS** sites. Render gives HTTPS for free.
- Why Render and not a Hugging Face Space: the free HF Space hit the account's "CPU Basic quota limit" and was paused
  (2026-12-05). The private HF **dataset** (storage) is not affected by that limit, so storage stays on HF.
- Render's disk is wiped when the service restarts or sleeps, so everything is pushed to a **private dataset** (permanent; only you
  can see it). On restart the app reloads its tables from there, so progress is never lost.
- Each person has their own **login**. The link alone is not enough to record. Only **aditya** (owner) can download data.

> Claude must not create accounts or handle tokens/passwords. You do steps 1–5 yourself.

## What the app does
1. **Login**: tap your name and type your password.
2. **Dashboard**: all 60 speaker slots in recording order (pilot → test → dev → train → stretch), with gender,
   split, progress and who recorded each. Filters: Test/Dev/Train, Male/Female, Open/In progress/Done/Mine.
3. **Open a slot** → **speaker details** (name, phone, college, district, age, device, rooms, notes) + **consent**.
   The slot then belongs to whoever saved it (others see it locked; the owner can still edit it).
4. **Mic check & practice** (nothing saved) → **20 clips**: card on screen, big red record button, live level meter,
   listen back, **Check & save**. Bad audio is refused on the spot; borderline audio asks "Save anyway?".
5. **🎵 Recordings** page (everyone): every speaker with their clips; play any clip. The speaker's collector or the
   owner can **delete a clip** (then record it again). Only the owner can **delete a whole speaker** (all clips, details,
   name and phone; the slot becomes open again; type the SPK id to confirm). Deletes also remove the files from the
   private dataset and are logged in `meta/deletions.jsonl`.
6. **Owner downloads** (dashboard, aditya only): Speakers CSV, Clips CSV, All audio (.zip of 16 kHz WAV per speaker).

## Where the data is stored (inside the private dataset)
| File | What |
|---|---|
| `meta/speakers.jsonl` | details + consent per speaker (no name/phone) |
| `private/personal.jsonl` | name, phone, college |
| `meta/clips.jsonl` | one row per saved take (the latest take of a clip is the one used) |
| `meta/deletions.jsonl` | who deleted which clip/speaker and when |
| `audio/SPK_xxx/SPK_xxx_NN.wav` | the clips, 16 kHz mono 16-bit |

---

## 1. Hugging Face account
Sign up at https://huggingface.co (free). Your username appears in your profile link: `huggingface.co/<hf-username>`.

## 2. Private dataset (where the data goes)
New → **Dataset** → name `tanglish-esevai-audio` → **Private** → Create.
Its id is `<hf-username>/tanglish-esevai-audio`.

## 3. Access token (lets the app write to that dataset)
Settings → **Access Tokens** → Create new token → **Write** (or fine-grained with write access to that one dataset).
Copy it once; do not paste it anywhere else (not in chat, not in git).

## 4. Push the app to GitHub
Render builds the app from our GitHub repo (`Adi-0202/tanglish-esevai-asr`, folder `app/recorder`). Before every
deploy: `.venv/bin/python src/build_recorder.py`, then commit and push `app/recorder/` (it holds only code and card
data, never names or audio). Render redeploys automatically after each push.

## 5. The Render web service (the app)
1. Sign up at https://render.com (free) with **GitHub**, and allow Render to see the `tanglish-esevai-asr` repo.
2. **New + → Web Service** → pick the repo.
3. Settings:

| Field | Value |
|---|---|
| Name | `tanglish-recorder` (the link becomes `https://tanglish-recorder.onrender.com`, or with a suffix if taken) |
| Language | **Docker** |
| Branch | `main` |
| Region | **Singapore** (closest to Tamil Nadu) |
| Root Directory | `app/recorder` |
| Dockerfile Path | `./Dockerfile` (default) |
| Instance Type | **Free** |

4. **Environment Variables** (same page, or later under *Environment*), four of them:

| Key | Value |
|---|---|
| `HF_TOKEN` | the token from step 3 |
| `HF_DATASET_REPO` | `<hf-username>/tanglish-esevai-audio` |
| `RECORDER_USERS` | `aditya:<pw1>,ashwin:<pw2>,divya:<pw3>,vivethasri:<pw4>` |
| `SESSION_SECRET` | any long random text (run `openssl rand -hex 32` in Terminal) |

Usernames must be exactly these four (lower case). `aditya` is the owner (admin). Give each friend their own password
privately. To change a password later, edit the variable; Render restarts the app.

5. **Deploy Web Service**. The first build takes ~5 minutes (Logs tab: "Your service is live"). If it fails, copy
   the last lines of the log and send them to me.

**Free plan:** after 15 min without visits the app sleeps; the next visit wakes it in ~1 minute (just wait on the
page). Nothing is lost: tables are reloaded from the dataset, audio is fetched from it when needed. It only sleeps after 15 quiet
minutes, and clips are pushed every 2 minutes (plus once more when the app shuts down), so every clip is already safe.

## 6. Test it (5 min)
1. Open the Render link (`https://tanglish-recorder.onrender.com` or what Render shows) on your **phone**.
2. Log in as `aditya`. You should see 60 slots and the "Owner downloads" box.
3. Press **🎧 Mic check** → allow the microphone → record the practice card. "Sounds good ✔" = the phone works.
4. Do the same on a friend's phone with their login (they will not see the downloads box).
5. After the first real clip, open the dataset (step 2) → Files: within ~2 minutes `audio/SPK_xxx/SPK_xxx_01.wav`
   and `meta/clips.jsonl` appear.

## Good to know
- **One shared database for all four of us:** everyone opens the same link, so everyone sees the same 60 slots,
  progress and recordings live (refresh the page to see others' new clips). Nothing is stored on anyone's phone.
- **Local tests are separate:** clips recorded on the laptop at http://localhost:7860 stay on the laptop; they do not
  appear in the online app.
- **Deleted for good?** The file disappears from the dataset's file list at once, but Hugging Face keeps old
  versions in the dataset's history. If a speaker withdraws consent, also run (owner, once, in Python):
  `HfApi().super_squash_history("<hf-username>/tanglish-esevai-audio", repo_type="dataset")` to wipe the history.
- **Sleeping:** the free Render service sleeps after 15 min without visits; opening the link wakes it in about a minute.
- **Phone permission:** the first time, the browser asks "Allow microphone?" → Allow. If you blocked it: browser site
  settings → Microphone → Allow, then reload.
- **Re-record:** tap the clip number in the strip, record again, save; the new take replaces the old file (every take
  is still logged in `clips.jsonl`).
- **Resume:** open the slot again → **Continue**; it jumps to the first unsaved clip.
- **Wrong slot (male speaker in a female slot etc.):** the form asks to confirm the gender. If a slot was filled by
  mistake, tell the owner; we fix it in the tables.
- **If cards change:** `src/make_cards.py`, then `src/build_recorder.py`, then commit + push (Render redeploys; only
  before that speaker records).
- **Downloads:** save exported CSV/zip files under `data/private/` (git-ignored). They contain names and phone numbers.
  The "All audio" zip is fetched from the private dataset if the app restarted or slept, so the first download after a
  restart takes longer.
- **Get everything with the CLI instead (P6):**
  ```bash
  .venv/bin/hf download <hf-username>/tanglish-esevai-audio --repo-type dataset --local-dir data/private/recorder
  ```
- **Run it on the laptop (no internet / testing):**
  ```bash
  cd app/recorder && RECORDER_USERS="aditya:test" ../../.venv/bin/python app.py
  ```
  then open http://localhost:7860. Clips are saved in `app/recorder/recordings/` (git-ignored). Phones cannot use a
  laptop-hosted page (no HTTPS), so this is laptop-only.
