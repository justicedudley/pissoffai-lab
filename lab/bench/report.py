"""Markdown tables for lab/README.md from bench results: python lab/bench/report.py before.json after.json

Table 1: per pipeline, level 3 as a scraper posing as a browser: share of real training text still reaching training.
Table 2: per platform (after only), the same share for the four filtered pipelines.
Table 3: every level/visitor for the after engine.
"""
import json
import sys

PIPES = ["fineweb", "dclm", "c4", "nemotron", "markdown+filters", "reader", "pilecc", "markdown"]
NAMES = {"fineweb": "FineWeb (trafilatura + Gopher/C4/FineWeb filters)", "dclm": "DCLM-style (resiliparse + heuristics)",
         "c4": "C4 (whole-page text + C4 filters)", "nemotron": "Nemotron-CC-style (jusText + heuristics)",
         "markdown+filters": "HTML to markdown + FineWeb filters", "reader": "Reader (Mozilla Readability port), no filters",
         "pilecc": "Pile-CC-style (jusText), no filters", "markdown": "HTML to markdown, no filters"}


def pct(x):
    return "n/a" if x is None else f"{x * 100:.1f}%"


def cell(res, pipe, variant, plat="all"):
    return res["results"][pipe][variant].get(plat)


def tables(before, after):
    """The three README tables as one markdown string."""
    lines = []
    print = lambda s="": lines.append(s)  # noqa: E731
    print(f"Level 3, scraper posing as a browser. {after['pages']} pages.\n")
    print("| Pipeline | Pages with trainable text | Real text reaching training, old engine | New engine | Share of the new engine's training text that is our payload |")
    print("|---|---|---|---|---|")
    for p in PIPES:
        b, a = cell(before, p, "L3-browser"), cell(after, p, "L3-browser")
        print(f"| {NAMES[p]} | {a['pages_with_trainable_text_unprotected']} | {pct(b['real_text_survival'])} | **{pct(a['real_text_survival'])}** | {pct(a['payload_share_of_training_text'])} |")

    plats = sorted({k for p in PIPES for k in after["results"][p]["L3-browser"] if k != "all"})
    print("\nNew engine, level 3, real text reaching training, by platform (pages with trainable text in brackets).\n")
    print("| Platform | " + " | ".join(NAMES[p].split(" (")[0] for p in PIPES[:6]) + " |")
    print("|---|" + "---|" * 6)
    for pl in plats:
        row = []
        for p in PIPES[:6]:
            c = cell(after, p, "L3-browser", pl)
            row.append("" if not c or not c["pages_with_trainable_text_unprotected"] else f"{pct(c['real_text_survival'])} ({c['pages_with_trainable_text_unprotected']})")
        print(f"| {pl} | " + " | ".join(row) + " |")

    print("\nNew engine, every level (real text reaching training).\n")
    VAR = [("L0", "No protection"), ("L1-browser", "Level 1"), ("L2-browser", "Level 2, scraper posing as a browser"),
           ("L3-browser", "Level 3-4, scraper posing as a browser"), ("L3-search", "Level 3, verified search engine (not a training pipeline; shows what Google keeps)"),
           ("L5-bot", "Level 5, unverified bot")]
    print("| Visitor | " + " | ".join(NAMES[p].split(" (")[0] for p in PIPES) + " |")
    print("|---|" + "---|" * len(PIPES))
    for v, label in VAR:
        if v not in after["results"]["fineweb"]:
            continue
        print(f"| {label} | " + " | ".join(pct(cell(after, p, v)["real_text_survival"]) for p in PIPES) + " |")
    return "\n".join(lines)


if __name__ == "__main__":
    before, after = (json.load(open(p, encoding="utf-8")) for p in sys.argv[1:3])
    sys.stdout.write(tables(before, after) + "\n")
