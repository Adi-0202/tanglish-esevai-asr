"""Check one speaker's recordings before anyone types them (Mac).

Run src/p6_prepare.py first, then:
  .venv/bin/python src/check_speaker.py SPK_033            all clips: card, loudness, sound, what two models hear
  .venv/bin/python src/check_speaker.py --pieces SPK_033_08 SPK_033_11    hear doubtful clips again in short pieces

"hi" = 4-5.5 kHz relative to 300-3000 Hz: about -10 to -33 is normal, -45 or lower is a phone/Bluetooth-type sound.
The models make mistakes, so a doubtful code still needs a human ear. Test speakers are refused.
"""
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


def main(args):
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
