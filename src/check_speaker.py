"""Check one speaker's recordings before anyone types them (Mac).

Run src/p6_prepare.py first, then:
  .venv/bin/python src/check_speaker.py SPK_033            all clips: card, loudness, sound, what two models hear
  .venv/bin/python src/check_speaker.py --pieces SPK_033_08 SPK_033_11    hear doubtful clips again in short pieces
  .venv/bin/python src/check_speaker.py --voices           does any person appear under two speaker numbers? (rough)

"hi" = 4-5.5 kHz relative to 300-3000 Hz: about -10 to -33 is normal, -45 or lower is a phone/Bluetooth-type sound.
The models make mistakes, so a doubtful code still needs a human ear. Test speakers are refused.
"""
import collections
import sys

import numpy as np
import soundfile as sf
import torch
from transformers import AutoModel

import p6_prepare as p
from p7_freeze import GLOSS, Unseen


def hear(model, x, lang="ta"):
    with torch.no_grad():
        h = model(torch.from_numpy(x).unsqueeze(0), lang, "rnnt")
    return h[0] if isinstance(h, (list, tuple)) else h


def high_sound(x, sr, k=1024):
    frames = np.array([x[a:a + k] for a in range(0, len(x) - k, 512)])
    power = (np.abs(np.fft.rfft(frames * np.hanning(k))) ** 2).mean(0)
    f = np.fft.rfftfreq(k, 1 / sr)
    band = lambda lo, hi: 10 * np.log10(power[(f >= lo) & (f < hi)].mean() + 1e-20)
    return round(band(4000, 5500) - band(300, 3000))


def voice_shape(x, sr, n=512, width=400, step=160):
    """MFCC 1-16 (100-3600 Hz, so narrow microphones compare too) and pitch of the louder 40 % of frames."""
    mel, hz = lambda f: 2595 * np.log10(1 + f / 700), lambda m: 700 * (10 ** (m / 2595) - 1)
    pts, fr = hz(np.linspace(mel(100), mel(3600), 32)), np.fft.rfftfreq(n, 1 / sr)
    bank = np.array([np.clip(np.minimum((fr - a) / (b - a), (c - fr) / (c - b)), 0, None) for a, b, c in zip(pts, pts[1:], pts[2:])])
    dct = np.array([np.cos(np.pi * q * (np.arange(30) + .5) / 30) for q in range(1, 17)])
    long = np.array([x[a:a + 640] for a in range(0, len(x) - 640, step)])
    energy = (long[:, :width] ** 2).mean(1)
    long = long[energy > np.quantile(energy, .6)]
    mfcc = np.log(np.abs(np.fft.rfft(long[:, :width] * np.hamming(width), n)) ** 2 @ bank.T + 1e-10) @ dct.T
    auto = lambda y: np.fft.irfft(np.abs(np.fft.rfft(y, 2048)) ** 2)[..., :400]
    window = auto(np.ones(640))
    ac = auto(long - long.mean(1, keepdims=True))
    r = (ac / (ac[:, :1] + 1e-12) / (window / window[0]))[:, 40:229]
    best = r.max(1)
    lag = np.array([np.argmax(row >= .93 * m) for row, m in zip(r, best)]) + 40
    pitch = (sr / lag)[best > .7]
    return mfcc, np.median(pitch) if len(pitch) else np.nan


def voices():
    shapes, pitch = collections.defaultdict(list), collections.defaultdict(list)
    for _, c in sorted(p.load_clips().items()):
        m, f = voice_shape(*sf.read(c["wav"], dtype="float32"))
        shapes[c["speaker"]].append(m)
        pitch[c["speaker"]].append(f)
    model = lambda parts: (np.concatenate(parts).mean(0), np.cov(np.concatenate(parts).T))

    def far(a, b):
        (m, s), (n, t) = a, b
        si, ti, q = np.linalg.inv(s), np.linalg.inv(t), m - n
        return float((np.trace(ti @ s) + np.trace(si @ t) - 2 * len(m) + q @ (si + ti) @ q) / 4)

    full = {s: model(v) for s, v in shapes.items()}
    print("distance: two halves of one person are usually under 1; two people are usually above 2.5")
    for s in full:
        near = sorted((round(far(full[s], full[t]), 2), t) for t in full if t != s)[:3]
        halves = round(far(model(shapes[s][::2]), model(shapes[s][1::2])), 2) if len(shapes[s]) > 1 else "-"
        print(s, f"pitch {np.nanmedian(pitch[s]):.0f} Hz, own halves {halves}, nearest", near)


def main(args):
    if args == ["--voices"]:
        return voices()
    pieces = args[:1] == ["--pieces"]
    names = args[1:] if pieces else args
    if not names:
        sys.exit(__doc__)
    clips = p.load_clips()
    plan = {(r["speaker_id"], int(r["clip_no"])): r for r in p._csv(p.ROOT / "data/cards/assignment.csv")}
    if any(r["split"].startswith("test") for (s, _), r in plan.items() if s in {n[:7] for n in names}):
        sys.exit("Test speaker: not checked with models (CLAUDE.md rule 7).")
    model = AutoModel.from_pretrained("ai4bharat/indic-conformer-600m-multilingual", trust_remote_code=True)

    if pieces:
        for i in names:
            x, sr = sf.read(clips[i]["wav"], dtype="float32")
            for width, step in ((3, 1.5), (5, 2.5)):
                for t in np.arange(0, len(x) / sr - 1, step):
                    print(i, width, round(float(t), 1), hear(model, x[int(t * sr):int((t + width) * sr)]), flush=True)
        return

    unseen, drafts = Unseen(p._csv(GLOSS)), p.load_drafts()
    raw = {(r["speaker_id"], int(r["clip_no"])): r for r in p._jsonl(p.REC / "meta/clips.jsonl")}
    for speaker in names:
        total, dbs, his = 0, [], []
        for i, c in clips.items():
            if c["speaker"] != speaker:
                continue
            x, sr = sf.read(c["wav"], dtype="float32")
            r, card, d = raw[(speaker, c["clip_no"])], c["card"], drafts.get((i, c["rec"]))
            total, dbs, his = total + c["dur"], dbs + [r["speech_db"]], his + [high_sound(x, sr)]
            h = hear(model, x)
            texts = [h] + ([d["raw"], d["draft"]] if d else [])
            ok = plan[(speaker, c["clip_no"])]["card_id"] == card["card_id"]
            print(f"\n{i} {c['rec']} {c['dur']:.1f}s card_ok={ok} {c['room']} db {r['speech_db']} hi {his[-1]} warn {r['warnings']}")
            print(" words:", card["words"], "| MUST:", card["must_say"])
            print(" B: ", d["raw"] if d else "(no draft: run src/p6_prepare.py)")
            print(" IC:", h)
            print(" HELD-OUT:", set().union(*(unseen.find(t) for t in texts)) or "none", flush=True)
        if dbs:
            print(f"\n{speaker}: {len(dbs)} clips, {total:.1f} s, db {min(dbs)} to {max(dbs)}, hi {min(his)} to {max(his)}, by {r['collector']}")
        else:
            print(f"{speaker}: no clips on this Mac")


if __name__ == "__main__":
    main(sys.argv[1:])
