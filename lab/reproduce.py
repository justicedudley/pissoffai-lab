"""One command for every published number of the pissoffAI lab's 999-page text benchmark.

  python lab/reproduce.py verify
      Recomputes every number from data/*.csv alone (standard library only, no page HTML, no engine) and checks it
      against what we published: the results files in lab/, the tables and figures in lab/README.md, the confidence
      interval block in lab/README.md and METHODOLOGY.md (and README.md when it carries the block).
      Exits 1 on any mismatch.

  python lab/reproduce.py full [--limit N] [--workers 8] [--engine engine/hostile.ts] [--out DIR]
      Rebuilds from the pages themselves: re-fetches any missing corpus page from Common Crawl by manifest
      (lab/corpus/refetch.py), renders every engine level (lab/bench/variants.mjs, needs Node 23+ and engine/hostile.ts),
      runs the eight pipelines (lab/bench/bench.py, needs the pinned Python packages, see METHODOLOGY.md), then
      the report, the statistics and the export, all into DIR (default build/), and compares the rebuilt rows with
      data/results.csv (every field except the timing column "ms", which depends on the machine). --limit N runs
      the first N pages only (a quick check); without it the run takes about 10 minutes with 8 workers.

  python lab/reproduce.py write
      Rewrites the generated blocks (between <!-- stats:headline --> markers) from data/results.csv.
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

DATA = os.path.join(ROOT, "data")
# where the confidence-interval block is published (METHODOLOGY.md sits in lab/ on the site repo, at the root of the public repo)
DOCS = [os.path.join(HERE, "README.md"), os.path.join(HERE, "METHODOLOGY.md"), os.path.join(ROOT, "METHODOLOGY.md"), os.path.join(ROOT, "README.md")]
BLOCK = re.compile(r"<!-- stats:headline -->\n(.*?)\n?<!-- /stats:headline -->", re.S)
START, END = "<!-- stats:headline -->\n", "\n<!-- /stats:headline -->"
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

    print(f"\n{'FAILED: ' + str(len(FAIL)) + ' check(s)' if FAIL else 'All published numbers match data/*.csv.'}")
    return 1 if FAIL else 0


def write():
    md = stats.markdown(stats.compute(os.path.join(DATA, "results.csv")))
    for doc in DOCS:
        if os.path.exists(doc):
            text = open(doc, encoding="utf-8").read()
            if BLOCK.search(text):
                text = BLOCK.sub(lambda m: START + md + END, text)
                open(doc, "w", encoding="utf-8", newline="\n").write(text)
                print("updated", os.path.relpath(doc, ROOT))
    return 0


def full(argv):
    import argparse

    ap = argparse.ArgumentParser(prog="reproduce.py full")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--engine", default=os.path.join(ROOT, "engine", "hostile.ts"))
    ap.add_argument("--out", default=os.path.join(ROOT, "build"))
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
    run(py, os.path.join(HERE, "export_data.py"), "--rows-old", old, "--rows-new", rows, "--rows-traf", os.path.join(a.out, "rows-traf.jsonl"),
        "--variants", vdir, "--out", data)
    run(py, os.path.join(HERE, "bench", "stats.py"), os.path.join(data, "results.csv"), "--out", os.path.join(a.out, "results-stats.json"))

    # compare the rebuilt rows with the published ones, every field but timing
    key = lambda r: (r["engine"], r["page_id"], r["pipeline"], r["variant"])  # noqa: E731
    fields = ["extracted_words", "final_words", "base_words", "real_survival", "payload_share", "drop"]
    pub = {key(r): r for r in read_csv("results.csv") if r["engine"] == "new"}
    got = [r for r in read_csv("results.csv", data) if r["engine"] == "new"]
    diff = [k for k in map(key, got) if k not in pub]
    diff += [key(r) for r in got if key(r) in pub and any(r[f] != pub[key(r)][f] for f in fields)]
    check(not diff, f"rebuilt rows match data/results.csv: {len(got) - len(diff)} of {len(got)}" + (f"; first difference: {diff[0]}" if diff else ""))
    gw = {(r["page_id"], r["variant"]): r for r in read_csv("weights.csv", data)}
    pw = [r for r in read_csv("weights.csv") if (r["page_id"], r["variant"]) in gw]
    wd = [r for r in pw if any(gw[(r["page_id"], r["variant"])][f] != r[f] for f in ("html_bytes", "bytes_added", "gzip_bytes_added"))]
    check(not wd, f"rebuilt page weights match data/weights.csv (bytes, gzip bytes): {len(pw) - len(wd)} of {len(pw)}")
    if not a.limit:
        check(json.load(open(os.path.join(a.out, "results-stats.json"), encoding="utf-8")) == load_json("results-stats.json"),
              "rebuilt statistics match lab/results-stats.json")
    print(f"\nRebuilt into {a.out}. Not rebuilt: the old engine's rows (see METHODOLOGY.md) and the render check (needs Chrome).")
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
