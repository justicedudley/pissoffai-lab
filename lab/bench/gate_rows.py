"""The Gate rows: level 3 + browser check, a scraper that does not run page scripts (variant L3-gate-noscript,
written by gate_variant.mjs). Same statistics as stats.py, from the bench's per-page rows of both corpora.

Usage: python lab/bench/gate_rows.py rows-corpus-1.jsonl rows-corpus-2.jsonl [--out lab/results-stats-gate.json]
"""

import json
import os
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from stats import EXTRA, NAMES, PIPES, bootstrap, leak_cell, r6, text_cell, weighted, wilson  # noqa: E402

VARIANT = "L3-gate-noscript"


def cell(rows, key):
    rows = sorted((r for r in rows if r["base_words"] > 0), key=lambda r: r["id"])
    base = [r["base_words"] for r in rows]
    surv = [r["real_survival"] or 0.0 for r in rows]
    n, k = len(rows), sum(1 for s in surv if s > 0)
    lo, hi = wilson(k, n)
    blo, bhi = bootstrap(base, surv, key)
    drops = Counter(r["drop"].split(":")[0].split(" (")[0] for r in rows if r["drop"])
    return {"n": n, "leaks": k, "leak_rate": r6(k / n) if n else None, "leak_ci": [r6(lo), r6(hi)], "real_words": sum(base),
            "real_text": r6(weighted(base, surv)), "real_text_ci": [r6(blo), r6(bhi)],
            "pages_kept_by_pipeline": sum(1 for r in rows if not r["drop"]),
            "words_collected": sum(r["final_words"] for r in rows), "dropped_by": dict(drops)}


def left_with(x):
    if x["n"] and x["pages_kept_by_pipeline"] == x["n"]:
        return f"the check page's own words ({x['words_collected'] // x['n']} per page)"
    reasons = ", ".join(f"{k} ({v})" for k, v in sorted(x["dropped_by"].items(), key=lambda kv: -kv[1]))
    if x["pages_kept_by_pipeline"] == 0:
        return "nothing: " + reasons
    return f"the check page's own words on {x['pages_kept_by_pipeline']} pages; dropped: {reasons}"


def compute(rows_by_corpus):
    """rows_by_corpus: {"corpus-1": [rows], "corpus-2": [rows]} (bench rows, any variants). Returns the published
    results-stats-gate.json content, markdown table included. Also used by lab/reproduce.py verify."""
    by = defaultdict(lambda: defaultdict(list))  # pipeline -> corpus -> rows
    for c, rows in rows_by_corpus.items():
        for r in rows:
            if r["variant"] == VARIANT:
                by[r["pipe"]][c].append(r)
    res = {"variant": VARIANT,
           "method": {"confidence": 0.95, "leak": "real_survival > 0", "leak_interval": "Wilson score",
                      "real_text_interval": "page-level percentile bootstrap"},
           "cells": {}}
    lines = ["| Pipeline | n | Pages leaking, both corpora | Real text reaching training | Corpus 1 | Corpus 2 | What the pipeline is left with |",
             "|---|---|---|---|---|---|---|"]
    for p in PIPES + EXTRA:
        both = cell([r for rs in by[p].values() for r in rs], f"gate:{p}")
        parts = {c: cell(rs, f"gate:{p}:{c}") for c, rs in sorted(by[p].items())}
        res["cells"][p] = {"both": both, **parts}
        per = [f"{parts[c]['leaks']} of {parts[c]['n']}" if c in parts else "" for c in ("corpus-1", "corpus-2")]
        lines.append(f"| {NAMES[p]} | {both['n']} | {leak_cell(both)} | {text_cell(both)} | {per[0]} | {per[1]} | {left_with(both)} |")
    res["markdown"] = lines
    return res


def main():
    argv = sys.argv[1:]
    out = ""
    if "--out" in argv:
        k = argv.index("--out")
        out = argv[k + 1]
        del argv[k : k + 2]
    rows = {f"corpus-{c}": [json.loads(line) for line in open(path, encoding="utf-8") if line.strip()] for c, path in enumerate(argv, 1)}
    res = compute(rows)
    if out:
        json.dump(res, open(out, "w", encoding="utf-8", newline="\n"), indent=1)
    print("\n".join(res["markdown"]))


if __name__ == "__main__":
    main()
