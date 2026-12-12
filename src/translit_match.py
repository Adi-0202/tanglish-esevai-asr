"""Transliteration-aware matching: is `ஸ்கூல்` the same word as `school`?

Both words are turned into a rough *sound key* (consonant classes, vowels dropped, doubled
sounds merged), and two words in different scripts match when their keys are equal:

    school -> SKL        ஸ்கூல் -> SKL       rate -> RT     ரேட் -> RT
    aadhaar -> TR        ஆதார் -> TR         okay -> *K     ஓகே -> *K   (* = starts with a vowel)

Matching is only tried where the normal word alignment already pairs the two words up (inside a
run of errors), never across the sentence, and only between a Latin word and a Tamil-script word.
A Tamil word may also cover an English word plus the Tamil ending written after it in our
references (`school க்கு` vs `ஸ்கூலுக்கு`, `form ஐ` vs `ஃபார்மை`).
Keys shorter than 2 symbols never match (too many accidental matches).

Used by score_translit.py (WER_translit) and metric_agreement.py. Not a change to our writing rule:
our own models must still write English in Latin letters; this only measures how much of an
error is script rather than hearing (D-047).
"""
import re

import jiwer

from tanglish_tags import ENDINGS

LATIN = re.compile(r"[A-Za-z]")
TAMIL = re.compile(r"[஀-௿]")

# Tamil consonant -> sound class ("" = dropped)
TA_CONS = {
    "க": "K", "ங": "N", "ச": "S", "ஞ": "N", "ட": "T", "ண": "N", "த": "T", "ந": "N", "ப": "P", "ம": "M",
    "ய": "", "ர": "R", "ல": "L", "வ": "V", "ழ": "L", "ள": "L", "ற": "R", "ன": "N",
    "ஜ": "S", "ஷ": "S", "ஸ": "S", "ஶ": "S", "ஹ": "",
}
TA_VOWELS = set("அஆஇஈஉஊஎஏஐஒஓஔ")
EN_CLASS = {"k": "K", "g": "K", "q": "K", "s": "S", "z": "S", "j": "S", "t": "T", "d": "T",
            "p": "P", "b": "P", "f": "P", "v": "V", "w": "V", "l": "L", "r": "R", "n": "N", "m": "M"}
EN_RULES = [  # applied in order, on lowercase letters only
    (r"tion", "shn"), (r"sion", "shn"), (r"ture", "chr"), (r"sch", "sk"), (r"ph", "f"),
    (r"igh", "i"), (r"gh", ""), (r"gn$", "n"), (r"ng$", "n"), (r"ck", "k"), (r"qu", "kw"), (r"x", "ks"), (r"^wr", "r"),
    (r"^kn", "n"), (r"mb$", "m"), (r"dge", "j"), (r"ge$", "j"), (r"oun", "own"),
    (r"sh", "S"), (r"ch", "S"), (r"th", "T"), (r"c(?=[eiy])", "s"), (r"(?<=...)e$", ""), (r"c", "k"),
]
# English letter names, for acronyms read letter by letter (OTP -> o-ti-pi -> ஓடிபி)
LETTER_NAMES = {"a": "ei", "b": "bi", "c": "si", "d": "di", "e": "i", "f": "ef", "g": "ji", "h": "ech",
                "i": "ai", "j": "je", "k": "ke", "l": "el", "m": "em", "n": "en", "o": "o", "p": "pi",
                "q": "kyu", "r": "ar", "s": "es", "t": "ti", "u": "yu", "v": "vi", "w": "dabilyu",
                "x": "eks", "y": "vai", "z": "set"}
ACRONYM_MAX = 4      # short CAPITAL words (acronyms) may also be read letter by letter
MIN_KEY = 2


def _dedupe(seq):
    out = []
    for c in seq:
        if not out or out[-1] != c:
            out.append(c)
    return "".join(out)


def key_latin(tok):
    w = re.sub(r"[^a-z]", "", tok.lower())
    if not w:
        return ""
    w = re.sub(r"^h", "", w)
    start = "*" if w[:1] in "aeiouy" else ""
    for pat, rep in EN_RULES:
        w = re.sub(pat, rep, w)
    out = [EN_CLASS.get(c, c if c in "KSTPVLRNM" else "") for c in w]
    return _dedupe([start] + [c for c in out if c])


def key_tamil(tok):
    chars = [c for c in tok if "஀" <= c <= "௿"]
    if not chars:
        return ""
    first = next((c for c in chars if c in TA_CONS or c in TA_VOWELS), "")
    start = "*" if first in TA_VOWELS or TA_CONS.get(first, "x") == "" else ""
    out = [TA_CONS[c] for c in chars if c in TA_CONS and TA_CONS[c]]
    return _dedupe([start] + out)


def script(tok):
    if LATIN.search(tok):
        return "en"
    if TAMIL.search(tok):
        return "ta"
    return ""


def key(tok):
    return key_latin(tok) if script(tok) == "en" else key_tamil(tok)


def latin_keys(tok):
    """Sound key of a Latin word, plus its letter-by-letter key if it is short (possible acronym)."""
    ks = {key_latin(tok)}
    w = re.sub(r"[^a-z]", "", tok.lower())
    if tok.isupper() and 2 <= len(w) <= ACRONYM_MAX:      # our references write acronyms in capitals
        ks.add(key_latin("".join(LETTER_NAMES[c] for c in w)))
    return {k for k in ks if len(k) >= MIN_KEY}


# Native Tamil words that SOUND like an English word (சரி ~ sir/sorry, அந்த ~ and, மேல ~ male): never
# treated as English written in Tamil letters. Taken from the most frequent matches on SPRING dev
# (all systems), checked by hand, 2026-12-12 (D-047). Short and closed on purpose.
TA_NATIVE = {
    "சரி", "அம்மா", "ஆமா", "ஆமாம்", "மூணு", "மேல்", "மேல", "மேலே", "மேலு", "பேசு", "அளவு", "அந்த", "இந்த",
    "எந்த", "இடம்", "எது", "இனி", "அப்ப", "இப்ப", "போட்டு", "செம்ம", "சம்", "காலையில", "உங்களுக்கு", "புட்சு",
    "புடுச்சு", "மதரா", "சீட்டு", "பால்", "நியமும்", "ஆனா", "அதை", "போக", "போயிட்டு", "இதோ", "தான்", "வேற",
    "புது", "மூணே", "வீட்டு", "பார்த்து", "பைசு",
}

TA_PULLI = "\u0BCD"
TA_SIGNS = set("\u0BBE\u0BBF\u0BC0\u0BC1\u0BC2\u0BC6\u0BC7\u0BC8\u0BCA\u0BCB\u0BCC")


def vowels_tamil(tok):
    """Number of syllables: independent vowels + consonants not killed by a pulli."""
    n = 0
    for i, c in enumerate(tok):
        if c in TA_VOWELS:
            n += 1
        elif c in TA_CONS:
            n += not (i + 1 < len(tok) and tok[i + 1] == TA_PULLI)
    return n


def vowels_latin(tok):
    w = re.sub(r"[^a-z]", "", tok.lower())
    w = re.sub(r"(?<=...)e$", "", w)
    return len(re.findall(r"[aeiouy]+", w))


def same_word(a, b, ref_is_tamil=False):
    """a, b in different scripts, equal sound keys and about the same number of syllables
    (Tamil may add one, e.g. card -> கார்டு). When the REFERENCE is the Tamil word, the key must
    have >= 3 symbols: short native Tamil words (சரி, எது, இனி) look like short English words."""
    sa, sb = script(a), script(b)
    if not sa or not sb or sa == sb:
        return False
    en, ta = (a, b) if sa == "en" else (b, a)
    if ta in TA_NATIVE:
        return False
    k = key_tamil(ta)
    if k not in latin_keys(en) or (ref_is_tamil and len(k) < 3):
        return False
    if en.isupper():                       # acronym read letter by letter: syllables differ
        return True
    return abs(vowels_tamil(ta) - vowels_latin(en)) <= 1


def covers_word_plus_ending(ref_word, ending, hyp_word):
    """`school` + `க்கு` written as one Tamil word `ஸ்கூலுக்கு`."""
    if script(ref_word) != "en" or script(hyp_word) != "ta" or ending not in ENDINGS:
        return False
    end = key_tamil(ending).lstrip("*")
    return any(key_tamil(hyp_word) == _dedupe(list(k) + list(end)) for k in latin_keys(ref_word))


def rewrite(ref, hyp):
    """Return (new_hyp, n_en_to_ta, n_ta_to_en): hyp words that are a different-script spelling of the
    reference word they are aligned with are replaced by that reference word (or word + ending)."""
    if not ref or not hyp:
        return list(hyp), 0, 0
    o = jiwer.process_words(" ".join(ref), " ".join(hyp))
    new, n_en, n_ta = [], 0, 0
    run_r, run_h = [], []

    def flush():
        nonlocal n_en, n_ta
        i = 0
        for h in run_h:
            done = False
            for j in range(i, len(run_r)):
                r = run_r[j]
                if j + 1 < len(run_r) and covers_word_plus_ending(r, run_r[j + 1], h):
                    new.extend([r, run_r[j + 1]]); n_en += 1; i = j + 2; done = True
                    break
                if same_word(r, h, ref_is_tamil=script(r) == "ta"):
                    new.append(r); i = j + 1; done = True
                    if script(r) == "en":
                        n_en += 1
                    else:
                        n_ta += 1
                    break
            if not done:
                new.append(h)
        run_r.clear(); run_h.clear()

    for ch in o.alignments[0]:
        if ch.type == "equal":
            flush()
            new.extend(hyp[ch.hyp_start_idx:ch.hyp_end_idx])
        else:
            run_r.extend(ref[ch.ref_start_idx:ch.ref_end_idx])
            run_h.extend(hyp[ch.hyp_start_idx:ch.hyp_end_idx])
    flush()
    return new, n_en, n_ta
