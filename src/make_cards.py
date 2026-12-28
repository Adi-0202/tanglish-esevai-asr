"""P4: generate the situation cards, give each speaker 20 cards, and run the leak checks.

How it works (simple version):
  1. data/cards/card_spec.yaml has ~60 hand-written situation TEMPLATES (separate ones for train, dev, test)
     plus 30 hand-written test_unseen cards.
  2. Each template is filled with a topic (the service) and portal words from the glossary. The generator
     always picks the LEAST-USED allowed word, so all glossary words get enough uses in training.
     Then refit() re-picks the extra words so they FIT the topic/situation (word_fit, fit_words; D-039).
  3. Words are filtered by their glossary role: test_unseen words only on test_unseen cards, dev_unseen
     words only on dev cards. A topic's code is shown only if the code is allowed in that pool.
  4. Each card is used by 2 speakers of the same split. Core speakers (the first 48) get cards first, so
     every card and every unseen word is covered even if only 48 people record.
  5. Checks: no card in two pools, unseen words only in their pool, card pool == speaker split,
     coverage of seen words, unseen-word spread, acronym/number shares, unseen words absent from SPRING train.

Outputs (all in git; no private data):
    data/cards/cards.tsv            every card
    data/cards/assignment.csv       speaker_id, clip_no (1-20), card_id, room (all quiet; test speakers 14-20 noisy, D-050)
    data/cards/review/<pool>.md     for the owner to read and fix templates
    data/cards/speakers/SPK_xxx.md  printable card list per speaker (backup if the recorder fails)
    results/card_checks.md          check report

    .venv/bin/python src/make_cards.py
"""
import csv
import random
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
SPEC = ROOT / "data" / "cards" / "card_spec.yaml"
GLOSSARY = ROOT / "data" / "glossary" / "glossary_v1.csv"
SHEET = ROOT / "data" / "speaker_sheet.csv"
OUT = ROOT / "data" / "cards"
REPORT = ROOT / "results" / "card_checks.md"
SPRING_TRAIN = ROOT / "data" / "spring" / "manifests" / "train_pool.tsv"
SEED = 20261203

ALLOWED = {"train": {"seen"}, "dev": {"seen", "dev_unseen"}, "test_main": {"seen"},
           "test_unseen": {"seen", "test_unseen"}}
SPLIT_POOLS = {"train": ["train"], "dev": ["dev"], "test": ["test_main", "test_unseen"]}
PER_SPEAKER = {"train": {"train": (10, 10)}, "dev": {"dev": (10, 10)},          # (keyword, detail)
               "test": {"test_main": (7, 7), "test_unseen": (6, 0)}}
LABEL = {"{CODE}": "service code", "{APP_ID}": "application number", "{MOB4}": "mobile number (last 4 digits)",
         "{SERVICE_NO}": "service number", "{REF}": "reference number", "{TXN}": "transaction ID",
         "{SURVEY}": "survey number", "{YEAR}": "year"}
# intents where the person applies for / waits for a service: paid, print-only, view-only topics never go here
APPLY_INTENTS = {"apply_new", "reapply", "how_many_days", "check_status", "upload_docs", "which_docs"}
TAMIL = re.compile(r"[஀-௿]")


def is_tamil(w):
    return bool(TAMIL.search(w[-1]))


def attach(word, ending):
    """Tamil-script topic + Tamil ending is ONE word (rule R9): பட்டா + க்கு -> பட்டாக்கு."""
    if ending == "க்கு":
        if word.endswith("ம்"):
            return word[:-2] + "த்துக்கு"
        if word.endswith("்"):
            return word[:-1] + "ுக்கு"
        return word + "க்கு"
    if ending == "ல":
        return word[:-2] + "த்துல" if word.endswith("ம்") else word + "ல"
    return word + ending


def values(rng):
    return {
        "{APP_ID}": f"TN-{rng.randint(10000, 99999)}-{rng.randint(10000, 99999)}",
        "{FEE}": str(rng.choice([30, 60, 100, 120, 150, 200, 250, 500])),
        "{AMOUNT}": str(rng.choice(range(450, 5001, 50))),
        "{SMALL}": str(rng.choice([1000, 1200, 1500])),
        "{DAYS}": str(rng.choice([3, 5, 7, 10, 15, 21, 30])),
        "{MONTHS}": str(rng.choice([2, 3, 4, 5, 6])),
        "{MOB4}": f"{rng.randint(0, 9999):04d}",
        "{TOKEN}": str(rng.randint(5, 150)),
        "{SURVEY}": f"{rng.randint(10, 499)}/{rng.randint(1, 9)}{rng.choice('ABCD')}",
        "{SERVICE_NO}": "".join(str(rng.randint(0, 9)) for _ in range(10)),
        "{REF}": str(rng.randint(10_000_000, 99_999_999)),
        "{TXN}": str(rng.randint(10 ** 9, 10 ** 10 - 1)),
        "{YEAR}": str(rng.randint(1998, 2008)),
        "{KB}": str(rng.choice([50, 100, 200, 500])),
        "{SC}": str(rng.choice([10, 20, 30, 40, 60])),
        "{MEMBERS}": str(rng.randint(2, 6)),
    }


def word_regex(w):
    flags = re.IGNORECASE if w.isascii() else 0
    return re.compile(r"(?<![\w\-])" + re.escape(w) + r"(?![\w\-])", flags)


def load_glossary():
    rows = list(csv.DictReader(open(GLOSSARY, encoding="utf-8")))
    return {r["word"]: r for r in rows}


def make(spec, gloss, rng):
    role = lambda w: gloss[w]["role"] if w in gloss else "seen"  # noqa: E731
    topics = []
    for t in spec["topics"]:
        d = t["domain"] if isinstance(t["domain"], list) else [t["domain"]]
        topics.append(dict(word=t["word"], domains=set(d), code=t.get("code"), tags=set(t.get("tags", []))))
    groups = spec["word_groups"]
    cards = []
    for pool in ("train", "dev", "test_main"):
        allowed = ALLOWED[pool]
        use = Counter()
        if pool == "dev":       # make sure every dev_unseen word appears on several dev cards
            for w, r in gloss.items():
                if r["role"] == "dev_unseen":
                    use[w] -= 8
        tps = [t for t in spec["templates"] if t["pool"] == pool]
        for typ in ("keyword", "detail"):
            tt = [t for t in tps if t["type"] == typ]
            n_total = spec["pool_sizes"][pool] // 2
            per = [n_total // len(tt) + (i < n_total % len(tt)) for i in range(len(tt))]
            for t, n in zip(tt, per):
                needs_code = "{CODE}" in t.get("situation", "") + " ".join(t.get("must", []))
                cand = [tp for tp in topics if role(tp["word"]) in allowed
                        and (tp["word"] in t["topics"] if "topics" in t else tp["domains"] & set(t["domains"]))
                        and ("need_tag" not in t or t["need_tag"] in tp["tags"])
                        and not ("noapply" in tp["tags"] and t["intent"] in APPLY_INTENTS and "topics" not in t)
                        and not (tp["domains"] & set(t.get("no_domain", [])))
                        and (not needs_code or (tp["code"] and role(tp["code"]) in allowed))]
                assert cand, f"{t['id']}: no topic fits"
                seen_texts, k, tries = set(), 0, 0
                while k < n:
                    def score(w):
                        return (use[w], rng.random())
                    def tkey(c):     # rarest of topic word and its code (if the card may show the code)
                        code_ok = c["code"] and role(c["code"]) in allowed and (needs_code or t.get("with_code"))
                        return (min(use[c["word"]], use[c["code"]] if code_ok else 99), rng.random())
                    tp = min(cand, key=tkey)
                    words = [tp["word"]]
                    if t.get("with_code") and tp["code"] and role(tp["code"]) in allowed:
                        words.append(tp["code"])
                    for g in t["words"]:
                        opts = [w for w in groups[g] if role(w) in allowed and w not in words]
                        words.append(min(opts, key=score))
                    v = values(rng)
                    if needs_code:
                        v["{CODE}"] = tp["code"]
                    sit = t["situation"]
                    if is_tamil(tp["word"]):
                        for e in ("க்கு", "ல"):
                            sit = sit.replace("{T} " + e + " ", attach(tp["word"], e) + " ")
                    sit = sit.replace("{T}", tp["word"])
                    must = []
                    for m in t.get("must", []):
                        key = m if m in LABEL else None
                        for a, b in v.items():
                            m = m.replace(a, b)
                        must.append(f"{LABEL[key]} {m}" if key else m)
                    for a, b in v.items():
                        sit = sit.replace(a, b)
                    sig = (tp["word"], tuple(sorted(words)))
                    tries += 1
                    if sig in seen_texts and tries < 200:   # same topic + words again: nudge and retry
                        for w in words:
                            use[w] += rng.random()
                        continue
                    seen_texts.add(sig)
                    for w in set(words) | ({tp["code"]} if needs_code else set()):
                        use[w] += 1
                    k += 1
                    cards.append(dict(card_id=f"{t['id']}-{k:02d}", pool=pool, template=t["id"], type=typ,
                                      intent=t["intent"], topic=tp["word"], words=" | ".join(words),
                                      must_say=" | ".join(must), situation=sit))
    for c in spec["test_unseen_cards"]:
        v = values(rng)
        must = []
        for m in c.get("must", []):
            key = m if m in LABEL else None
            for a, b in v.items():
                m = m.replace(a, b)
            must.append(f"{LABEL[key]} {m}" if key else (f"service code {m}" if re.match(r"[A-Z]{3}-\d{3}$", m) else m))
        cards.append(dict(card_id=c["id"], pool="test_unseen", template=c["id"], type="detail" if must else "keyword",
                          intent="unseen", topic=c["words"][0], words=" | ".join(c["words"]),
                          must_say=" | ".join(must), situation=c["situation"]))
    return cards


def refit(cards, spec, gloss, rng):
    """Re-pick each card's extra words so they fit the topic and situation (D-039).

    make() is left exactly as it was, so card IDs, topics, numbers and the speaker assignment stay the same;
    only the extra "Words to use" change. Rules: `word_fit` (a word only on matching topics) and a template's
    optional `fit_words` (narrower lists for its situation). Least-used allowed word first, as in make().
    """
    role = lambda w: gloss[w]["role"] if w in gloss else "seen"  # noqa: E731
    groups, fit = spec["word_groups"], spec.get("word_fit", {})
    topics = {}
    for t in spec["topics"]:
        d = t["domain"] if isinstance(t["domain"], list) else [t["domain"]]
        topics[t["word"]] = dict(domains=set(d), tags=set(t.get("tags", [])))
    tmpl = {t["id"]: t for t in spec["templates"]}

    def fits(w, topic):
        r = fit.get(w)
        if not r:
            return True
        tp = topics[topic]
        return bool(set(r.get("domains", [])) & tp["domains"] or set(r.get("tags", [])) & tp["tags"]
                    or topic in r.get("topics", []))

    use = defaultdict(Counter)
    for w, r in gloss.items():
        if r["role"] == "dev_unseen":
            use["dev"][w] -= 8
    changed = 0
    for c in cards:
        if c["pool"] == "test_unseen":
            continue
        t = tmpl[c["template"]]
        old = [w.strip() for w in c["words"].split("|")]
        n_extra = len(t["words"])
        words = old[:len(old) - n_extra]          # topic (+ its code) stay
        for g in t.get("fit_words", t["words"]):
            pool_words = g if isinstance(g, list) else groups[g]
            opts = [w for w in pool_words if role(w) in ALLOWED[c["pool"]] and w not in words and fits(w, c["topic"])]
            assert opts, f"{c['card_id']}: no word fits from {g}"
            w = min(opts, key=lambda x: (use[c["pool"]][x], rng.random()))
            use[c["pool"]][w] += 1
            words.append(w)
        changed += words != old
        c["words"] = " | ".join(words)
    return changed


def assign(cards, speakers, rng):
    by_pool = defaultdict(list)
    for c in cards:
        by_pool[c["pool"]].append(c)
    uses = Counter()
    word_spk = defaultdict(set)
    rows = []
    for split in ("train", "dev", "test"):
        spk = sorted([s for s in speakers if s["split"] == split],
                     key=lambda s: (s["tier"] != "core", int(s["record_order"])))
        got = {s["speaker_id"]: [] for s in spk}
        for tier in ("core", "stretch"):
            group = [s for s in spk if s["tier"] == tier]
            for pool, (nk, nd) in PER_SPEAKER[split].items():
                pc = by_pool[pool]
                unseen_words = lambda c: [w.strip() for w in c["words"].split("|")]  # noqa: E731
                for typ, need in (("keyword", nk), ("detail", nd)):
                    for _ in range(need):
                        for s in group:
                            sid = s["speaker_id"]
                            mine = {c["card_id"] for c in got[sid]}
                            tmpl = Counter(c["template"] for c in got[sid])
                            opts = [c for c in pc if (c["type"] == typ or pool == "test_unseen")
                                    and c["card_id"] not in mine and uses[c["card_id"]] < 2]
                            assert opts, f"ran out of {pool} {typ} cards for {sid}"

                            def key(c):
                                spread = (min(len(word_spk[w]) for w in unseen_words(c))
                                          if pool == "test_unseen" else 0)
                                return (uses[c["card_id"]], spread, tmpl[c["template"]], rng.random())
                            c = min(opts, key=key)
                            uses[c["card_id"]] += 1
                            got[sid].append(c)
                            for w in unseen_words(c):
                                word_spk[w].add(sid)
        for s in spk:
            sid = s["speaker_id"]
            order = got[sid][:]
            rng.shuffle(order)
            for i, c in enumerate(order, 1):
                rows.append(dict(speaker_id=sid, split=split, tier=s["tier"], clip_no=i, card_id=c["card_id"],
                                 pool=c["pool"], room="noisy" if split == "test" and i > 13 else "quiet"))
    return rows


def card_text(c, spec):
    lines = [f"**Card {c['card_id']}**", f"- **Words to use:** {c['words'].replace(' | ', ', ')}"]
    if c["must_say"]:
        lines.append(f"- **Must say:** {c['must_say'].replace(' | ', ', ')}")
    lines += [f"- **Situation:** {c['situation']}", f"- *{spec['instruction'][c['type']]}*"]
    return "\n".join(lines)


def check(cards, rows, speakers, gloss):
    out, ok = [], True

    def line(s):
        out.append(s)

    def fail(s):
        nonlocal ok
        ok = False
        line(f"- **FAIL** {s}")

    full = {c["card_id"]: " ".join([c["words"], c["must_say"], c["situation"]]) for c in cards}
    pool_of = {c["card_id"]: c["pool"] for c in cards}
    line("# P4 card checks\n")
    line(f"Generated by `src/make_cards.py` (seed {SEED}).\n")
    line("| Pool | Cards | Templates |\n|---|---|---|")
    for p in ("train", "dev", "test_main", "test_unseen"):
        cs = [c for c in cards if c["pool"] == p]
        line(f"| {p} | {len(cs)} | {len({c['template'] for c in cs})} |")
    line("\n## Leak checks")
    tp = defaultdict(set)
    for c in cards:
        tp[c["template"]].add(c["pool"])
    if any(len(v) > 1 for v in tp.values()):
        fail("a template is used in two pools")
    texts = defaultdict(set)
    for c in cards:
        texts[c["situation"]].add(c["pool"])
    if any(len(v) > 1 for v in texts.values()):
        fail("identical situation text in two pools")
    for w, r in gloss.items():
        if r["role"] == "seen":
            continue
        home = "test_unseen" if r["role"] == "test_unseen" else "dev"
        rx = word_regex(w)
        bad = sorted({pool_of[cid] for cid, t in full.items() if rx.search(t)} - {home})
        if bad:
            fail(f"unseen word `{w}` ({r['role']}) appears in pool(s) {bad}")
    spl = {s["speaker_id"]: s["split"] for s in speakers}
    for r in rows:
        if r["pool"] not in SPLIT_POOLS[spl[r["speaker_id"]]]:
            fail(f"{r['speaker_id']} ({spl[r['speaker_id']]}) got {r['pool']} card {r['card_id']}")
    spk_cards = defaultdict(list)
    for r in rows:
        spk_cards[r["speaker_id"]].append(r["card_id"])
    for sid, cs in spk_cards.items():
        if len(cs) != 20 or len(set(cs)) != 20:
            fail(f"{sid} has {len(cs)} cards ({len(set(cs))} distinct)")
    if SPRING_TRAIN.exists():
        txt = SPRING_TRAIN.read_text(encoding="utf-8")
        for w, r in gloss.items():
            if r["role"] != "seen" and word_regex(w).search(txt):
                fail(f"unseen word `{w}` occurs in SPRING train_pool text")
        line("- SPRING train_pool checked: no unseen word in its transcripts" if ok else "")
    if ok:
        line("- PASS: templates disjoint by pool; no shared situation text; every unseen word only in its own pool;"
             " every speaker has 20 distinct cards from their own split")

    line("\n## Coverage of seen glossary words in TRAIN clips (card uses x speakers)")
    for label, tiers in (("core 48", {"core"}), ("all 60", {"core", "stretch"})):
        cnt = Counter()
        for r in rows:
            if r["split"] == "train" and r["tier"] in tiers:
                for w, g in gloss.items():
                    if g["role"] == "seen" and word_regex(w).search(full[r["card_id"]]):
                        cnt[w] += 1
        seen = [w for w, g in gloss.items() if g["role"] == "seen"]
        low = sorted([w for w in seen if cnt[w] < 5], key=lambda w: cnt[w])
        line(f"- {label}: {sum(cnt[w] >= 5 for w in seen)}/{len(seen)} seen words used >= 5 times; "
             f"median {sorted(cnt[w] for w in seen)[len(seen) // 2]}")
        if low:
            line(f"  - below 5: " + ", ".join(f"`{w}` ({cnt[w]})" for w in low))

    line("\n## Unseen words: uses and distinct speakers")
    line("| Word | Role | Uses core | Speakers core | Uses all | Speakers all |\n|---|---|---|---|---|---|")
    for w, g in gloss.items():
        if g["role"] == "seen":
            continue
        rx = word_regex(w)
        res = []
        for tiers in ({"core"}, {"core", "stretch"}):
            rs = [r for r in rows if r["tier"] in tiers and rx.search(full[r["card_id"]])]
            res += [len(rs), len({r["speaker_id"] for r in rs})]
        line(f"| {w} | {g['role']} | {res[0]} | {res[1]} | {res[2]} | {res[3]} |")
        if g["role"] == "test_unseen" and res[1] < 5:
            fail(f"`{w}` reaches only {res[1]} core test speakers (need >= 5, D-028)")

    line("\n## Speech-pattern targets (share of clips, all 60)")
    acr = [w for w, g in gloss.items() if g["type"] in ("acronym", "code")]
    acr_rx = [word_regex(w) for w in acr]
    n = len(rows)
    a = sum(any(x.search(full[r["card_id"]]) for x in acr_rx) for r in rows)
    d = sum(bool(re.search(r"\d", full[r["card_id"]])) for r in rows)
    line(f"- acronym or code on card: {100 * a / n:.0f} % (target >= 25 %)")
    line(f"- number / code / fee on card: {100 * d / n:.0f} % (target >= 20 %)")
    line("- English word + Tamil ending: measured after transcription (P6); templates are written to trigger"
         " ல / க்கு / ஐ / ஓட / ஏ endings")
    line("\n**RESULT: " + ("ALL CHECKS PASS" if ok else "SOME CHECKS FAILED") + "**")
    return ok, "\n".join(out)


def write_template_review(cards):
    """One entry per template with 2 example cards: what the owner reviews (not all 600 cards)."""
    by = defaultdict(list)
    for c in cards:
        by[c["template"]].append(c)
    names = {"TR": "TRAIN", "DV": "DEV", "TS": "TEST MAIN", "TU": "TEST UNSEEN (hand-written)"}
    out = [f"# Card review: one entry per template ({len(by)} items)", "",
           "Wording does not matter (speakers say it their own way). Check only: can all the words fit? is the "
           "situation possible? anything clearly wrong? Write the ID + note and send it to Claude.", ""]
    cur = None
    for t in sorted(by, key=lambda x: (list(names).index(x[:2]), x)):
        if t[:2] != cur:
            cur = t[:2]
            out += ["", f"## {names[cur]}", ""]
        cs = by[t]
        out.append(f"### {t}  ({len(cs)} cards, {cs[0]['type']}, {cs[0]['intent']})  ☐ OK ☐ fix")
        out.append(f"topics: {', '.join(sorted({c['topic'] for c in cs}))}")
        for c in cs[:2]:
            m = f" · must say: {c['must_say'].replace(' | ', ', ')}" if c["must_say"] else ""
            out.append(f"- {c['situation']}  \n  *words:* {c['words'].replace(' | ', ', ')}{m}")
        out.append("")
    (OUT / "review" / "TEMPLATES_REVIEW.md").write_text("\n".join(out), encoding="utf-8")


def main():
    spec = yaml.safe_load(open(SPEC, encoding="utf-8"))
    gloss = load_glossary()
    speakers = list(csv.DictReader(open(SHEET, encoding="utf-8")))
    rng = random.Random(SEED)
    cards = make(spec, gloss, rng)
    rows = assign(cards, speakers, rng)
    n_changed = refit(cards, spec, gloss, random.Random(SEED + 1))   # after assign: draw + assignment unchanged
    print(f"refit: extra words changed on {n_changed} of {len(cards)} cards")

    cols = ["card_id", "pool", "template", "type", "intent", "topic", "words", "must_say", "situation"]
    with open(OUT / "cards.tsv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols, delimiter="\t")
        w.writeheader()
        w.writerows(cards)
    with open(OUT / "assignment.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["speaker_id", "split", "tier", "clip_no", "card_id", "pool", "room"])
        w.writeheader()
        w.writerows(rows)
    (OUT / "review").mkdir(exist_ok=True)
    for p in ("train", "dev", "test_main", "test_unseen"):
        cs = [c for c in cards if c["pool"] == p]
        body = [f"# {p} cards ({len(cs)})\n", "Review: is the Tamil natural? Would a student say this? "
                "Fix the TEMPLATE in `card_spec.yaml` (not single cards), then re-run `src/make_cards.py`.\n"]
        body += [card_text(c, spec) + "\n" for c in cs]
        (OUT / "review" / f"{p}.md").write_text("\n".join(body), encoding="utf-8")
    (OUT / "speakers").mkdir(exist_ok=True)
    byid = {c["card_id"]: c for c in cards}
    for s in speakers:
        rs = [r for r in rows if r["speaker_id"] == s["speaker_id"]]
        body = [f"# {s['speaker_id']} ({s['split']}, collector: {s['collector']})\n",
                "Practice (not saved as data):\n"] + [f"- {p}" for p in spec["practice"]] + [""]
        for r in rs:
            body.append(f"## Clip {r['clip_no']:02d} ({r['room']} room)\n" + card_text(byid[r["card_id"]], spec) + "\n")
        (OUT / "speakers" / f"{s['speaker_id']}.md").write_text("\n".join(body), encoding="utf-8")
    write_template_review(cards)
    ok, rep = check(cards, rows, speakers, gloss)
    REPORT.write_text(rep + "\n", encoding="utf-8")
    print(rep)
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
