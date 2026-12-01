"""Write the public dataset (data/*.csv) from the benchmark's own outputs. No page HTML and no extracted text leave
this script: only page addresses in Common Crawl, hashes, labels and numbers.

  data/pages.csv    one row per corpus page: where it lives in Common Crawl and its SHA-256
  data/results.csv  one row per page x engine x pipeline x visitor: word counts, survival, payload share, drop reason
  data/weights.csv  one row per page x visitor: bytes the engine adds and how long the transform took
  data/render.csv   one row per sampled page x visitor: did the visible text, accessibility tree, screenshot change

Usage:
  python lab/export_data.py [--rows-old full-main-rows.jsonl] [--rows-new full-g-rows.jsonl]
                            [--rows-traf full-g-traf-rows.jsonl] [--variants <variants-dir>] [--render lab/results-render-noscripts.json]

Defaults point at D:/tmp/pissoffai-lab (the 2026-11-26 runs). Only the standard library is needed.
Version 1.1 (data/v1.1/corpus-1/, data/v1.1/corpus-2/): every file carries an engine column, filled from LABEL=PATH
arguments, which may repeat. Pass --manifest "" to skip pages.csv (corpus 1: same pages as data/pages.csv).
Version 1.2 (data/v1.2/gate/corpus-1/, data/v1.2/gate/corpus-2/): the browser-check rows, results.csv only (pages as in
data/pages.csv and data/v1.1/corpus-2/pages.csv):
  python lab/export_data.py --manifest "" --rows-old "" --rows-new "" --rows-traf "" --label-rows gate=<rows.jsonl> --results-only --out data/v1.2/gate/corpus-1
  python lab/export_data.py --manifest lab/corpus-2/manifest.jsonl --rows-old "" --rows-new "" --rows-traf ""     --label-rows step7=<rows> --label-rows step8=<rows> --label-variants step7=<dir> --label-variants step8=<dir>     --label-render step7=lab/results-render-2026-11.json --label-render step8=<render.json> --out data/v1.1/corpus-2
"""

import argparse
import csv
import gzip
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
LAB = os.environ.get("PA_LAB", "D:/tmp/pissoffai-lab")
VARIANTS = ["L0", "L2-browser", "L3-browser", "L3-search", "L5-bot"]
WEIGHT_VARIANTS = ["L1-browser", "L2-browser", "L3-browser", "L3-search", "L5-bot"]

PAGE_FIELDS = ["id", "url", "crawl", "warc", "offset", "length", "record_id", "sha256", "bytes", "platform", "genre", "source"]
RESULT_FIELDS = ["engine", "page_id", "pipeline", "variant", "extracted_words", "final_words", "base_words",
                 "real_survival", "payload_share", "drop", "ms"]
WEIGHT_FIELDS = ["page_id", "variant", "html_bytes", "bytes_added", "transform_ms", "gzip_bytes_added", "in_gzip_sample"]
RENDER_FIELDS = ["page_id", "platform", "words", "error", "variant", "text_same", "ax_same", "shot_same"]
WIKI = "https://en.wikipedia.org/wiki/"


def num(x):
    """Floats as repr (round-trips exactly), None as empty."""
    if x is None:
        return ""
    if isinstance(x, bool):
        return "1" if x else "0"
    return repr(x) if isinstance(x, float) else str(x)


def write(path, fields, rows):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fields, lineterminator="\n")
        w.writeheader()
        for r in rows:
            w.writerow(r)
    print(f"{os.path.relpath(path, ROOT)}: {len(rows)} rows")


def pages(manifest):
    out = []
    for line in open(manifest, encoding="utf-8"):
        if not line.strip():
            continue
        m = json.loads(line)
        url = m.get("url", "")
        if m["id"].startswith("sample-wiki-"):
            url = WIKI + m["id"][len("sample-wiki-"):]
        out.append({"id": m["id"], "url": url, "crawl": m.get("crawl", ""), "warc": m.get("warc", ""),
                    "offset": m.get("offset", ""), "length": m.get("length", ""), "record_id": m.get("record_id", ""),
                    "sha256": m["sha256"], "bytes": m["bytes"], "platform": m["platform"], "genre": m["genre"],
                    "source": {"lab/samples": "wikipedia-2026-11-20" if m["id"].startswith("sample-wiki-") else "pissoffai-sample"}.get(m["source"], m["source"])})
    return out


def results(engine, path):
    out = []
    for line in open(path, encoding="utf-8"):
        if not line.strip():
            continue
        r = json.loads(line)
        out.append({"engine": engine, "page_id": r["id"], "pipeline": r["pipe"], "variant": r["variant"],
                    "extracted_words": r["extracted_words"], "final_words": r["final_words"], "base_words": r["base_words"],
                    "real_survival": num(r["real_survival"]), "payload_share": num(r["payload_share"]), "drop": r["drop"],
                    "ms": num(r["ms"])})
    order = {v: i for i, v in enumerate(VARIANTS + ["L3-gate-noscript"])}
    out.sort(key=lambda r: (r["page_id"], r["pipeline"], order[r["variant"]]))
    return out


def weights(vdir):
    rows = [json.loads(l) for l in open(os.path.join(vdir, "weights.jsonl"), encoding="utf-8") if l.strip()]
    # weights.py measured gzip on every n-th page of weights.jsonl (about 200 pages); keep that exact sample flagged
    step = max(1, len(rows) // 200)
    sample = {r["id"] for r in rows[::step]}
    out = []
    for r in rows:
        a = len(gzip.compress(open(os.path.join(vdir, "L0", r["id"] + ".html"), "rb").read(), 6))
        for v in WEIGHT_VARIANTS:
            b = len(gzip.compress(open(os.path.join(vdir, v, r["id"] + ".html"), "rb").read(), 6))
            out.append({"page_id": r["id"], "variant": v, "html_bytes": r["bytes"], "bytes_added": r[f"{v}_added"],
                        "transform_ms": num(r[f"{v}_ms"]), "gzip_bytes_added": b - a, "in_gzip_sample": int(r["id"] in sample)})
    return out


def render(path):
    d = json.load(open(path, encoding="utf-8"))
    out = []
    for r in d["rows"]:
        if "error" in r:
            out.append({"page_id": r["id"], "platform": "", "words": "", "error": 1, "variant": "", "text_same": "", "ax_same": "", "shot_same": ""})
            continue
        st = r["stable"]
        for v in ["L1-browser", "L2-browser", "L3-browser", "L3-search"]:
            x = r[v]
            # blank = the untouched page did not render the same way twice, so this field is not compared
            out.append({"page_id": r["id"], "platform": r["platform"], "words": r["words"], "error": 0, "variant": v,
                        **{f"{f}_same": (num(bool(x[f])) if st[f] and x.get(f) is not None else "") for f in ("text", "ax", "shot")}})
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--manifest", default=os.path.join(HERE, "corpus", "manifest.jsonl"))
    ap.add_argument("--rows-old", default=os.path.join(LAB, "full-main-rows.jsonl"))
    ap.add_argument("--rows-new", default=os.path.join(LAB, "full-g-rows.jsonl"))
    ap.add_argument("--rows-traf", default=os.path.join(LAB, "full-g-traf-rows.jsonl"))
    ap.add_argument("--variants", default=os.path.join(LAB, "full-g"))
    ap.add_argument("--render", default=os.path.join(HERE, "results-render-noscripts.json"))
    ap.add_argument("--out", default=os.path.join(ROOT, "data"))
    ap.add_argument("--engine", default="new", help="engine label for --rows-new and --rows-traf")
    ap.add_argument("--label-rows", action="append", default=[], help="LABEL=rows.jsonl (version 1.1)")
    ap.add_argument("--label-variants", action="append", default=[], help="LABEL=variants-dir (version 1.1)")
    ap.add_argument("--label-render", action="append", default=[], help="LABEL=render.json (version 1.1)")
    ap.add_argument("--results-only", action="store_true", help="write results.csv only (version 1.2, the browser-check rows)")
    a = ap.parse_args()
    pairs = lambda xs: [x.split("=", 1) for x in xs]  # noqa: E731
    if a.manifest:
        write(os.path.join(a.out, "pages.csv"), PAGE_FIELDS, pages(a.manifest))
    res = (results("old", a.rows_old) if a.rows_old else []) + (results(a.engine, a.rows_new) if a.rows_new else []) +         (results(a.engine, a.rows_traf) if a.rows_traf else [])
    for label, path in pairs(a.label_rows):
        res += results(label, path)
    write(os.path.join(a.out, "results.csv"), RESULT_FIELDS, res)
    if a.results_only:
        return
    if a.label_variants:
        write(os.path.join(a.out, "weights.csv"), ["engine"] + WEIGHT_FIELDS,
              [{"engine": label, **r} for label, d in pairs(a.label_variants) for r in weights(d)])
    else:
        write(os.path.join(a.out, "weights.csv"), WEIGHT_FIELDS, weights(a.variants))
    if a.label_render:
        write(os.path.join(a.out, "render.csv"), ["engine"] + RENDER_FIELDS,
              [{"engine": label, **r} for label, path in pairs(a.label_render) for r in render(path)])
    else:
        write(os.path.join(a.out, "render.csv"), RENDER_FIELDS, render(a.render))


if __name__ == "__main__":
    main()
