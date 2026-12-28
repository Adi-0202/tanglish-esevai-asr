"""Blind dev check (D-061): do the draft-based dev references lean toward model B?

Train/dev references were typed by CORRECTING a model-B draft (with the card visible). People tend to keep what the
draft says when unsure, so B can look better on dev than it is. About 1 in 4 dev clips were also typed BY EAR (no draft,
no card) by someone who never opened that clip's draft (src/transcribe_app.py, "Blind dev check").

    .venv/bin/python src/blind_dev_check.py

For the clips that have both versions, typed by two different people, it reports:
  1. agreement: WER / CER between the by-ear text and the draft-based reference (human agreement on dev);
  2. bias: model B's WER against the draft-based reference vs against the by-ear text, paired per speaker
     (bootstrap range).  B much better against the draft-based reference = references lean toward B.
     Done for B's raw output and for the tidied draft the typists saw.
Writes results/p16/blind_dev_check.md and .json.  Record the numbers in results/result_metrics.md (tag CHECK).
Dev only: this never reads the test split.
"""
import argparse
import json
from pathlib import Path

import p6_prepare as p6
from asr_metrics import Scorer, summarize
from bootstrap import paired_bootstrap
from transcribe_app import blind_file, in_blind_sample, load_typed, views_file

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results/p16"


def blind_before_draft():
    """(clip, take) -> {who: newest blind row saved BEFORE that person first opened the clip's draft}."""
    first = {}
    for r in p6._jsonl(views_file()):
        if r.get("kind") == "draft":
            first.setdefault((r["id"], r["rec"], r["who"]), r["time"])
    out = {}
    for r in p6._jsonl(blind_file()):
        seen = first.get((r["id"], r["rec"], r["who"]))
        if seen is None or r["time"] < seen:
            out.setdefault((r["id"], r["rec"]), {})[r["who"]] = r
    return out


def pairs():
    """(clip, reference row, blind row, draft row) for sample clips with both versions by different people."""
    typed, blind, drafts = load_typed(), blind_before_draft(), p6.load_drafts()
    out, same = [], 0
    for c in p6.load_clips().values():
        key = (c["id"], c["rec"])
        if c["split"] != "dev" or not in_blind_sample(c["id"]) or key not in typed or key not in blind:
            continue
        ref = list(typed[key].values())[-1]
        others = [r for w, r in blind[key].items() if w not in typed[key]]
        if not others:
            same += 1
            continue
        out.append((c, ref, others[-1], drafts.get(key)))
    return out, same


def per_speaker(rows):
    """speaker -> (word errors, words)"""
    d = {}
    for spk, r in rows:
        e, n = d.get(spk, (0, 0))
        d[spk] = (e + r["word_err"], n + r["n_words"])
    return d


def run(draws=10000):
    got, same = pairs()
    if not got:
        print(f"no dev clip has both a draft-based and a blind transcript by different people yet ({same} by the "
              f"same person). Type some on the page: 'Blind dev check'.")
        return
    sc = Scorer.for_refs([r["text"] for _, r, _, _ in got] + [b["text"] for _, _, b, _ in got])
    agree = summarize([sc.utterance(r["text"], b["text"]) for _, r, b, _ in got])
    res = {"clips": len(got), "speakers": len({c["speaker"] for c, *_ in got}), "same_person_skipped": same,
           "agreement": {k: agree[k] for k in ("WER", "CER", "WER_relaxed", "civic_err", "number_code_exact")}}
    for kind in ("raw", "draft"):
        use = [(c, r, b, d) for c, r, b, d in got if d]
        if not use:
            continue
        vs_ref = [(c["speaker"], sc.utterance(r["text"], d[kind])) for c, r, b, d in use]
        vs_blind = [(c["speaker"], sc.utterance(b["text"], d[kind])) for c, r, b, d in use]
        a, bl = per_speaker(vs_ref), per_speaker(vs_blind)
        keys = sorted(a)
        # the two references differ in length: put the by-ear errors on the draft-based word count (same WER per
        # speaker), so the paired bootstrap compares B's WER against the two references speaker by speaker
        boot = paired_bootstrap([bl[k][0] * a[k][1] / max(bl[k][1], 1) for k in keys], [a[k][0] for k in keys],
                                [a[k][1] for k in keys], draws, seed=0)
        res[f"B_{kind}"] = {"clips": len(use),
                            "WER_vs_draft_based_ref": summarize([r for _, r in vs_ref])["WER"],
                            "WER_vs_blind_ref": summarize([r for _, r in vs_blind])["WER"],
                            "diff_points": round(boot["diff"], 2), "range": [round(boot["lo"], 2), round(boot["hi"], 2)]}
    lines = ["# Blind dev check (D-061)", "",
             f"{res['clips']} dev clips from {res['speakers']} speakers typed both ways by different people "
             f"({same} clips skipped: same person typed both).", "",
             "| Human agreement (by-ear vs draft-based) | value |", "|---|---|"]
    lines += [f"| {k} | {v} |" for k, v in res["agreement"].items()]
    for kind in ("raw", "draft"):
        if f"B_{kind}" in res:
            x = res[f"B_{kind}"]
            lines += ["", f"**Model B ({kind} output)** on {x['clips']} clips: WER {x['WER_vs_draft_based_ref']} % against the "
                      f"draft-based reference vs {x['WER_vs_blind_ref']} % against the by-ear text; difference "
                      f"{x['diff_points']:+} points, 95 % range [{x['range'][0]:+}, {x['range'][1]:+}]. "
                      "Negative = B looks better against the draft-based reference (bias toward B)."]
    lines += ["", "Report this in the paper: dev numbers use draft-based references; test uses by-ear references."]
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "blind_dev_check.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    (OUT / "blind_dev_check.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    print("\n".join(lines))
    return res


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--draws", type=int, default=10000)
    run(ap.parse_args().draws)


if __name__ == "__main__":
    main()
