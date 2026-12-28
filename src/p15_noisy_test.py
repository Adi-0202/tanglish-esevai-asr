"""P15: build the private TEST package for the final run, with noisy copies of the quiet test clips (D-050).

Run ONCE, after the lock (ROADMAP Gate 2) and after the TEST noise is recorded (fan, window, corridor; never the
files used for training):
    .venv/bin/python src/p15_noisy_test.py --noise <folder with TEST noise recordings>

What it makes (data/private/p15_upload/, never in git):
    esevai_test.tsv                 all test clips, as frozen by P7 (human answer key)
    esevai_test_quiet.tsv           the quiet clips (1-13 of each test speaker), clean
    esevai_test_quiet_snr20.tsv     the same quiet clips with test noise added at 20 dB (light) ...
    esevai_test_quiet_snr10.tsv     ... 10 dB (moderate) ...
    esevai_test_quiet_snr5.tsv      ... 5 dB (heavy)
    esevai_test_realnoise.tsv       clips 14-20, recorded in real noise (the check on simulated noise)
    audio/<clip>.flac, audio/<clip>__snr<L>.flac, noise_plan.tsv, README.md, dataset-metadata.json (private Kaggle)

Rules:
- Every quiet clip gets ONE noise stretch (file + start), picked with a fixed seed from the clip id; the same stretch is
  used at every level, so between levels only the loudness of the noise changes.
- utt_id stays the clip id in every condition, so clean vs noisy results can be compared clip by clip (paired bootstrap).
- The test noise files must not be the training noise files (same file content -> refused).
- SNR and mixing are the same as in training (src/noise_mix.py); every made copy is measured and must hit its SNR.
Scoring these files is a TEST run: log each one in logs/test_access_log.md first.
"""
import argparse
import csv
import hashlib
import json
import shutil
import sys
import zlib
from pathlib import Path

import numpy as np
import soundfile as sf

from noise_mix import PEAK, SR, load_noise_named, mix_noise, noise_piece

ROOT = Path(__file__).resolve().parents[1]
FROZEN = ROOT / "data/private/frozen"
TRAIN_NOISE = ROOT / "data/private/p13_upload/noise_train"
OUT = ROOT / "data/private/p15_upload"
LEVELS = (20, 10, 5)
SEED = 20261228
KAGGLE_ID = "adityasuresh1010/tanglish-esevai-p15-test"


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def audio_sha(x):
    return hashlib.sha256(np.round(x * 32767).astype(np.int16).tobytes()).hexdigest()


def read_tsv(path):
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE))


def write_tsv(path, rows, cols):
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, cols, delimiter="\t", extrasaction="ignore", quoting=csv.QUOTE_NONE, escapechar="\\")
        w.writeheader()
        w.writerows(rows)


def check_frozen(frozen):
    """test.tsv must be exactly the file P7 froze."""
    hashes = frozen / "hashes.json"
    if not hashes.exists():
        sys.exit(f"{frozen} is not frozen (no hashes.json): run src/p7_freeze.py --freeze first")
    want = json.loads(hashes.read_text()).get("test.tsv")
    if want != sha(frozen / "test.tsv"):
        sys.exit("test.tsv differs from the frozen version: run src/p7_freeze.py --verify")


def plan_for(clip_id, n, noises, seed):
    """Same clip id + seed -> same noise file and start, on any machine."""
    rng = np.random.default_rng([seed, zlib.crc32(clip_id.encode())])
    k = int(rng.integers(len(noises)))
    name, x = noises[k]
    start = int(rng.integers(0, max(1, len(x) - n + 1)))
    return k, name, start, len(x) < n


def build(frozen, noise_dir, out, levels=LEVELS, seed=SEED, train_noise=TRAIN_NOISE):
    check_frozen(frozen)
    rows = read_tsv(frozen / "test.tsv")
    if not rows or "room" not in rows[0]:
        sys.exit("test.tsv has no rows or no 'room' column")
    noises = load_noise_named(noise_dir)
    test_hashes = {audio_sha(x): n for n, x in noises}
    if Path(train_noise).exists():
        same = [f"{test_hashes[audio_sha(x)]} = train {n}" for n, x in load_noise_named(train_noise)
                if audio_sha(x) in test_hashes]
        if same:
            sys.exit("test noise must not be training noise: " + "; ".join(same))
    else:
        print(f"note: no training noise folder at {train_noise}; overlap not checked")
    if out.exists():
        sys.exit(f"{out} exists already: look at it, remove it, then run again (the result is the same every time)")
    tmp = out.with_name(out.name + "_tmp")
    shutil.rmtree(tmp, ignore_errors=True)
    (tmp / "audio").mkdir(parents=True)

    cols = list(rows[0].keys()) + ["condition", "snr_db", "noise_file", "noise_start_s"]
    quiet = [r for r in rows if r["room"] == "quiet"]
    real = [r for r in rows if r["room"] != "quiet"]
    by_level = {L: [] for L in levels}
    plan, worst = [], 0.0
    for r in rows:
        shutil.copy(frozen / "audio" / f"{r['wav_id']}.flac", tmp / "audio" / f"{r['wav_id']}.flac")
    for r in quiet:
        x, sr = sf.read(frozen / "audio" / f"{r['wav_id']}.flac", dtype="float32")
        assert sr == SR and x.ndim == 1, r["wav_id"]
        k, name, start, tiled = plan_for(r["utt_id"], len(x), noises, seed)
        plan.append({"utt_id": r["utt_id"], "noise_file": name, "noise_start_s": f"{start / SR:.3f}", "tiled": int(tiled)})
        piece = noise_piece(noises[k][1], len(x), start)
        for L in levels:
            y = mix_noise(x, noises[k][1], L, start=start)
            wid = f"{r['wav_id']}__snr{L}"
            sf.write(tmp / "audio" / f"{wid}.flac", y, SR, subtype="PCM_16")
            # check the SAVED file: undo the possible turn-down, take the speech out, measure what is left
            saved, _ = sf.read(tmp / "audio" / f"{wid}.flac", dtype="float32")
            a = np.sqrt(np.mean(x ** 2) / (np.mean(piece ** 2) * 10 ** (L / 10)))
            peak = np.max(np.abs(x + a * piece))
            g = PEAK / peak if peak > PEAK else 1.0
            rest = saved - g * x
            got = 10 * np.log10(np.mean((g * x) ** 2) / np.mean(rest ** 2))
            worst = max(worst, abs(got - L))
            by_level[L].append({**r, "wav_id": wid, "condition": f"quiet+noise{L}dB", "snr_db": L,
                                "noise_file": name, "noise_start_s": f"{start / SR:.3f}"})
    if worst > 0.1:
        sys.exit(f"mixing check failed: an SNR is {worst:.2f} dB off")
    write_tsv(tmp / "esevai_test.tsv", [{**r, "condition": r["room"]} for r in rows], cols)
    write_tsv(tmp / "esevai_test_quiet.tsv", [{**r, "condition": "quiet"} for r in quiet], cols)
    write_tsv(tmp / "esevai_test_realnoise.tsv", [{**r, "condition": "real noise"} for r in real], cols)
    for L in levels:
        write_tsv(tmp / f"esevai_test_quiet_snr{L}.tsv", by_level[L], cols)
    write_tsv(tmp / "noise_plan.tsv", plan, ["utt_id", "noise_file", "noise_start_s", "tiled"])

    spk = lambda rs: len({r["speaker"] for r in rs})
    hrs = lambda rs: sum(float(r["dur"]) for r in rs) / 3600
    used = sorted({p["noise_file"] for p in plan})
    L_ = ["# tanglish-esevai-p15-test (PRIVATE: test answer key)", "",
          "Final test only (P15). Every scoring run on these files goes in logs/test_access_log.md first.", "",
          "| File | Clips | Speakers | Hours |", "|---|---|---|---|"]
    for f, rs in [("esevai_test.tsv", rows), ("esevai_test_quiet.tsv", quiet), ("esevai_test_realnoise.tsv", real)] + \
                 [(f"esevai_test_quiet_snr{L}.tsv", by_level[L]) for L in levels]:
        L_.append(f"| {f} | {len(rs)} | {spk(rs)} | {hrs(rs):.2f} |")
    L_ += ["", f"Noise: {len(noises)} test noise files ({sum(len(x) for _, x in noises) / SR / 60:.1f} min), {len(used)} used; "
           f"{sum(p['tiled'] for p in plan)} clips needed a repeated (looped) noise file. Seed {seed}. "
           f"Largest SNR error {worst:.3f} dB.", "",
           "| Noise file | SHA-256 of samples |", "|---|---|"] + [f"| {n} | `{audio_sha(x)[:16]}…` |" for n, x in noises]
    (tmp / "README.md").write_text("\n".join(L_) + "\n")
    (tmp / "dataset-metadata.json").write_text(json.dumps(
        {"title": KAGGLE_ID.split("/")[1], "id": KAGGLE_ID, "licenses": [{"name": "other"}]}, indent=1))
    tmp.rename(out)
    print("\n".join(L_))
    print(f"\nfolder: {out}\nupload (private, only at P15): kaggle datasets create -p {out}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--noise", required=True, help="folder with the TEST noise recordings (wav/flac)")
    ap.add_argument("--frozen", default=str(FROZEN))
    ap.add_argument("--train-noise", default=str(TRAIN_NOISE))
    ap.add_argument("--out", default=str(OUT))
    ap.add_argument("--levels", type=int, nargs="+", default=list(LEVELS))
    a = ap.parse_args()
    build(Path(a.frozen), a.noise, Path(a.out), tuple(a.levels), SEED, a.train_noise)


if __name__ == "__main__":
    main()
