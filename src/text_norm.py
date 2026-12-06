"""Shared text rules for transcripts, SPRING-INX labels and model output.

normalize(text)    -> cleaned text in our writing style (docs/transcription_guide.md).
                      Use the SAME function on reference and hypothesis before scoring.
check_rules(text)  -> list of rule problems in a hand-typed transcript (for P6 typing).

Run this file to self-test on the 20 guide examples:
    .venv/bin/python src/text_norm.py
"""
import re
import unicodedata

TAMIL = "஀-௿"
TA = f"[{TAMIL}]"
LAT = "[A-Za-z0-9]"

FILLERS = {"ஆஹ்", "அஹ்", "ம்", "ம்ம்", "ம்ம்ம்", "உம்ம்", "ஹ்ம்", "ஹ்ம்ம்", "ஓஹ்", "ஏஹ்",
           "um", "umm", "uh", "uhm", "hmm", "hm", "ah", "eh", "mm", "mmm"}

# Tamil ending after an English token, written with the linking sound -> bare spoken ending (R5)
GLIDE_ENDINGS = {"யே": "ஏ", "யா": "ஆ", "யும்": "உம்", "யை": "ஐ", "யோட": "ஓட", "யு": "உ",
                 "வே": "ஏ", "வா": "ஆ", "வும்": "உம்", "வை": "ஐ", "வோட": "ஓட",
                 "ம்": "உம்", "வு": "உ",
                 "ஆஹ்": "ஆ", "அஹ்": "அ"}

# one spelling per word (glossary spelling wins, R17); also quotative நு -> னு (R5b)
SPELLING = {"license": "licence", "licenses": "licences", "aadhar": "aadhaar", "center": "centre",
            "centers": "centres", "acknowledgment": "acknowledgement", "நு": "னு"}

EN_NUMBER_WORDS = {"zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine",
                   "ten", "eleven", "twelve", "thirteen", "fourteen", "fifteen", "sixteen",
                   "seventeen", "eighteen", "nineteen", "twenty", "thirty", "forty", "fifty",
                   "sixty", "seventy", "eighty", "ninety", "hundred", "thousand", "lakh", "lakhs",
                   "crore", "crores"}
TA_NUMBER_WORDS = {"ஒன்னு", "ஒன்று", "ரெண்டு", "இரண்டு", "மூணு", "மூன்று", "நாலு", "நான்கு",
                   "அஞ்சு", "ஐந்து", "ஏழு", "எட்டு", "ஒம்பது", "ஒன்பது", "பத்து", "இருபது",
                   "முப்பது", "நாப்பது", "ஐம்பது", "அம்பது", "அறுபது", "எழுபது", "எம்பது", "தொண்ணூறு",
                   "நூறு", "ஆயிரம்", "லட்சம்", "கோடி"}

# English words typed in Tamil letters (R10): flag only, never auto-convert
EN_IN_TAMIL = {"ஆபீஸ்": "office", "ஆபிஸ்": "office", "சர்டிபிகேட்": "certificate", "அப்ளை": "apply",
               "போர்ட்டல்": "portal", "ஃபார்ம்": "form", "பார்ம்": "form", "லாகின்": "login",
               "பாஸ்வேர்ட்": "password", "மொபைல்": "mobile", "நம்பர்": "number", "ஸ்டேட்டஸ்": "status",
               "டவுன்லோட்": "download", "அப்லோட்": "upload", "சைன்": "sign", "ஆன்லைன்": "online"}

CODE_RE = re.compile(r"^[A-Za-z0-9]+([-/][A-Za-z0-9]+)+$")   # REV-103, 245/2B, e-sevai


def _is_latin(tok):
    return bool(re.match(LAT, tok)) or tok == "<unk>"


def _is_acronym(tok):
    letters = re.sub(r"[^A-Za-z]", "", tok)
    return len(letters) >= 2 and letters.isupper()


ZERO_WIDTH = dict.fromkeys(map(ord, "​‌‍⁠﻿­"), None)
TAMIL_DIGITS = {ord(c): str(i) for i, c in enumerate("௦௧௨௩௪௫௬௭௮௯")}


def normalize(text):
    t = unicodedata.normalize("NFC", text).translate(ZERO_WIDTH).translate(TAMIL_DIGITS)
    t = t.replace("<unk>", " \x00 ")
    # keep - and / only between two Latin/digit characters (inside codes); everything else -> space
    t = re.sub(r"(?<=[A-Za-z0-9])([-/])(?=[A-Za-z0-9])", lambda m: "\x01" if m.group(1) == "-" else "\x02", t)
    t = re.sub(rf"[^{TAMIL}A-Za-z0-9\x00\x01\x02\s]", " ", t)
    t = t.replace("\x01", "-").replace("\x02", "/")
    # split glued Latin/Tamil (R4)
    t = re.sub(rf"(?<={LAT})(?={TA})", " ", t)
    t = re.sub(rf"(?<={TA})(?={LAT})", " ", t)
    out = []
    for tok in t.split():
        if tok == "\x00":
            out.append("<unk>")
            continue
        if re.match(LAT, tok) and not _is_acronym(tok):
            tok = tok.lower()
        tok = SPELLING.get(tok, tok)
        prev_latin = bool(out) and _is_latin(out[-1])
        if prev_latin and tok in GLIDE_ENDINGS:
            tok = GLIDE_ENDINGS[tok]
        elif tok in FILLERS or tok.lower() in FILLERS:
            continue
        if tok.isdigit() and out and out[-1].isdigit():   # phone / ID numbers: one block (R6)
            out[-1] += tok
            continue
        out.append(tok)
    return " ".join(out)


def check_rules(text):
    """Return a list of human-readable problems. Empty list = looks fine."""
    probs = []
    if text != text.strip() or "  " in text:
        probs.append("extra spaces")
    bad_punct = re.findall(rf"[^{TAMIL}A-Za-z0-9\s<>/\-]", text)
    if bad_punct:
        probs.append(f"R18 punctuation: {''.join(sorted(set(bad_punct)))}")
    for tok in text.replace("<unk>", " ").split():
        if re.search(rf"{LAT}{TA}|{TA}{LAT}", tok):
            probs.append(f"R4 glued Tamil/English: {tok}")
        if re.match(r"[A-Za-z]", tok) and not _is_acronym(tok) and tok != tok.lower():
            probs.append(f"R2 English must be lowercase (or full capitals if acronym): {tok}")
        if re.search(rf"[A-Za-z0-9]-{TA}|{TA}-", tok):
            probs.append(f"R4 hyphen at boundary: {tok}")
        if tok.lower() in EN_NUMBER_WORDS or tok in TA_NUMBER_WORDS:
            probs.append(f"R6 number as word (use digits?): {tok}")
        if tok in EN_IN_TAMIL:
            probs.append(f"R10 English word in Tamil letters: {tok} -> {EN_IN_TAMIL[tok]}")
        if tok.lower() in SPELLING and SPELLING[tok.lower()] != tok:
            probs.append(f"R17 spelling: {tok} -> {SPELLING[tok.lower()]}")
    toks0 = text.split()
    for i, tok in enumerate(toks0):
        after_latin = i > 0 and _is_latin(toks0[i - 1]) and toks0[i - 1] != "<unk>"
        if (tok in FILLERS or tok.lower() in FILLERS) and not (after_latin and tok in GLIDE_ENDINGS):
            probs.append(f"R12 filler: {tok}")
    toks = text.split()
    for a, b in zip(toks, toks[1:]):
        if a.isdigit() and b.isdigit():
            probs.append(f"R6 write the number as one block: {a} {b} -> {a}{b}")
        if _is_latin(a) and a != "<unk>" and b in GLIDE_ENDINGS and b not in ("ஆஹ்", "அஹ்"):
            probs.append(f"R5 drop linking sound: {a} {b} -> {a} {GLIDE_ENDINGS[b]}")
    if re.search(r"<(?!unk>)[^>]*>", text):
        probs.append("R15 only <unk> is allowed in angle brackets")
    return probs


GUIDE_EXAMPLES = [
    "என் CAN number க்கு OTP வரல",
    "portal ல login பண்ண முடியல",
    "income certificate க்கு apply பண்ணணும்",
    "aadhaar card ஓட xerox கொண்டு வாங்க",
    "form அ fill பண்ணி upload பண்ணுங்க",
    "OTP ஏ வரல sir",
    "community certificate உம் nativity certificate உம் வேணும்",
    "service code REV-103",
    "fee 60 rupees தான்",
    "60 ரூபா கட்டுனேன்",
    "application number TN-72024-13304",
    "3 நாள்ல certificate வரும்",
    "பட்டா transfer க்கு சிட்டா extract வேணும்",
    "தமிழ் நிலம் site ல check பண்ணுங்க",
    "புதுமை பெண் scheme க்கு eligible ஆ",
    "என்னோட ration card ல name தப்பா இருக்கு",
    "application status pending னு காட்டுது",
    "அந்த <unk> office ல கேளுங்க",
    "நான் already confirm பண்ணிட்டேன்",
    "TNPDS website ல smart card status பாக்கலாம்",
]

if __name__ == "__main__":
    ok = True
    for ex in GUIDE_EXAMPLES:
        p, n = check_rules(ex), normalize(ex)
        if p or n != ex:
            ok = False
            print("FAIL:", ex, p, "->", n)
    bad = {
        "Jeep trip ல வந்து, அப்படியே பனிமாதிரி.": "jeep trip ல வந்து அப்படியே பனிமாதிரி",
        "Individual ஆஹ் family ஓட போனோம்னா": "individual ஆ family ஓட போனோம்னா",
        "ஆஹ் என்ன'பண்ற?": "என்ன பண்ற",
        "Tataல OTP யே வரல": "tata ல OTP ஏ வரல",
        "portal-ல REV-103 க்கு <unk> போ": "portal ல REV-103 க்கு <unk> போ",
        "service number ம் photo வும் signature யும்": "service number உம் photo உம் signature உம்",
        "payment failed நு learners license aadhar": "payment failed னு learners licence aadhaar",
        "98765 43210 க்கு 15 days": "9876543210 க்கு 15 days",
        "ம்ம் சரி": "சரி",
        "சர்‌டிபிகேட் ௬௦ ரூபா": "சர்டிபிகேட் 60 ரூபா",   # zero-width joiner removed, Tamil digits -> 60
    }
    for src, want in bad.items():
        got = normalize(src)
        if got != want:
            ok = False
            print("NORM FAIL:", src, "->", got, "want", want)
    print("checker on a bad line:", check_rules("Portalல OTP யே varala, sixty ரூபா"))
    print("ALL OK" if ok else "SOME FAILED")
