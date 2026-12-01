"""One command for every published number of the pissoffAI lab's text benchmarks (methodology v1.0.0, v1.1.0 and v1.2.0).

  python lab/reproduce.py verify
      Recomputes every number from data/*.csv and data/v1.1/*/*.csv alone (standard library only, no page HTML, no
      engine) and checks it against what we published: the results files in lab/, the tables and figures in
      lab/README.md, and the generated blocks in lab/README.md and METHODOLOGY.md (and README.md when it carries them).
      Version 1.0.0: corpus 1 (999 pages), engines old and new (step 7). Version 1.1.0: corpus 2 (2,642 pages) with
      step 7 and step 8, corpus 1 with step 8, and both corpora together. Version 1.2.0: level 3 with the browser check
      (visitor L3-gate-noscript) on both corpora, from data/v1.2/gate/*/results.csv, and the browser-check client
      results quoted in lab/README.md (lab/gate/results-*.json). Exits 1 on any mismatch.

  python lab/reproduce.py full [--limit N] [--workers 8] [--engine engine/hostile.ts] [--out DIR] [--against 1.0|1.1]
      Rebuilds corpus 1 from the pages themselves: re-fetches any missing page from Common Crawl by manifest
      (lab/corpus/refetch.py), renders every engine level (lab/bench/variants.mjs, needs Node 23+ and engine/hostile.ts),
      runs the pipelines (lab/bench/bench.py, needs the pinned Python packages, see METHODOLOGY.md), then the report,
      the statistics and the export, all into DIR (default build/), and compares the rebuilt rows with the published
      ones (every field except the timing column "ms", which depends on the machine): by default version 1.1's
      data/v1.1/corpus-1/results.csv (engine step 8, the engine in this repository); --against 1.0 compares with
      data/results.csv (pass the step-7 engine from commit 151e5dd as --engine). --limit N runs the first N pages only
      (a quick check); without it the run takes about 10 minutes with 8 workers.

  python lab/reproduce.py write
      Rewrites the generated blocks (between <!-- stats:... --> markers) from the data.
"""

import csv
import json
import os
import re
import statistics as st
import subprocess
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(HERE, "bench"))

from bench import aggregate  # noqa: E402  (pure standard library at import time)
from report import tables  # noqa: E402
import stats  # noqa: E402
import gate_rows  # noqa: E402

DATA = os.path.join(ROOT, "data")
# where the confidence-interval block is published (METHODOLOGY.md sits in lab/ on the site repo, at the root of the public repo)
DOCS = [os.path.join(HERE, "README.md"), os.path.join(HERE, "METHODOLOGY.md"), os.path.join(ROOT, "METHODOLOGY.md"), os.path.join(ROOT, "README.md")]
BLOCK = re.compile(r"<!-- stats:headline -->\n(.*?)\n?<!-- /stats:headline -->", re.S)
START, END = "<!-- stats:headline -->\n", "\n<!-- /stats:headline -->"
# version 1.1 (2026-11-29), checked only when data/v1.1/ exists: corpus 2 (benchmark 2, data/v1.1/corpus-2/) with the
# engine before step 8 ("step7", the engine of version 1.0) and after it ("step8"), and corpus 1 with "step8"
# (data/v1.1/corpus-1/; its "step7" rows are version 1.0's "new" rows in data/results.csv)
V11 = os.path.join(DATA, "v1.1")
V11_C1, V11_C2 = os.path.join(V11, "corpus-1"), os.path.join(V11, "corpus-2")
OLD, NEW = "step7", "step8"
BLOCK2 = re.compile(r"<!-- stats:bench-2026-11 -->\n(.*?)\n?<!-- /stats:bench-2026-11 -->", re.S)
START2, END2 = "<!-- stats:bench-2026-11 -->\n", "\n<!-- /stats:bench-2026-11 -->"
BLOCK3 = re.compile(r"<!-- stats:v1.1-corpus-1 -->\n(.*?)\n?<!-- /stats:v1.1-corpus-1 -->", re.S)
START3, END3 = "<!-- stats:v1.1-corpus-1 -->\n", "\n<!-- /stats:v1.1-corpus-1 -->"
BLOCK4 = re.compile(r"<!-- stats:v1.1-combined -->\n(.*?)\n?<!-- /stats:v1.1-combined -->", re.S)
START4, END4 = "<!-- stats:v1.1-combined -->\n", "\n<!-- /stats:v1.1-combined -->"
# version 1.2 (2026-12-01), checked only when data/v1.2/ exists: level 3 with the browser check, a scraper that runs no
# page scripts (visitor L3-gate-noscript), both corpora, engine label "gate" (the check page is the same for every URL)
V12 = os.path.join(DATA, "v1.2", "gate")
V12_C1, V12_C2 = os.path.join(V12, "corpus-1"), os.path.join(V12, "corpus-2")
GATE_DIR = os.path.join(HERE, "gate")
BLOCK5 = re.compile(r"<!-- stats:v1.2-gate -->\n(.*?)\n?<!-- /stats:v1.2-gate -->", re.S)
START5, END5 = "<!-- stats:v1.2-gate -->\n", "\n<!-- /stats:v1.2-gate -->"
FAIL = []


def check(ok, what):
    print(("  ok    " if ok else "  FAIL  ") + what)
    if not ok:
        FAIL.append(what)


def read_csv(name, data=DATA):
    return list(csv.DictReader(open(os.path.join(data, name), encoding="utf-8", newline="")))


def rows_by_engine(results):
    out = defaultdict(list)
    for r in results:
        out[r["engine"]].append({"id": r["page_id"], "pipe": r["pipeline"], "variant": r["variant"],
                                 "extracted_words": int(r["extracted_words"]), "final_words": int(r["final_words"]),
                                 "base_words": int(r["base_words"]), "drop": r["drop"],
                                 "real_survival": float(r["real_survival"]) if r["real_survival"] else None,
                                 "payload_share": float(r["payload_share"]) if r["payload_share"] else None,
                                 "ms": float(r["ms"]), "minhash": None})
    return out


def strip(res):
    """Published results without the corpus-level MinHash dedup (needs the text, not in the public data)."""
    return {k: v for k, v in res.items() if not k.startswith("_")}


def same_results(got, pub):
    """Every field must be equal, except the timing average ms_per_page, which may differ by 0.1 ms: Python 3.12
    changed how sum() adds floats, so an average that sits on a rounding edge can come out one step apart on older
    Pythons. No claim rests on timing."""
    got, pub = strip(got), strip(pub)
    if got.keys() != pub.keys():
        return False
    for p in got:
        if got[p].keys() != pub[p].keys():
            return False
        for v in got[p]:
            if got[p][v].keys() != pub[p][v].keys():
                return False
            for pl in got[p][v]:
                a, b = dict(got[p][v][pl]), dict(pub[p][v][pl])
                if abs(a.pop("ms_per_page") - b.pop("ms_per_page")) > 0.1 + 1e-9 or a != b:
                    return False
    return True


def load_json(name):
    return json.load(open(os.path.join(HERE, name), encoding="utf-8"))


def weight_summary(weights):
    """Exactly lab/bench/weights.py, from data/weights.csv."""
    by_v = defaultdict(list)
    for r in weights:
        by_v[r["variant"]].append(r)
    out = {}
    for v in ["L1-browser", "L2-browser", "L3-browser", "L3-search", "L5-bot"]:
        rs = by_v[v]
        added = [int(r["bytes_added"]) for r in rs]
        pct = [int(r["bytes_added"]) / int(r["html_bytes"]) for r in rs if int(r["html_bytes"])]
        ms = [float(r["transform_ms"]) for r in rs]
        gz = [int(r["gzip_bytes_added"]) for r in rs if r["in_gzip_sample"] == "1"]
        out[v] = {"median_gzip_bytes_added": int(st.median(gz)), "p90_gzip_bytes_added": int(sorted(gz)[int(len(gz) * 0.9)]),
                  "median_bytes_added": int(st.median(added)), "p90_bytes_added": int(sorted(added)[int(len(added) * 0.9)]),
                  "median_pct_of_html": round(st.median(pct) * 100, 2), "median_ms": round(st.median(ms), 3),
                  "p99_ms": round(sorted(ms)[int(len(ms) * 0.99)], 2)}
    return out


def render_summary(render):
    out = {}
    pages = [r for r in render if r["error"] == "0"]
    for v in ["L1-browser", "L2-browser", "L3-browser", "L3-search"]:
        rs = [r for r in pages if r["variant"] == v]
        out[v] = {}
        for f in ("text", "ax", "shot"):
            stable = [r for r in rs if r[f"{f}_same"] != ""]
            out[v][f] = {"stable_pages": len(stable), "identical": sum(r[f"{f}_same"] == "1" for r in stable),
                         "differs": sorted(r["page_id"] for r in stable if r[f"{f}_same"] == "0")}
    return out


def blocks_ok(md):
    for doc in DOCS:
        if not os.path.exists(doc):
            continue
        text = open(doc, encoding="utf-8").read()
        m = BLOCK.search(text)
        if doc.endswith(os.path.join("lab", "README.md")) or doc.endswith("METHODOLOGY.md") or m:
            check(bool(m) and m.group(1) == md, f"confidence-interval block in {os.path.relpath(doc, ROOT)} matches data/results.csv")


def verify():
    print("Recomputing from data/*.csv")
    pages = read_csv("pages.csv")
    meta = {p["id"]: p for p in pages}
    results = read_csv("results.csv")
    eng = rows_by_engine(results)
    readme = open(os.path.join(HERE, "README.md"), encoding="utf-8").read()
    lines = set(readme.splitlines())

    # corpus
    plat = defaultdict(int)
    genre = defaultdict(int)
    for p in pages:
        plat[p["platform"]] += 1
        genre[p["genre"]] += 1
    check(len(pages) == 999, f"{len(pages)} pages in data/pages.csv")
    names = [("wordpress", "WordPress"), ("squarespace", "Squarespace"), ("carrd", "Carrd"), ("webflow", "Webflow"),
             ("plain-neocities", "Neocities"), ("wix", "Wix"), ("plain-github", "GitHub Pages"), ("cargo", "Cargo"), ("blogger", "Blogger")]
    s = ", ".join(f"{n} {plat[k]}" for k, n in names[:-1]) + f", {names[-1][1]} {plat[names[-1][0]]}"
    check(f"Platforms: {s}," in readme, f"README platform counts: {s}")
    s = f"art {genre['art']}, photography {genre['photo']}, writing {genre['writing']}"
    check(s in readme, f"README genre counts: {s}")

    # main results: the aggregates published in results-bench-*.json, then the README tables built from them
    agg = {}
    for name, e in (("main", "old"), ("new", "new")):
        rows = [r for r in eng[e] if r["pipe"] in stats.PIPES]
        agg[name] = {"pages": len({r["id"] for r in rows}), "results": aggregate(rows, meta)}
        pub = load_json(f"results-bench-{name}.json")
        check(same_results(agg[name]["results"], pub["results"]) and agg[name]["pages"] == pub["pages"],
              f"lab/results-bench-{name}.json: every pipeline x visitor x platform cell ({len(rows)} rows)")
    tab = [l for l in tables(agg["main"], agg["new"]).splitlines() if l.strip()]
    missing = [l for l in tab if l not in lines]
    check(not missing, f"lab/README.md result tables: {len(tab) - len(missing)} of {len(tab)} lines match" + (f"; first mismatch: {missing[0]}" if missing else ""))
    pay = [agg["new"]["results"][p]["L3-browser"]["all"]["payload_share_of_training_text"] for p in ("pilecc", "markdown")]
    s = f"{round(min(pay) * 100)}-{round(max(pay) * 100)}% of what it collects from protected pages"
    check(s in readme, f"README payload range: {s}")

    # trafilatura at default / recall settings
    rows = [r for r in eng["new"] if r["pipe"] in stats.EXTRA]
    tr = aggregate(rows, meta)
    pub = load_json("results-bench-trafilatura-settings.json")
    check(same_results(tr, pub["results"]), f"lab/results-bench-trafilatura-settings.json ({len(rows)} rows)")
    n = [tr[p]["L3-browser"]["all"]["pages_with_trainable_text_unprotected"] for p in stats.EXTRA]
    sv = [tr[p]["L3-browser"]["all"]["real_text_survival"] for p in stats.EXTRA]
    dr = [tr[p]["L3-browser"]["all"]["drop_reasons"] for p in stats.EXTRA]
    check(all(x == 0 for x in sv) and f"({n[0]} and {n[1]} pages with trainable text" in readme
          and all(d == {"Gopher repetition": k} for d, k in zip(dr, n)), f"README trafilatura settings: 0.0% at level 3, {n[0]} and {n[1]} pages, all dropped by Gopher repetition")

    # statistics
    st_now = stats.compute(os.path.join(DATA, "results.csv"))
    pub = json.load(open(os.path.join(HERE, "results-stats.json"), encoding="utf-8"))
    check(st_now == pub, f"lab/results-stats.json: {len(st_now['cells'])} cells (n, leaks, Wilson and bootstrap intervals)")
    blocks_ok(stats.markdown(st_now))

    # weight
    w = weight_summary(read_csv("weights.csv"))
    check(w == load_json("results-weights-new.json"), "lab/results-weights-new.json: medians and tails per level")
    l3 = w["L3-browser"]
    s = f"Level 3: {l3['median_gzip_bytes_added']} bytes gzipped ({l3['median_bytes_added'] / 1000:.1f} KB raw, {l3['median_pct_of_html']:.1f}% of the HTML)"
    check(s in readme, f"README weight: {s}")
    lo = min(w[v]["median_gzip_bytes_added"] for v in ("L1-browser", "L2-browser", "L3-search"))
    hi = max(w[v]["median_gzip_bytes_added"] for v in ("L1-browser", "L2-browser", "L3-search"))
    check(f"verified search engines: {lo}-{hi} bytes gzipped" in readme, f"README weight, levels 1-2 and search engines: {lo}-{hi} bytes gzipped")

    # visible change (render check, page scripts off)
    render = read_csv("render.csv")
    rs = render_summary(render)
    pub = load_json("results-render-noscripts.json")
    same = all(rs[v][f]["stable_pages"] == pub["summary"][v][f]["stable_pages"] and rs[v][f]["identical"] == pub["summary"][v][f]["identical"]
               and rs[v][f]["differs"] == sorted(pub["summary"][v][f]["differs"]) for v in rs for f in rs[v])
    check(same, "lab/results-render-noscripts.json: summary per level and check")
    sampled = len({r["page_id"] for r in render})
    errors = sum(1 for r in render if r["error"] == "1")
    rendered = sampled - errors
    text_all = all(rs[v]["text"]["identical"] == rendered for v in rs)
    check(text_all and f"render check, {sampled} sampled pages" in readme and f"identical on all {rendered} pages that rendered ({errors} timed out)" in readme,
          f"README render check: {sampled} sampled, visible text identical on all {rendered} rendered ({errors} timed out), every level")
    ax, shot = len(rs["L3-browser"]["ax"]["differs"]), len(rs["L3-browser"]["shot"]["differs"])
    check(f"accessibility tree differed on {ax} pages and the first-screen picture on {shot} pages at level 3" in readme,
          f"README render check: level 3 accessibility tree {ax} pages, screenshot {shot} pages")
    ctrl = all(set(rs["L3-browser"][f]["differs"]) <= set(rs["L1-browser"][f]["differs"]) | set(rs["L3-search"][f]["differs"]) for f in ("ax", "shot"))
    check(ctrl, "README render check: every page flagged at level 3 was also flagged for level 1 or the search-engine control")

    if os.path.isdir(V11):
        verify_v11()
    if os.path.isdir(V12):
        verify_v12()

    more = [d for d, here in (("data/v1.1/*/*.csv", os.path.isdir(V11)), ("data/v1.2/gate/*/*.csv", os.path.isdir(V12))) if here]
    print(f"\n{'FAILED: ' + str(len(FAIL)) + ' check(s)' if FAIL else 'All published numbers match data/*.csv' + (' and ' + ' and '.join(more) if more else '') + '.'}")
    return 1 if FAIL else 0


def by_engine(rows, engine):
    return [r for r in rows if r["engine"] == engine]


def v11_blocks():
    """The three version 1.1 README blocks: corpus 2 (step 8 next to step 7), corpus 1 (step 8 next to version 1.0) and
    both corpora together on step 8 (the headline on pissoffai.com/lab)."""
    p2 = {p["id"]: p["platform"] for p in read_csv("pages.csv", V11_C2)}
    st2 = stats.compute(os.path.join(V11_C2, "results.csv"), p2)
    md2 = stats.markdown_compare(st2, NEW, st2, OLD, sorted(set(p2.values())), [
        "Level 3, scraper posing as a browser, one page per site, 2,642 pages. Engine step 7 = the engine benchmark 2 first",
        "measured (the engine of version 1.0); step 8 = structure-aware insertion points (engine changelog)."])
    p1 = {p["id"]: p["platform"] for p in read_csv("pages.csv")}
    st1 = stats.compute(os.path.join(V11_C1, "results.csv"), p1)
    st10 = stats.compute(os.path.join(DATA, "results.csv"))
    st10 = {"cells": {k.replace("new/", f"{OLD}/", 1): v for k, v in st10["cells"].items() if k.startswith("new/")}}
    md1 = stats.markdown_compare(st1, NEW, st10, OLD, sorted(set(p1.values())), [
        "Level 3, scraper posing as a browser, 999 pages. Engine step 7 = the new engine of version 1.0 (data/results.csv,",
        "engine \"new\"); step 8 = structure-aware insertion points (data/v1.1/corpus-1/)."])
    both = [os.path.join(V11_C1, "results.csv"), os.path.join(V11_C2, "results.csv")]
    stb = stats.compute(both, engine=NEW)
    stb["five_pipelines_combined"] = stats.combined(both, NEW)
    mdb = stats.markdown_combined(stb, st1, st2, NEW, stb["five_pipelines_combined"])
    return st1, md1, st2, md2, stb, mdb


def verify_v11():
    """Version 1.1: corpus 2 with both engines and corpus 1 with step 8, from data/v1.1/*/*.csv alone."""
    print("\nVersion 1.1: recomputing from data/v1.1/corpus-2/*.csv and data/v1.1/corpus-1/*.csv")
    pages = read_csv("pages.csv", V11_C2)
    meta2 = {p["id"]: p for p in pages}
    samp = json.load(open(os.path.join(HERE, "corpus-2", "sampling.json"), encoding="utf-8"))
    plat = defaultdict(int)
    for p in pages:
        plat[p["platform"]] += 1
    check(len(pages) == samp["pages"] and dict(sorted(plat.items())) == samp["platforms"],
          f"{len(pages)} pages in data/v1.1/corpus-2/pages.csv, per platform as in lab/corpus-2/sampling.json")
    man = [json.loads(l) for l in open(os.path.join(HERE, "corpus-2", "manifest.jsonl"), encoding="utf-8") if l.strip()]
    check(sorted((m["id"], m["sha256"]) for m in man) == sorted((p["id"], p["sha256"]) for p in pages),
          "data/v1.1/corpus-2/pages.csv lists exactly the pages (and SHA-256) of lab/corpus-2/manifest.jsonl")
    hosts = [re.sub(r"^www\.", "", re.sub(r"^https?://([^/:?#]+).*", r"\1", p["url"]).lower()) for p in pages]
    check(len(set(hosts)) == len(hosts), f"one page per host ({len(set(hosts))} hosts)")
    meta1 = {p["id"]: p for p in read_csv("pages.csv")}
    res2, res1 = read_csv("results.csv", V11_C2), read_csv("results.csv", V11_C1)
    w2, w1 = read_csv("weights.csv", V11_C2), read_csv("weights.csv", V11_C1)
    r2, r1 = read_csv("render.csv", V11_C2), read_csv("render.csv", V11_C1)
    st1, md1, st2, md2, stb, mdb = v11_blocks()
    for corpus, meta, res, w, r, eng, names in [
        ("corpus-2", meta2, res2, w2, r2, OLD, ("results-bench-2026-11.json", "results-weights-2026-11.json", "results-render-2026-11.json")),
        ("corpus-2", meta2, res2, w2, r2, NEW, ("results-bench-v1.1-corpus-2.json", "results-weights-v1.1-corpus-2.json", "results-render-v1.1-corpus-2.json")),
        ("corpus-1", meta1, res1, w1, r1, NEW, ("results-bench-v1.1-corpus-1.json", "results-weights-v1.1-corpus-1.json", "results-render-v1.1-corpus-1.json")),
    ]:
        rows = rows_by_engine(res)[eng]
        pub = load_json(names[0])
        check(same_results(aggregate(rows, meta), pub["results"]) and len({x["id"] for x in rows}) == pub["pages"],
              f"lab/{names[0]}: {corpus}, engine {eng}, every pipeline x visitor x platform cell ({len(rows)} rows)")
        check(weight_summary(by_engine(w, eng)) == load_json(names[1]), f"lab/{names[1]}: {corpus}, engine {eng}, medians and tails per level")
        rs, pubr = render_summary(by_engine(r, eng)), load_json(names[2])
        check(all(rs[v][f]["stable_pages"] == pubr["summary"][v][f]["stable_pages"] and rs[v][f]["identical"] == pubr["summary"][v][f]["identical"]
                  and rs[v][f]["differs"] == sorted(pubr["summary"][v][f]["differs"]) for v in rs for f in rs[v]),
              f"lab/{names[2]}: {corpus}, engine {eng}, render summary per level and check ({len({x['page_id'] for x in by_engine(r, eng)})} pages)")
    check(st2 == load_json("results-stats-2026-11.json"), f"lab/results-stats-2026-11.json: {len(st2['cells'])} cells (corpus 2, both engines, overall and per platform)")
    check(st1 == load_json("results-stats-v1.1-corpus-1.json"), f"lab/results-stats-v1.1-corpus-1.json: {len(st1['cells'])} cells (corpus 1, step 8, overall and per platform)")
    text = open(os.path.join(HERE, "README.md"), encoding="utf-8").read()
    m = BLOCK2.search(text)
    check(bool(m) and m.group(1) == md2, "benchmark-2 block in lab/README.md matches data/v1.1/corpus-2/results.csv")
    m = BLOCK3.search(text)
    check(bool(m) and m.group(1) == md1, "version 1.1 corpus-1 block in lab/README.md matches data/v1.1/corpus-1/results.csv and data/results.csv")
    check(stb == load_json("results-stats-v1.1-combined.json"),
          f"lab/results-stats-v1.1-combined.json: {len(stb['cells'])} cells (both corpora, step 8) and the five pipelines combined")
    for doc in DOCS:
        if not os.path.exists(doc):
            continue
        m = BLOCK4.search(open(doc, encoding="utf-8").read())
        if doc.endswith(os.path.join("lab", "README.md")) or doc.endswith("METHODOLOGY.md") or m:
            check(bool(m) and m.group(1) == mdb, f"version 1.1 both-corpora block in {os.path.relpath(doc, ROOT)} matches data/v1.1/*/results.csv")
    # the figures quoted in plain words (lab/README.md, and pissoffai.com/lab)
    c = stb["cells"]
    for p in ("fineweb", "c4", "nemotron", "dclm", "reader", "trafilatura-default", "trafilatura-recall"):
        x = c[f"{NEW}/{p}/L3-browser"]
        check(f"{x['leaks']} of {x['n']:,}" in text, f"README plain words, {p}: {x['leaks']} of {x['n']:,} pages leaking (both corpora)")
    five = stb["five_pipelines_combined"]
    s = f"{five['real_text'] * 100:.2f}% of the real words"
    check(s in text, f"README plain words, five pipelines combined: {s}")
    s = f"about {c[f'{NEW}/pilecc/L3-browser']['real_text'] * 100:.1f}% and {c[f'{NEW}/markdown/L3-browser']['real_text'] * 100:.1f}% of the words"
    check(s in text, f"README plain words, no-filter pipelines: {s}")


def v12_rows():
    """Browser-check rows per corpus, from data/v1.2/gate/*/results.csv."""
    return {"corpus-1": rows_by_engine(read_csv("results.csv", V12_C1))["gate"], "corpus-2": rows_by_engine(read_csv("results.csv", V12_C2))["gate"]}


def verify_v12():
    """Version 1.2: level 3 with the browser check, a scraper that runs no page scripts, from data/v1.2/gate/*/results.csv;
    then the browser-check client results quoted in lab/README.md, from lab/gate/results-*.json."""
    print("\nVersion 1.2: recomputing from data/v1.2/gate/corpus-1/results.csv and data/v1.2/gate/corpus-2/results.csv")
    rows = v12_rows()
    metas = {"corpus-1": {p["id"]: p for p in read_csv("pages.csv")}, "corpus-2": {p["id"]: p for p in read_csv("pages.csv", V11_C2)}}
    for c, rs in rows.items():
        pub = load_json(f"results-bench-gate-{c}.json")
        ids = {x["id"] for x in rs}
        check(same_results(aggregate(rs, metas[c]), pub["results"]) and len(ids) == pub["pages"] == len(metas[c]),
              f"lab/results-bench-gate-{c}.json: {c}, every pipeline x visitor x platform cell ({len(rs)} rows, {len(ids)} pages)")
    res = gate_rows.compute(rows)
    check(res == load_json("results-stats-gate.json"), f"lab/results-stats-gate.json: {len(res['cells'])} pipelines, both corpora and each")
    v11 = load_json("results-stats-v1.1-combined.json")["cells"]
    leaks = sum(x["both"]["leaks"] for x in res["cells"].values())
    words = sum(1 for r in rows["corpus-1"] + rows["corpus-2"] if r["variant"] == gate_rows.VARIANT and (r["real_survival"] or 0) > 0)
    check(leaks == 0 and words == 0 and len(res["cells"]) == 10, f"browser check: 0 pages leaking and 0 rows with any real word, all {len(res['cells'])} pipelines")
    check(all(x["both"]["n"] == v11[f"{NEW}/{p}/L3-browser"]["n"] for p, x in res["cells"].items()),
          "browser check: n per pipeline equals the level-3 table's n (same pages, same unprotected reference)")
    text = open(os.path.join(HERE, "README.md"), encoding="utf-8").read()
    md = "\n".join(res["markdown"])
    for doc in DOCS:
        if not os.path.exists(doc):
            continue
        m = BLOCK5.search(open(doc, encoding="utf-8").read())
        if doc.endswith(os.path.join("lab", "README.md")) or m:
            check(bool(m) and m.group(1) == md, f"browser-check block in {os.path.relpath(doc, ROOT)} matches data/v1.2/gate/*/results.csv")
    # the browser-check clients (lab/gate/README.md): what the README says against the result files
    hard = json.load(open(os.path.join(GATE_DIR, "results-hardened.json"), encoding="utf-8"))
    cl = json.load(open(os.path.join(GATE_DIR, "results-clients-hardened.json"), encoding="utf-8"))
    cont = json.load(open(os.path.join(GATE_DIR, "results-continue.json"), encoding="utf-8"))
    real = hard["real_browsers"]
    ms = sorted(b["signals"]["ms"] for b in real)
    check(all(b["verdict"] == "human" and b["layout"]["ok"] for b in real) and f"{ms[0]}-{ms[-1]} ms" in text,
          f"README browser check: {len(real)} real browsers passed as people, layout answer right, {ms[0]}-{ms[-1]} ms")
    heads = hard["headless_checks"] + list(cl["checks"])
    check(all(h["verdict"] == "automation" and h["layout"]["ok"] for h in heads),
          f"README browser check: {len(heads)} headless Chrome checks answered the layout and were judged automation")
    by = {r["client"]: r for r in cl["results"]}
    check(by["requests"]["first_page"] == "challenge" and by["puppeteer-like"]["first_page"] == "decoy-only"
          and by["stealth"]["crawl"] == {"decoy-only": {"pages": 150, "first": 1}},
          "README browser check: requests got the check page, Puppeteer-style the decoy, stealth the decoy on all 150 pages")
    s, first = cont["summary"], cont["summary"]["real_pages_first_pass"]
    check(not cont["continue_before_wait"]["pass_issued"] and first == 20
          and f"{s['real_pages']} level-3 pages in {s['passes_used']} passes" in text,
          f"README Continue client: no pass before the wait, {first} pages on the first pass, {s['real_pages']} in {s['passes_used']} passes")


def write():
    md = stats.markdown(stats.compute(os.path.join(DATA, "results.csv")))
    for doc in DOCS:
        if os.path.exists(doc):
            text = open(doc, encoding="utf-8").read()
            if BLOCK.search(text):
                text = BLOCK.sub(lambda m: START + md + END, text)
                open(doc, "w", encoding="utf-8", newline="\n").write(text)
                print("updated", os.path.relpath(doc, ROOT))
    if os.path.isdir(V11):
        _, md1, _, md2, stb, mdb = v11_blocks()
        with open(os.path.join(HERE, "results-stats-v1.1-combined.json"), "w", encoding="utf-8", newline="\n") as fh:
            json.dump(stb, fh, indent=1, sort_keys=True)
            fh.write("\n")
        print("wrote lab/results-stats-v1.1-combined.json")
        for doc in DOCS:
            if not os.path.exists(doc):
                continue
            text = open(doc, encoding="utf-8").read()
            new = BLOCK2.sub(lambda m: START2 + md2 + END2, text)
            new = BLOCK3.sub(lambda m: START3 + md1 + END3, new)
            new = BLOCK4.sub(lambda m: START4 + mdb + END4, new)
            if new != text:
                open(doc, "w", encoding="utf-8", newline="\n").write(new)
                print("updated the version 1.1 blocks in", os.path.relpath(doc, ROOT))
    if os.path.isdir(V12):
        md = "\n".join(gate_rows.compute(v12_rows())["markdown"])
        for doc in DOCS:
            if os.path.exists(doc):
                text = open(doc, encoding="utf-8").read()
                new = BLOCK5.sub(lambda m: START5 + md + END5, text)
                if new != text:
                    open(doc, "w", encoding="utf-8", newline="\n").write(new)
                    print("updated the version 1.2 block in", os.path.relpath(doc, ROOT))
    return 0


def full(argv):
    import argparse

    ap = argparse.ArgumentParser(prog="reproduce.py full")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--engine", default=os.path.join(ROOT, "engine", "hostile.ts"))
    ap.add_argument("--out", default=os.path.join(ROOT, "build"))
    ap.add_argument("--against", choices=["1.0", "1.1"], default="1.1" if os.path.isdir(V11) else "1.0",
                    help="compare with version 1.0 (engine step 7: check out its engine and pass --engine) or 1.1 (step 8)")
    a = ap.parse_args(argv)
    py = sys.executable
    corpus = os.environ.get("PA_CORPUS", "D:/tmp/pissoffai-lab/corpus")
    os.makedirs(a.out, exist_ok=True)
    run = lambda *cmd: print("$", " ".join(cmd), flush=True) or subprocess.run(cmd, check=True, cwd=ROOT)  # noqa: E731
    run(py, os.path.join(HERE, "corpus", "refetch.py"), *(["--limit", str(a.limit)] if a.limit else []))
    if not os.path.exists(a.engine):
        print(f"{a.engine} is not here (the protection engine is optional in the public repo); stopping before the engine step.\n"
              "Everything above it, and `reproduce.py verify`, works without it.")
        return 2
    vdir = os.path.join(a.out, "variants")
    if a.limit:  # a smaller corpus: the first N pages of the manifest
        sub = os.path.join(a.out, "corpus")
        os.makedirs(sub, exist_ok=True)
        ids = [json.loads(l) for l in open(os.path.join(HERE, "corpus", "manifest.jsonl"), encoding="utf-8") if l.strip()][: a.limit]
        with open(os.path.join(sub, "manifest.jsonl"), "w", encoding="utf-8", newline="\n") as fh:
            fh.writelines(json.dumps(m, sort_keys=True) + "\n" for m in ids)
        os.makedirs(os.path.join(sub, "html"), exist_ok=True)
        for m in ids:
            with open(os.path.join(corpus, "html", m["id"] + ".html"), "rb") as src, open(os.path.join(sub, "html", m["id"] + ".html"), "wb") as dst:
                dst.write(src.read())
        corpus = sub
    run("node", os.path.join(HERE, "bench", "variants.mjs"), a.engine, corpus, vdir)
    rows = os.path.join(a.out, "rows-new.jsonl")
    run(py, os.path.join(HERE, "bench", "bench.py"), vdir, os.path.join(a.out, "results-bench-new.json"), "--corpus", corpus,
        "--workers", str(a.workers), "--rows", rows)
    run(py, os.path.join(HERE, "bench", "bench.py"), vdir, os.path.join(a.out, "results-bench-traf.json"), "--corpus", corpus,
        "--workers", str(a.workers), "--rows", os.path.join(a.out, "rows-traf.jsonl"), "--pipes", "trafilatura-default,trafilatura-recall")
    with open(os.path.join(a.out, "report.md"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(tables(load_json("results-bench-main.json"), json.load(open(os.path.join(a.out, "results-bench-new.json"), encoding="utf-8"))) + "\n")
    data = os.path.join(a.out, "data")
    # the old-engine rows cannot be rebuilt without the old engine; reuse the published ones so the export is complete
    old = os.path.join(a.out, "rows-old.jsonl")
    with open(old, "w", encoding="utf-8", newline="\n") as fh:
        for r in read_csv("results.csv"):
            if r["engine"] == "old":
                fh.write(json.dumps({"id": r["page_id"], "pipe": r["pipeline"], "variant": r["variant"], "extracted_words": int(r["extracted_words"]),
                                     "final_words": int(r["final_words"]), "base_words": int(r["base_words"]), "drop": r["drop"],
                                     "real_survival": float(r["real_survival"]) if r["real_survival"] else None,
                                     "payload_share": float(r["payload_share"]) if r["payload_share"] else None, "ms": float(r["ms"])}) + "\n")
    if a.against == "1.0":  # version 1.0: engine "new" (step 7) in data/
        pub_name, pub_eng, pub_dir = "data/results.csv", "new", DATA
    else:  # version 1.1: engine step 8 on corpus 1, data/v1.1/corpus-1/
        pub_name, pub_eng, pub_dir = "data/v1.1/corpus-1/results.csv", NEW, V11_C1
    # the rebuilt rows carry the published engine label, so the statistics' fixed seeds (which include it) line up
    run(py, os.path.join(HERE, "export_data.py"), "--rows-old", old, "--rows-new", rows, "--rows-traf", os.path.join(a.out, "rows-traf.jsonl"),
        "--variants", vdir, "--out", data, "--engine", pub_eng)
    run(py, os.path.join(HERE, "bench", "stats.py"), os.path.join(data, "results.csv"), "--out", os.path.join(a.out, "results-stats.json"))

    # compare the rebuilt rows with the published ones, every field but timing
    key = lambda r: (r["engine"], r["page_id"], r["pipeline"], r["variant"])  # noqa: E731
    fields = ["extracted_words", "final_words", "base_words", "real_survival", "payload_share", "drop"]
    pub = {key(r): r for r in read_csv("results.csv", pub_dir) if r["engine"] == pub_eng}
    pub_w = [r for r in read_csv("weights.csv", pub_dir) if r.get("engine", pub_eng) == pub_eng]
    got = [r for r in read_csv("results.csv", data) if r["engine"] == pub_eng]
    diff = [k for k in map(key, got) if k not in pub]
    diff += [key(r) for r in got if key(r) in pub and any(r[f] != pub[key(r)][f] for f in fields)]
    check(not diff, f"rebuilt rows match {pub_name}: {len(got) - len(diff)} of {len(got)}" + (f"; first difference: {diff[0]}" if diff else ""))
    gw = {(r["page_id"], r["variant"]): r for r in read_csv("weights.csv", data)}
    pw = [r for r in pub_w if (r["page_id"], r["variant"]) in gw]
    wd = [r for r in pw if any(gw[(r["page_id"], r["variant"])][f] != r[f] for f in ("html_bytes", "bytes_added", "gzip_bytes_added"))]
    check(not wd, f"rebuilt page weights match {pub_name.replace('results', 'weights')} (bytes, gzip bytes): {len(pw) - len(wd)} of {len(pw)}")
    if not a.limit:
        got_st = json.load(open(os.path.join(a.out, "results-stats.json"), encoding="utf-8"))
        if a.against == "1.0":
            check(got_st == load_json("results-stats.json"), "rebuilt statistics match lab/results-stats.json")
        else:  # the rebuilt step-8 cells against the published ones (overall, not per platform)
            pub_st = load_json("results-stats-v1.1-corpus-1.json")["cells"]
            mine = {k: v for k, v in got_st["cells"].items() if k.startswith(f"{NEW}/")}
            check(mine == {k: v for k, v in pub_st.items() if k.count("/") == 2},
                  "rebuilt statistics match lab/results-stats-v1.1-corpus-1.json (overall cells)")
    print(f"\nRebuilt into {a.out}, compared with version {a.against}. Not rebuilt: the old engine's rows (see METHODOLOGY.md), "
          "corpus 2 (lab/corpus-2/build.py, then the same steps) and the render check (needs Chrome).")
    return 1 if FAIL else 0


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "verify":
        sys.exit(verify())
    if cmd == "full":
        sys.exit(full(sys.argv[2:]))
    if cmd == "write":
        sys.exit(write())
    print(__doc__)
    sys.exit(2)


if __name__ == "__main__":
    main()
