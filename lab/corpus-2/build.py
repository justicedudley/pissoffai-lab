"""Corpus 2 (benchmark 2026-11): a larger, platform-stratified sample from a newer Common Crawl crawl.

Same page rule as corpus 1 (lab/corpus/): English artist / photography / writing pages, strict genre rule
(lab/corpus/finalize.py strict_genre). Differences: crawl CC-MAIN-2026-47, at most ONE page per host (results are
per site), no host that is in corpus 1, English decided by fastText lid.176 (en >= 0.65 on the page's visible text)
on top of the CDX language field, a per-platform target, and Blogger custom domains detected in the WARC scan.

  index     list captures from the CDX index for hosted-platform subdomains (status 200, HTML, CDX language eng)
  fetch     per platform: hosts in a fixed-seed order, up to 2 captures tried per host, at most 1 page kept per host
  scan N    custom domains: stream the first N WARC files of a fixed random order, detect the platform from the
            HTML, cache the candidates per WARC file
  fill      fill each platform's remaining target from the scan candidates, in WARC order, one page per host
  finalize  re-check every SHA-256, genre and language; write the manifests and lab/corpus-2/sampling.json

The HTML stays outside git (PA_CORPUS, default D:/tmp/pissoffai-lab/corpus-2). Every page is stored as decoded by
lab/corpus/cc_fetch.py fetch() from its WARC offset/length, so `lab/corpus/refetch.py --manifest
lab/corpus-2/manifest.jsonl` rebuilds it byte for byte.

Usage: python lab/corpus-2/build.py index [platform ...]|fetch|scan N|fill|finalize
"""

import gzip
import hashlib
import json
import os
import random
import re
import sys
import time
import urllib.request
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor

import truststore

truststore.inject_into_ssl()
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "corpus"))
from cc_fetch import fetch as fetch_once  # noqa: E402  (same decoding as corpus 1 and refetch.py)
from finalize import strict_genre  # noqa: E402

CRAWL = "CC-MAIN-2026-47"
SEED = 20261129
OUT = os.environ.get("PA_CORPUS", "D:/tmp/pissoffai-lab/corpus-2")
LID = os.environ.get("PA_LID", "D:/tmp/pissoffai-lab/models/lid.176.bin")
UA = "pissoffai-lab/1.1 (research; corpus sampling)"
TARGET = {"wordpress": 400, "squarespace": 400, "wix": 400, "carrd": 400, "cargo": 400, "webflow": 400, "blogger": 400,
          "plain-neocities": 150, "plain-github": 150}
HOSTED = {"cargo": "*.cargo.site", "carrd": "*.carrd.co", "wix": "*.wixsite.com", "webflow": "*.webflow.io",
          "wordpress": "*.wordpress.com", "squarespace": "*.squarespace.com", "plain-neocities": "*.neocities.org",
          "plain-github": "*.github.io", "blogger": "*.blogspot.com"}
INDEX_PAGES = {"plain-github": 60, "blogger": 400}  # random CDX index pages; every other platform: all of them
SCANNED = ("wordpress", "squarespace", "wix", "webflow", "cargo", "carrd", "blogger")
SIGNS = [  # corpus 1's signatures (first match wins) plus Blogger's generator tag
    ("squarespace", r"static1\.squarespace\.com|<!-- This is Squarespace\. -->"),
    ("wix", r"static\.parastorage\.com|content=\"Wix\.com Website Builder\""),
    ("webflow", r"data-wf-site=|\.webflow\.(?:com|io)"),
    ("cargo", r"\.cargo\.site|cargocollective\.com"),
    ("carrd", r"carrd\.co"),
    ("blogger", r"content=['\"]blogger['\"]\s+name=['\"]generator|name=['\"]generator['\"]\s+content=['\"]blogger['\"]|www\.blogger\.com/static/v1/"),
    ("wordpress", r"content=\"WordPress|/wp-content/|/wp-includes/"),
]
SKIP_URL = re.compile(r"\.(css|js|xml|txt|json|jpe?g|png|gif|svg|webp|pdf|ico|woff2?|mp4|zip)(\?|$)", re.I)
SUBDOMAIN = re.compile(r"\.(blogspot|wordpress|squarespace|wixsite|webflow|carrd|cargo)\.")
_lid = None


def fetch(c, rounds=4):
    """cc_fetch.fetch with long pauses between rounds: data.commoncrawl.org answers 403/503 when it is busy."""
    for i in range(rounds):
        html = fetch_once(c)
        if html is not None:
            return html
        time.sleep(30 * (i + 1))
    return None


def host_of(url):
    return re.sub(r"^www\.", "", re.sub(r"^https?://([^/:?#]+).*", r"\1", url).lower())


def visible_text(html):
    return re.sub(r"\s+", " ", re.sub(r"<(script|style)[\s\S]*?</\1>|<[^>]+>", " ", html, flags=re.I)).strip()


def english(html):
    global _lid
    if _lid is None:
        import fasttext
        _lid = fasttext.load_model(LID)
    t = visible_text(html)[:20000]
    if not t:
        return False
    labels, scores = _lid.predict(t, k=1)
    return labels[0] == "__label__en" and scores[0] >= 0.65


def keep(html):
    """The page rule: size limit, strict genre, English. Returns the genre or None."""
    if not html or len(html) > 3_000_000:
        return None
    g = strict_genre(html)
    return g if g and english(html) else None


def corpus1_hosts():
    p = os.path.join(os.path.dirname(HERE), "corpus", "manifest.jsonl")
    rows = [json.loads(l) for l in open(p, encoding="utf-8") if l.strip()]
    return {host_of(r["url"]) for r in rows if r.get("url")}


def get(url, tries=10):
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=120) as r:
                return r.read().decode("utf-8", "replace")
        except Exception as e:  # 503/504 and a bad-certificate backend are routine on the public index
            if getattr(e, "code", None) == 404:
                return ""
            wait = min(120, 5 * 2**i)
            print(f"  retry {i + 1} in {wait}s ({str(e)[:80]})", file=sys.stderr, flush=True)
            time.sleep(wait)
    raise RuntimeError(f"gave up: {url}")


def cluster():
    """The CDX index's own block list (cluster.idx), read from data.commoncrawl.org. A CDX server "page" is one of
    these blocks, so reading block k of a query here returns what the server returns for page=k. Used instead of
    index.commoncrawl.org, which refused connections for long stretches during this run."""
    path = os.path.join(OUT, "cluster.idx")
    if not os.path.exists(path):
        url = f"https://data.commoncrawl.org/cc-index/collections/{CRAWL}/indexes/cluster.idx"
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=600) as r:
            data = r.read()
        open(path, "wb").write(data)
    rows = [l.split("\t") for l in open(path, encoding="utf-8").read().splitlines() if l]
    return [r[0].split(" ")[0] for r in rows], rows


def query_blocks(pattern, keys):
    """Blocks of a domain query (*.example.com): every block that can hold a key starting with 'com,example)' or 'com,example,'."""
    prefix = ",".join(reversed(pattern.lstrip("*.").split(".")))
    import bisect
    lo = max(0, bisect.bisect_left(keys, prefix) - 1)  # the block before the first match can hold the first lines
    hi = bisect.bisect_left(keys, prefix + "-")  # '-' sorts after ')' and ','
    return prefix, lo, hi


def read_block(row, prefix, tries=10):
    _, cdx, off, ln, _ = row
    url = f"https://data.commoncrawl.org/cc-index/collections/{CRAWL}/indexes/{cdx}"
    off, ln = int(off), int(ln)
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Range": f"bytes={off}-{off + ln - 1}"})
            with urllib.request.urlopen(req, timeout=120) as r:
                text = gzip.decompress(r.read()).decode("utf-8", "replace")
            break
        except Exception as e:
            print(f"  retry {i + 1} ({str(e)[:60]})", file=sys.stderr, flush=True)
            time.sleep(min(60, 5 * 2**i))
    else:
        raise RuntimeError(f"gave up: {cdx} {off}")
    out = []
    for line in text.splitlines():
        key, _, rest = line.partition(" ")
        if not (key.startswith(prefix + ")") or key.startswith(prefix + ",")):
            continue
        try:
            ts, _, js = rest.partition(" ")
            r = json.loads(js) | {"timestamp": ts}
        except json.JSONDecodeError:
            continue
        # the CDX server filters used for corpus 1: status 200, detected MIME text/html, language field contains eng
        if r.get("status") == "200" and r.get("mime-detected") == "text/html" and "eng" in (r.get("languages") or ""):
            out.append(r)
    return out


def index(names=None):
    os.makedirs(os.path.join(OUT, "cc"), exist_ok=True)
    keys, rows = cluster()
    for name, pattern in HOSTED.items():
        if names and name not in names:
            continue
        path = os.path.join(OUT, "cc", f"candidates-{name}.jsonl")
        if os.path.exists(path + ".done"):
            continue
        prefix, lo, hi = query_blocks(pattern, keys)
        n = hi - lo
        picks = sorted(random.Random(f"{SEED}:index:{name}").sample(range(n), min(INDEX_PAGES.get(name, n), n)))
        with ThreadPoolExecutor(4) as ex:
            blocks = list(ex.map(lambda p: read_block(rows[lo + p], prefix), picks))
        with open(path, "w", encoding="utf-8") as fh:
            for p, recs in zip(picks, blocks):
                recs = [{k: r.get(k) for k in ("url", "timestamp", "filename", "offset", "length", "languages")} | {"cdx_page": p} for r in recs]
                fh.write("".join(json.dumps(r) + "\n" for r in recs) or json.dumps({"cdx_page": p, "empty": True}) + "\n")
        with open(path + ".done", "w") as fh:
            json.dump({"index_pages_total": n, "index_pages_read": len(picks), "picks": picks}, fh)
        print(f"{name}: {n} index pages, read {len(picks)}", flush=True)


def page_row(platform, genre, source, c, html, **extra):
    sha = hashlib.sha256(html.encode("utf-8")).hexdigest()
    pid = f"{platform}-{sha[:12]}"
    with open(os.path.join(OUT, "html", pid + ".html"), "w", encoding="utf-8", newline="") as fh:
        fh.write(html)
    return {"id": pid, "platform": platform, "genre": genre, "source": source, "crawl": CRAWL, "url": c["url"],
            "timestamp": c.get("timestamp", ""), "warc": c["filename"], "offset": str(c["offset"]), "length": str(c["length"]),
            "sha256": sha, "bytes": len(html.encode("utf-8")), **extra}


def fetch_platform(name, excl, used, tries_per_host=2, workers=6):
    recs = [json.loads(l) for l in open(os.path.join(OUT, "cc", f"candidates-{name}.jsonl"), encoding="utf-8") if l.strip()]
    by_host = defaultdict(list)
    for r in recs:
        if r.get("url") and not SKIP_URL.search(r["url"]):
            by_host[host_of(r["url"])].append(r)
    hosts = sorted(h for h in by_host if h not in excl)
    random.Random(f"{SEED}:fetch:{name}").shuffle(hosts)
    for h in hosts:
        caps = sorted(by_host[h], key=lambda r: (r["url"], r["timestamp"]))
        random.Random(f"{SEED}:{h}").shuffle(caps)
        by_host[h] = caps[:tries_per_host]
    rows = []
    st = Counter(hosts_in_index=len(by_host), hosts_excluded_corpus1=len(by_host) - len(hosts))

    # outcome cache, so a restarted run does not fetch again: capture -> rejected (null) or the kept page's genre
    cache_path = os.path.join(OUT, f"fetch-cache-{name}.jsonl")
    cache = {}
    if os.path.exists(cache_path):
        for l in open(cache_path, encoding="utf-8"):
            try:
                d = json.loads(l)
                cache[d["k"]] = d["g"]
            except (json.JSONDecodeError, KeyError):
                pass
    cache_fh = open(cache_path, "a", encoding="utf-8")
    lock = __import__("threading").Lock()

    def try_host(h):
        fetched = failed = 0
        for c in by_host[h]:
            k = f"{c['filename']}:{c['offset']}"
            if k in cache and cache[k] is None:
                continue
            html = fetch(c)
            fetched += 1
            if html is None:  # not cached: a failed fetch is tried again on a later run
                failed += 1
                continue
            g = keep(html)
            with lock:
                cache_fh.write(json.dumps({"k": k, "g": g}) + "\n")
                cache_fh.flush()
            if g:
                return h, c, html, g, fetched, failed
        return h, None, None, None, fetched, failed

    i = 0
    window = 16 * workers  # a sliding window: one slow host does not hold up the others
    with ThreadPoolExecutor(workers) as ex:
        futs = {}
        while len(rows) < TARGET[name] and i < len(hosts):
            for j in range(i, min(len(hosts), i + window)):
                if j not in futs:
                    futs[j] = ex.submit(try_host, hosts[j])
            h, c, html, g, fetched, failed = futs.pop(i).result()  # consumed in the fixed host order
            i += 1
            st["captures_fetched"] += fetched
            st["fetch_failed"] += failed
            if c is not None and h not in used:
                rows.append(page_row(name, g, "commoncrawl", c, html))
                used.add(h)
            if i % 240 == 0:
                print(f"  {name}: tried {i}/{len(hosts)} hosts, kept {len(rows)}", flush=True)
        for f in futs.values():
            f.cancel()
    cache_fh.close()
    st.update(hosts_tried=i, hosts_eligible=len(hosts), kept=len(rows))
    return rows, dict(st)


def cmd_fetch(names=None):
    """One platform at a time per process (platform host sets are disjoint, so platforms can run in parallel)."""
    os.makedirs(os.path.join(OUT, "html"), exist_ok=True)
    excl = corpus1_hosts()
    for name in HOSTED:
        man = os.path.join(OUT, f"manifest-cc-{name}.jsonl")
        if (names and name not in names) or os.path.exists(man):
            continue
        rows, st = fetch_platform(name, excl, set(), workers=int(os.environ.get("PA_FETCH_WORKERS", "10")))
        with open(man + ".tmp", "w", encoding="utf-8") as fh:
            fh.write("".join(json.dumps(r) + "\n" for r in rows))
            fh.write(json.dumps({"_stats": st}) + "\n")
        os.replace(man + ".tmp", man)
        print(f"{name}: {st}", flush=True)


def cc_rows():
    """The index-route pages of every platform, and the per-platform sampling counts."""
    rows, stats = [], {}
    for name in HOSTED:
        for l in open(os.path.join(OUT, f"manifest-cc-{name}.jsonl"), encoding="utf-8"):
            r = json.loads(l)
            if "_stats" in r:
                stats[name] = r["_stats"]
            else:
                rows.append(r)
    return rows, stats


def scan_warc(w):
    """Candidates in one WARC file: the first page per host whose platform is detected and that passes the page rule."""
    from warcio.archiveiterator import ArchiveIterator

    out = os.path.join(OUT, "scan", w.split("/")[-1] + ".jsonl")
    if os.path.exists(out):
        return out
    try:
        import psutil
        psutil.Process().nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
    except Exception:
        pass
    local = download(w)
    if not local:
        return None
    for attempt in range(1):
        cands, hosts, seen = [], set(), 0
        try:
            resp = open(local, "rb")
            it = ArchiveIterator(resp)
            for rec in it:
                if rec.rec_type != "response" or not rec.http_headers:
                    continue
                if "html" not in (rec.http_headers.get_header("Content-Type") or "") or rec.http_headers.get_statuscode() != "200":
                    continue
                seen += 1
                url = rec.rec_headers.get_header("WARC-Target-URI")
                host = host_of(url)
                if host in hosts:
                    continue
                body = rec.content_stream().read()
                if len(body) > 3_000_000:
                    continue
                head = body[:400000].decode("utf-8", "replace")
                plat = next((p for p, rx in SIGNS if re.search(rx, head)), None)
                if not plat or not keep(body.decode("utf-8", "replace")):
                    continue
                hosts.add(host)
                it.read_to_end(rec)
                cands.append({"platform": plat, "url": url, "host": host, "filename": w,
                              "offset": it.get_record_offset(), "length": it.get_record_length(),
                              "timestamp": re.sub(r"\D", "", rec.rec_headers.get_header("WARC-Date") or "")[:14],
                              "record_id": rec.rec_headers.get_header("WARC-Record-ID")})
            resp.close()
            break
        except Exception as e:
            print(f"  {w.split('/')[-1]}: read failed after {seen} pages ({type(e).__name__}: {str(e)[:80]})", flush=True)
            resp.close()
            os.remove(local)
            return None
    with open(out + ".tmp", "w", encoding="utf-8") as fh:
        fh.write(json.dumps({"warc": w, "html_responses": seen}) + "\n")
        fh.write("".join(json.dumps(c) + "\n" for c in cands))
    os.replace(out + ".tmp", out)
    os.remove(local)
    return out


def download(w, tries=40):
    """Whole WARC file to disk, resuming with Range requests (the process can be suspended for minutes while a game runs)."""
    local = os.path.join(OUT, "scan", "tmp", w.split("/")[-1])
    os.makedirs(os.path.dirname(local), exist_ok=True)
    total = None
    for i in range(tries):
        have = os.path.getsize(local) if os.path.exists(local) else 0
        if total is not None and have == total:
            return local
        try:
            req = urllib.request.Request(f"https://data.commoncrawl.org/{w}", headers={"User-Agent": UA, "Range": f"bytes={have}-"})
            with urllib.request.urlopen(req, timeout=120) as r, open(local, "ab") as fh:
                cr = r.headers.get("Content-Range")  # bytes a-b/total
                if cr:
                    total = int(cr.rsplit("/", 1)[1])
                elif have == 0:
                    total = int(r.headers["Content-Length"])
                else:  # server ignored the range: start over
                    fh.truncate(0)
                    total = int(r.headers["Content-Length"])
                while chunk := r.read(1 << 20):
                    fh.write(chunk)
        except urllib.error.HTTPError as e:
            if e.code == 416 and total is None:  # already complete from an earlier run
                return local
            print(f"  {w.split('/')[-1]}: download retry {i + 1} ({e})", flush=True)
            time.sleep(min(60, 5 * (i + 1)))
        except Exception as e:
            print(f"  {w.split('/')[-1]}: download retry {i + 1} ({type(e).__name__}: {str(e)[:60]})", flush=True)
            time.sleep(min(60, 5 * (i + 1)))
    have = os.path.getsize(local) if os.path.exists(local) else 0
    return local if total is not None and have == total else None


def warc_order():
    cache = os.path.join(OUT, "warc.paths")
    if not os.path.exists(cache):
        url = f"https://data.commoncrawl.org/crawl-data/{CRAWL}/warc.paths.gz"
        data = gzip.decompress(urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=300).read())
        open(cache, "wb").write(data)
    paths = open(cache, encoding="utf-8").read().split()
    return random.Random(f"{SEED}:scan").sample(paths, 400)  # a fixed order; `scan N` reads the first N


def cmd_scan(n, procs=int(os.environ.get("PA_SCAN_PROCS", "4"))):
    os.makedirs(os.path.join(OUT, "scan"), exist_ok=True)
    order = warc_order()[:n]
    with ProcessPoolExecutor(procs) as ex:
        for w, out in zip(order, ex.map(scan_warc, order)):
            print(f"{w.split('/')[-1]}: {'ok' if out else 'FAILED'}", flush=True)


def cmd_fill():
    """Fill each platform's remaining target from the cached scan candidates, WARC files in the fixed order."""
    excl = corpus1_hosts()
    cc = cc_rows()[0]
    have = Counter(r["platform"] for r in cc)
    used = excl | {host_of(r["url"]) for r in cc}
    need = lambda p: TARGET.get(p, 0) - have[p]  # noqa: E731
    contiguous = []  # the cached prefix of the fixed order, so the result does not depend on which files finished first
    for w in warc_order():
        if not os.path.exists(os.path.join(OUT, "scan", w.split("/")[-1] + ".jsonl")):
            break
        contiguous.append(w)
    rows, st, warcs, responses = [], Counter(), 0, 0
    with ThreadPoolExecutor(6) as ex:
        for w in contiguous:
            if all(need(p) <= 0 for p in SCANNED):
                break
            lines = [json.loads(l) for l in open(os.path.join(OUT, "scan", w.split("/")[-1] + ".jsonl"), encoding="utf-8") if l.strip()]
            warcs += 1
            responses += lines[0]["html_responses"]
            cands = [c for c in lines[1:] if need(c["platform"]) > 0 and c["host"] not in used]
            for c, html in zip(cands, ex.map(fetch, cands)):
                st[f"candidates_{c['platform']}"] += 1
                if need(c["platform"]) <= 0 or c["host"] in used:
                    continue
                g = keep(html)  # re-checked on the text as fetch() decodes it (what refetch.py rebuilds)
                if not g:
                    st["rejected_after_refetch"] += 1
                    continue
                rows.append(page_row(c["platform"], g, "commoncrawl-warc-scan", c, html, record_id=c["record_id"],
                                     host_type="platform-subdomain" if SUBDOMAIN.search(c["url"]) else "custom-domain"))
                used.add(c["host"])
                have[c["platform"]] += 1
    with open(os.path.join(OUT, "manifest-warc.jsonl"), "w", encoding="utf-8") as fh:
        fh.write("".join(json.dumps(r) + "\n" for r in rows))
    st.update(warcs_used=warcs, warcs_cached=len(contiguous), html_responses_scanned=responses, kept=len(rows))
    json.dump(dict(st), open(os.path.join(OUT, "fill-stats.json"), "w", encoding="utf-8"), indent=1)
    print(dict(st), dict(have))


def cmd_finalize():
    rows, rejected = [], Counter()
    warc = [json.loads(l) for l in open(os.path.join(OUT, "manifest-warc.jsonl"), encoding="utf-8") if l.strip()]
    for r in cc_rows()[0] + warc:
        html = open(os.path.join(OUT, "html", r["id"] + ".html"), encoding="utf-8", newline="").read()
        if hashlib.sha256(html.encode("utf-8")).hexdigest() != r["sha256"]:
            rejected["hash mismatch"] += 1
            continue
        g = keep(html)
        if not g:
            rejected["rule"] += 1
            continue
        r["genre"] = g
        rows.append(r)
    hosts = Counter(host_of(r["url"]) for r in rows)
    assert max(hosts.values()) == 1, "more than one page per host"
    assert len({r["id"] for r in rows}) == len(rows), "duplicate page id"
    rows.sort(key=lambda r: r["id"])
    for path in (os.path.join(OUT, "manifest.jsonl"), os.path.join(HERE, "manifest.jsonl")):
        with open(path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write("".join(json.dumps(r, sort_keys=True) + "\n" for r in rows))
    idx = {}
    for n in HOSTED:
        d = json.load(open(os.path.join(OUT, "cc", f"candidates-{n}.jsonl.done"), encoding="utf-8"))
        idx[n] = {"index_pages_total": d["index_pages_total"], "index_pages_read": d["index_pages_read"]}
    samp = {"crawl": CRAWL, "seed": SEED, "targets": TARGET, "pages": len(rows),
            "platforms": dict(sorted(Counter(r["platform"] for r in rows).items())),
            "genres": dict(sorted(Counter(r["genre"] for r in rows).items())),
            "by_source": {s: dict(sorted(Counter(r["platform"] for r in rows if r["source"] == s).items()))
                          for s in ("commoncrawl", "commoncrawl-warc-scan")},
            "cdx_index_pages": idx,
            # capture counts are left out: a restarted run skips captures it had already rejected, so they undercount
            "cdx_fetch": {n: {k: v for k, v in s.items() if k not in ("captures_fetched", "fetch_failed")} for n, s in cc_rows()[1].items()},
            "warc_scan": json.load(open(os.path.join(OUT, "fill-stats.json"), encoding="utf-8")),
            "rejected_at_finalize": dict(rejected)}
    with open(os.path.join(HERE, "sampling.json"), "w", encoding="utf-8", newline="\n") as fh:
        json.dump(samp, fh, indent=1, sort_keys=True)
        fh.write("\n")
    print(len(rows), samp["platforms"], samp["genres"], "rejected", dict(rejected))


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "scan":
        cmd_scan(int(sys.argv[2]))
    elif cmd == "index":
        index(sys.argv[2:])
    else:
        {"fetch": lambda: cmd_fetch(sys.argv[2:]), "fill": cmd_fill, "finalize": cmd_finalize}[cmd]()
