"""Checks for the D-061 scores: format-fair WER, civic core, exact sign-flip test.
    .venv/bin/python src/test_d061_metrics.py"""
from asr_metrics import Scorer, summarize
from bootstrap import holm, min_p, sign_flip_p

sc = Scorer()
REF = "என் application number TN-72024-13304 REV-103 service க்கு apply பண்ணேன்"
# 1. same words, number words instead of digits: strict counts many errors, fair counts none
r = sc.utterance(REF, "என் application number tn seven two zero two four one three three zero four rev one zero "
                      "three service க்கு apply பண்ணேன்")
assert r["word_err"] > 10 and r["f_word_err"] == 0 and r["f_num_hit"] == r["f_n_num"] == 2, r
# 2. Tamil letters for English + spaced code: fair fixes the format, not the words
r = sc.utterance(REF, "என் அப்ளிகேஷன் நம்பர் டி என் 72024 13304 REV 103 service க்கு அப்ளை பண்ணேன்")
assert r["f_word_err"] == 0 and r["f_num_hit"] == 2, r
# 3. a WRONG code stays wrong in the fair view
r = sc.utterance(REF, "என் application number TN 72024 13305 REV 108 service க்கு apply பண்ணேன்")
assert r["f_num_hit"] == 0 and r["f_word_err"] == 2, r
# 4. Tamil number words
r = sc.utterance("token 12 வாங்குனேன்", "token ஒன்னு ரெண்டு வாங்குனேன்")
assert r["word_err"] == 2 and r["f_word_err"] == 0, r
# 5. civic core skips portal words
r = sc.utterance("EB bill க்கு patta upload பண்ணேன்", "EB bill க்கு pattu upload பண்ணேன்")
assert r["civic_core_n"] >= 1 and r["civic_core_err"] == 1 and r["civic_all_n"] > r["civic_core_n"], r
s = summarize([r])
assert s["civic_core_err"] == 100.0 and "WER_fair" in s and "number_code_exact_fair" in s
# 6. exact test
assert abs(sign_flip_p([10] * 8, [5] * 8) - 2 / 256) < 1e-12 and min_p(8) == 2 / 256
assert sign_flip_p([5] * 8, [5] * 8) == 1.0
assert max(holm([2 / 256] * 3)) < 0.05 and max(holm([2 / 256] * 7)) > 0.05
# 7. a wrong survey number stays wrong (the "/" is kept); a right code written apart counts as right
#    (numbers right next to each other are joined by the frozen normalizer itself, on both sides)
r = sc.utterance("survey எண் 53/6A REV-103 க்கு 5 நாள்", "survey எண் 5/36A REV 103 க்கு 5 நாள்")
assert (r["f_num_hit"], r["f_n_num"]) == (2, 3), r
# 8. Tamil words that look like numbers are not counted as numbers; "0 balance" = "zero balance"
r = sc.utterance("ஒன்னு சொல்லணும் zero balance account", "ஒன்னு சொல்லணும் 0 balance account")
assert r["f_n_num"] == 0 and r["f_word_err"] == 0, r
# 9. civic core fair: a right code written differently counts as right; a wrong code stays wrong
r = sc.utterance(REF, "என் application number TN 72024 13304 REV 103 service க்கு apply பண்ணேன்")
assert r["civic_core_err"] == 1 and r["civic_core_fair_err"] == 0, r
r = sc.utterance(REF, "என் application number TN 72024 13304 REV 108 service க்கு apply பண்ணேன்")
assert r["civic_core_fair_err"] == 1, r
assert min_p(0) == 1.0
# 10. a reference scored against itself is always fully right, however the code is written
for ref in ("rev 103 போடுங்க", "TN 72024 13304 வந்துச்சு", "REV-103 க்கு token 12", "survey 53/6A"):
    r = sc.utterance(ref, ref)
    assert r["f_num_hit"] == r["f_n_num"] > 0 and r["f_word_err"] == 0, (ref, r)
# 11. D-065: "forty-five" and "forty five" give the same fair form
r = sc.utterance("afternoon two forty-five க்கு bus", "afternoon two forty five க்கு bus")
assert r["f_word_err"] == 0, r
# 12. D-065: the relaxed score does not depend on the order of a set (ஐடி = ID or IT)
from asr_metrics import Relaxer
assert Relaxer({"IT", "ID"}, word_map={})(["ஐடி"])[0] == Relaxer({"ID", "IT"}, word_map={})(["ஐடி"])[0] == ["id"]
print("ALL OK")
