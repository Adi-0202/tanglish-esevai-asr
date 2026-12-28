"""Checks for p16_results.py and p16_error_sheet.py on made-up score files (nothing real is read or written).

  .venv/bin/python src/test_p16.py
Builds per-clip score files with the real scorer (asr_metrics.Scorer) in a temp folder, runs every command,
and checks the numbers against hand counts.
"""
import csv
import json
import subprocess
import sys
import tempfile
from pathlib import Path

from asr_metrics import Scorer

HERE = Path(__file__).resolve().parent
PY = sys.executable
OK = True


def check(name, cond, extra=""):
    global OK
    OK &= bool(cond)
    print(("ok   " if cond else "FAIL ") + name + (f"  ({extra})" if extra and not cond else ""))


# id, speaker, reference, A output, B output, C output
CLIPS = [
    ("u1", "S1", "patta transfer க்கு apply பண்ணனும்", "பட்டா டிரான்ஸ்பர் அப்ளை பண்ணனும்", "patta transfer க்கு apply பண்ணனும்", "patta transfer க்கு apply பண்ணனும்"),
    ("u2", "S1", "என் application number TNP 482 சார்", "என் அப்ளிகேஷன் நம்பர் சார்", "என் application number TNP 428 சார்", "என் application number TNP 482 சார்"),
    ("u3", "S2", "community certificate எப்போ கிடைக்கும்", "கம்யூனிட்டி சர்டிபிகேட் எப்போ கிடைக்கும்", "community certificate எப்போ கிடைக்கும்", "community certificate எப்போ கிடைக்கும்"),
    ("u4", "S2", "OTP வரல சார் form ல", "ஓடிபி வரல சார் பாரம் ல", "OTP வரல சார் form", "OTP வரல சார் form ல"),
    ("u5", "S3", "EB bill கட்டணும்", "இபி பில் கட்டணும் கட்டணும் கட்டணும் கட்டணும் கட்டணும்", "EB bill கட்டணும்", "EB bill கட்டனும்"),
    ("u6", "S3", "income certificate க்கு VAO கிட்ட போகணும்", "இன்கம் சர்டிபிகேட் விஏஓ போகணும்", "income certificate க்கு VO கிட்ட போகணும்", "income certificate க்கு VAO கிட்ட போகணும்"),
]


def write_scores(folder, set_, system, col, clips=CLIPS, id_suffix=""):
    sc = Scorer.for_refs([c[2] for c in clips])
    rows = []
    for c in clips:
        r = sc.utterance(c[2], c[col])
        rows.append({"id": c[0] + id_suffix, "unit": c[1], **r})
    with open(folder / f"{set_}__{system}.utts.tsv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), delimiter="\t", lineterminator="\n", quoting=csv.QUOTE_NONE,
                           escapechar="\\")
        w.writeheader()
        w.writerows(rows)
    return rows


def run(*args, ok=True):
    p = subprocess.run([PY, *args], cwd=HERE, capture_output=True, text=True)
    if ok and p.returncode:
        print(p.stdout, p.stderr)
    return p


def main():
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        sc, out, priv = tmp / "scores", tmp / "out", tmp / "priv"
        sc.mkdir()
        rows = {s: write_scores(sc, "dev", s, col) for s, col in (("A", 3), ("B", 4), ("C", 5))}
        # noise sets: quiet (same clips), +noise copies = A/B outputs as stand-in, realnoise = other clips
        for s, col in (("esevai_test_quiet", 5), ("esevai_test_quiet_snr20", 4), ("esevai_test_quiet_snr10", 4),
                       ("esevai_test_quiet_snr5", 3)):
            write_scores(sc, s, "C", col)
        write_scores(sc, "esevai_test_realnoise", "C", 4, CLIPS[:3], id_suffix="_rn")
        R = ["p16_results.py", "--scores", str(sc), "--out", str(out)]

        # ---- table
        p = run(*R, "table", "--set", "dev", "--systems", "A", "B", "C")
        check("table runs", p.returncode == 0)
        t = json.loads((out / "table__dev.json").read_text())
        n_words = sum(r["n_words"] for r in rows["C"])
        check("C WER = hand count", t["C"]["WER"] == round(100 * sum(r["word_err"] for r in rows["C"]) / n_words, 2),
              t["C"]["WER"])
        check("C better than B better than A", t["C"]["WER"] < t["B"]["WER"] < t["A"]["WER"])
        check("only clip with a code: C right, B wrong", t["C"]["all_numbers_right_%"] == 100 and t["B"]["all_numbers_right_%"] == 0,
              (t["C"]["all_numbers_right_%"], t["B"]["all_numbers_right_%"]))
        check("A loop counted", t["A"]["loop_%"] > 0 and t["C"]["loop_%"] == 0, t["A"]["loop_%"])
        check("columns for switch + ending present", "switch" in t["C"] and "ending" in t["C"])

        # ---- compare
        p = run(*R, "compare", "--set", "dev", "--pairs", "A:C", "B:C", "--metrics", "wer", "civic", "--draws", "500")
        check("compare runs", p.returncode == 0)
        c = json.loads((out / "compare__dev.json").read_text())
        check("4 tests, Holm p >= raw p", len(c) == 4 and all(x["p_holm"] >= x["p"] for x in c))
        check("A->C difference negative (C fewer errors)", c[0]["diff"] < 0)
        check("3 speakers resampled", c[0]["units"] == 3)
        write_scores(sc, "dev", "short", 5, CLIPS[:4])
        p = run(*R, "compare", "--set", "dev", "--pairs", "A:short", ok=False)
        check("compare refuses systems scored on different clips", p.returncode != 0)

        # ---- breakdown with clip info
        info = tmp / "clip_info.tsv"
        cols = ["utt_id", "gender", "device", "room", "dur", "en_share", "n_num", "n_code", "copy_overlap", "collector"]
        with open(info, "w", encoding="utf-8") as f:
            f.write("\t".join(cols) + "\n")
            for i, cl in enumerate(CLIPS):
                f.write("\t".join([cl[0], "F" if cl[1] != "S2" else "M", "phone", "quiet", str(5 + 4 * i), "0.4",
                                   "1" if cl[0] == "u2" else "0", "0", "0.1", "owner"]) + "\n")
        p = run(*R, "breakdown", "--set", "dev", "--systems", "B", "C", "--info", str(info))
        check("breakdown runs", p.returncode == 0)
        b = json.loads((out / "breakdown__dev.json").read_text())
        check("by speaker: 3 groups", len(b["speaker"]) == 3)
        check("by gender: M = S2 only, 2 clips", b["gender"]["M"]["clips"] == 2 and b["gender"]["M"]["speakers"] == 1)
        check("clip length bins", set(b["clip length"]) == {"< 8 s", "8-15 s", "15 s +"}, b["clip length"].keys())

        # ---- fixed / broken
        p = run(*R, "fixed", "--set", "dev", "--before", "B", "--after", "C")
        check("fixed runs", p.returncode == 0)
        f = json.loads((out / "fixed__dev__B__C.json").read_text())
        fixed = dict(f["fixed_words"])
        check("C fixed 482, VAO, ல", fixed.get("482") == 1 and fixed.get("VAO") == 1 and fixed.get("ல") == 1, fixed)
        check("C broke கட்டணும்", dict(f["broken_words"]).get("கட்டணும்") == 1, f["broken_words"])
        check("number type: 1 fixed", f["types"]["num"]["fixed"] == 1, f["types"].get("num"))

        # ---- noise
        p = run(*R, "noise", "--system", "C", "--draws", "500")
        check("noise runs", p.returncode == 0)
        n = json.loads((out / "noise__C.json").read_text())
        check("snr5 worse than clean, paired", n["esevai_test_quiet_snr5"]["paired"] and n["esevai_test_quiet_snr5"]["diff"] > 0)
        check("real-noise clips not paired", not n["esevai_test_realnoise"]["paired"])

        # ---- error sheet
        E = ["p16_error_sheet.py", "--scores", str(sc), "--out", str(out), "--priv", str(priv)]
        p = run(*E, "make", "--set", "dev", "--systems", "A=A", "B=B", "C=C", "--n", "6", "--seed", "1")
        check("sheet make runs", p.returncode == 0)
        sheet = list(csv.DictReader(open(priv / "error_sheet.tsv", encoding="utf-8"), delimiter="\t"))
        key = {r["item"]: r["system"] for r in csv.DictReader(open(priv / "error_key.tsv", encoding="utf-8"), delimiter="\t")}
        check("2 per system, C has only 1 error so 1", sorted(key.values()) == ["A", "A", "B", "B", "C"], sorted(key.values()))
        check("sheet is blind (no system column)", "system" not in sheet[0] and "score_name" not in sheet[0])
        check("error piece marked in context", all("[[" in r["reference_marked"] and "]]" in r["system_output_marked"] for r in sheet))
        p2 = run(*E, "make", "--set", "dev", "--systems", "A=A", "--n", "3", ok=False)
        check("make refuses to overwrite a sheet", p2.returncode != 0)
        same = run(*E, "make", "--set", "dev", "--systems", "A=A", "B=B", "C=C", "--n", "6", "--seed", "1", "--force")
        sheet2 = list(csv.DictReader(open(priv / "error_sheet.tsv", encoding="utf-8"), delimiter="\t"))
        check("same seed -> same sheet", same.returncode == 0 and sheet2 == sheet)
        p = run(*E, "tally", ok=False)
        check("tally refuses unlabelled sheet", p.returncode != 0)
        labs = ["sound", "civic", "number", "ending", "invented", "boundary"]
        with open(priv / "error_sheet.tsv", "w", encoding="utf-8", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=list(sheet[0]), delimiter="\t", lineterminator="\n")
            w.writeheader()
            for r, lab in zip(sheet, labs):
                w.writerow({**r, "label": lab})
        p = run(*E, "tally")
        check("tally runs", p.returncode == 0)
        tl = json.loads((out / "error_labels.json").read_text())
        check("tally counts 5 labels, C = 1", tl["labelled"] == 5 and sum(sum(v for k2, v in d.items() if k2 != "score_name")
                                                                       for d in tl["per_system"].values()) == 5
              and sum(v for k2, v in tl["per_system"]["C"].items() if k2 != "score_name") == 1)
        check("published counts hold no transcript text", "பண்ணனும்" not in (out / "error_labels.md").read_text())
        p = run(*E, "examples", "--set", "dev", "--systems", "A=A", "B=B", "C=C", "--n", "3")
        ex = (priv / "worked_examples__dev.md").read_text()
        check("examples skip A's looping clip u5", p.returncode == 0 and "u5" not in ex and "## u" in ex, ex[:200])

    print("\nALL OK" if OK else "\nSOME CHECKS FAILED")
    sys.exit(0 if OK else 1)


if __name__ == "__main__":
    main()
