"""Background-noise mixing at a chosen SNR (D-050). One definition, used by training (src/train_stage1.py,
random noise on train clips) and by the noisy test copies (src/p15_noisy_test.py, fixed noise on quiet test clips).

SNR = 10 * log10(speech power / noise power), power = mean square over the whole clip.
If the mix would go past full scale, speech and noise are turned down together (the SNR stays exact; no clipping).
"""
from pathlib import Path

import numpy as np
import soundfile as sf

SR = 16000
PEAK = 0.99


def load_noise_named(noise_dir):
    """[(file name, 16 kHz mono float32 array)] for every wav/flac below noise_dir (>= 1 s, not silent)."""
    out = []
    for p in sorted(Path(noise_dir).rglob("*")):
        if p.suffix.lower() not in (".wav", ".flac"):
            continue
        x, sr = sf.read(p, dtype="float32", always_2d=True)
        x = x.mean(axis=1)
        if sr != SR:
            import soxr
            x = soxr.resample(x, sr, SR).astype(np.float32)
        if len(x) >= SR and np.sqrt(np.mean(x ** 2)) > 1e-4:
            out.append((p.name, x))
    assert out, f"no usable noise files (wav/flac, >= 1 s, not silent) under {noise_dir}"
    return out


def load_noise(noise_dir):
    return [x for _, x in load_noise_named(noise_dir)]


def noise_piece(noise, n, start):
    """n samples of noise from `start` (the noise is repeated if it is shorter than n)."""
    if len(noise) < n + start:
        noise = np.tile(noise, (n + start) // len(noise) + 1)
    return noise[start:start + n]


def mix_noise(speech, noise, snr_db, rng=None, start=None):
    """speech + a stretch of `noise` at snr_db. start=None: random start from rng."""
    if start is None:
        start = int(rng.integers(0, max(1, len(noise) - len(speech) + 1)))
    n = noise_piece(noise, len(speech), start)
    ps, pn = np.mean(speech ** 2), np.mean(n ** 2)
    if ps < 1e-10 or pn < 1e-10:
        return speech
    out = speech + n * np.sqrt(ps / (pn * 10 ** (snr_db / 10)))
    peak = np.max(np.abs(out))
    if peak > PEAK:
        out = out * (PEAK / peak)
    return out.astype(np.float32)
