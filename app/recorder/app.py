"""Tanglish e-Sevai recorder (P5): a small web app for phones and laptops.

Flow: login -> dashboard of 60 speaker slots (in recording order) -> open a slot -> speaker details + consent
-> mic check -> 20 cards, one clip each -> done.  The owner (admin) can download CSVs and all audio as a zip.

Each clip is recorded in the browser as WAV, checked on the server (length, loudness, distortion, silence),
converted to 16 kHz mono PCM-16 and saved.  Nothing is saved for the mic check.

Storage ("database" = append-only JSON-lines tables; the newest row per speaker/clip wins):
  meta/speakers.jsonl     speaker details + consent (no name/phone)
  private/personal.jsonl  name, phone, college (only in the private dataset and the owner's export)
  meta/clips.jsonl        one row per saved take (latest take = the one used)
  audio/SPK_xxx/SPK_xxx_NN.wav
Always a local folder (DATA_DIR); on the Hugging Face Space it is also pushed to a PRIVATE dataset every
2 minutes, and the tables are restored from it when the Space restarts.

Environment (Space secrets; never in code or git):
  RECORDER_USERS   "aditya:pw1,ashwin:pw2,divya:pw3,vivethasri:pw4"
  ADMIN_USERS      who may download data (default "aditya")
  SESSION_SECRET   any long random string (keeps people logged in across restarts)
  HF_DATASET_REPO  e.g. "yourname/tanglish-esevai-audio"   (private dataset)
  HF_TOKEN         write token for that dataset
  DATA_DIR         local folder (default ./recordings)

Run locally:
  RECORDER_USERS="aditya:test,ashwin:test" ../../.venv/bin/python app.py      -> http://localhost:7860
"""
import asyncio
import csv
import datetime as dt
import hashlib
import hmac
import io
import json
import os
import secrets
import tempfile
import threading
import time
import zipfile
from pathlib import Path
from zoneinfo import ZoneInfo

import soundfile as sf
from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from starlette.background import BackgroundTask

from audio_check import SR, check

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
OUT = Path(os.environ.get("DATA_DIR", HERE / "recordings"))
REPO = os.environ.get("HF_DATASET_REPO", "")
TOKEN = os.environ.get("HF_TOKEN", "")
USERS = dict(p.strip().split(":", 1) for p in os.environ.get("RECORDER_USERS", "").split(",") if ":" in p)
USERS = {k.strip().lower(): v for k, v in USERS.items()}
ADMINS = {u.strip().lower() for u in os.environ.get("ADMIN_USERS", "aditya").split(",") if u.strip()}
SECRET = os.environ.get("SESSION_SECRET") or secrets.token_hex(32)
COOKIE = "rec_session"
IST = ZoneInfo("Asia/Kolkata")
LOCAL_LOCK = threading.Lock()

CARDS = {r["card_id"]: r for r in csv.DictReader(open(DATA / "cards.tsv", encoding="utf-8"), delimiter="\t")}
EXAMPLES = ({r["card_id"]: r["example"] for r in csv.DictReader(open(DATA / "examples.tsv", encoding="utf-8"), delimiter="\t")}
            if (DATA / "examples.tsv").exists() else {})
SLOTS = {r["speaker_id"]: r for r in csv.DictReader(open(DATA / "speakers.csv", encoding="utf-8"))}
PLAN = {}
for r in csv.DictReader(open(DATA / "assignment.csv", encoding="utf-8")):
    PLAN.setdefault(r["speaker_id"], []).append(r)
for v in PLAN.values():
    v.sort(key=lambda r: int(r["clip_no"]))
META = json.loads((DATA / "meta.json").read_text(encoding="utf-8"))
N_CLIPS = 20

DISTRICTS = ["Ariyalur", "Chengalpattu", "Chennai", "Coimbatore", "Cuddalore", "Dharmapuri", "Dindigul", "Erode",
             "Kallakurichi", "Kancheepuram", "Kanniyakumari", "Karur", "Krishnagiri", "Madurai", "Mayiladuthurai",
             "Nagapattinam", "Namakkal", "Nilgiris", "Perambalur", "Pudukkottai", "Ramanathapuram", "Ranipet",
             "Salem", "Sivaganga", "Tenkasi", "Thanjavur", "Theni", "Thoothukudi", "Tiruchirappalli",
             "Tirunelveli", "Tirupathur", "Tiruppur", "Tiruvallur", "Tiruvannamalai", "Tiruvarur", "Vellore",
             "Viluppuram", "Virudhunagar", "Other (outside TN)"]
AGE_BANDS = ["18-20", "21-23", "24+"]

# ------------------------------------------------------------------ storage


def _scheduler():
    if not (REPO and TOKEN):
        return None
    from huggingface_hub import CommitScheduler, snapshot_download
    OUT.mkdir(parents=True, exist_ok=True)
    try:   # restore the tables so progress survives a Space restart (audio stays in the repo)
        snapshot_download(REPO, repo_type="dataset", token=TOKEN, local_dir=OUT,
                          allow_patterns=["meta/*.jsonl", "private/*.jsonl"])
    except Exception as e:  # noqa: BLE001
        print("restore failed (new repo?):", e)
    return CommitScheduler(repo_id=REPO, repo_type="dataset", folder_path=OUT, every=2, private=True, token=TOKEN,
                           allow_patterns=["meta/*", "private/*", "audio/*"])


SCHED = _scheduler()
LOCK = SCHED.lock if SCHED else LOCAL_LOCK


def now():
    return dt.datetime.now(IST).strftime("%Y-%m-%d %H:%M:%S")


def _append(name, rec):
    p = OUT / name
    p.parent.mkdir(parents=True, exist_ok=True)
    with LOCK:
        with open(p, "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")


def _read(name):
    p = OUT / name
    if not p.exists():
        return []
    with LOCK:
        lines = p.read_text(encoding="utf-8").splitlines()
    return [json.loads(x) for x in lines if x.strip()]


def latest(name):
    """speaker_id -> newest row of a details table."""
    out = {}
    for r in _read(name):
        out[r["speaker_id"]] = r
    return out


def clips_by_speaker():
    """speaker_id -> {clip_no: newest take row}."""
    out = {}
    for r in _read("meta/clips.jsonl"):
        out.setdefault(r["speaker_id"], {})[int(r["clip_no"])] = r
    return out


# ------------------------------------------------------------------ login (signed cookie)


def _sign(user, exp):
    return hmac.new(SECRET.encode(), f"{user}|{exp}".encode(), hashlib.sha256).hexdigest()


def make_token(user):
    exp = int(time.time()) + 14 * 24 * 3600
    return f"{user}|{exp}|{_sign(user, exp)}"


def current_user(req: Request):
    tok = req.cookies.get(COOKIE, "")
    try:
        user, exp, sig = tok.split("|")
        if int(exp) > time.time() and user in USERS and hmac.compare_digest(sig, _sign(user, int(exp))):
            return user
    except ValueError:
        pass
    return None


def need_user(req):
    u = current_user(req)
    if not u:
        raise HTTPException(401, "Please log in again.")
    return u


def need_admin(req):
    u = need_user(req)
    if u not in ADMINS:
        raise HTTPException(403, "Only the owner can download data.")
    return u


def need_slot(spk):
    if spk not in SLOTS:
        raise HTTPException(404, "No such speaker slot.")
    return SLOTS[spk]


# ------------------------------------------------------------------ app

app = FastAPI(title="Tanglish recorder", docs_url=None, redoc_url=None, openapi_url=None)


@app.middleware("http")
async def no_cache(request, call_next):
    resp = await call_next(request)
    if request.url.path.startswith("/api/") or request.url.path in ("/", "/index.html"):
        resp.headers["Cache-Control"] = "no-store"
    return resp


@app.post("/api/login")
async def login(req: Request):
    body = await req.json()
    user = str(body.get("user", "")).strip().lower()
    pw = str(body.get("password", ""))
    if user not in USERS or not hmac.compare_digest(USERS[user].encode(), pw.encode()):
        await asyncio.sleep(0.6)
        raise HTTPException(401, "Wrong name or password.")
    resp = JSONResponse({"user": user, "admin": user in ADMINS})
    https = req.url.scheme == "https" or req.headers.get("x-forwarded-proto") == "https"
    resp.set_cookie(COOKIE, make_token(user), max_age=14 * 24 * 3600, httponly=True,
                    samesite="none" if https else "lax", secure=https)
    return resp


@app.post("/api/logout")
def logout():
    resp = JSONResponse({"ok": True})
    resp.delete_cookie(COOKIE)
    return resp


@app.get("/api/me")
def me(req: Request):
    u = current_user(req)
    return {"user": u, "admin": (u in ADMINS) if u else False, "users": sorted(USERS),
            "districts": DISTRICTS, "age_bands": AGE_BANDS}


def slot_summary(spk, det, pers, clips):
    s = SLOTS[spk]
    d = det.get(spk)
    n = len(clips.get(spk, {}))
    status = "done" if n >= N_CLIPS else "recording" if n else "details" if d else "open"
    return {**s, "status": status, "clips_done": n, "collector_user": d["collector"] if d else None,
            "name": (pers.get(spk) or {}).get("name", "") if d else ""}


@app.get("/api/slots")
def slots(req: Request):
    need_user(req)
    det, pers, clips = latest("meta/speakers.jsonl"), latest("private/personal.jsonl"), clips_by_speaker()
    rows = [slot_summary(k, det, pers, clips) for k in SLOTS]
    rows.sort(key=lambda r: int(r["record_order"]))
    return rows


def can_edit(user, spk, det):
    d = det.get(spk)
    return user in ADMINS or not d or d["collector"] == user


@app.get("/api/slot/{spk}")
def slot(spk: str, req: Request):
    user = need_user(req)
    need_slot(spk)
    det, pers, clips = latest("meta/speakers.jsonl"), latest("private/personal.jsonl"), clips_by_speaker()
    mine = clips.get(spk, {})
    cards = []
    for a in PLAN[spk]:
        c = CARDS[a["card_id"]]
        n = int(a["clip_no"])
        t = mine.get(n)
        cards.append({"clip_no": n, "room": a["room"], "card_id": c["card_id"], "type": c["type"],
                      "topic": c["topic"], "words": [w for w in c["words"].split(" | ") if w],
                      "must_say": [w for w in c["must_say"].split(" | ") if w], "situation": c["situation"],
                      "instruction": META["instruction"][c["type"]], "example": EXAMPLES.get(c["card_id"], ""),
                      "saved": bool(t), "dur": t["dur"] if t else None, "warnings": t["warnings"] if t else [],
                      "take": t["take"] if t else 0})
    d = det.get(spk)
    return {"slot": slot_summary(spk, det, pers, clips), "details": d, "personal": pers.get(spk) if d else None,
            "can_edit": can_edit(user, spk, det), "cards": cards, "practice": META["practice"]}


@app.post("/api/slot/{spk}/details")
async def save_details(spk: str, req: Request):
    user = need_user(req)
    s = need_slot(spk)
    det = latest("meta/speakers.jsonl")
    if not can_edit(user, spk, det):
        raise HTTPException(403, f"{spk} is being recorded by {det[spk]['collector']}.")
    b = await req.json()
    name = str(b.get("name", "")).strip()
    phone = "".join(ch for ch in str(b.get("phone", "")) if ch.isdigit() or ch == "+")
    errs = []
    if len(name) < 2:
        errs.append("speaker name")
    if b.get("age_band") not in AGE_BANDS:
        errs.append("age")
    if b.get("home_district") not in DISTRICTS:
        errs.append("home district")
    if not str(b.get("phone_model", "")).strip():
        errs.append("recording device")
    if not b.get("gender_ok"):
        errs.append(f"confirm the speaker is {'male' if s['gender'] == 'M' else 'female'}")
    if not b.get("consent_research"):
        errs.append("research consent (required)")
    if errs:
        raise HTTPException(400, "Please fill: " + ", ".join(errs) + ".")
    old = det.get(spk)
    _append("private/personal.jsonl", {"speaker_id": spk, "name": name[:80], "phone": phone[:15],
                                       "college": str(b.get("college", "")).strip()[:120], "time": now()})
    _append("meta/speakers.jsonl", {
        "speaker_id": spk, "split": s["split"], "tier": s["tier"], "gender": s["gender"], "pilot": s["pilot"],
        "collector": old["collector"] if old else user, "edited_by": user,
        "consent_research": True, "consent_release": bool(b.get("consent_release")),
        "session_date": old["session_date"] if old else now()[:10],
        "age_band": b["age_band"], "home_district": b["home_district"],
        "phone_model": str(b.get("phone_model", "")).strip()[:80],
        "quiet_room": str(b.get("quiet_room", "")).strip()[:80],
        "noisy_place": str(b.get("noisy_place", "")).strip()[:80],
        "notes": str(b.get("notes", "")).strip()[:500], "time": now()})
    return {"ok": True}


def _read_wav(data: bytes):
    try:
        x, sr = sf.read(io.BytesIO(data), dtype="float32", always_2d=False)
    except Exception:  # noqa: BLE001
        raise HTTPException(400, "Could not read the recording. Please record again.")
    return sr, x


def _stats(m):
    return {"dur": round(m["dur"], 1), "loud_db": round(m["speech_db"]), "speech_pct": round(100 * m["speech_frac"])}


@app.post("/api/mictest")
async def mictest(req: Request, audio: UploadFile = File(...)):
    need_user(req)
    sr, x = _read_wav(await audio.read())
    _, m, hard, warn = check(sr, x)
    return {"ok": not hard, "hard": hard, "warn": warn, "stats": _stats(m)}


@app.post("/api/slot/{spk}/clip/{n}")
async def save_clip(spk: str, n: int, req: Request, audio: UploadFile = File(...), force: str = Form("0")):
    user = need_user(req)
    s = need_slot(spk)
    det = latest("meta/speakers.jsonl")
    if spk not in det:
        raise HTTPException(400, "Fill the speaker details first.")
    if not can_edit(user, spk, det):
        raise HTTPException(403, f"{spk} is being recorded by {det[spk]['collector']}.")
    if not 1 <= n <= N_CLIPS:
        raise HTTPException(404, "No such clip.")
    sr, data = _read_wav(await audio.read())
    x, m, hard, warn = check(sr, data)
    st = _stats(m)
    if hard:
        return {"saved": False, "hard": hard, "warn": warn, "stats": st}
    if warn and force != "1":
        return {"saved": False, "hard": [], "warn": warn, "stats": st, "confirm": True}
    a = PLAN[spk][n - 1]
    rel = f"audio/{spk}/{spk}_{n:02d}.wav"
    path = OUT / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    with LOCK:
        sf.write(path, x, SR, subtype="PCM_16")
    takes = sum(1 for r in _read("meta/clips.jsonl") if r["speaker_id"] == spk and int(r["clip_no"]) == n)
    _append("meta/clips.jsonl", {
        "speaker_id": spk, "clip_no": n, "card_id": a["card_id"], "pool": a["pool"], "split": s["split"],
        "room": a["room"], "file": rel, "dur": round(m["dur"], 2), "speech_db": round(m["speech_db"], 1),
        "clip_frac": round(m["clip_frac"], 4), "speech_frac": round(m["speech_frac"], 2), "warnings": warn,
        "saved_anyway": bool(warn), "take": takes + 1, "collector": user, "input_sr": sr,
        "device": req.headers.get("user-agent", "")[:200], "time": now()})
    done = len(clips_by_speaker().get(spk, {}))
    return {"saved": True, "hard": [], "warn": warn, "stats": st, "clips_done": done}


# ------------------------------------------------------------------ recordings page: list, play, delete


def _rewrite(name, keep):
    """Rewrite a table keeping only rows where keep(row) is True (used for deletes). Returns rows removed."""
    p = OUT / name
    if not p.exists():
        return 0
    with LOCK:
        rows = [x for x in p.read_text(encoding="utf-8").splitlines() if x.strip()]
        kept = [x for x in rows if keep(json.loads(x))]
        p.write_text("".join(x + "\n" for x in kept), encoding="utf-8")
    return len(rows) - len(kept)


def _remote_delete(patterns, msg):
    """Remove files from the private dataset too (the 2-minute sync only adds/updates files, never deletes)."""
    if not (REPO and TOKEN):
        return
    try:
        from huggingface_hub import HfApi
        HfApi(token=TOKEN).delete_files(REPO, delete_patterns=patterns, repo_type="dataset", commit_message=msg)
    except Exception as e:  # noqa: BLE001  (file may not be uploaded yet: nothing to delete)
        print("remote delete:", patterns, e)


@app.get("/api/library")
def library(req: Request):
    user = need_user(req)
    det, pers, clips = latest("meta/speakers.jsonl"), latest("private/personal.jsonl"), clips_by_speaker()
    out = []
    for spk in sorted(set(det) | set(clips), key=lambda k: int(SLOTS[k]["record_order"])):
        cl = []
        for n, r in sorted(clips.get(spk, {}).items()):
            c = CARDS.get(r["card_id"], {})
            cl.append({"clip_no": n, "card_id": r["card_id"], "topic": c.get("topic", ""), "room": r["room"],
                       "dur": r["dur"], "warnings": r["warnings"], "take": r["take"], "collector": r["collector"],
                       "time": r["time"]})
        out.append({**slot_summary(spk, det, pers, clips), "clips": cl, "can_edit": can_edit(user, spk, det),
                    "can_delete_speaker": user in ADMINS})
    return out


@app.get("/api/audio/{spk}/{n}")
def audio(spk: str, n: int, req: Request):
    need_user(req)
    need_slot(spk)
    r = clips_by_speaker().get(spk, {}).get(n)
    if not r:
        raise HTTPException(404, "No such clip.")
    path = OUT / r["file"]
    if not path.exists() and REPO and TOKEN:   # saved before the last restart: fetch from the private dataset
        from huggingface_hub import hf_hub_download
        path = Path(hf_hub_download(REPO, r["file"], repo_type="dataset", token=TOKEN))
    if not path.exists():
        raise HTTPException(404, "Audio file not found.")
    return FileResponse(path, media_type="audio/wav")


@app.delete("/api/slot/{spk}/clip/{n}")
def delete_clip(spk: str, n: int, req: Request):
    user = need_user(req)
    need_slot(spk)
    det = latest("meta/speakers.jsonl")
    if not can_edit(user, spk, det):
        raise HTTPException(403, "Only the speaker's collector or the owner can delete clips.")
    if not _rewrite("meta/clips.jsonl", lambda r: not (r["speaker_id"] == spk and int(r["clip_no"]) == n)):
        raise HTTPException(404, "No such clip.")
    rel = f"audio/{spk}/{spk}_{n:02d}.wav"
    with LOCK:
        (OUT / rel).unlink(missing_ok=True)
    _remote_delete([rel], f"delete {spk} clip {n}")
    _append("meta/deletions.jsonl", {"speaker_id": spk, "what": f"clip {n}", "by": user, "time": now()})
    return {"ok": True, "clips_done": len(clips_by_speaker().get(spk, {}))}


@app.delete("/api/slot/{spk}")
def delete_speaker(spk: str, req: Request):
    """Remove a speaker completely (all clips, details, name/phone); the slot becomes open again. Owner only."""
    user = need_admin(req)
    need_slot(spk)
    gone = _rewrite("meta/clips.jsonl", lambda r: r["speaker_id"] != spk)
    _rewrite("meta/speakers.jsonl", lambda r: r["speaker_id"] != spk)
    _rewrite("private/personal.jsonl", lambda r: r["speaker_id"] != spk)
    with LOCK:
        for f in (OUT / "audio" / spk).glob("*.wav"):
            f.unlink(missing_ok=True)
    _remote_delete([f"audio/{spk}/*"], f"delete speaker {spk}")
    _append("meta/deletions.jsonl", {"speaker_id": spk, "what": f"speaker ({gone} clip rows)", "by": user,
                                     "time": now()})
    return {"ok": True}


# ------------------------------------------------------------------ exports (owner only)


def _csv_text(rows, cols):
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=cols, extrasaction="ignore")
    w.writeheader()
    for r in rows:
        w.writerow({k: ("; ".join(v) if isinstance(v, list) else v) for k, v in r.items()})
    return "﻿" + buf.getvalue()       # BOM so Excel shows Tamil correctly


def _csv_response(rows, cols, fname):
    return Response(_csv_text(rows, cols), media_type="text/csv; charset=utf-8",
                    headers={"Content-Disposition": f'attachment; filename="{fname}"'})


SPK_COLS = ["speaker_id", "record_order", "split", "tier", "gender", "pilot", "status", "clips_done", "collector",
            "name", "phone", "college", "consent_research", "consent_release", "session_date", "age_band",
            "home_district", "phone_model", "quiet_room", "noisy_place", "notes", "last_update"]


@app.get("/api/export/speakers.csv")
def export_speakers(req: Request):
    need_admin(req)
    det, pers, clips = latest("meta/speakers.jsonl"), latest("private/personal.jsonl"), clips_by_speaker()
    rows = []
    for spk in sorted(SLOTS, key=lambda k: int(SLOTS[k]["record_order"])):
        s, d, p = SLOTS[spk], det.get(spk, {}), pers.get(spk, {})
        summ = slot_summary(spk, det, pers, clips)
        rows.append({**s, **{k: d.get(k, "") for k in ("collector", "session_date", "age_band", "home_district",
                                                         "phone_model", "quiet_room", "noisy_place", "notes")},
                     **{k: p.get(k, "") for k in ("name", "phone", "college")},
                     "status": summ["status"], "clips_done": summ["clips_done"],
                     "consent_research": "yes" if d.get("consent_research") else "",
                     "consent_release": ("yes" if d.get("consent_release") else "no") if d else "",
                     "last_update": d.get("time", "")})
    return _csv_response(rows, SPK_COLS, f"speakers_{now()[:10]}.csv")


CLIP_COLS = ["speaker_id", "clip_no", "file", "card_id", "split", "pool", "room", "topic", "words", "must_say",
             "situation", "dur", "speech_db", "clip_frac", "speech_frac", "warnings", "saved_anyway", "take",
             "collector", "input_sr", "device", "time"]


def clip_rows():
    rows = []
    for cl in clips_by_speaker().values():
        for r in cl.values():
            c = CARDS.get(r["card_id"], {})
            rows.append({**r, "topic": c.get("topic", ""), "words": c.get("words", ""),
                         "must_say": c.get("must_say", ""), "situation": c.get("situation", "")})
    rows.sort(key=lambda r: (int(SLOTS[r["speaker_id"]]["record_order"]), int(r["clip_no"])))
    return rows


@app.get("/api/export/clips.csv")
def export_clips(req: Request):
    need_admin(req)
    return _csv_response(clip_rows(), CLIP_COLS, f"clips_{now()[:10]}.csv")


@app.get("/api/export/audio.zip")
def export_audio(req: Request):
    """All saved clips (latest take) as 16 kHz WAV, one folder per speaker, plus clips.csv."""
    need_admin(req)
    rows = clip_rows()
    remote = None
    if REPO and TOKEN and any(not (OUT / r["file"]).exists() for r in rows):
        from huggingface_hub import snapshot_download     # clips saved before the last restart live only online
        remote = Path(snapshot_download(REPO, repo_type="dataset", token=TOKEN, allow_patterns=["audio/*"]))
    tmp = tempfile.NamedTemporaryFile(suffix=".zip", delete=False)
    missing = []
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as z:
        for r in rows:
            src = OUT / r["file"]
            if not src.exists() and remote and (remote / r["file"]).exists():
                src = remote / r["file"]
            if src.exists():
                z.write(src, "tanglish_audio/" + r["file"].removeprefix("audio/"))
            else:
                missing.append(r["file"])
        z.writestr("tanglish_audio/clips.csv", _csv_text(rows, CLIP_COLS))
        if missing:
            z.writestr("tanglish_audio/MISSING.txt", "\n".join(missing))
    tmp.close()
    return FileResponse(tmp.name, media_type="application/zip", filename=f"tanglish_audio_{now()[:10]}.zip",
                        background=BackgroundTask(os.unlink, tmp.name))


# ------------------------------------------------------------------ frontend

app.mount("/", StaticFiles(directory=HERE / "static", html=True), name="static")

if __name__ == "__main__":
    import uvicorn
    if not USERS:
        raise SystemExit("Set RECORDER_USERS, e.g. RECORDER_USERS='aditya:test,ashwin:test'")
    uvicorn.run(app, host="0.0.0.0", port=int(os.environ.get("PORT", 7860)))
