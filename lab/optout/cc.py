"""Common Crawl access helpers for the opt-out study (public bucket over HTTPS, no index server needed).

The CDX index is read straight from the bucket: cluster.idx (one line per 3000-capture block, ~100 MB,
downloaded once) is binary-searched locally, then one HTTP range request reads the gzip block. This avoids
the flaky index.commoncrawl.org server. Every request: truststore certificates, timeout, retries with backoff.
"""

import bisect
import gzip
import io
import json
import os
import random
import re
import sys
import threading
import time
import urllib.request
import zlib

import truststore

truststore.inject_into_ssl()  # Windows certificate store (the bundled CA list here is stale)

UA = "pissoffAI-research/1.0 (+https://pissoffai.com/lab; hello@pissoffai.com)"
BUCKET = "https://data.commoncrawl.org/"
CRAWL = os.environ.get("PA_CRAWL", "CC-MAIN-2026-47")  # newest crawl listed in collinfo.json on 2026-11-28
WORK = os.environ.get("PA_OPTOUT", "D:/tmp/pissoffai-optout")  # raw host data stays outside git


RPS = float(os.environ.get("PA_CC_RPS", "3"))  # global cap on requests per second to the bucket
_pace = threading.Lock()
_next = [0.0]
_cool = [0.0]  # shared cool-down after a throttle answer


def _wait():
    with _pace:
        now = time.monotonic()
        t = max(now, _next[0], _cool[0])
        _next[0] = t + 1.0 / RPS
    if t > now:
        time.sleep(t - now)


def get(path, rng=None, tries=7, timeout=120):
    """GET a bucket path (optionally a byte range), paced to RPS across threads.

    CloudFront answers 403 (not 503) when it throttles an address, so 403 and 5xx both back off: a shared
    cool-down stops every thread, doubling up to 10 minutes. 404/416 are real and raise at once.
    """
    url = path if path.startswith("http") else BUCKET + path
    hdr = {"User-Agent": UA}
    if rng:
        hdr["Range"] = f"bytes={rng[0]}-{rng[1]}"
    err = None
    for i in range(tries):
        _wait()
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=hdr), timeout=timeout) as r:
                return r.read()
        except Exception as e:
            code = getattr(e, "code", None)
            if code in (404, 416):
                raise
            err = e
            pause = min(600, (30 if code == 403 else 3) * 2**i) * (0.5 + random.random())
            if code in (403, 429, 503):
                with _pace:
                    _cool[0] = max(_cool[0], time.monotonic() + pause)
                log(f"  throttled ({code}), cooling {pause:.0f}s")
            time.sleep(pause)
    raise RuntimeError(f"gave up on {url}: {err}")


class Index:
    """Local view of cluster.idx: block start keys -> (cdx file, offset, length)."""

    def __init__(self, crawl=CRAWL):
        self.crawl = crawl
        path = os.path.join(WORK, f"cluster-{crawl[8:]}.idx")
        if not os.path.exists(path):
            data = get(f"cc-index/collections/{crawl}/indexes/cluster.idx", timeout=900)
            with open(path, "wb") as fh:
                fh.write(data)
        self.keys, self.loc = [], []
        with open(path, encoding="utf-8", errors="replace") as fh:
            for line in fh:
                key, rest = line.split("\t", 1)
                f, off, ln = rest.split("\t")[:3]
                self.keys.append(key)
                self.loc.append((f, int(off), int(ln)))

    def blocks_for_prefix(self, prefix):
        """Indices of every block that can contain SURT keys starting with prefix."""
        lo = max(0, bisect.bisect_left(self.keys, prefix) - 1)
        hi = bisect.bisect_left(self.keys, prefix + "\uffff")
        return list(range(lo, hi))

    def read_block(self, i):
        f, off, ln = self.loc[i]
        raw = get(f"cc-index/collections/{self.crawl}/indexes/{f}", (off, off + ln - 1))
        text = zlib.decompress(raw, 16 + zlib.MAX_WBITS).decode("utf-8", "replace")
        out = []
        for line in text.splitlines():
            parts = line.split(" ", 2)
            if len(parts) == 3:
                try:
                    rec = json.loads(parts[2])
                except json.JSONDecodeError:
                    continue
                rec["surt"] = parts[0]
                out.append(rec)
        return out

    def lookup_host(self, surt_host):
        """All captures whose SURT key starts with '<surt_host>)' (one or two block reads)."""
        prefix = surt_host + ")"
        recs = []
        for i in self.blocks_for_prefix(prefix):
            recs += [r for r in self.read_block(i) if r["surt"].startswith(prefix)]
        return recs


def surt_host(host):
    parts = host.lower().strip(".").split(".")
    if parts and parts[0] == "www":
        parts = parts[1:]
    return ",".join(reversed(parts))


def warc_record(rec):
    """Fetch one WARC record by CDX filename/offset/length. Returns (status, headers dict lowercased, body bytes)."""
    off, ln = int(rec["offset"]), int(rec["length"])
    raw = gzip.decompress(get(rec["filename"], (off, off + ln - 1), timeout=60))
    parts = raw.split(b"\r\n\r\n", 2)
    head = parts[1].decode("latin-1", "replace") if len(parts) > 1 else ""
    body = parts[2] if len(parts) > 2 else b""
    lines = head.split("\r\n")
    m = re.match(r"HTTP/\S+\s+(\d+)", lines[0] if lines else "")
    hdrs = {}
    for l in lines[1:]:
        if ":" in l:
            k, v = l.split(":", 1)
            k = k.strip().lower()
            hdrs[k] = (hdrs[k] + ", " if k in hdrs else "") + v.strip()
    return (int(m.group(1)) if m else None), hdrs, body


def decode(body, hdrs=None):
    m = re.search(rb"charset=[\"']?([\w-]+)", (hdrs or {}).get("content-type", "").encode() + body[:2000], re.I)
    enc = (m.group(1).decode() if m else "utf-8").lower()
    try:
        return body.decode(enc, "replace")
    except LookupError:
        return body.decode("utf-8", "replace")


_lock = threading.Lock()


def log(*a):
    with _lock:
        print(*a, file=sys.stderr, flush=True)
