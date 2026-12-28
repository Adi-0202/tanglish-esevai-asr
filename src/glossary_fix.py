"""P14 glossary spelling-fixer: put near-miss civic words and service codes back into their glossary spelling.

No model, no GPU: it only edits the text a speech model wrote.

    from glossary_fix import Fixer
    Fixer().fix("code PDF 501 ல EW certificate க்கு")   ->  ("code PDS-501 ல EWS certificate க்கு", [changes])

    .venv/bin/python src/glossary_fix.py --hyp results/hyp/X.tsv --out results/hyp/X__fix.tsv              # fix a file
    .venv/bin/python src/glossary_fix.py --hyp results/hyp/X.tsv --out results/hyp/X__fix.tsv --ref dev.tsv  # + fix / harm
    .venv/bin/python src/glossary_fix.py --drafts       # show what it would change in the P6 drafts (no reference)

Rules (fixed in D-056, before any e-Sevai dev transcript exists; change them only from DEV results, never test):
1. Codes: letters + 3 digits ("RIV 108", "PDF502", "rv 109") -> a known code with the SAME digits whose letters are
   1 edit away (or 2 edits, if the hyp has >= 4 letters and only one code fits: "fee 120" must stay). Ties -> no change.
   Known codes = glossary codes with role "seen" + codes on TRAIN cards (D-063). Held-out words (roles dev_unseen /
   test_unseen) and codes found only on dev or test cards are never used, so the fixer cannot "know" a held-out
   word and the seen/unseen comparison stays fair. The same rule holds for glossary words (step 2) and for the
   words that are protected from changes.
   scope="all" (--scope all) also uses the held-out glossary words: a separate, clearly labelled system
   ("+fixer (all glossary)") = what a glossary that happens to list the new schemes could recover. Never the default.
2. Words: a run of Latin words that is close to a Latin glossary term (or one of its other spellings) is replaced by it:
   similarity >= 0.85 (1 - edits / longer length, letters and digits only); single-word terms only when >= 7 letters
   and similarity >= 0.90 (SPRING dev: "tension" -> "pension" was the only change, and it was wrong),
   and never when the difference is only a missing/extra piece at the start or end ("approve" -> "approved",
   "district" -> "e-district", "transaction" -> "transaction ID" are NOT changed: people really say these).
3. A span that already is a glossary term (any listed spelling) is never touched by rule 2; rule 1 still applies when
   it is followed by 3 digits that form a near code ("PDF 501" -> "PDS-501"). Tamil words, Tamil endings after an
   English word, numbers and IDs are left as they are.
Report both: how many changes helped (utterance WER went down) and how many hurt (went up). The harm rate matters as
much as the fix rate, because a fixer can also invent civic words that were never said.
"""
import argparse
import csv
import json
import re
import sys
from pathlib import Path

from asr_metrics import Glossary, prep

ROOT = Path(__file__).resolve().parents[1]
GLOSS = ROOT / "data/glossary/glossary_v1.csv"
CARDS = ROOT / "data/cards/cards.tsv"
MIN_SIM, MIN_SINGLE, MIN_SIM_SINGLE = 0.85, 7, 0.90
CODE = re.compile(r"^([A-Za-z]{2,5})-?(\d{3})$")
LETTERS, DIGITS3 = re.compile(r"^[A-Za-z]{2,5}$"), re.compile(r"^\d{3}$")
WORD = re.compile(r"^[A-Za-z][A-Za-z'-]*$")


def key(s):
    return re.sub(r"[^a-z0-9]", "", s.lower())


def edits(a, b):
    """Levenshtein distance."""
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


def sim(a, b):
    return 1 - edits(a, b) / max(len(a), len(b), 1)


def known_codes(gloss=GLOSS, cards=CARDS, scope="seen"):
    codes = {r["word"] for r in csv.DictReader(open(gloss, encoding="utf-8"))
             if r["type"] == "code" and (scope == "all" or r["role"] == "seen")}
    for c in csv.DictReader(open(cards, encoding="utf-8"), delimiter="\t"):
        if c["pool"] == "train":
            codes |= set(re.findall(r"\b[A-Z]{2,4}-\d{3}\b", " ".join(c.values())))
    by_digits = {}
    for c in sorted(codes):
        p, d = c.split("-")
        by_digits.setdefault(d, []).append(p)
    return by_digits


class Fixer:
    def __init__(self, gloss=GLOSS, cards=CARDS, min_sim=MIN_SIM, min_single=MIN_SINGLE, scope="seen"):
        if scope not in ("seen", "all"):
            raise ValueError("scope must be 'seen' or 'all'")
        self.scope = scope
        self.gl = Glossary(gloss, roles=None if scope == "all" else {"seen"})     # protected words, same scope
        self.min_sim, self.min_single = min_sim, min_single
        self.codes = known_codes(gloss, cards, scope)
        self.terms = {}                                  # key -> written form (Latin forms of non-code terms)
        for r in csv.DictReader(open(gloss, encoding="utf-8")):
            if r["type"] == "code" or (scope == "seen" and r["role"] != "seen"):   # held-out words: only scope all
                continue
            main = key(r["word"])
            for f in [r["word"]] + [x.strip() for x in r["other_spellings"].split(";") if x.strip()]:
                if f != r["word"] and key(f) in main:    # short form of the main word ("pre-matric"): never inserted
                    continue
                toks = prep(f)
                if toks and all(WORD.match(t) for t in toks):
                    self.terms.setdefault(key(f), " ".join(toks))
        self.maxlen = max(len(t.split()) for t in self.terms.values())

    # ---------------------------------------------------------------- codes
    def code_at(self, toks, i):
        """(tokens used, fixed code) or None."""
        m = CODE.match(toks[i])
        if m:
            letters, digits, used = m.group(1), m.group(2), 1
        elif LETTERS.match(toks[i]) and i + 1 < len(toks) and DIGITS3.match(toks[i + 1]):
            letters, digits, used = toks[i], toks[i + 1], 2
        else:
            return None
        cands = self.codes.get(digits, [])
        if not cands:
            return None
        scored = sorted((edits(letters.upper(), p), p) for p in cands)
        d, best = scored[0]
        unique = len(scored) == 1 or scored[1][0] > d
        if d == 0 or (d == 1 and unique) or (d == 2 and unique and len(letters) >= 4):    # "fee 120" stays (D-056)
            return used, f"{best}-{digits}"
        return None

    # ---------------------------------------------------------------- words
    def term_at(self, toks, i, protected):
        """(similarity, tokens used, glossary form) for the best close term starting at i, or None.
        protected[j] = id of the exact glossary term covering token j (0 = none). A span may contain a protected term
        only whole ("post matrix scholarship" may include the exact term "scholarship"), never cut through one."""
        cands = []
        for n in range(min(self.maxlen + 1, len(toks) - i), 0, -1):
            span = toks[i:i + n]
            ids = {protected[j] for j in range(i, i + n) if protected[j]}
            cut = any((i > 0 and protected[i - 1] == g) or (i + n < len(toks) and protected[i + n] == g) for g in ids)
            if cut or all(protected[i:i + n]) or not all(WORD.match(t) for t in span):
                continue
            k = key(" ".join(span))
            for tk, form in self.terms.items():
                if abs(len(tk) - len(k)) > 3 or abs(len(form.split()) - n) > 1:
                    continue
                if len(form.split()) == 1 and len(tk) < self.min_single:
                    continue
                if tk in k or k in tk:                   # only an edge piece differs, or already equal
                    continue
                s = sim(k, tk)
                if s >= (MIN_SIM_SINGLE if len(form.split()) == 1 else self.min_sim):
                    cands.append((s, n, form))
        if not cands:
            return None
        top = max(cands)[:2]                             # highest similarity, then the longer span
        forms = {f for s, n, f in cands if (s, n) == top}
        return (top[0], top[1], forms.pop()) if len(forms) == 1 else None   # two different terms tie -> no change

    # ---------------------------------------------------------------- main
    def fix(self, text):
        toks = prep(text)
        protected = [0] * len(toks)
        for g, (a, b, _, _) in enumerate(self.gl.find(toks), 1):
            protected[a:b] = [g] * (b - a)
        out, changes, i = [], [], 0
        while i < len(toks):
            hit = self.code_at(toks, i)                  # codes first, even after a glossary word ("PDF 502")
            if not hit and not protected[i]:
                t = self.term_at(toks, i, protected)
                nxt = self.term_at(toks, i + 1, protected) if t and i + 1 < len(toks) else None
                if t and not (nxt and nxt[0] > t[0]):         # a better match one word later: this word is not part of it
                    hit = t[1:]
            if hit:
                used, new = hit
                old = " ".join(toks[i:i + used])
                if old != new:
                    changes.append((old, new))
                out.append(new)
                i += used
            else:
                out.append(toks[i])
                i += 1
        return " ".join(out), changes


# -------------------------------------------------------------------- files
def read_tsv(path):
    with open(path, encoding="utf-8") as f:
        return list(csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE))


def fix_file(fixer, hyp, out):
    rows = read_tsv(hyp)
    hcol = "hyp" if "hyp" in rows[0] else "text"
    log = []
    for r in rows:
        new, ch = fixer.fix(r[hcol] or "")
        if ch:
            log.append((r.get("utt_id") or r.get("id"), r[hcol], new, ch))
        r[hcol] = new
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, list(rows[0].keys()), delimiter="\t", quoting=csv.QUOTE_NONE, escapechar="\\")
        w.writeheader()
        w.writerows(rows)
    return rows, log


def judge(ref_path, log):
    """Per changed utterance: did WER go down (helped), up (hurt) or stay (neutral)?"""
    import jiwer
    refs = {(r.get("utt_id") or r.get("id")): " ".join(prep(r["text"])) for r in read_tsv(ref_path)}
    helped = hurt = same = 0
    detail = []
    for uid, before, after, ch in log:
        ref = refs.get(uid, "")
        if not ref:
            continue
        b, a = jiwer.wer(ref, " ".join(prep(before))), jiwer.wer(ref, " ".join(prep(after)))
        verdict = "helped" if a < b else "hurt" if a > b else "same"
        helped, hurt, same = helped + (a < b), hurt + (a > b), same + (a == b)
        detail.append({"id": uid, "verdict": verdict, "changes": ch, "ref": ref})
    return {"changed_utts": len(detail), "helped": helped, "hurt": hurt, "same": same}, detail


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--scope", choices=["seen", "all"], default="seen",
                    help="seen (default, D-063) or all = also the held-out glossary words (separate labelled system)")
    ap.add_argument("--hyp")
    ap.add_argument("--out")
    ap.add_argument("--ref", help="reference manifest (DEV only) -> helped / hurt counts")
    ap.add_argument("--drafts", action="store_true", help="list what would change in data/private/transcripts/drafts.jsonl")
    a = ap.parse_args()
    fx = Fixer(scope=a.scope)
    if a.drafts:
        n = 0
        for line in open(ROOT / "data/private/transcripts/drafts.jsonl", encoding="utf-8"):
            d = json.loads(line)
            _, ch = fx.fix(d["draft"])
            for old, new in ch:
                print(f"{d['id']}\t{old}  ->  {new}")
                n += 1
        print(f"\n{n} changes")
        return
    if not (a.hyp and a.out):
        sys.exit("give --hyp and --out (or --drafts)")
    if a.ref and "test" in Path(a.ref).name:
        sys.exit("--ref looks like a TEST file: the fixer is judged on dev only (P15 runs it once, logged)")
    rows, log = fix_file(fx, a.hyp, a.out)
    print(f"{len(log)} of {len(rows)} utterances changed -> {a.out}")
    for uid, before, after, ch in log[:40]:
        print(f"  {uid}: " + "; ".join(f"{o} -> {n}" for o, n in ch))
    if a.ref:
        summ, detail = judge(a.ref, log)
        print(json.dumps(summ))
        Path(a.out).with_suffix(".changes.json").write_text(
            json.dumps({"summary": summ, "detail": detail}, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
