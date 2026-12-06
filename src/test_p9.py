"""Tests for the P9 tools, on tiny examples whose answers were worked out by hand.

    .venv/bin/python src/test_p9.py
"""
import csv
import tempfile
from pathlib import Path

import numpy as np

from asr_metrics import Relaxer, Scorer, summarize, tamil_spellings
from bootstrap import compare, holm, paired_bootstrap

sc = Scorer()
fails = []


def check(name, got, want):
    if got != want:
        fails.append(f"{name}: got {got!r}, want {want!r}")


def u(ref, hyp):
    return sc.utterance(ref, hyp)


# 1. glued Tamil/English is split before scoring; one wrong word of 5 = 20 %
r = u("portal ல login பண்ண முடியல", "portalல login பண்ணு முடியல")
check("glued split + 1 sub", (r["S"], r["D"], r["I"], r["n_words"]), (1, 0, 0, 5))

# 2. acronym in Tamil letters: wrong in strict, right in relaxed
r = u("TNPDS website ல check பண்ணுங்க", "டிஎன்பிடிஎஸ் வெப்சைட் ல check பண்ணுங்க")
check("strict errors", r["word_err"], 2)
check("relaxed errors", r["r_word_err"], 0)
check("acronym latin / any script", (r["n_acr"], r["acr_hit"], r["acr_relaxed_hit"]), (1, 0, 1))
check("english in tamil letters", (r["n_en"], r["en_tamil_letters"]), (3, 2))

# 3. acronym spelled with spaces: strict = 1 sub + 4 ins, relaxed = 0
r = u("TNPDS website ல check பண்ணுங்க", "டி என் பி டி எஸ் website ல check பண்ணுங்க")
check("spaced acronym strict", (r["S"], r["I"]), (1, 4))
check("spaced acronym relaxed", r["r_word_err"], 0)

# 4. civic word in romanized form is a civic error; no false insertion (same glossary entry)
r = u("பட்டா transfer க்கு apply பண்ணணும்", "patta transfer க்கு apply பண்ணணும்")
check("civic error", (r["civic_all_n"], r["civic_all_err"], r["false_ins"]), (1, 1, 0))

# 5. false insertion: OTP written but not spoken ("pending" is itself a glossary word, G145)
r = u("status pending ஆ இருக்கு", "OTP status pending ஆ இருக்கு")
check("false insertion", (r["civic_all_n"], r["false_ins"], r["I"]), (1, 1, 1))

# 6. codes and numbers must match exactly
r = u("service code REV-103 fee 60", "service code REV 103 fee 60")
check("number/code exact", (r["n_num"], r["num_hit"]), (2, 1))

# 7. empty hypothesis = all deletions; reference of only <unk> = nothing to score, hyp words are insertions
r = u("OTP வரல", "")
check("empty hyp", (r["D"], r["word_err"], r["n_words"]), (2, 2, 2))
r = u("<unk>", "ஏதோ சொன்னாங்க")
check("unk-only ref", (r["n_words"], r["I"]), (0, 2))

# 8. ending after English: missing ending with correct English word
r = u("OTP க்கு wait பண்ணுங்க", "OTP wait பண்ணுங்க")
check("ending err, stem ok", (r["n_endings"], r["ending_err"], r["ending_err_stem_ok"]), (1, 1, 1))

# 9. switch-point words vs others: in 'சரி OTP வரல இன்னும்' switch words = சரி, OTP, வரல ; other = இன்னும்
r = u("சரி OTP வரல இன்னும்", "சரி OTP வரலை இன்னும்")
check("switch words", (r["n_switch_words"], r["switch_err"], r["n_other_words"], r["other_err"]), (3, 1, 1, 0))

# 10. hallucination flags
r = u("சரி", "சரி சரி சரி சரி சரி சரி சரி சரி")
check("loop + runaway", (r["loop"], r["runaway"]), (1, 1))
r = u("சரி", "नमस्ते சரி")
check("other script", r["other_script"] > 0.3, True)

# 11. letter spellings and relaxer
check("OTP spelling", ("ஓ", "டி", "பி") in tamil_spellings("OTP"), True)
check("relaxer", Relaxer({"EB"}, {})(["இபி", "bill"])[0], ["eb", "bill"])

# 12. corpus summary: WER = sum errors / sum words
rows = [u("a b c d", "a b x d"), u("e f", "e")]
check("corpus WER", summarize(rows)["WER"], round(100 * 2 / 6, 2))

# 13. bootstrap: clear difference vs no difference
rng = np.random.default_rng(1)
n = np.full(20, 100)
a_err = rng.binomial(100, 0.30, 20)
b_err = rng.binomial(100, 0.20, 20)
res = paired_bootstrap(a_err, b_err, n, draws=4000)
check("clear difference detected", res["hi"] < 0, True)
res = paired_bootstrap(a_err, a_err, n, draws=4000)
check("identical systems", (res["lo"] <= 0 <= res["hi"], res["p"]), (True, 1.0))

# 14. Holm correction (hand-computed)
check("holm", [round(x, 3) for x in holm([0.01, 0.04, 0.03])], [0.03, 0.06, 0.06])

# 15. end to end through files (score.py output format -> bootstrap.compare)
with tempfile.TemporaryDirectory() as td:
    def write(name, errs):
        p = Path(td) / name
        with open(p, "w", encoding="utf-8", newline="") as f:
            w = csv.writer(f, delimiter="\t")
            w.writerow(["id", "unit", "word_err", "n_words", "char_err", "n_chars", "r_word_err", "r_n_words",
                        "r_char_err", "r_n_chars"])
            for i, e in enumerate(errs):
                w.writerow([f"u{i}", f"spk{i % 5}", e, 10, e, 50, e, 10, e, 50])
        return p
    pa, pb = write("a.tsv", [3] * 20), write("b.tsv", [1] * 20)
    res = compare(pa, pb, "wer", draws=2000)
    check("file compare", (round(res["A"], 1), round(res["B"], 1), res["units"]), (30.0, 10.0, 5))

print("\n".join(fails) if fails else "P9 tests: ALL OK")
