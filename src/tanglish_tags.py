"""Tanglish word tags: language of each word, switch points, English word + Tamil ending, mixing measures.

Works on NORMALIZED text (src/text_norm.normalize), one space between words.

    tag(tok)            -> "ta" (Tamil script), "en" (Latin letters), "num" (has a digit: 60, REV-103), "unk"
    switch_flags(toks)  -> per word: True if its language differs from the previous or next Tamil/English word
                           (numbers and <unk> are language-neutral and skipped)
    ending_flags(toks)  -> per word: True if it is a Tamil ending (ENDINGS) right after an English word
    utterance_stats(t)  -> counts + English share + CMI + number of switch points for one utterance

CMI = Code-Mixing Index (Gamback and Das): 100 * (1 - max_lang_words / (n - neutral_words)); 0 = one language
only, 50 = perfectly even two-language mix. Verify the original citation before writing the paper.

ENDINGS: Tamil endings that attach to an English word. Chosen from SPRING-INX train_pool only (never test):
tokens that follow an English word in >= 80 % of their uses and are grammatical endings, plus உம் / கு / ஐ
from the writing guide (D-034, docs/decision_log.md).

Self-test:  .venv/bin/python src/tanglish_tags.py
"""
import re

TAMIL_RE = re.compile(r"[஀-௿]")
LATIN_RE = re.compile(r"[A-Za-z]")
DIGIT_RE = re.compile(r"[0-9]")

ENDINGS = {
    "ல", "லயே", "லயும்", "லா", "க்கு", "கு", "ஐ", "ஓட", "அ", "ஆ", "ஆவே", "ஏ", "உ", "உம்",
    "லாம்", "னு", "ன்னு", "னா", "ன்னா", "ங்களா",
}


def tag(tok):
    if tok == "<unk>":
        return "unk"
    if DIGIT_RE.search(tok):
        return "num"
    if LATIN_RE.search(tok):
        return "en"
    if TAMIL_RE.search(tok):
        return "ta"
    return "unk"


def switch_flags(toks):
    tags = [tag(t) for t in toks]
    lang_idx = [i for i, g in enumerate(tags) if g in ("ta", "en")]
    flags = [False] * len(toks)
    for k, i in enumerate(lang_idx):
        prev_diff = k > 0 and tags[lang_idx[k - 1]] != tags[i]
        next_diff = k + 1 < len(lang_idx) and tags[lang_idx[k + 1]] != tags[i]
        flags[i] = prev_diff or next_diff
    return flags


def ending_flags(toks):
    return [i > 0 and t in ENDINGS and tag(toks[i - 1]) == "en" for i, t in enumerate(toks)]


def n_switches(toks):
    langs = [g for g in map(tag, toks) if g in ("ta", "en")]
    return sum(1 for a, b in zip(langs, langs[1:]) if a != b)


def cmi(toks):
    tags = [tag(t) for t in toks]
    n_ta, n_en = tags.count("ta"), tags.count("en")
    if n_ta + n_en == 0:
        return 0.0
    return 100.0 * (1 - max(n_ta, n_en) / (n_ta + n_en))


def utterance_stats(text):
    toks = text.split()
    tags = [tag(t) for t in toks]
    n_ta, n_en, n_num = tags.count("ta"), tags.count("en"), tags.count("num")
    return {"n_words": len(toks), "n_ta": n_ta, "n_en": n_en, "n_num": n_num,
            "en_share": n_en / (n_ta + n_en) if n_ta + n_en else 0.0,
            "cmi": cmi(toks), "n_switch": n_switches(toks), "n_ending": sum(ending_flags(toks))}


if __name__ == "__main__":
    s = "என் CAN number க்கு OTP வரல 60 ரூபா"
    t = s.split()
    assert [tag(x) for x in t] == ["ta", "en", "en", "ta", "en", "ta", "num", "ta"]
    assert ending_flags(t) == [False, False, False, True, False, False, False, False]
    # switches: என்|CAN, number|க்கு, க்கு|OTP, OTP|வரல  (60 is neutral, வரல->ரூபா same language)
    assert n_switches(t) == 4
    assert switch_flags(t) == [True, True, True, True, True, True, False, False]
    assert cmi("portal ல login பண்ண முடியல".split()) == 40.0          # 2 en, 3 ta -> 100*(1-3/5)
    assert cmi("சரி வாங்க".split()) == 0.0 and cmi("".split()) == 0.0
    st = utterance_stats("service code REV-103")
    assert st["n_num"] == 1 and st["n_switch"] == 0 and st["en_share"] == 1.0
    print("tanglish_tags: ALL OK")
