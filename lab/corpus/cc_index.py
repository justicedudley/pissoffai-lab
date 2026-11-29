"""Step 1 of the corpus: list candidate pages from the Common Crawl CDX index (one crawl, fixed seed).

Hosted-platform subdomains stand in for customer sites (same platform HTML as custom domains).
Polite: sequential requests, a pause between calls, backoff on 5xx. Output: candidates-<platform>.jsonl.

Usage: python lab/corpus/cc_index.py [platform ...]
"""

import json
import os
import random
import sys
import time
import urllib.parse
import urllib.request

import truststore

truststore.inject_into_ssl()  # Windows certificate store (the bundled CA list here is stale)

CRAWL = "CC-MAIN-2026-43"
OUT = os.environ.get("PA_CORPUS", "D:/tmp/pissoffai-lab/corpus")
UA = "pissoffai-lab/0.2 (research; corpus sampling)"
PLATFORMS = {
    "cargo": "*.cargo.site",
    "carrd": "*.carrd.co",
    "wix": "*.wixsite.com",
    "webflow": "*.webflow.io",
    "wordpress": "*.wordpress.com",
    "squarespace": "*.squarespace.com",
    "plain-neocities": "*.neocities.org",
    "plain-github": "*.github.io",
    "blogger": "*.blogspot.com",
}
PAGES_PER_PLATFORM = int(os.environ.get("PA_PAGES", "4"))  # random CDX index pages (each ~3000 captures)
ROUND = os.environ.get("PA_ROUND", "")  # a second round (new seed, new file) tops up platforms that came up short


def get(url, tries=8):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=120) as r:
                return r.read().decode("utf-8", "replace")
        except Exception as e:  # 503/504 are routine on the public index
            code = getattr(e, "code", None)
            if code == 404:
                return ""
            wait = min(60, 5 * 2**i)
            print(f"  retry {i + 1} in {wait}s ({e})", file=sys.stderr)
            time.sleep(wait)
    raise RuntimeError(f"gave up: {url}")


def main(names):
    rng = random.Random(20261126 + (int(ROUND) if ROUND else 0))
    api = f"https://index.commoncrawl.org/{CRAWL}-index"
    for name in names:
        pattern = PLATFORMS[name]
        q = {"url": pattern, "output": "json"}
        path = os.path.join(OUT, "cc", f"candidates-{name}{'-r' + ROUND if ROUND else ''}.jsonl")
        if os.path.exists(path) and os.path.getsize(path) > 0:
            print(f"{name}: already sampled, skipping")
            continue
        for _ in range(6):  # the index sometimes returns a truncated body
            try:
                n = json.loads(get(f"{api}?{urllib.parse.urlencode(q)}&showNumPages=true"))["pages"]
                break
            except json.JSONDecodeError:
                time.sleep(30)
        else:
            print(f"{name}: index unavailable, skipped")
            continue
        picks = sorted(rng.sample(range(n), min(PAGES_PER_PLATFORM, n)))
        kept = 0
        with open(path, "w", encoding="utf-8") as fh:
            for p in picks:
                time.sleep(3)
                url = f"{api}?{urllib.parse.urlencode(q)}&page={p}&filter==status:200&filter==mime-detected:text/html&filter=languages:eng"
                for line in get(url).splitlines():
                    if line.startswith("{") and line.endswith("}"):
                        try:
                            rec = json.loads(line)
                        except json.JSONDecodeError:
                            continue
                        rec["platform"], rec["cdx_page"] = name, p
                        fh.write(json.dumps(rec) + "\n")
                        kept += 1
        print(f"{name}: {n} index pages, sampled {picks}, {kept} captures -> {path}")


if __name__ == "__main__":
    main(sys.argv[1:] or list(PLATFORMS))
