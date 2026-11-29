"""Page weight and transform time per level, from <variants-dir>/weights.jsonl (written by variants.mjs), plus the
gzip-compressed bytes added (what actually crosses the wire), measured from the variant files themselves."""
import json
import statistics as st
import gzip
import os
import sys

rows = [json.loads(l) for l in open(sys.argv[1] + "/weights.jsonl", encoding="utf-8") if l.strip()]
out = {}
for v in ["L1-browser", "L2-browser", "L3-browser", "L3-search", "L5-bot"]:
    added = [r[f"{v}_added"] for r in rows]
    pct = [r[f"{v}_added"] / r["bytes"] for r in rows if r["bytes"]]
    ms = [r[f"{v}_ms"] for r in rows]
    gz = []
    for r in rows[:: max(1, len(rows) // 200)]:  # every n-th page, about 200 pages
        a = open(os.path.join(sys.argv[1], "L0", r["id"] + ".html"), "rb").read()
        b = open(os.path.join(sys.argv[1], v, r["id"] + ".html"), "rb").read()
        gz.append(len(gzip.compress(b, 6)) - len(gzip.compress(a, 6)))
    out[v] = {"median_gzip_bytes_added": int(st.median(gz)), "p90_gzip_bytes_added": int(sorted(gz)[int(len(gz) * 0.9)]),"median_bytes_added": int(st.median(added)), "p90_bytes_added": int(sorted(added)[int(len(added) * 0.9)]),
              "median_pct_of_html": round(st.median(pct) * 100, 2), "median_ms": round(st.median(ms), 3), "p99_ms": round(sorted(ms)[int(len(ms) * 0.99)], 2)}
print(json.dumps(out, indent=1))
