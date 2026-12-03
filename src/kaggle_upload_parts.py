"""Upload data/spring/kaggle_upload/part1..N one by one as private Kaggle datasets. RESUMABLE:
a part that already exists on Kaggle is skipped, so after any break just run the same command again.

    .venv/bin/python src/kaggle_upload_parts.py --user YOUR_KAGGLE_USERNAME

Uses the owner's own Kaggle token (~/.kaggle/access_token). -t keeps the .tsv manifests as they are.
"""
import argparse
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
UP = ROOT / "data" / "spring" / "kaggle_upload"
KAGGLE = str(ROOT / ".venv" / "bin" / "kaggle")
SLUG = "spring-inx-tamil-flac"


def exists(ds):
    r = subprocess.run([KAGGLE, "datasets", "status", ds], capture_output=True, text=True)
    return r.returncode == 0 and "403" not in r.stdout + r.stderr and "404" not in r.stdout + r.stderr


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--user", required=True)
    ap.add_argument("--tries", type=int, default=3)
    args = ap.parse_args()
    parts = sorted(UP.glob("part*"), key=lambda p: int(p.name[4:]))
    assert parts, "run src/spring_kaggle_package.py first"
    for d in parts:
        ds = f"{args.user}/{SLUG}-p{d.name[4:]}"
        if exists(ds):
            print(f"== {d.name}: already on Kaggle ({ds}), skipping", flush=True)
            continue
        for t in range(1, args.tries + 1):
            gb = sum(p.stat().st_size for p in d.iterdir()) / 1e9
            print(f"== {d.name}: uploading {gb:.2f} GB -> {ds} (try {t}/{args.tries}) "
                  f"started {time.strftime('%H:%M')}", flush=True)
            r = subprocess.run([KAGGLE, "datasets", "create", "-p", str(d), "-t"])
            if r.returncode == 0 and exists(ds):
                print(f"== {d.name}: DONE {time.strftime('%H:%M')}", flush=True)
                break
            print(f"== {d.name}: failed (exit {r.returncode}); retrying in 30 s", flush=True)
            time.sleep(30)
        else:
            sys.exit(f"{d.name} failed {args.tries} times. Check internet, then run this command again.")
    print("ALL PARTS UPLOADED. Attach every part to the Kaggle notebook.")


if __name__ == "__main__":
    main()
