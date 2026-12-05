"""Audio check for one recorded clip: convert to 16 kHz mono and decide if it is usable.

Whisper needs 16 kHz mono. Phones record at 44.1/48 kHz, often stereo, so we convert here (soxr = high quality
resampler). Then simple measurements catch the common recording problems on the spot, so the collector can
re-record immediately instead of finding bad audio days later.

    HARD fails (cannot be saved): shorter than 1.5 s, longer than 30 s, almost no speech.
    WARNINGS (can be saved anyway): too quiet, distorted (clipping), a lot of silence.
"""
import numpy as np
import soxr

SR = 16000
MIN_S, MAX_S = 1.5, 30.0
QUIET_DB = -38.0        # speech loudness (dBFS) below this = too quiet
CLIP_FRAC = 0.002       # more than 0.2 % samples at full scale = distorted
MIN_SPEECH = 0.25       # less than 25 % of frames with speech = mostly silence (hard fail below 10 %)


def to_16k_mono(sr, data):
    x = np.asarray(data)
    if x.dtype.kind == "i":
        x = x.astype(np.float32) / np.iinfo(x.dtype).max
    else:
        x = x.astype(np.float32)
    if x.ndim == 2:                       # (samples, channels) -> mono
        x = x.mean(axis=1)
    if sr != SR:
        x = soxr.resample(x, sr, SR)
    return np.clip(x, -1.0, 1.0).astype(np.float32)


def measure(x):
    frame = int(0.03 * SR)
    n = len(x) // frame
    if n == 0:
        return dict(dur=len(x) / SR, speech_db=-99.0, clip_frac=0.0, speech_frac=0.0)
    f = x[: n * frame].reshape(n, frame)
    db = 10 * np.log10(np.mean(f ** 2, axis=1) + 1e-10)
    thr = max(db.max() - 30.0, -50.0)     # frames within 30 dB of the loudest = speech
    speech = db > thr
    speech_db = float(10 * np.log10(np.mean(f[speech] ** 2) + 1e-10)) if speech.any() else -99.0
    return dict(dur=len(x) / SR, speech_db=speech_db,
                clip_frac=float(np.mean(np.abs(x) >= 0.99)), speech_frac=float(speech.mean()))


def check(sr, data):
    """Returns (audio_16k, stats, hard_errors, warnings)."""
    x = to_16k_mono(sr, data)
    m = measure(x)
    hard, warn = [], []
    if m["dur"] < MIN_S:
        hard.append(f"too short ({m['dur']:.1f} s, need at least {MIN_S:.1f} s)")
    if m["dur"] > MAX_S:
        hard.append(f"too long ({m['dur']:.0f} s, max {MAX_S:.0f} s): split the answer or say it shorter")
    if m["speech_db"] < -55 or m["speech_frac"] < 0.10:
        hard.append("almost no speech heard: check the microphone permission and speak closer")
    else:
        if m["speech_db"] < QUIET_DB:
            warn.append(f"quiet ({m['speech_db']:.0f} dB): hold the phone a bit closer")
        if m["speech_frac"] < MIN_SPEECH:
            warn.append("a lot of silence: start speaking soon after pressing record")
    if m["clip_frac"] > CLIP_FRAC:
        warn.append("distorted (too loud): hold the phone a bit further away")
    return x, m, hard, warn
