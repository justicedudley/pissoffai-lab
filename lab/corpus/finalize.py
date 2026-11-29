"""Step 3 of the corpus: merge the per-source manifests, re-check every file's SHA-256, apply the strict
genre rule (artist / photography / writing pages only), and write:
  <corpus>/manifest.jsonl     the benchmark's page list (what bench.py and variants.mjs read)
  lab/corpus/manifest.jsonl   the same list, committed: crawl, WARC file, offset/length or record id, SHA-256

Usage: python lab/corpus/finalize.py
"""

import hashlib
import json
import os
import re
from collections import Counter

OUT = os.environ.get("PA_CORPUS", "D:/tmp/pissoffai-lab/corpus")
HERE = os.path.dirname(__file__)
# Strict rule: generic words ("blog", "photos", "gallery", "published") do not count; a page needs 6+ points,
# title hits count 5. Ties go to the first genre listed.
STRICT = {
    "art": r"\b(artists?|paintings?|painter|illustrat\w+|sculpt\w+|ceramic\w*|portfolio|exhibitions?|drawings?|printmak\w+|artworks?|watercolou?rs?|oil on canvas|mixed media)\b",
    "photo": r"\b(photograph(y|er|ers|s)|weddings?|portraits?|darkroom|35mm|elopements?|headshots?)\b",
    "writing": r"\b(poems?|poetry|poets?|essays?|novels?|novelist|short stor(y|ies)|writers?|fiction|memoir|manuscripts?|literary)\b",
}


def strict_genre(html):
    t = re.sub(r"<(script|style)[\s\S]*?</\1>|<[^>]+>", " ", html, flags=re.I).lower()
    title = (re.search(r"<title[^>]*>([\s\S]*?)</title>", html, re.I) or [None, ""])[1].lower()
    scores = {g: len(re.findall(p, title)) * 5 + len(re.findall(p, t)) for g, p in STRICT.items()}
    g, s = max(scores.items(), key=lambda kv: kv[1])
    return g if s >= 6 else None


def main():
    rows, rejected = [], Counter()
    for m in ["manifest-cc.jsonl", "manifest-warc.jsonl", "manifest-samples.jsonl"]:
        p = os.path.join(OUT, m)
        if not os.path.exists(p):
            continue
        for line in open(p, encoding="utf-8"):
            if not line.strip():
                continue
            r = json.loads(line)
            path = os.path.join(OUT, "html", r["id"] + ".html")
            try:
                html = open(path, encoding="utf-8", newline="").read()
            except OSError:
                rejected["unreadable (still being written?)"] += 1
                continue
            if hashlib.sha256(html.encode("utf-8")).hexdigest() != r["sha256"]:
                rejected["hash mismatch"] += 1
                continue
            g = r["genre"] if r["platform"] == "samples" else strict_genre(html)
            if not g:
                rejected[f"genre ({r['platform']})"] += 1
                continue
            r["genre"] = g
            r["bytes"] = len(html.encode("utf-8"))
            rows.append(r)
    rows.sort(key=lambda r: r["id"])
    for path in (os.path.join(OUT, "manifest.jsonl"), os.path.join(HERE, "manifest.jsonl")):
        with open(path, "w", encoding="utf-8", newline="\n") as fh:
            for r in rows:
                fh.write(json.dumps(r, sort_keys=True) + "\n")
    print(f"{len(rows)} pages", dict(Counter(r["platform"] for r in rows)), dict(Counter(r["genre"] for r in rows)))
    print("rejected", dict(rejected))


if __name__ == "__main__":
    main()
