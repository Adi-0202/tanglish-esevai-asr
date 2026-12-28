"""Checks that the recorder can never upload tables that drop rows (audit Group 1).

    cd app/recorder && ../../.venv/bin/python test_restore.py
"""
import json
import os
import sys
import tempfile
import threading
from pathlib import Path
from types import SimpleNamespace as NS

os.environ.pop("HF_DATASET_REPO", None)          # import without a scheduler
sys.path.insert(0, str(Path(__file__).resolve().parent))
import app  # noqa: E402

FAIL = []


def ok(cond, msg):
    print(("OK  " if cond else "BAD ") + msg)
    if not cond:
        FAIL.append(msg)


def row(spk, t, **k):
    return json.dumps({"speaker_id": spk, "time": t, **k})


class Api:
    """Fake HfApi: `files` maps path -> text held online."""
    def __init__(self, files=None, exists=True, error=None, token_ok=True):
        self.files, self.exists, self.error, self.token_ok, self.calls = files or {}, exists, error, token_ok, 0

    def repo_exists(self, *a, **k):
        self.calls += 1
        if self.error:
            raise self.error
        return self.exists

    def whoami(self):
        if not self.token_ok:
            raise PermissionError("401 bad token")

    def list_repo_tree(self, *a, **k):
        return [NS(path=f, size=len(t.encode())) for f, t in self.files.items()]

    def list_repo_files(self, *a, **k):
        return list(self.files)


def snapshot(files, broken=()):
    def dl(repo, local_dir, **k):
        for f, t in files.items():
            if f in broken or not app._is_table(f):
                continue
            p = Path(local_dir) / f
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(t)
    return dl


def one_file(files):
    def dl(repo, f, local_dir, **k):
        p = Path(local_dir) / f
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(files[f])
        return str(p)
    return dl


def refused(fn):
    try:
        fn()
    except app.RestoreRefused as e:
        return str(e)
    return None


def fresh():
    d = tempfile.mkdtemp()
    app.OUT, app.REPO = Path(d), "x/y"
    app.DELETED.clear()
    return Path(d)


T = {"meta/speakers.jsonl": row("SPK_001", "2026-12-01 10:00:00") + "\n",
     "meta/clips.jsonl": row("SPK_001", "2026-12-01 10:01:00", clip_no=1) + "\n",
     "private/personal.jsonl": row("SPK_001", "2026-12-01 10:00:00", name="x") + "\n",
     "audio/a.wav": "RIFF"}

# ---- restore at startup
fresh()
got = app._restore(Api(T), snapshot(T), wait=0)
ok(got == sorted(f for f in T if app._is_table(f)), "normal restore returns the 3 tables")

fresh()
msg = refused(lambda: app._restore(Api(T), snapshot(T, broken={"meta/clips.jsonl"}), wait=0))
ok(msg is not None and "refusing to start" in msg, "a table missing after download stops the app")

fresh()
short = dict(T, **{"meta/clips.jsonl": ""})
msg = refused(lambda: app._restore(Api(T), snapshot(short), wait=0))
ok(msg is not None and "wrong size" in msg, "a table that arrives empty/short stops the app")

fresh()
api = Api(error=ConnectionError("network down"))
msg = refused(lambda: app._restore(api, snapshot({}), wait=0))
ok(msg is not None and api.calls == 3, "network error: 3 tries, then stops")

fresh()
os.environ.pop("RECORDER_ALLOW_EMPTY_START", None)
msg = refused(lambda: app._restore(Api(exists=False), snapshot({}), wait=0))
ok(msg is not None and "not found" in msg, "missing repo stops the app unless allowed")
os.environ["RECORDER_ALLOW_EMPTY_START"] = "1"
ok(app._restore(Api(exists=False), snapshot({}), wait=0) == [], "missing repo allowed with the env switch")
msg = refused(lambda: app._restore(Api(exists=False, token_ok=False), snapshot({}), wait=0))
ok(msg is not None, "bad token never starts empty, even with the env switch")
os.environ.pop("RECORDER_ALLOW_EMPTY_START")

fresh()
ok(app._restore(Api({"audio/a.wav": "RIFF"}), snapshot({}), wait=0) == [], "existing repo with no tables yet starts")

# ---- merge before every upload
a, b, c = row("SPK_001", "2026-12-01 10:00:00"), row("SPK_002", "2026-12-02 10:00:00"), row("SPK_003", "2026-12-03 10:00:00")
rows, n = app.merge_rows([a, c], [a, b])
ok(rows == [a, b, c] and n == 1, "merge adds the missing online row, in time order")
rows, n = app.merge_rows([a, c], [a, b], deleted={b})
ok(rows == [a, c] and n == 0, "a row deleted on purpose is not merged back")
rows, n = app.merge_rows([a], [a, '{"speaker_id": "SPK_0', ""])
ok(rows == [a] and n == 0, "broken or empty online lines are ignored")

d = fresh()
online = {"meta/clips.jsonl": "\n".join([a, b]) + "\n"}
(d / "meta").mkdir()
(d / "meta/clips.jsonl").write_text(c + "\n")        # e.g. cut short locally, or an older copy saved b online
app.merge_online(Api(online), threading.Lock(), one_file(online))
ok((d / "meta/clips.jsonl").read_text().splitlines() == [a, b, c], "local table regains online rows before upload")
ok(not any((d / app.STAGING).iterdir()), "no temp files left behind")

d = fresh()
(d / "meta").mkdir()
(d / "meta/clips.jsonl").write_text("\n".join([a, b, c]) + "\n")
removed = app._rewrite("meta/clips.jsonl", lambda r: r["speaker_id"] != "SPK_002")
online = {"meta/clips.jsonl": "\n".join([a, b, c]) + "\n"}
app.merge_online(Api(online), threading.Lock(), one_file(online))
ok(removed == 1 and (d / "meta/clips.jsonl").read_text().splitlines() == [a, c], "delete survives the merge")

print("ALL OK" if not FAIL else f"{len(FAIL)} FAILED")
sys.exit(1 if FAIL else 0)
