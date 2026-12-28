"""Checks for src/backup_transcripts.py (audit Group 1).   .venv/bin/python src/test_backup_transcripts.py"""
import os
import sys
import tempfile
from pathlib import Path

tmp = Path(tempfile.mkdtemp())
os.environ["P6_DIR"] = str(tmp / "trans")
sys.path.insert(0, str(Path(__file__).resolve().parent))
import backup_transcripts as b  # noqa: E402

FAIL = []


def ok(cond, msg):
    print(("OK  " if cond else "BAD ") + msg)
    if not cond:
        FAIL.append(msg)


trans, dest = tmp / "trans", tmp / "bk"
trans.mkdir()
ok(b.local_copy(dest=dest) is None, "nothing to back up -> no folder")
(trans / "typed.jsonl").write_text('{"a": 1}\n')
(trans / "test_aditya.txt").write_text("x\ty\n")
(trans / "empty.jsonl").write_text("")
out = b.local_copy(stamp="s0", dest=dest, keep=2)
ok(sorted(p.name for p in out.iterdir()) == ["test_aditya.txt", "typed.jsonl"], "copies typed.jsonl + test exports, skips empty")
(trans / "typed.jsonl").write_text('{"a": 1}\n{"a": 2}\n')
b.local_copy(stamp="s1", dest=dest, keep=2)
b.local_copy(stamp="s2", dest=dest, keep=2)
ok(sorted(p.name for p in dest.iterdir()) == ["s1", "s2"], "keeps only the newest copies when nothing shrank")
(trans / "typed.jsonl").write_text("")                       # emptied -> skipped by files(); test file still there
(trans / "typed.jsonl").write_text('{"a"')                    # cut short
b.local_copy(stamp="s3", dest=dest, keep=2)
b.local_copy(stamp="s4", dest=dest, keep=2)
ok({"s1", "s2"} <= {p.name for p in dest.iterdir()}, "a shrunken typed.jsonl never pushes out the good copies")
calls = []
b.upload = lambda folder: (_ for _ in ()).throw(ConnectionError("offline"))
b.LOCAL = dest
b.backup()                                                     # must not raise
ok(True, "backup() survives a network error")
dest2 = tmp / "bk2"
(trans / "typed.jsonl").write_text('{"a": 1}\n{"a": 2}\n{"a": 3}\n')
(trans / "test_aditya.txt").write_text("a long first version\n")
b.local_copy(stamp="t0", dest=dest2, keep=1)
(trans / "test_aditya.txt").write_text("short\n")             # re-export can be shorter: that is normal
b.local_copy(stamp="t1", dest=dest2, keep=1)
ok(sorted(p.name for p in dest2.iterdir()) == ["t1"], "a shorter test export does not block pruning")
ok(b.same_as_newest(dest2), "same_as_newest: nothing changed")
(trans / "typed.jsonl").write_text('{"a": 1}\n{"a": 2}\n{"a": 3}\n{"a": 4}\n')
ok(not b.same_as_newest(dest2), "same_as_newest: a new save is noticed")
print("ALL OK" if not FAIL else f"{len(FAIL)} FAILED")
sys.exit(1 if FAIL else 0)
