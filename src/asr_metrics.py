"""ASR scoring for Tanglish: WER/CER (strict + relaxed) and civic / code-switching metrics (P9, Step 10).

Definitions (logged as D-035 in docs/decision_log.md; do not change after the first test run):

  Text prep      normalize() (src/text_norm.py) on reference AND hypothesis; then <unk> words are removed from both
                 (unclear audio is not scored).
  strict         exact tokens after normalize (our writing rules: Tamil in Tamil script, English lowercase Latin,
                 acronyms in capitals).
  relaxed        strict + English written in Tamil letters mapped to Latin (acronyms spelled letter by letter, e.g.
                 டிஎன்பிடிஎஸ் / டி என் பி டி எஸ் -> TNPDS; common words from text_norm.EN_IN_TAMIL and
                 data/glossary/relaxed_map.tsv), then everything lower-cased. Applied to both sides.
  WER / CER      corpus level: sum of (S + D + I) / sum of reference words (or characters incl. spaces;
                 characters = Unicode code points, so a Tamil vowel sign counts as one character).
  civic-word error   glossary terms (canonical + other_spellings, longest match) found in the reference; a term
                 occurrence is correct only if every word of it is aligned as a hit. error = wrong / all occurrences.
                 Reported for all terms and by role (seen / dev_unseen / test_unseen).
  false insertion    a glossary term appears more often in the hypothesis than in the reference (per utterance, excess
                 count). Reported per 100 utterances.
  acronym in Latin   reference acronyms (>= 2 capital letters) that are hits in strict mode.
  English in Tamil letters   reference English words that are hits in relaxed mode but not in strict mode.
  number/code exact  reference words with a digit (60, REV-103, TN-72024-13304) that are hits (strict).
  switch-point words reference Tamil/English words next to a language change; error = not a hit.
  ending errors      Tamil endings right after an English word (tanglish_tags.ENDINGS) that are not hits;
                 "stem ok, ending wrong" = the English word before it is a hit.
  hallucination      other_script = share of letters in the RAW hypothesis that are neither Tamil nor Latin;
                 loop = a 1-4 word sequence repeated >= 4 times in a row; runaway = hyp words > 2 * ref words + 5.
  WER_no_loop    DIAGNOSTIC (D-036): WER over utterances with neither loop nor runaway; never replaces WER.
"""
import csv
import itertools
import re
from pathlib import Path

import jiwer

from tanglish_tags import ending_flags, switch_flags, tag
from text_norm import EN_IN_TAMIL, normalize

ROOT = Path(__file__).resolve().parents[1]
GLOSSARY = ROOT / "data/glossary/glossary_v1.csv"
RELAXED_MAP = ROOT / "data/glossary/relaxed_map.tsv"

# English letter names as Whisper writes them in Tamil script (variants kept small on purpose)
LETTER_TA = {
    "A": ["ஏ"], "B": ["பி"], "C": ["சி"], "D": ["டி"], "E": ["ஈ", "இ"], "F": ["எஃப்", "எப்"], "G": ["ஜி"],
    "H": ["ஹெச்", "எச்"], "I": ["ஐ"], "J": ["ஜே"], "K": ["கே"], "L": ["எல்"], "M": ["எம்"], "N": ["என்"],
    "O": ["ஓ"], "P": ["பி"], "Q": ["க்யூ"], "R": ["ஆர்"], "S": ["எஸ்"], "T": ["டி"], "U": ["யு", "யூ"],
    "V": ["வி"], "W": ["டபிள்யூ", "டபுள்யூ"], "X": ["எக்ஸ்"], "Y": ["வை"], "Z": ["இசட்", "ஜெட்"],
}


def is_acronym(tok):
    letters = re.sub(r"[^A-Za-z]", "", tok)
    return len(letters) >= 2 and letters.isupper() and not re.search(r"[0-9]", tok)


def tamil_spellings(acr, cap=64):
    """All letter-by-letter Tamil spellings of an acronym, as tuples of letter names."""
    letters = [c for c in acr if c.isalpha()]
    if not letters or any(c.upper() not in LETTER_TA for c in letters):
        return []
    return list(itertools.islice(itertools.product(*(LETTER_TA[c.upper()] for c in letters)), cap))


def prep(text):
    return [t for t in normalize(text).split() if t != "<unk>"]


# ------------------------------------------------------------------ glossary


class Glossary:
    def __init__(self, path=GLOSSARY):
        self.pat = {}            # tuple(tokens) -> (gid, role)   strict
        self.pat_low = {}        # same, lower-cased (relaxed)
        self.acronyms = set()
        for r in csv.DictReader(open(path, encoding="utf-8")):
            forms = [r["word"]] + [x for x in r["other_spellings"].split(";") if x.strip()]
            for f in forms:
                toks = tuple(prep(f))
                if toks:
                    self.pat.setdefault(toks, (r["id"], r["role"]))
                    self.pat_low.setdefault(tuple(t.lower() for t in toks), (r["id"], r["role"]))
                for t in toks:
                    if is_acronym(t):
                        self.acronyms.add(t)
        self.maxlen = max(len(k) for k in self.pat)

    def find(self, toks, relaxed=False):
        """Greedy longest-match, non-overlapping: list of (start, end, gid, role)."""
        pat = self.pat_low if relaxed else self.pat
        out, i = [], 0
        while i < len(toks):
            for n in range(min(self.maxlen, len(toks) - i), 0, -1):
                hit = pat.get(tuple(toks[i:i + n]))
                if hit:
                    out.append((i, i + n, *hit))
                    i += n
                    break
            else:
                i += 1
        return out


# ------------------------------------------------------------------ relaxed mode


def load_relaxed_map(path=RELAXED_MAP):
    m = dict(EN_IN_TAMIL)
    if Path(path).exists():
        for line in open(path, encoding="utf-8"):
            if line.strip() and not line.startswith("#"):
                ta, en = line.rstrip("\n").split("\t")[:2]
                m[ta.strip()] = en.strip()
    return m


class Relaxer:
    """Maps English written in Tamil letters back to Latin, then lower-cases. Returns (tokens, src_index)."""

    def __init__(self, acronyms, word_map=None):
        self.word_map = load_relaxed_map() if word_map is None else word_map
        self.glued, self.spaced = {}, {}
        for a in acronyms:
            for sp in tamil_spellings(a):
                self.glued.setdefault("".join(sp), a)
                if len(sp) > 1:
                    self.spaced.setdefault(sp, a)
        self.maxlen = max((len(k) for k in self.spaced), default=1)

    def __call__(self, toks):
        out, src, i = [], [], 0
        while i < len(toks):
            for n in range(min(self.maxlen, len(toks) - i), 1, -1):
                a = self.spaced.get(tuple(toks[i:i + n]))
                if a:
                    out.append(a.lower()); src.append(i); i += n
                    break
            else:
                t = toks[i]
                t = self.glued.get(t) or self.word_map.get(t) or t
                out.append(t.lower()); src.append(i); i += 1
        return out, src


# ------------------------------------------------------------------ alignment


def align_words(ref, hyp):
    """Returns (S, D, I, hit_flags per reference word)."""
    if not ref:
        return 0, 0, len(hyp), []
    if not hyp:
        return 0, len(ref), 0, [False] * len(ref)
    o = jiwer.process_words(" ".join(ref), " ".join(hyp))
    hits = [False] * len(ref)
    for ch in o.alignments[0]:
        if ch.type == "equal":
            for k in range(ch.ref_start_idx, ch.ref_end_idx):
                hits[k] = True
    return o.substitutions, o.deletions, o.insertions, hits


def char_errors(ref, hyp):
    r, h = " ".join(ref), " ".join(hyp)
    if not r:
        return len(h), 0
    if not h:
        return len(r), len(r)
    o = jiwer.process_characters(r, h)
    return o.substitutions + o.deletions + o.insertions, len(r)


def other_script_share(raw):
    letters = [c for c in raw if c.isalpha()]
    if not letters:
        return 0.0
    other = [c for c in letters if not ("஀" <= c <= "௿" or c.isascii())]
    return len(other) / len(letters)


def has_loop(toks, reps=4):
    for n in range(1, 5):
        for i in range(0, len(toks) - n * reps + 1):
            seq = toks[i:i + n]
            if all(toks[i + k * n:i + (k + 1) * n] == seq for k in range(1, reps)):
                return True
    return False


# ------------------------------------------------------------------ per utterance


class Scorer:
    def __init__(self, glossary=None, extra_acronyms=()):
        self.g = glossary or Glossary()
        self.relax = Relaxer(self.g.acronyms | set(extra_acronyms))

    @classmethod
    def for_refs(cls, refs, glossary=None):
        """Relaxed mode knows the glossary acronyms plus every acronym in this set's references."""
        acr = {t for r in refs for t in prep(r) if is_acronym(t)}
        return cls(glossary, acr)

    def utterance(self, ref_raw, hyp_raw):
        ref, hyp = prep(ref_raw), prep(hyp_raw)
        row = {"ref_norm": " ".join(ref), "hyp_norm": " ".join(hyp)}
        # strict
        S, D, I, hits = align_words(ref, hyp)
        ce, cn = char_errors(ref, hyp)
        row.update(n_words=len(ref), S=S, D=D, I=I, word_err=S + D + I, n_chars=cn, char_err=ce)
        # relaxed
        rref, rsrc = self.relax(ref)
        rhyp, _ = self.relax(hyp)
        rS, rD, rI, rhits = align_words(rref, rhyp)
        rce, rcn = char_errors(rref, rhyp)
        row.update(r_n_words=len(rref), r_word_err=rS + rD + rI, r_n_chars=rcn, r_char_err=rce)
        relaxed_hit = [False] * len(ref)       # relaxed hit mapped back to strict reference positions
        for k, i in enumerate(rsrc):
            relaxed_hit[i] = rhits[k]

        tags = [tag(t) for t in ref]
        en = [i for i, g in enumerate(tags) if g == "en"]
        acr = [i for i in en if is_acronym(ref[i])]
        num = [i for i, g in enumerate(tags) if g == "num"]
        sw = switch_flags(ref)
        endf = ending_flags(ref)
        lang = [i for i, g in enumerate(tags) if g in ("ta", "en")]
        row.update(
            n_en=len(en), en_hit=sum(hits[i] for i in en),
            en_tamil_letters=sum(relaxed_hit[i] and not hits[i] for i in en),
            n_acr=len(acr), acr_hit=sum(hits[i] for i in acr), acr_relaxed_hit=sum(relaxed_hit[i] for i in acr),
            n_num=len(num), num_hit=sum(hits[i] for i in num),
            n_switch_words=sum(sw[i] for i in lang), switch_err=sum(sw[i] and not hits[i] for i in lang),
            n_other_words=sum(not sw[i] for i in lang), other_err=sum(not sw[i] and not hits[i] for i in lang),
            n_endings=sum(endf), ending_err=sum(e and not hits[i] for i, e in enumerate(endf)),
            ending_err_stem_ok=sum(e and not hits[i] and hits[i - 1] for i, e in enumerate(endf)),
        )
        # civic words (strict alignment), by role
        terms_ref = self.g.find(ref)
        for role in ("all", "seen", "dev_unseen", "test_unseen"):
            occ = [t for t in terms_ref if role == "all" or t[3] == role]
            row[f"civic_{role}_n"] = len(occ)
            row[f"civic_{role}_err"] = sum(not all(hits[s:e]) for s, e, _, _ in occ)
        r_terms = self.g.find(rref, relaxed=True)
        row["civic_all_r_err"] = sum(not all(rhits[s:e]) for s, e, _, _ in r_terms)
        # false insertions: glossary terms more often in hyp than in ref
        cnt_ref, cnt_hyp = {}, {}
        for _, _, gid, _ in terms_ref:
            cnt_ref[gid] = cnt_ref.get(gid, 0) + 1
        for _, _, gid, _ in self.g.find(hyp):
            cnt_hyp[gid] = cnt_hyp.get(gid, 0) + 1
        row["false_ins"] = sum(max(0, c - cnt_ref.get(g, 0)) for g, c in cnt_hyp.items())
        # hallucination
        row["other_script"] = round(other_script_share(hyp_raw), 4)
        row["loop"] = int(has_loop(hyp))
        row["runaway"] = int(len(hyp) > 2 * len(ref) + 5)
        return row


def summarize(rows):
    """Corpus-level numbers (percentages) from per-utterance rows."""
    s = lambda k: sum(r[k] for r in rows)   # noqa: E731
    pct = lambda a, b: round(100.0 * a / b, 2) if b else None   # noqa: E731
    clean = [r for r in rows if not r["loop"] and not r["runaway"]]
    out = {
        "n_utts": len(rows), "n_words": s("n_words"),
        "WER": pct(s("word_err"), s("n_words")), "CER": pct(s("char_err"), s("n_chars")),
        # diagnostic only (D-036): WER on utterances without loop/runaway output; main WER stays above
        "WER_no_loop": pct(sum(r["word_err"] for r in clean), sum(r["n_words"] for r in clean)),
        "no_loop_utts": len(clean),
        "WER_relaxed": pct(s("r_word_err"), s("r_n_words")), "CER_relaxed": pct(s("r_char_err"), s("r_n_chars")),
        "sub_%": pct(s("S"), s("n_words")), "del_%": pct(s("D"), s("n_words")), "ins_%": pct(s("I"), s("n_words")),
        "english_word_acc": pct(s("en_hit"), s("n_en")),
        "english_in_tamil_letters_%": pct(s("en_tamil_letters"), s("n_en")),
        "acronym_latin_acc": pct(s("acr_hit"), s("n_acr")),
        "acronym_any_script_acc": pct(s("acr_relaxed_hit"), s("n_acr")),
        "number_code_exact": pct(s("num_hit"), s("n_num")),
        "switch_word_err": pct(s("switch_err"), s("n_switch_words")),
        "non_switch_word_err": pct(s("other_err"), s("n_other_words")),
        "ending_err": pct(s("ending_err"), s("n_endings")),
        "ending_err_stem_ok": pct(s("ending_err_stem_ok"), s("n_endings")),
        "civic_err": pct(s("civic_all_err"), s("civic_all_n")),
        "civic_err_relaxed": pct(s("civic_all_r_err"), s("civic_all_n")),
        "civic_seen_err": pct(s("civic_seen_err"), s("civic_seen_n")),
        "civic_unseen_err": pct(s("civic_test_unseen_err") + s("civic_dev_unseen_err"),
                                s("civic_test_unseen_n") + s("civic_dev_unseen_n")),
        "civic_terms_n": s("civic_all_n"),
        "false_ins_per_100_utts": pct(s("false_ins"), len(rows)),
        "loop_%": pct(s("loop"), len(rows)), "runaway_%": pct(s("runaway"), len(rows)),
        "other_script_utts_%": pct(sum(r["other_script"] > 0.05 for r in rows), len(rows)),
    }
    return out
