"""Checks for the glossary spelling-fixer (P14): .venv/bin/python src/test_glossary_fix.py
Cases come from real model-B drafts of train/dev clips (never test) plus hand-made traps."""
from glossary_fix import Fixer, edits, sim

fx = Fixer()

FIX = {   # model text -> fixed text
    "code PDF 501 ல": "code PDS-501 ல",
    "RIV 108 க்கு apply": "REV-108 க்கு apply",
    "வந்து rv 109 என்னோட": "வந்து REV-109 என்னோட",
    "REB 120 token": "REV-120 token",
    "code EMT 504": "code EMP-504",
    "court CSSE 701 token": "court CSS-701 token",
    "code PDS501 ல": "code PDS-501 ல",
    "EW certificate க்கு apply": "EWS certificate க்கு apply",
    "free receipt உம் வேணும்": "fee receipt உம் வேணும்",
    "legal hair certificate": "legal heir certificate",
    "post matrix scholarship account ல": "post matric scholarship account ல",
    "premetric scholarship பணம்": "pre matric scholarship பணம்",
    "sir deserted women certificate க்கு": "sir deserted woman certificate க்கு",
    "IMSC code மாறிருக்கு": "IFSC code மாறிருக்கு",
}
KEEP = [  # must not change
    "code PDF 502 ல",                            # PDS-502 is a held-out (dev_unseen) code: the fixer never knows it
    "RIV 107 க்கு apply",                         # REV-107 is held out for test (test_unseen)
    "approve ஆயிடுச்சா",                       # people say "approve": only an ending differs
    "e district ல login",                       # spaced form is fine for the scorer; nothing to fix here
    "district office ல",                        # "district" is not "e-district"
    "transaction ID 8602115924 வந்துச்சு",       # exact term + an ID: IDs are never touched
    "transaction fail ஆச்சு",                    # "transaction" is not "transaction ID"
    "graduate certificate",                     # missing first word is not a spelling slip
    "REV-103 status",                           # already right
    "TDP 601 எங்க",                              # TEB-601, CTP-601, CMW-601 all 2 edits away: tie -> no change
    "room 101 ல",                               # 3 edits from any code
    "fee 150 rupees",                           # no code has these digits with letters close to "fee"
    "fee 120 கட்டுனேன்",                          # "fee" is 2 edits from REV (REV-120): 3-letter words need 1 edit
    "token 108 வாங்கிருக்கேன்",                    # 5 letters, far from REV
    "tension ஆ இருக்கு",                         # SPRING dev: was wrongly changed to "pension" before the 0.90 rule
    "pre matrix college details",               # "pre-matric" alone is never inserted
    "பட்டா transfer க்கு VAO கிட்ட",              # Tamil + exact terms
    "நேத்து நான் school க்கு போனேன்",
    "",
]


def main():
    assert edits("kitten", "sitting") == 3 and edits("", "abc") == 3 and abs(sim("abc", "abd") - 2 / 3) < 1e-9
    bad = []
    for src, want in FIX.items():
        got, ch = fx.fix(src)
        if got != want or not ch:
            bad.append(f"FIX  {src!r}: got {got!r}, want {want!r}")
    for src in KEEP:
        got, ch = fx.fix(src)
        if ch:
            bad.append(f"KEEP {src!r}: changed {ch}")
    # known codes come only from "seen" glossary codes and TRAIN cards (D-063): held-out and dev/test-only codes are unknown
    assert "COT" in fx.codes["602"] and "CSS" in fx.codes["701"]
    assert "PDS" not in fx.codes.get("502", []) and "REV" not in fx.codes.get("107", []) + fx.codes.get("118", [])
    import csv
    from glossary_fix import GLOSS, key
    held = [r["word"] for r in csv.DictReader(open(GLOSS, encoding="utf-8")) if r["role"] != "seen"]
    assert not [w for w in held if key(w) in fx.terms], "the fixer knows a held-out glossary word"
    assert not any(r != "seen" for r in {v[1] for v in fx.gl.pat.values()}), "held-out words protected by default"
    fa = Fixer(scope="all")                       # labelled upper-bound variant knows them
    assert fa.fix("code PDF 502 ல")[0] == "code PDS-502 ல" and "PDS" in fa.codes["502"]
    print("\n".join(bad) if bad else f"ALL OK ({len(FIX)} fixes, {len(KEEP)} keeps)")
    raise SystemExit(1 if bad else 0)


if __name__ == "__main__":
    main()
