"""Back up the typed transcripts (audit Group 1): they exist only on this Mac until P7 freezes them.

    .venv/bin/python src/backup_transcripts.py              # local copy + upload to the private HF dataset
    .venv/bin/python src/backup_transcripts.py --local-only # local copy only

- Local: data/private/backups/transcripts/<YYYYmmdd-HHMMSS>/  (the newest 30 are kept, but old copies are never
  pruned when a file got smaller than in the last copy: typed.jsonl only grows, so smaller = something is wrong)
- Online: backup/transcripts/<YYYYmmdd-HHMMSS>/ in the PRIVATE recordings dataset (p6_prepare.REPO).
  The recorder never writes or deletes backup/*, so these copies are safe from it.
The typing page runs this automatically (local copy + upload in the background) every time it starts and stops;
run it by hand at the end of a typing day if the page was left open.
"""
import argparse
import shutil
import time
from datetime import datetime
from pathlib import Path

import p6_prepare as p6

ROOT = Path(__file__).resolve().parents[1]
LOCAL = ROOT / "data/private/backups/transcripts"
KEEP = 30


def files():
    found = list(p6.TRANS.glob("*.jsonl")) + list(p6.TRANS.glob("test_*.txt"))
    return sorted(p for p in found if p.stat().st_size > 0)


def shrunk(src, dest):
    """Files that are smaller now than their largest earlier backup (not just the newest: that one may be bad too)."""
    old = [d for d in dest.iterdir() if d.is_dir()] if dest.exists() else []
    out = []
    for p in src:
        if p.suffix != ".jsonl":       # only the append-only tables must never shrink (test exports are rewritten)
            continue
        sizes = [(d / p.name).stat().st_size for d in old if (d / p.name).exists()]
        if sizes and p.stat().st_size < max(sizes):
            out.append(p.name)
    return out


def local_copy(stamp=None, dest=None, keep=KEEP):
    dest = dest or LOCAL
    src = files()
    if not src:
        print("nothing to back up in", p6.TRANS)
        return None
    small = shrunk(src, dest)
    out = dest / (stamp or datetime.now().strftime("%Y%m%d-%H%M%S"))
    out.mkdir(parents=True, exist_ok=True)
    for p in src:
        data = p.read_bytes()                  # read once, so a save during the copy cannot make sizes disagree
        (out / p.name).write_bytes(data)
        if (out / p.name).stat().st_size != len(data):
            raise RuntimeError(f"copy of {p.name} has the wrong size")
    if small:
        print(f"WARNING: {', '.join(small)} got SMALLER than in the last backup. Old backups are kept; "
              f"check the file before typing more.")
    else:
        old = sorted(d for d in dest.iterdir() if d.is_dir())
        for d in old[:-keep]:
            shutil.rmtree(d)
    print(f"local backup: {out} ({', '.join(p.name for p in src)})")
    return out


def upload(folder):
    from huggingface_hub import HfApi
    HfApi().upload_folder(repo_id=p6.REPO, repo_type="dataset", folder_path=str(folder),
                          path_in_repo=f"backup/transcripts/{folder.name}",
                          commit_message=f"transcript backup {folder.name}")
    print(f"uploaded to {p6.REPO}: backup/transcripts/{folder.name}")


def backup(online=True):
    """Local copy, then upload; never raises (so typing is never blocked by a network problem)."""
    try:
        out = local_copy()
        if out and online:
            upload(out)
    except Exception as e:  # noqa: BLE001
        print("WARNING: transcript backup failed:", e)


def same_as_newest(dest=None):
    """True when every file equals its copy in the newest local backup (nothing new to save)."""
    dest = dest or LOCAL
    old = sorted(d for d in dest.iterdir() if d.is_dir()) if dest.exists() else []
    src = files()
    return bool(old) and bool(src) and all((old[-1] / p.name).exists() and
                                           (old[-1] / p.name).read_bytes() == p.read_bytes() for p in src)


def backup_loop(every=1800):
    """For the typing page: back up now, then every 30 minutes if anything changed."""
    while True:
        if not same_as_newest():
            backup()
        time.sleep(every)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--local-only", action="store_true")
    a = ap.parse_args()
    out = local_copy()
    if out and not a.local_only:
        upload(out)


if __name__ == "__main__":
    main()
