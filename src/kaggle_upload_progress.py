"""Show live progress of the running part upload (src/kaggle_upload_parts.py).

The Kaggle CLI uploads files in os.listdir() order, so the file it has open tells us how far it is.

    .venv/bin/python src/kaggle_upload_progress.py          # updates every 20 s, Ctrl+C to quit
"""
import os
import subprocess
import time
from pathlib import Path

UP = Path(__file__).resolve().parents[1] / "data" / "spring"


def current_file():
    ps = subprocess.run(["pgrep", "-f", "kaggle datasets create"], capture_output=True, text=True).stdout.split()
    if not ps:
        return None, None
    out = subprocess.run(["lsof", "-p", ps[0]], capture_output=True, text=True).stdout
    for line in out.splitlines():
        if str(UP) in line and line.endswith(".flac"):
            return ps[0], Path(line.split(maxsplit=8)[-1])
    return ps[0], ""


def main():
    t0, b0 = time.time(), None
    while True:
        pid, cur = current_file()
        if pid is None:
            print("\nno upload running right now (between parts, finished, or stopped).")
            return
        if cur:
            files = os.listdir(cur.parent)
            sizes = [(cur.parent / f).stat().st_size for f in files]
            total = sum(sizes)
            i = files.index(cur.name)
            done = sum(sizes[:i])
            if b0 is None or done < b0:          # first look, or a new part started
                t0, b0 = time.time(), done
            rate = (done - b0) / max(time.time() - t0, 1)
            eta = f"{(total - done) / rate / 3600:.1f} h left in this part" if rate > 0 and done > b0 else "measuring speed..."
            print(f"\r{cur.parent.name}: file {i + 1}/{len(files)}  {done / 1e9:.2f}/{total / 1e9:.1f} GB "
                  f"({100 * done / total:.0f} %)  {eta}   ", end="", flush=True)
        time.sleep(20)


if __name__ == "__main__":
    main()
