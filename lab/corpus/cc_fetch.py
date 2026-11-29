"""Step 2 of the corpus: fetch sampled captures from Common Crawl WARC files (HTTP range requests on
data.commoncrawl.org), keep English artist / photography / writing pages, write HTML + manifest.

At most 2 pages per host, fixed seed. The HTML stays outside git (PA_CORPUS); the manifest records the crawl,
WARC filename, offset, length and SHA-256 of every page so the corpus can be rebuilt byte for byte.

Usage: python lab/corpus/cc_fetch.py [per_platform_target] [platform ...]
"""

import gzip
import hashlib
import io
import json
import os
import random
import re
import sys
import time
import urllib.request
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor

import truststore

sys.path.insert(0, os.path.dirname(__file__))

truststore.inject_into_ssl()

OUT = os.environ.get("PA_CORPUS", "D:/tmp/pissoffai-lab/corpus")
UA = "pissoffai-lab/0.2 (research; corpus sampling)"
GENRES = {
    "art": r"\b(artist|painting|paintings|illustrat\w+|sculpture|ceramic\w*|portfolio|exhibition|gallery|drawings?|printmak\w+|studio|commissions?|artwork)\b",
    "photo": r"\b(photograph\w*|photos?|wedding|portraits?|shoot|camera|prints)\b",
    "writing": r"\b(poems?|poetry|essays?|novel|stories|writer|author|fiction|memoir|blog|chapter|published)\b",
}


def fetch(rec, tries=5):
    url = f"https://data.commoncrawl.org/{rec['filename']}"
    off, ln = int(rec["offset"]), int(rec["length"])
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Range": f"bytes={off}-{off + ln - 1}"})
            with urllib.request.urlopen(req, timeout=60) as r:
                raw = gzip.decompress(r.read())
            # WARC record: WARC headers, blank line, HTTP headers, blank line, body
            parts = raw.split(b"\r\n\r\n", 2)
            http_head, body = parts[1], parts[2]
            m = re.search(rb"charset=([\w-]+)", http_head + body[:2000], re.I)
            enc = (m.group(1).decode() if m else "utf-8").lower()
            try:
                return body.decode(enc, "replace")
            except LookupError:
                return body.decode("utf-8", "replace")
        except Exception as e:
            time.sleep(2 * (i + 1))
            err = e
    print(f"  fail {rec['url']}: {err}", file=sys.stderr)
    return None


def genre(html):
    from finalize import strict_genre  # the strict rule decides; the loose one below is kept for reference

    return strict_genre(html)


def loose_genre(html):
    t = re.sub(r"<(script|style)[\s\S]*?</\1>|<[^>]+>", " ", html, flags=re.I).lower()
    title = (re.search(r"<title[^>]*>([\s\S]*?)</title>", html, re.I) or [None, ""])[1].lower()
    scores = {g: len(re.findall(p, title)) * 5 + len(re.findall(p, t)) for g, p in GENRES.items()}
    g, s = max(scores.items(), key=lambda kv: kv[1])
    return g if s >= 3 else None


def main(target, only):
    rng = random.Random(20261126)
    os.makedirs(os.path.join(OUT, "html"), exist_ok=True)
    manifest_path = os.path.join(OUT, "manifest-cc.jsonl")
    done = set()
    done_urls = set()
    if os.path.exists(manifest_path):
        recs_done = [json.loads(l) for l in open(manifest_path, encoding="utf-8") if l.strip()]
        done = {r["id"] for r in recs_done}
        done_urls = {r["url"] for r in recs_done}
    files = sorted(f for f in os.listdir(os.path.join(OUT, "cc")) if f.startswith("candidates-"))
    if only:
        files = [f for f in files if f[len("candidates-") : -len(".jsonl")].split("-r")[0] in only]
    for f in files:
        recs = [json.loads(l) for l in open(os.path.join(OUT, "cc", f), encoding="utf-8")]
        platform = recs[0]["platform"] if recs else f
        by_host = defaultdict(list)
        for r in recs:
            host = re.sub(r"^https?://([^/]+).*", r"\1", r["url"]).lower()
            if not re.search(r"\.(css|js|xml|txt|json|jpg|png|pdf)(\?|$)", r["url"]):
                by_host[host].append(r)
        pool = []
        for host in sorted(by_host):
            caps = by_host[host]
            rng.shuffle(caps)
            pool += [c for c in caps if c["url"] not in done_urls][:2]
        rng.shuffle(pool)
        kept = 0  # resume: count only earlier pages that pass the current (strict) genre rule
        for i in done:
            if i.startswith(platform + "-"):
                with open(os.path.join(OUT, "html", i + ".html"), encoding="utf-8") as fh:
                    kept += bool(genre(fh.read()))
        print(f"{platform}: {len(recs)} captures, {len(by_host)} hosts, pool {len(pool)}, already {kept}")
        i = 0
        with ThreadPoolExecutor(4) as ex, open(manifest_path, "a", encoding="utf-8") as man:
            while kept < target and i < len(pool):
                batch = pool[i : i + 16]
                i += 16
                for rec, html in zip(batch, ex.map(fetch, batch)):
                    if not html or kept >= target or len(html) > 3_000_000:
                        continue
                    sha = hashlib.sha256(html.encode("utf-8")).hexdigest()
                    pid = f"{platform}-{sha[:12]}"
                    g = genre(html)
                    if pid in done or not g:
                        continue
                    with open(os.path.join(OUT, "html", pid + ".html"), "w", encoding="utf-8", newline="") as fh:
                        fh.write(html)
                    man.write(json.dumps({"id": pid, "platform": platform, "genre": g, "source": "commoncrawl", "crawl": "CC-MAIN-2026-43",
                                          "url": rec["url"], "timestamp": rec["timestamp"], "warc": rec["filename"],
                                          "offset": rec["offset"], "length": rec["length"], "sha256": sha}) + "\n")
                    done.add(pid)
                    kept += 1
                time.sleep(0.5)
        print(f"  {platform}: kept {kept}")


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 200, sys.argv[2:])
