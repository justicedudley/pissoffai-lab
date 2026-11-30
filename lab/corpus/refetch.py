"""Rebuild the corpus HTML from lab/corpus/manifest.jsonl (the page list) and check every page's SHA-256.

  Common Crawl pages with offset/length: one HTTP range request each (decoded exactly as cc_fetch.py did)
  Common Crawl pages with a record id (cc_warc_scan.py): the WARC file is read from its start until that record
  sample-artist: lab/samples/artist.html (our own page, in git)
  sample-wiki-*: five Wikipedia articles saved on 2026-11-20. Wikipedia changes, so these cannot be fetched again
                 byte for byte; put the saved files in PA_SAMPLES (named wiki-<Title>.html) or leave them out.

The SHA-256 is of the page as decoded text, saved as UTF-8 (the way the collectors stored it), not of the raw bytes.

Usage: python lab/corpus/refetch.py [--check] [--limit N] [--manifest lab/corpus-2/manifest.jsonl]
       (writes to PA_CORPUS/html and PA_CORPUS/manifest.jsonl; for corpus 2 set PA_CORPUS=D:/tmp/pissoffai-lab/corpus-2)
"""

import argparse
import hashlib
import io
import json
import os
import shutil
import sys
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.environ.get("PA_CORPUS", "D:/tmp/pissoffai-lab/corpus")
SAMPLES = os.environ.get("PA_SAMPLES", os.path.join(os.path.dirname(HERE), "samples"))
UA = "pissoffai-lab/1.0 (research; corpus rebuild)"


def sha(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def by_offset(m):
    sys.path.insert(0, HERE)
    from cc_fetch import fetch  # noqa: E402  (same decoding as the original fetch)

    return fetch({"filename": m["warc"], "offset": m["offset"], "length": m["length"], "url": m["url"]})


def by_record(m):
    from warcio.archiveiterator import ArchiveIterator

    req = urllib.request.Request(f"https://data.commoncrawl.org/{m['warc']}", headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=300) as resp:
        for rec in ArchiveIterator(io.BufferedReader(resp, 1 << 20)):
            if rec.rec_headers.get_header("WARC-Record-ID") == m["record_id"]:
                return rec.content_stream().read().decode("utf-8", "replace")
    return None


def sample(m):
    name = "artist.html" if m["id"] == "sample-artist" else m["id"].replace("sample-", "") + ".html"
    p = os.path.join(SAMPLES, name)
    return open(p, encoding="utf-8", newline="").read() if os.path.exists(p) else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="only report which pages are missing or wrong")
    ap.add_argument("--limit", type=int, default=0, help="fetch at most N missing pages")
    ap.add_argument("--manifest", default=os.path.join(HERE, "manifest.jsonl"), help="page list (default: corpus 1)")
    a = ap.parse_args()
    os.makedirs(os.path.join(OUT, "html"), exist_ok=True)
    rows = [json.loads(l) for l in open(a.manifest, encoding="utf-8") if l.strip()]
    ok, missing, fetched, failed = 0, [], 0, []
    for m in rows:
        p = os.path.join(OUT, "html", m["id"] + ".html")
        if os.path.exists(p) and sha(open(p, encoding="utf-8", newline="").read()) == m["sha256"]:
            ok += 1
        else:
            missing.append(m)
    print(f"{ok} of {len(rows)} pages present with the right SHA-256, {len(missing)} missing or different")
    if not a.check:
        for m in missing[: a.limit or None]:
            html = sample(m) if m["source"] == "lab/samples" else by_offset(m) if m.get("offset") else by_record(m)
            if html is None or sha(html) != m["sha256"]:
                failed.append(m["id"])
                print(f"  could not rebuild {m['id']}" + (" (hash differs)" if html else ""), file=sys.stderr)
                continue
            with open(os.path.join(OUT, "html", m["id"] + ".html"), "w", encoding="utf-8", newline="") as fh:
                fh.write(html)
            fetched += 1
        print(f"fetched {fetched}, failed {len(failed)}")
        shutil.copyfile(a.manifest, os.path.join(OUT, "manifest.jsonl"))
    sys.exit(1 if (failed or (a.check and missing)) else 0)


if __name__ == "__main__":
    main()
