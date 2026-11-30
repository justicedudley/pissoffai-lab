"""Sample sizes and 95% confidence intervals for the benchmark's numbers, from the public dataset alone.

For every engine x pipeline x visitor:
  n                  pages where the pipeline keeps some text from the unprotected page ("pages with trainable text")
  leaks              of those, pages where any of that real text still reaches training (real_survival > 0)
  leak_rate          leaks / n, with a Wilson score interval (95%)
  real_text          real text reaching training, weighted by words: sum(base_words x real_survival) / sum(base_words)
                     (the number in the README tables), with a page-level percentile bootstrap interval (95%):
                     10,000 resamples of the n pages with replacement, fixed seed per cell

When every page has the same value (for example no page leaks at all), every resample gives that value, so the
bootstrap interval is that single point. It cannot say how often a leak would show up on pages we did not test;
the Wilson interval on the leak rate gives that upper bound (0 of 402 pages: at most 0.95%).

Only the Python standard library is used, and the random numbers come from random.Random.random(), which Python
guarantees to repeat for the same seed, so the intervals are identical on every machine.

Usage: python lab/bench/stats.py [data/results.csv] [--out lab/results-stats.json] [--markdown]
"""

import csv
import json
import math
import os
import random
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
Z = 1.959963984540054  # two-sided 95%
RESAMPLES = 10_000
SEED = 20261129
PIPES = ["fineweb", "dclm", "c4", "nemotron", "markdown+filters", "reader", "pilecc", "markdown"]
EXTRA = ["trafilatura-default", "trafilatura-recall"]
VARIANTS = ["L0", "L2-browser", "L3-browser", "L3-search", "L5-bot"]
NAMES = {"fineweb": "FineWeb", "dclm": "DCLM-style", "c4": "C4", "nemotron": "Nemotron-CC-style",
         "markdown+filters": "HTML to markdown + FineWeb filters", "reader": "Reader, no filters",
         "pilecc": "Pile-CC-style, no filters", "markdown": "HTML to markdown, no filters",
         "trafilatura-default": "trafilatura default + FineWeb filters", "trafilatura-recall": "trafilatura favor_recall + FineWeb filters"}


def wilson(k, n, z=Z):
    if n == 0:
        return None, None
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0.0, c - h), min(1.0, c + h)


def weighted(base, surv):
    den = sum(base)
    return math.fsum(b * s for b, s in zip(base, surv)) / den if den else None


def bootstrap(base, surv, key, b=RESAMPLES):
    """Percentile interval of the word-weighted share over page-level resamples (nearest rank: 250th and 9,750th)."""
    n = len(base)
    if n == 0:
        return None, None
    if len(set(surv)) == 1:  # every resample gives the same value
        return surv[0], surv[0]
    rnd = random.Random(f"{SEED}:{key}").random
    bs = [x * s for x, s in zip(base, surv)]
    vals = []
    for _ in range(b):
        idx = [int(rnd() * n) for _ in range(n)]
        # math.fsum is exactly rounded, so the result does not depend on the Python version's sum() algorithm
        vals.append(math.fsum(map(bs.__getitem__, idx)) / sum(map(base.__getitem__, idx)))
    vals.sort()
    return vals[math.ceil(0.025 * b) - 1], vals[math.ceil(0.975 * b) - 1]


def load(path, platform=None, engine=None):
    """Cells keyed (engine, pipeline, visitor); with platform (page id -> platform) also (engine, pipeline, visitor, platform).
    path may be a list of results.csv files (version 1.1: both corpora together); engine keeps only that engine's rows."""
    cells = defaultdict(list)
    paths = path if isinstance(path, (list, tuple)) else [path]
    rows = (r for f in paths for r in csv.DictReader(open(f, encoding="utf-8", newline="")))
    for r in rows:
        if engine and r["engine"] != engine:
            continue
        if int(r["base_words"]) > 0:
            s = float(r["real_survival"]) if r["real_survival"] else 0.0
            t = (int(r["base_words"]), s, r["page_id"])
            cells[(r["engine"], r["pipeline"], r["variant"])].append(t)
            if platform:
                cells[(r["engine"], r["pipeline"], r["variant"], platform[r["page_id"]])].append(t)
    return cells


def r6(x):
    return None if x is None else round(x, 6)


def compute(path, platform=None, engine=None):
    cells = load(path, platform, engine)
    out = {"method": {"confidence": 0.95, "leak": "real_survival > 0", "leak_interval": "Wilson score",
                      "real_text_interval": "page-level percentile bootstrap", "resamples": RESAMPLES, "seed": SEED},
           "cells": {}}
    for key, rows in sorted(cells.items()):
        rows.sort(key=lambda t: t[2])
        base = [t[0] for t in rows]
        surv = [t[1] for t in rows]
        n, k = len(rows), sum(1 for s in surv if s > 0)
        lo, hi = wilson(k, n)
        blo, bhi = bootstrap(base, surv, ":".join(key))
        out["cells"]["/".join(key)] = {"n": n, "leaks": k, "leak_rate": r6(k / n), "leak_ci": [r6(lo), r6(hi)],
                                              "real_words": sum(base), "real_text": r6(weighted(base, surv)), "real_text_ci": [r6(blo), r6(bhi)]}
    return out


def pct(x, d=2):
    return f"{x * 100:.{d}f}%"


def leak_cell(x):
    lo, hi = x["leak_ci"]
    ci = f"at most {pct(hi, 1)}" if lo == 0 else f"at least {pct(lo, 1)}" if hi == 1 else f"{pct(lo, 1)}-{pct(hi, 1)}"
    share = "" if x["leaks"] in (0, x["n"]) else f" = {pct(x['leak_rate'], 1)}"
    return f"{x['leaks']} of {x['n']}{share} ({ci})"


def text_cell(x):
    lo, hi = x["real_text_ci"]
    return f"{pct(x['real_text'])} (" + (f"no spread: every page {pct(lo)}" if lo == hi else f"{pct(lo)}-{pct(hi)}") + ")"


def markdown(st):
    """The headline block for README/METHODOLOGY: level 3, scraper posing as a browser, both engines."""
    c = st["cells"]
    lines = ["Level 3, scraper posing as a browser. n = pages where the pipeline keeps some text from the unprotected page.",
             "Pages leaking = pages where any of that real text still reaches training, with a 95% Wilson interval. Real text",
             "reaching training is weighted by words, with a 95% page-level bootstrap interval (10,000 resamples, seed 20261129).",
             "When no page leaks, the bootstrap has no spread and the Wilson bound is the honest upper limit.", "",
             "| Pipeline | n | Pages leaking, new engine | Real text reaching training, new engine | Pages leaking, old engine | Real text reaching training, old engine |",
             "|---|---|---|---|---|---|"]
    for p in PIPES:
        new, old = c[f"new/{p}/L3-browser"], c[f"old/{p}/L3-browser"]
        lines.append(f"| {NAMES[p]} | {new['n']} | {leak_cell(new)} | {text_cell(new)} | {leak_cell(old)} | {text_cell(old)} |")
    for p in EXTRA:
        x = c[f"new/{p}/L3-browser"]
        lines.append(f"| {NAMES[p]} | {x['n']} | {leak_cell(x)} | {text_cell(x)} | not run | not run |")
    lines.append("")
    l5 = [c[f"new/{p}/L5-bot"] for p in PIPES]
    lines.append(f"Level 5, unverified bot, new engine: {sum(x['leaks'] for x in l5)} pages leaking across the 8 pipelines "
                 f"(n = {min(x['n'] for x in l5)} to {max(x['n'] for x in l5)} per pipeline).")
    return "\n".join(lines)


def markdown_platforms(st, eng, platforms):
    """The benchmark-2 block: one engine, level 3 headline for all ten pipelines, level 5, then pages leaking per platform."""
    c = st["cells"]
    pipes = PIPES + [p for p in EXTRA if f"{eng}/{p}/L3-browser" in c]
    lines = ["Level 3, scraper posing as a browser, one page per site. n = pages where the pipeline keeps some text from the",
             "unprotected page. Pages leaking = pages where any of that real text still reaches training (95% Wilson interval).",
             "Real text reaching training is weighted by words (95% page-level bootstrap, 10,000 resamples, seed 20261129).", "",
             "| Pipeline | n | Pages leaking | Real text reaching training |", "|---|---|---|---|"]
    for p in pipes:
        x = c[f"{eng}/{p}/L3-browser"]
        lines.append(f"| {NAMES[p]} | {x['n']} | {leak_cell(x)} | {text_cell(x)} |")
    lines.append("")
    l5 = [c[f"{eng}/{p}/L5-bot"] for p in pipes]
    lines.append(f"Level 5, unverified bot: {sum(x['leaks'] for x in l5)} pages leaking across the {len(pipes)} pipelines "
                 f"(n = {min(x['n'] for x in l5)} to {max(x['n'] for x in l5)} per pipeline).")
    lines += ["", "Level 3, scraper posing as a browser, by platform: pages leaking of n (real text reaching training, words).", "",
              "| Platform | " + " | ".join(NAMES[p] for p in pipes) + " |", "|---|" + "---|" * len(pipes)]
    for pl in platforms:
        row = []
        for p in pipes:
            x = c.get(f"{eng}/{p}/L3-browser/{pl}")
            row.append("" if not x else f"{x['leaks']}/{x['n']} ({pct(x['real_text'])})")
        lines.append(f"| {pl} | " + " | ".join(row) + " |")
    return "\n".join(lines)


def markdown_compare(new, new_eng, old, old_eng, platforms, intro):
    """Version 1.1 blocks: level 3 for every pipeline both runs have, engine after step 8 (new) next to the engine before
    it (old, possibly from another results file), level 5 for the new engine, then pages leaking per platform (new)."""
    c, o = new["cells"], old["cells"]
    pipes = [p for p in PIPES + EXTRA if f"{new_eng}/{p}/L3-browser" in c and f"{old_eng}/{p}/L3-browser" in o]
    lines = intro + ["n = pages where the pipeline keeps some text from the unprotected page. Pages leaking = pages where any",
                     "of that real text still reaches training (95% Wilson interval). Real text reaching training is weighted by",
                     "words (95% page-level bootstrap, 10,000 resamples, seed 20261129).", "",
                     "| Pipeline | n | Pages leaking, engine step 8 | Real text reaching training, step 8 | Pages leaking, engine step 7 | Real text reaching training, step 7 |",
                     "|---|---|---|---|---|---|"]
    for p in pipes:
        x, y = c[f"{new_eng}/{p}/L3-browser"], o[f"{old_eng}/{p}/L3-browser"]
        n = str(x["n"]) if x["n"] == y["n"] else f"{x['n']} (step 7: {y['n']})"
        lines.append(f"| {NAMES[p]} | {n} | {leak_cell(x)} | {text_cell(x)} | {leak_cell(y)} | {text_cell(y)} |")
    lines.append("")
    l5 = [c[f"{new_eng}/{p}/L5-bot"] for p in pipes]
    lines.append(f"Level 5, unverified bot, engine step 8: {sum(x['leaks'] for x in l5)} pages leaking across the {len(pipes)} pipelines "
                 f"(n = {min(x['n'] for x in l5)} to {max(x['n'] for x in l5)} per pipeline).")
    lines += ["", "Engine step 8, level 3, scraper posing as a browser, by platform: pages leaking of n (real text reaching training, words).", "",
              "| Platform | " + " | ".join(NAMES[p] for p in pipes) + " |", "|---|" + "---|" * len(pipes)]
    for pl in platforms:
        row = []
        for p in pipes:
            x = c.get(f"{new_eng}/{p}/L3-browser/{pl}")
            row.append("" if not x else f"{x['leaks']}/{x['n']} ({pct(x['real_text'])})")
        lines.append(f"| {pl} | " + " | ".join(row) + " |")
    return "\n".join(lines)


FIVE = ["fineweb", "dclm", "c4", "nemotron", "reader"]  # the pipelines the engine targets that keep less than everything


def combined(path, engine, pipes=FIVE, variant="L3-browser"):
    """Real text reaching training through several pipelines together: per page, the words of every pipeline's
    reference (pages where a pipeline keeps nothing unprotected add nothing) and the words of them still reaching
    training; the share is weighted by words, with the same page-level bootstrap (a page carries all its pipelines)."""
    per = defaultdict(lambda: [0, 0.0])
    paths = path if isinstance(path, (list, tuple)) else [path]
    for f in paths:
        for r in csv.DictReader(open(f, encoding="utf-8", newline="")):
            if r["engine"] == engine and r["pipeline"] in pipes and r["variant"] == variant and int(r["base_words"]) > 0:
                b = int(r["base_words"])
                x = per[r["page_id"]]
                x[0] += b
                x[1] += b * (float(r["real_survival"]) if r["real_survival"] else 0.0)
    ids = sorted(per)
    base = [per[i][0] for i in ids]
    surv = [per[i][1] / per[i][0] for i in ids]
    lo, hi = bootstrap(base, surv, f"{engine}:combined:{','.join(pipes)}:{variant}")
    return {"pipelines": list(pipes), "variant": variant, "pages": len(ids), "pages_leaking": sum(1 for s in surv if s > 0),
            "real_words": sum(base), "real_words_reaching_training": r6(math.fsum(per[i][1] for i in ids)),
            "real_text": r6(weighted(base, surv)), "real_text_ci": [r6(lo), r6(hi)]}


def markdown_combined(both, c1, c2, eng, five):
    """Version 1.1 headline: both corpora together (engine step 8), then each corpus alone, then the five targeted
    pipelines combined and level 5."""
    b, x1, x2 = both["cells"], c1["cells"], c2["cells"]
    pipes = [p for p in PIPES + EXTRA if f"{eng}/{p}/L3-browser" in b]
    lines = ["Level 3, scraper posing as a browser, engine step 8, both corpora: 3,641 pages (999 from CC-MAIN-2026-43 and",
             "2,642 from CC-MAIN-2026-47, one per site). n = pages where the pipeline keeps some text from the unprotected page.",
             "Pages leaking = pages where any of that real text still reaches training (95% Wilson interval). Real text reaching",
             "training is weighted by words (95% page-level bootstrap, 10,000 resamples, seed 20261129).", "",
             "| Pipeline | n | Pages leaking, both corpora | Real text reaching training, both corpora | Corpus 1 (999 pages) | Corpus 2 (2,642 pages) |",
             "|---|---|---|---|---|---|"]
    for p in pipes:
        k = f"{eng}/{p}/L3-browser"
        y1, y2 = x1[k], x2[k]
        lines.append(f"| {NAMES[p]} | {b[k]['n']} | {leak_cell(b[k])} | {text_cell(b[k])} | "
                     f"{y1['leaks']} of {y1['n']}, {pct(y1['real_text'])} | {y2['leaks']} of {y2['n']}, {pct(y2['real_text'])} |")
    lines.append("")
    lines.append(f"The five pipelines the engine targets that keep less than everything ({', '.join(NAMES[p].split(',')[0] for p in five['pipelines'])}) "
                 f"together: {pct(five['real_text'], 3)} of real words reach training ({pct(five['real_text_ci'][0], 3)}-{pct(five['real_text_ci'][1], 3)}; "
                 f"{five['real_words_reaching_training']:,.0f} of {five['real_words']:,} reference words, {five['pages_leaking']} of {five['pages']} pages).")
    l5 = [b[f"{eng}/{p}/L5-bot"] for p in pipes]
    lines.append("")
    lines.append(f"Level 5, unverified bot, engine step 8, both corpora: {sum(x['leaks'] for x in l5)} pages leaking across the {len(pipes)} pipelines "
                 f"(n = {min(x['n'] for x in l5)} to {max(x['n'] for x in l5)} per pipeline).")
    return "\n".join(lines)


def main():
    import argparse

    ap = argparse.ArgumentParser()
    ap.add_argument("results", nargs="?", default=os.path.join(ROOT, "data", "results.csv"))
    ap.add_argument("--out", default=os.path.join(ROOT, "lab", "results-stats.json"))
    ap.add_argument("--markdown", action="store_true")
    ap.add_argument("--pages", default="", help="pages.csv: also compute every cell per platform (benchmark 2)")
    ap.add_argument("--engine", default="", help="with --pages: the engine label for the benchmark-2 markdown block")
    a = ap.parse_args()
    if a.pages:
        plat = {r["id"]: r["platform"] for r in csv.DictReader(open(a.pages, encoding="utf-8", newline=""))}
        st = compute(a.results, plat)
        with open(a.out, "w", encoding="utf-8", newline="\n") as fh:
            json.dump(st, fh, indent=1, sort_keys=True)
            fh.write("\n")
        print(markdown_platforms(st, a.engine or "current", sorted(set(plat.values()))) if a.markdown else f"{len(st['cells'])} cells -> {a.out}")
        return
    st = compute(a.results)
    with open(a.out, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(st, fh, indent=1, sort_keys=True)
        fh.write("\n")
    print(markdown(st) if a.markdown else f"{len(st['cells'])} cells -> {a.out}")


if __name__ == "__main__":
    main()
