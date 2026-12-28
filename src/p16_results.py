"""P16 / analysis plan B4-B6 + Part C: turn saved per-clip score files into the paper's result tables.

Reads results/scores/<set>__<system>.utts.tsv (written by src/score.py). No model is run here.

  table     main table (WER, CER, civic seen/unseen, codes/numbers, acronyms, false insertions, loops) + task view
            .venv/bin/python src/p16_results.py table --set esevai_dev --systems A_whisper_small B C-small_seed0
  compare   paired speaker bootstrap range (10,000 draws) + exact sign-flip p + Holm over the tests in THIS call (D-061)
            confirmatory family (one call, WER only; 'C-small_seed*' = mean of all seeds):
            .venv/bin/python src/p16_results.py compare --set esevai_test --pairs 'B:C-small_seed*' A_whisper_small:B 'D_seed0:C-small_seed*' --metrics wer
            anything else is exploratory, e.g. --metrics wer_fair civic_core
  breakdown WER (and civic error) by speaker, gender, device, room, clip length, English share, numbers, example copying
            .venv/bin/python src/p16_results.py breakdown --set esevai_dev --systems B C-small_seed0 [--info data/private/p16/clip_info.tsv]
  fixed     what Stage 2 changed, word by word: right in C but wrong in B ("fixed") and the reverse ("broken"), by word type
            .venv/bin/python src/p16_results.py fixed --set esevai_dev --before B --after C-small_seed0
  noise     same quiet test clips clean vs + noise at 20 / 10 / 5 dB (paired), and the real-noise clips
            .venv/bin/python src/p16_results.py noise --system C-small_seed0 [--sets esevai_test_quiet ...]
Each command prints a markdown table and writes it to results/p16/<command>__<set or system>.md (+ .json).
Test sets: only after the P15 run (logged in logs/test_access_log.md); nothing here decides settings.
"""
import argparse
import collections
import csv
import json
import sys
from pathlib import Path

from asr_metrics import Glossary, align_words, is_acronym
from bootstrap import holm, min_p, paired_bootstrap, sign_flip_p
from tanglish_tags import ending_flags, tag

csv.field_size_limit(sys.maxsize)
ROOT = Path(__file__).resolve().parents[1]
SCORES = ROOT / "results/scores"
OUT = ROOT / "results/p16"
INFO = ROOT / "data/private/p16/clip_info.tsv"
I = int

# metric: (errors in one clip, size of one clip)
METRICS = {
    "wer": (lambda r: I(r["word_err"]), lambda r: I(r["n_words"])),
    "cer": (lambda r: I(r["char_err"]), lambda r: I(r["n_chars"])),
    "wer_relaxed": (lambda r: I(r["r_word_err"]), lambda r: I(r["r_n_words"])),
    "civic": (lambda r: I(r["civic_all_err"]), lambda r: I(r["civic_all_n"])),
    # D-061: headline civic number (codes, acronyms, certificates, schemes, Tamil civic words; not portal words)
    "civic_core": (lambda r: I(r.get("civic_core_err") or 0), lambda r: I(r.get("civic_core_n") or 0)),
    "civic_core_fair": (lambda r: I(r.get("civic_core_fair_err") or 0), lambda r: I(r.get("civic_core_n") or 0)),
    # D-061: format-fair view (digits, code separators and case ignored on both sides)
    "wer_fair": (lambda r: I(r.get("f_word_err") or 0), lambda r: I(r.get("f_n_words") or 0)),
    "number_fair": (lambda r: I(r.get("f_n_num") or 0) - I(r.get("f_num_hit") or 0), lambda r: I(r.get("f_n_num") or 0)),
    "civic_seen": (lambda r: I(r["civic_seen_err"]), lambda r: I(r["civic_seen_n"])),
    "civic_unseen": (lambda r: I(r["civic_dev_unseen_err"]) + I(r["civic_test_unseen_err"]),
                     lambda r: I(r["civic_dev_unseen_n"]) + I(r["civic_test_unseen_n"])),
    "number": (lambda r: I(r["n_num"]) - I(r["num_hit"]), lambda r: I(r["n_num"])),
    "acronym": (lambda r: I(r["n_acr"]) - I(r["acr_hit"]), lambda r: I(r["n_acr"])),
    "english": (lambda r: I(r["n_en"]) - I(r["en_hit"]), lambda r: I(r["n_en"])),
    "switch": (lambda r: I(r["switch_err"]), lambda r: I(r["n_switch_words"])),
    "ending": (lambda r: I(r["ending_err"]), lambda r: I(r["n_endings"])),
}


def load(set_, system):
    p = SCORES / f"{set_}__{system}.utts.tsv"
    if not p.exists():
        sys.exit(f"missing {p}: score that system first (src/score.py)")
    with open(p, encoding="utf-8") as f:
        return list(csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE))


def load_runs(set_, system):
    """One system, or several seeds: 'C-small_seed*' -> every matching score file (D-061: mean of the seeds)."""
    if "*" not in system:
        return [load(set_, system)]
    import re
    pat = re.compile(re.escape(f"{set_}__{system}").replace(r"\*", r"\d+") + r"\.utts\.tsv$")
    paths = sorted(p for p in SCORES.glob(f"{set_}__{system}.utts.tsv") if pat.fullmatch(p.name))   # seed0, not seed0_x
    if not paths:
        sys.exit(f"no score files match {set_}__{system}.utts.tsv")
    runs = []
    for p in paths:
        with open(p, encoding="utf-8") as f:
            runs.append(list(csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE)))
    if any(sorted(r["id"] for r in x) != sorted(r["id"] for r in runs[0]) for x in runs):
        sys.exit(f"the seeds of {system} were not scored on the same clips")
    print(f"{system}: mean of {len(runs)} seed(s): " + ", ".join(p.name.split("__")[1][:-9] for p in paths))
    return runs


def mean_units(runs, metric):
    """speaker -> [mean errors over the runs, size]"""
    us = [per_unit(r, metric) for r in runs]
    if any(u.keys() != us[0].keys() or any(u[k][1] != us[0][k][1] for k in u) for u in us):
        sys.exit("the seeds were scored on different reference text (word counts differ); re-score them together")
    return {k: [sum(u[k][0] for u in us) / len(us), us[0][k][1]] for k in us[0]}


def rate(rows, metric):
    e, n = METRICS[metric]
    tot = sum(n(r) for r in rows)
    return round(100 * sum(e(r) for r in rows) / tot, 2) if tot else None


def write(name, lines, data):
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{name}.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    (OUT / f"{name}.json").write_text(json.dumps(data, indent=1, ensure_ascii=False), encoding="utf-8")
    print("\n".join(lines))
    print(f"\n-> {OUT / name}.md")


def fmt(x):
    return "–" if x is None else f"{x:.2f}" if isinstance(x, float) else str(x)


# ------------------------------------------------------------------ table
def task_view(rows):
    """Clips where every number/code is right, every civic word is right, and both (what an operator needs)."""
    with_num = [r for r in rows if I(r["n_num"])]
    with_civ = [r for r in rows if I(r["civic_all_n"])]
    both = [r for r in rows if I(r["n_num"]) or I(r["civic_all_n"])]
    ok_num = lambda r: I(r["num_hit"]) == I(r["n_num"])
    ok_civ = lambda r: I(r["civic_all_err"]) == 0
    p = lambda a, b: round(100 * a / b, 1) if b else None
    return {"all_numbers_right_%": p(sum(map(ok_num, with_num)), len(with_num)),
            "all_civic_right_%": p(sum(map(ok_civ, with_civ)), len(with_civ)),
            "all_numbers_and_civic_right_%": p(sum(ok_num(r) and ok_civ(r) for r in both), len(both))}


def cmd_table(a):
    cols = ["WER", "WER fair", "CER", "civic core err", "civic core err fair", "civic err", "civic seen err", "civic unseen err", "number/code err", "number/code err fair", "acronym err",
            "English word err", "switch-point err", "ending err", "false ins /100", "loop %", "all codes right %", "all civic right %", "codes + civic right %"]
    L = [f"## Main table: {a.set}", "", "| System | Clips | " + " | ".join(cols) + " |", "|---|---|" + "---|" * len(cols)]
    data = {}
    for s in a.systems:
        rows = load(a.set, s)
        tv = task_view(rows)
        d = {"clips": len(rows), "WER": rate(rows, "wer"), "WER_fair": rate(rows, "wer_fair"), "CER": rate(rows, "cer"),
             "civic_core": rate(rows, "civic_core"), "civic_core_fair": rate(rows, "civic_core_fair"), "civic": rate(rows, "civic"),
             "civic_seen": rate(rows, "civic_seen"), "civic_unseen": rate(rows, "civic_unseen"),
             "number": rate(rows, "number"), "number_fair": rate(rows, "number_fair"), "acronym": rate(rows, "acronym"),
             "english": rate(rows, "english"), "switch": rate(rows, "switch"), "ending": rate(rows, "ending"),
             "false_ins_per_100": round(100 * sum(I(r["false_ins"]) for r in rows) / len(rows), 2),
             "loop_%": round(100 * sum(I(r["loop"]) for r in rows) / len(rows), 2), **tv}
        data[s] = d
        L.append(f"| {s} | {d['clips']} | " + " | ".join(fmt(d[k]) for k in
                 ["WER", "WER_fair", "CER", "civic_core", "civic_core_fair", "civic", "civic_seen", "civic_unseen", "number", "number_fair", "acronym", "english", "switch", "ending", "false_ins_per_100", "loop_%",
                  "all_numbers_right_%", "all_civic_right_%", "all_numbers_and_civic_right_%"]) + " |")
    L += ["", "Errors are % (lower is better); the last three columns are % of clips that contain such words (higher is better).",
          "'fair' = digits, code separators and upper/lower case ignored on both sides (D-061): the gain left once writing "
          "style is set aside. WER fair has its own word count (a joined code is one word): compare it only with WER fair. "
          "'civic core' = codes, acronyms, certificates, schemes, Tamil civic words (the headline)."]
    write(f"table__{a.set}", L, data)


# ------------------------------------------------------------------ compare
def per_unit(rows, metric):
    e, n = METRICS[metric]
    d = collections.defaultdict(lambda: [0, 0])
    for r in rows:
        d[r["unit"]][0] += e(r)
        d[r["unit"]][1] += n(r)
    return d


def cmd_compare(a):
    tests = []
    for pair in a.pairs:
        x, y = pair.split(":")
        rx, ry = load_runs(a.set, x), load_runs(a.set, y)
        if sorted(r["id"] for r in rx[0]) != sorted(r["id"] for r in ry[0]):
            sys.exit(f"{x} and {y} were not scored on the same clips")
        for m in a.metrics:
            ux, uy = mean_units(rx, m), mean_units(ry, m)
            keys = sorted(k for k in ux if ux[k][1])
            if not keys:
                continue
            ex, ey = [ux[k][0] for k in keys], [uy[k][0] for k in keys]
            res = paired_bootstrap(ex, ey, [ux[k][1] for k in keys], draws=a.draws)
            res["p_boot"], res["p"] = res["p"], sign_flip_p(ex, ey)
            res["units_differ"] = sum(abs(p - q) > 1e-9 for p, q in zip(ex, ey))
            tests.append({"a": x, "b": y, "metric": m, **{k: (round(float(v), 4) if k not in ("units", "units_differ") else v)
                                                          for k, v in res.items()}})
    for t, adj in zip(tests, holm([t["p"] for t in tests])):
        t["p_holm"] = round(adj, 4)
        t["real"] = bool(t["lo"] > 0 or t["hi"] < 0) and adj < 0.05
    m = len(tests)
    L = [f"## Comparisons: {a.set} (speaker bootstrap range, {a.draws} draws; exact sign-flip p; Holm over these {m} tests)", "",
         "| A | B | Metric | A % | B % | B - A [95 % range] | p (exact) | p (Holm) | Speakers | Real? |", "|---|---|---|---|---|---|---|---|---|---|"]
    for t in tests:
        L.append(f"| {t['a']} | {t['b']} | {t['metric']} | {t['A']:.2f} | {t['B']:.2f} | {t['diff']:+.2f} [{t['lo']:+.2f}, {t['hi']:+.2f}] | "
                 f"{t['p']:.4f} | {t['p_holm']:.4f} | {t['units']} | {'yes' if t['real'] else 'no'} |")
    L += ["", "Negative B - A = B makes fewer errors. 'Real' = the 95 % range excludes 0 and the Holm-adjusted exact p < 0.05.",
          "Only the planned family in docs/analysis_plan.md Part C (one call, WER) is confirmatory; any other call is exploratory."]
    for t in tests:      # speakers with no difference cannot help: the smallest p depends on the others only
        if min_p(t["units_differ"]) * m > 0.05:
            L.append(f"WARNING ({t['a']} vs {t['b']}, {t['metric']}): only {t['units_differ']} speakers differ, so the smallest "
                     f"exact p is {min_p(t['units_differ']):.4f}; over {m} tests Holm cannot reach 0.05.")
    write(f"compare__{a.set}", L, tests)


# ------------------------------------------------------------------ breakdown
def bins():
    def length(r):
        d = float(r["dur"])
        return "< 8 s" if d < 8 else "8-15 s" if d < 15 else "15 s +"

    def en(r):
        x = float(r["en_share"] or 0)
        return "< 25 % English" if x < .25 else "25-50 % English" if x < .5 else ">= 50 % English"

    def copy(r):
        if r["copy_overlap"] == "":
            return "n/a"
        return "copied < 20 %" if float(r["copy_overlap"]) < .2 else "copied 20-50 %" if float(r["copy_overlap"]) < .5 else "copied >= 50 %"
    return {"gender": lambda r: r["gender"], "device": lambda r: r["device"], "room": lambda r: r["room"],
            "clip length": length, "English share": en,
            "has number/code": lambda r: "yes" if int(r["n_num"]) or int(r["n_code"]) else "no",
            "example copying (D-042)": copy, "collector": lambda r: r["collector"] or "?"}


def cmd_breakdown(a):
    info = {}
    if Path(a.info).exists():
        with open(a.info, encoding="utf-8") as f:
            info = {r["utt_id"]: r for r in csv.DictReader(f, delimiter="\t")}
    else:
        print(f"note: no {a.info} (run src/p16_dataset.py): only the per-speaker breakdown")
    rows = {s: {r["id"]: r for r in load(a.set, s)} for s in a.systems}
    data, L = {}, [f"## Breakdowns: {a.set}", "", "WER % (civic-word error % in brackets); clips and speakers per group.", ""]
    groupers = {"speaker": None, **(bins() if info else {})}
    for gname, fn in groupers.items():
        groups = collections.defaultdict(list)
        for uid in rows[a.systems[0]]:
            if gname == "speaker":
                key = rows[a.systems[0]][uid]["unit"]
            elif uid in info:
                key = fn(info[uid])
            else:
                continue
            groups[key].append(uid)
        if not groups:
            continue
        L += [f"### By {gname}", "", "| Group | Clips | Speakers | " + " | ".join(a.systems) + " |", "|---|---|---|" + "---|" * len(a.systems)]
        data[gname] = {}
        for key in sorted(groups):
            ids = groups[key]
            spk = len({rows[a.systems[0]][u]["unit"] for u in ids})
            cells, d = [], {}
            for s in a.systems:
                rs = [rows[s][u] for u in ids if u in rows[s]]
                w, c = rate(rs, "wer"), rate(rs, "civic")
                d[s] = {"wer": w, "civic": c}
                cells.append(f"{fmt(w)} ({fmt(c)})")
            data[gname][key] = {"clips": len(ids), "speakers": spk, **d}
            L.append(f"| {key} | {len(ids)} | {spk} | " + " | ".join(cells) + " |")
        L.append("")
    L.append("Groups with few speakers are descriptive only (no significance claims).")
    write(f"breakdown__{a.set}", L, data)


# ------------------------------------------------------------------ fixed / broken
def word_types(ref, gl):
    """One set of types per reference word: ta / en / acronym / number / civic / ending."""
    types = [{tag(t)} for t in ref]
    for i, t in enumerate(ref):
        if is_acronym(t):
            types[i].add("acronym")
    for s, e, _, role in gl.find(ref):
        for i in range(s, e):
            types[i] |= {"civic", f"civic_{role}"}
    for i, f in enumerate(ending_flags(ref)):
        if f:
            types[i].add("ending")
    return types


def cmd_fixed(a):
    gl = Glossary()
    rb = {r["id"]: r for r in load(a.set, a.before)}
    ra = {r["id"]: r for r in load(a.set, a.after)}
    if set(rb) != set(ra):
        sys.exit("the two systems were not scored on the same clips")
    count = collections.defaultdict(collections.Counter)
    fixed_w, broken_w = collections.Counter(), collections.Counter()
    for uid, b in rb.items():
        ref = b["ref_norm"].split()
        if not ref:
            continue
        hb = align_words(ref, b["hyp_norm"].split())[3]
        ha = align_words(ref, ra[uid]["hyp_norm"].split())[3]
        for i, ty in enumerate(word_types(ref, gl)):
            for t in ty | {"all"}:
                c = count[t]
                c["n"] += 1
                c["right_before"] += hb[i]
                c["right_after"] += ha[i]
                c["fixed"] += (not hb[i]) and ha[i]
                c["broken"] += hb[i] and not ha[i]
            if not hb[i] and ha[i]:
                fixed_w[ref[i]] += 1
            if hb[i] and not ha[i]:
                broken_w[ref[i]] += 1
    order = ["all", "ta", "en", "acronym", "num", "civic", "civic_seen", "civic_dev_unseen", "civic_test_unseen", "ending"]
    L = [f"## What changed from {a.before} to {a.after}: {a.set} (reference words)", "",
         f"| Word type | Words | Right in {a.before} % | Right in {a.after} % | Fixed | Broken | Net |", "|---|---|---|---|---|---|---|"]
    for t in order:
        c = count.get(t)
        if not c:
            continue
        L.append(f"| {t} | {c['n']} | {100 * c['right_before'] / c['n']:.1f} | {100 * c['right_after'] / c['n']:.1f} | "
                 f"{c['fixed']} | {c['broken']} | {c['fixed'] - c['broken']:+d} |")
    L += ["", "Fixed = wrong before, right after; broken = the reverse. 'num' = numbers and codes.", "",
          "Most often fixed: " + ", ".join(f"{w} {n}" for w, n in fixed_w.most_common(15)), "",
          "Most often broken: " + ", ".join(f"{w} {n}" for w, n in broken_w.most_common(15))]
    write(f"fixed__{a.set}__{a.before}__{a.after}", L,
          {"types": {k: dict(v) for k, v in count.items()}, "fixed_words": fixed_w.most_common(50),
           "broken_words": broken_w.most_common(50)})


# ------------------------------------------------------------------ noise
def cmd_noise(a):
    clean_set, noisy = a.sets[0], a.sets[1:]
    clean = load(clean_set, a.system)
    L = [f"## Noise: {a.system} (speaker bootstrap range vs {clean_set}, {a.draws} draws; exact sign-flip p, Holm)", "",
         "| Condition | Clips | WER | CER | civic err | number/code err | WER change vs clean [95 % range] | p (Holm) |",
         "|---|---|---|---|---|---|---|---|"]
    res, tests = [], []
    for s in noisy:
        rows = load(s, a.system)
        paired = sorted(r["id"] for r in rows) == sorted(r["id"] for r in clean)
        t = None
        if paired:
            uc, un = per_unit(clean, "wer"), per_unit(rows, "wer")
            keys = sorted(uc)
            ec, en_ = [uc[k][0] for k in keys], [un[k][0] for k in keys]
            t = paired_bootstrap(ec, en_, [uc[k][1] for k in keys], draws=a.draws)
            t["p_boot"], t["p"] = t["p"], sign_flip_p(ec, en_)
            tests.append(t)
        res.append((s, rows, t))
    adj = iter(holm([t["p"] for t in tests]))
    out = {}
    L.append(f"| {clean_set} (clean) | {len(clean)} | {fmt(rate(clean, 'wer'))} | {fmt(rate(clean, 'cer'))} | "
             f"{fmt(rate(clean, 'civic'))} | {fmt(rate(clean, 'number'))} | – | – |")
    for s, rows, t in res:
        p = next(adj) if t else None
        ch = f"{t['diff']:+.2f} [{t['lo']:+.2f}, {t['hi']:+.2f}]" if t else "not the same clips: no paired test"
        L.append(f"| {s} | {len(rows)} | {fmt(rate(rows, 'wer'))} | {fmt(rate(rows, 'cer'))} | {fmt(rate(rows, 'civic'))} | "
                 f"{fmt(rate(rows, 'number'))} | {ch} | {fmt(round(p, 4)) if p is not None else '–'} |")
        out[s] = {"wer": rate(rows, "wer"), "paired": bool(t), **({k: float(v) for k, v in t.items()} if t else {}),
                  "p_holm": p}
    L += ["", "The real-noise clips are different sentences from the quiet ones, so they are compared only by eye "
          "(supporting evidence, D-050)."]
    write(f"noise__{a.system}", L, {"clean": {"set": clean_set, "wer": rate(clean, "wer")}, **out})


def main():
    global OUT, SCORES
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default=str(OUT), help="output folder (default results/p16)")
    ap.add_argument("--scores", default=str(SCORES), help="score files folder (default results/scores)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    t = sub.add_parser("table"); t.add_argument("--set", required=True); t.add_argument("--systems", nargs="+", required=True)
    c = sub.add_parser("compare"); c.add_argument("--set", required=True); c.add_argument("--pairs", nargs="+", required=True)
    c.add_argument("--metrics", nargs="+", default=["wer"], choices=list(METRICS)); c.add_argument("--draws", type=int, default=10000)
    b = sub.add_parser("breakdown"); b.add_argument("--set", required=True); b.add_argument("--systems", nargs="+", required=True)
    b.add_argument("--info", default=str(INFO))
    f = sub.add_parser("fixed"); f.add_argument("--set", required=True); f.add_argument("--before", required=True)
    f.add_argument("--after", required=True)
    n = sub.add_parser("noise"); n.add_argument("--system", required=True); n.add_argument("--draws", type=int, default=10000)
    n.add_argument("--sets", nargs="+", default=["esevai_test_quiet", "esevai_test_quiet_snr20", "esevai_test_quiet_snr10",
                                                 "esevai_test_quiet_snr5", "esevai_test_realnoise"])
    a = ap.parse_args()
    OUT, SCORES = Path(a.out), Path(a.scores)
    {"table": cmd_table, "compare": cmd_compare, "breakdown": cmd_breakdown, "fixed": cmd_fixed, "noise": cmd_noise}[a.cmd](a)


if __name__ == "__main__":
    main()
