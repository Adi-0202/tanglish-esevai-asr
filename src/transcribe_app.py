"""P6 step 2: typing page for transcripts (runs only on this Mac).

    .venv/bin/python src/transcribe_app.py             # then open http://127.0.0.1:8765
    .venv/bin/python src/transcribe_app.py --status    # who typed how much
    .venv/bin/python src/transcribe_app.py --export-test aditya friend
                                                       # two files for src/compare_transcripts.py (human agreement)

- Train/dev: starts from the model-B draft. One person per clip is enough.
- Test: empty box, no draft, no card values. Each person types alone and never sees the other's text.
- The name "final" settles test clips: it sees both texts, only after two people have typed the clip. A settled clip is
  locked for the typists, so the agreement number stays honest.
- Every save is added to data/private/transcripts/typed.jsonl (old versions stay; the newest one counts).
"""
import argparse
import collections
import json
import re
import threading
from datetime import datetime
from pathlib import Path

import p6_prepare as p6
from text_norm import check_rules, normalize

PORT = 8765
FINAL = "final"
STYLE = Path(__file__).resolve().parents[1] / "app/recorder/static/style.css"      # same look as the recorder
WHO = re.compile(r"[a-z]{2,20}")
LOCK = threading.Lock()


def typed_file():
    return p6.TRANS / "typed.jsonl"


def load_typed():
    """(clip id, take) -> {who: newest saved row}"""
    out = collections.defaultdict(dict)
    for r in p6._jsonl(typed_file()):
        out[r["id"], r["rec"]].pop(r["who"], None)      # newest saver goes last
        out[r["id"], r["rec"]][r["who"]] = r
    return out


def visible(clip, rows, who):
    """The saved row this person may see. Test: only their own. Train/dev: the newest by anyone."""
    if clip["split"] == "test" or who == FINAL:
        return rows.get(who)
    return list(rows.values())[-1] if rows else None


def typists(rows):
    return {w: r["text"] for w, r in rows.items() if w != FINAL}


def can_settle(clip, rows):
    return clip["split"] == "test" and len(typists(rows)) >= 2


def make_app(port=PORT):
    from fastapi import FastAPI, HTTPException, Request
    from fastapi.responses import FileResponse, JSONResponse
    app = FastAPI()
    hosts = {f"127.0.0.1:{port}", f"localhost:{port}"}

    @app.middleware("http")
    async def local_only(request: Request, call_next):
        if request.headers.get("host") not in hosts:
            return JSONResponse({"detail": "local use only"}, 403)
        if request.method == "POST" and "application/json" not in request.headers.get("content-type", ""):
            return JSONResponse({"detail": "json only"}, 415)
        resp = await call_next(request)
        resp.headers["Cache-Control"] = "no-store"
        return resp

    def need_who(who):
        if not WHO.fullmatch(who or ""):
            raise HTTPException(400, "name: 2-20 small letters")
        return who

    def need_clip(cid):
        clip = p6.load_clips().get(cid)
        if not clip:
            raise HTTPException(404, "clip not found")
        return clip

    @app.get("/")
    def page():
        return FileResponse(Path(__file__).with_name("transcribe_app.html"))

    @app.get("/style.css")
    def style():
        return FileResponse(STYLE)

    @app.get("/api/clips")
    def clips(who: str):
        need_who(who)
        typed = load_typed()
        ever = {cid for cid, _ in typed}
        out = []
        for c in p6.load_clips().values():
            rows = typed.get((c["id"], c["rec"]), {})
            if who == FINAL and not can_settle(c, rows):
                continue
            row = visible(c, rows, who)
            old = c["id"] in ever and (c["id"], c["rec"]) not in typed
            out.append({"id": c["id"], "speaker": c["speaker"], "split": c["split"],
                        "dur": c["dur"], "state": "unsure" if row and row["unsure"] else "done" if row else "again" if old else "todo"})
        return out

    @app.get("/api/clip/{cid}")
    def clip(cid: str, who: str):
        need_who(who)
        c = need_clip(cid)
        test = c["split"] == "test"
        rows = load_typed().get((c["id"], c["rec"]), {})
        if who == FINAL and not can_settle(c, rows):
            raise HTTPException(403, "Two people must type this test clip first.")
        row = visible(c, rows, who)
        d = None if test else p6.load_drafts().get((c["id"], c["rec"]))
        return {"id": cid, "split": c["split"], "dur": c["dur"], "rec": c["rec"],
                "text": row["text"] if row else (d["draft"] if d else ""),
                "saved_by": row["who"] if row else None, "unsure": bool(row and row["unsure"]),
                "note": row["note"] if row else "", "has_draft": bool(d), "both": typists(rows) if who == FINAL else None,
                "locked": test and who != FINAL and FINAL in rows,
                "words": None if test else c["card"]["words"], "must_say": None if test else c["card"]["must_say"]}

    @app.get("/api/audio/{cid}")
    def audio(cid: str):
        return FileResponse(need_clip(cid)["wav"], media_type="audio/wav")

    @app.post("/api/check")
    async def check(req: Request):
        b = await req.json()
        text = str(b.get("text", ""))
        c = need_clip(str(b.get("id", "")))
        hints = []
        if c["split"] != "test" and text.strip():
            for part in filter(None, (x.strip() for x in c["card"]["must_say"].split("|"))):
                value = part.split()[-1] if re.search(r"\d", part.split()[-1]) else ""
                if value and value.lower() not in text.lower():
                    hints.append(f"Card says {part}. Listen again; write what was really said.")
        return {"problems": check_rules(text), "hints": hints, "tidy": normalize(text)}

    @app.post("/api/save")
    async def save(req: Request):
        b = await req.json()
        who, c = need_who(b.get("who")), need_clip(str(b.get("id", "")))
        text = " ".join(str(b.get("text", "")).split())
        if not text:
            raise HTTPException(400, "The text is empty.")
        if b.get("rec") != c["rec"]:
            raise HTTPException(409, "This clip was recorded again. Open it again.")
        if b.get("listened") is not True:
            raise HTTPException(400, "Listen to the whole clip first.")
        rows = load_typed().get((c["id"], c["rec"]), {})
        if who == FINAL and not can_settle(c, rows):
            raise HTTPException(403, "Two people must type this test clip first.")
        if c["split"] == "test" and who != FINAL and FINAL in rows:
            raise HTTPException(403, "This test clip is settled and locked.")
        d = None if c["split"] == "test" else p6.load_drafts().get((c["id"], c["rec"]))
        row = {"id": c["id"], "rec": c["rec"], "split": c["split"], "who": who, "text": text,
               "unsure": bool(b.get("unsure")), "note": str(b.get("note", ""))[:500], "from_draft": bool(d),
               "time": datetime.now().isoformat(timespec="seconds")}
        with LOCK:
            p6.TRANS.mkdir(parents=True, exist_ok=True)
            with open(typed_file(), "a", encoding="utf-8") as f:
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
        return {"ok": True}

    return app


def status():
    typed, n = load_typed(), collections.defaultdict(collections.Counter)
    for c in p6.load_clips().values():
        rows = typed.get((c["id"], c["rec"]), {})
        k = n[c["split"], c["speaker"]]
        k["clips"] += 1
        k["unsure"] += any(r["unsure"] for r in rows.values())
        if c["split"] == "test":
            for w in rows:
                k[f"typed by {w}"] += 1
        else:
            k["typed"] += bool(rows)
    for (split, spk), k in n.items():
        print(f"{split:5s} {spk}  " + "  ".join(f"{a}: {b}" for a, b in k.items()))


def export_test(a, b):
    typed, rows = load_typed(), []
    for c in p6.load_clips().values():
        got = typed.get((c["id"], c["rec"]), {})
        if c["split"] == "test" and a in got and b in got:
            rows.append((c["id"], got[a]["text"], got[b]["text"]))
    if not rows:
        print(f"no test clip typed by both {a} and {b} yet")
        return
    for who, i in ((a, 1), (b, 2)):
        path = p6.TRANS / f"test_{who}.txt"
        path.write_text("".join(f"{r[0]}\t{r[i]}\n" for r in rows), encoding="utf-8")
        print(f"{len(rows)} clips -> {path}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--status", action="store_true")
    ap.add_argument("--export-test", nargs=2, metavar=("NAME1", "NAME2"))
    ap.add_argument("--port", type=int, default=PORT)
    a = ap.parse_args()
    if a.status:
        status()
    elif a.export_test:
        export_test(*a.export_test)
    else:
        import uvicorn
        print(f"Open http://127.0.0.1:{a.port}   (stop with Ctrl+C)")
        uvicorn.run(make_app(a.port), host="127.0.0.1", port=a.port, log_level="warning")
