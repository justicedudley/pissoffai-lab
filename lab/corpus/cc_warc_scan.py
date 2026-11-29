"""Corpus top-up for custom-domain sites: stream the first part of a few random WARC files from one crawl
(a single HTTP range request each), detect the site platform from its HTML, keep English artist /
photography / writing pages. This is how WordPress (self-hosted) and custom-domain Squarespace/Wix/Webflow
pages enter the corpus; the CDX index cannot find them by host name.

Usage: python lab/corpus/cc_warc_scan.py <n_warcs> <mb_per_warc> [per_platform_cap]
"""

import gzip
import hashlib
import io
import json
import os
import random
import re
import sys
import urllib.request

import truststore
from warcio.archiveiterator import ArchiveIterator

truststore.inject_into_ssl()
sys.path.insert(0, os.path.dirname(__file__))
from cc_fetch import genre  # noqa: E402

CRAWL = "CC-MAIN-2026-43"
OUT = os.environ.get("PA_CORPUS", "D:/tmp/pissoffai-lab/corpus")
UA = "pissoffai-lab/0.2 (research; corpus sampling)"
SIGNS = [  # first match wins; order matters (a Squarespace site can mention WordPress)
    ("squarespace", r"static1\.squarespace\.com|<!-- This is Squarespace\. -->"),
    ("wix", r"static\.parastorage\.com|content=\"Wix\.com Website Builder\""),
    ("webflow", r"data-wf-site=|\.webflow\.(?:com|io)"),
    ("cargo", r"\.cargo\.site|cargocollective\.com"),
    ("carrd", r"carrd\.co"),
    ("wordpress", r"content=\"WordPress|/wp-content/|/wp-includes/"),
]


class Limited(io.RawIOBase):
    def __init__(self, resp):
        self.resp = resp

    def readable(self):
        return True

    def readinto(self, b):
        try:
            data = self.resp.read(len(b))
        except Exception:
            data = b""
        b[: len(data)] = data
        return len(data)


def main(n_warcs, mb, cap):
    rng = random.Random(20261126 + int(os.environ.get("PA_SEED", "0")))  # PA_SEED: a new set of WARC files
    paths_url = f"https://data.commoncrawl.org/crawl-data/{CRAWL}/warc.paths.gz"
    paths = gzip.decompress(urllib.request.urlopen(urllib.request.Request(paths_url, headers={"User-Agent": UA})).read()).decode().split()
    picks = rng.sample(paths, n_warcs)
    man_path = os.path.join(OUT, "manifest-warc.jsonl")
    done = {json.loads(l)["id"] for l in open(man_path, encoding="utf-8")} if os.path.exists(man_path) else set()
    counts = {}
    hosts = set()
    with open(man_path, "a", encoding="utf-8") as man:
        for w in picks:
            req = urllib.request.Request(f"https://data.commoncrawl.org/{w}", headers={"User-Agent": UA, "Range": f"bytes=0-{mb * 1024 * 1024}"})
            resp = urllib.request.urlopen(req, timeout=300)
            seen = 0
            try:
                for rec in ArchiveIterator(io.BufferedReader(Limited(resp), 1 << 20)):
                    if rec.rec_type != "response":
                        continue
                    ctype = rec.http_headers.get_header("Content-Type") if rec.http_headers else ""
                    if "html" not in (ctype or ""):
                        continue
                    seen += 1
                    url = rec.rec_headers.get_header("WARC-Target-URI")
                    host = re.sub(r"^https?://([^/]+).*", r"\1", url).lower()
                    body = rec.content_stream().read()
                    if host in hosts or len(body) > 3_000_000:
                        continue
                    html = body.decode("utf-8", "replace")
                    m = re.search(r"<html[^>]*\blang=[\"']?([a-zA-Z-]+)", html[:5000])
                    if m and not m.group(1).lower().startswith("en"):  # English pages only (lang attribute)
                        continue
                    plat = next((p for p, rx in SIGNS if re.search(rx, html[:400000])), None)
                    if not plat or counts.get(plat, 0) >= cap:
                        continue
                    g = genre(html)
                    if not g:
                        continue
                    sha = hashlib.sha256(html.encode("utf-8")).hexdigest()
                    pid = f"{plat}-{sha[:12]}"
                    if pid in done:
                        continue
                    with open(os.path.join(OUT, "html", pid + ".html"), "w", encoding="utf-8", newline="") as fh:
                        fh.write(html)
                    man.write(json.dumps({"id": pid, "platform": plat, "genre": g, "source": "commoncrawl-warc-scan", "crawl": CRAWL,
                                          "host_type": "custom-domain", "url": url, "warc": w,
                                          "record_id": rec.rec_headers.get_header("WARC-Record-ID"), "sha256": sha}) + "\n")
                    done.add(pid)
                    hosts.add(host)
                    counts[plat] = counts.get(plat, 0) + 1
            except Exception as e:  # the range ends mid-record: expected
                print(f"  {w.split('/')[-1]}: stopped ({type(e).__name__})")
            print(f"{w.split('/')[-1]}: {seen} HTML responses, totals {counts}", flush=True)


if __name__ == "__main__":
    main(int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]) if len(sys.argv) > 3 else 200)
