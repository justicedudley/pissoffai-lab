"""Phase B of the opt-out study: a polite live scan for the signals Common Crawl cannot see.

Per host, in this order and never more than 4 HTTP requests in total (redirect hops and the one allowed
retry count toward the 4):
  1. /robots.txt                  our own UA's rules are obeyed for every later request
  2. the homepage                 noai / noimageai meta, X-Robots-Tag, tdm-reservation meta + header, genre
  3. /ai.txt                      Spawning ai.txt (a text file with a non-empty Disallow)
  4. /.well-known/tdmrep.json     TDMRep file (an entry with tdm-reservation 1)
Global rate: 1 request every 2 seconds across the whole scan (one thread). Byte caps on every response.
No forms, logins, images or scripts. Raw host names stay in the output file under PA_OPTOUT (outside git);
anything public uses only sha256('pissoffai-optout-2026:' + host).

The full scan needs the owner's approval: without --owner-approved the scan refuses more than 50 hosts.

Usage:
  python lab/optout/scan_live.py --hosts FILE [--limit 50] [--out NAME]
  python lab/optout/scan_live.py --pilot [--limit 50]     # stratified pick from the Phase A frame
"""

import argparse
import hashlib
import http.client
import json
import os
import random
import re
import socket
import ssl
import sys
import time
import urllib.parse

import truststore

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "corpus"))
import signals as S  # noqa: E402
from finalize import strict_genre  # noqa: E402

UA = "pissoffAI-research/1.0 (+https://pissoffai.com/lab; hello@pissoffai.com)"
UA_TOKEN = "pissoffai-research"
WORK = os.environ.get("PA_OPTOUT", "D:/tmp/pissoffai-optout")
SALT = "pissoffai-optout-2026:"
MAX_PER_HOST = 4
GAP = 2.0  # seconds between any two requests, whole scan
PILOT_MAX = 50
CAPS = {"robots": 512 * 1024, "home": 1024 * 1024, "ai": 64 * 1024, "tdm": 64 * 1024}
TIMEOUT = 20
CTX = truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT)


class Pacer:
    def __init__(self, gap):
        self.gap, self.next = gap, 0.0

    def wait(self):
        now = time.monotonic()
        if now < self.next:
            time.sleep(self.next - now)
        self.next = time.monotonic() + self.gap


class Host:
    """One host's request budget. Every network attempt (hop or retry) spends one request."""

    def __init__(self, pacer):
        self.pacer, self.used, self.log = pacer, 0, []

    def request(self, url, cap):
        """GET without following redirects. Returns (status, headers, body) or None when the budget is spent."""
        if self.used >= MAX_PER_HOST:
            return None
        u = urllib.parse.urlsplit(url)
        self.pacer.wait()
        self.used += 1
        conn = None
        try:
            cls = http.client.HTTPSConnection if u.scheme == "https" else http.client.HTTPConnection
            conn = cls(u.hostname, u.port, timeout=TIMEOUT, **({"context": CTX} if u.scheme == "https" else {}))
            conn.request("GET", (u.path or "/") + (f"?{u.query}" if u.query else ""),
                         headers={"User-Agent": UA, "Accept": "text/html,text/plain,application/json;q=0.9,*/*;q=0.5",
                                  "Accept-Encoding": "identity", "Connection": "close"})
            r = conn.getresponse()
            body = r.read(cap)
            hdrs = {k.lower(): v for k, v in r.getheaders()}
            self.log.append((url, r.status))
            return r.status, hdrs, body
        except (OSError, http.client.HTTPException, ssl.SSLError, socket.timeout) as e:
            self.log.append((url, f"error:{type(e).__name__}"))
            return ("error", {}, b"")
        finally:
            if conn:
                conn.close()

    def get(self, url, cap, follow=2, retry=True):
        """GET following at most `follow` same-site redirects, one retry on a network error or 5xx."""
        tried_retry = False
        for _ in range(follow + 2):
            res = self.request(url, cap)
            if res is None:
                return None, url
            st, hdrs, body = res
            if (st == "error" or (isinstance(st, int) and st >= 500)) and retry and not tried_retry:
                tried_retry = True
                continue
            if isinstance(st, int) and st in (301, 302, 303, 307, 308) and follow > 0 and hdrs.get("location"):
                nxt = urllib.parse.urljoin(url, hdrs["location"])
                if not same_site(url, nxt):
                    return (st, hdrs, body), nxt  # off-site redirect: stop, record it
                url, follow = nxt, follow - 1
                continue
            return res, url
        return None, url


def same_site(a, b):
    ha, hb = (urllib.parse.urlsplit(x).hostname or "" for x in (a, b))
    strip = lambda h: h[4:] if h.startswith("www.") else h  # noqa: E731
    return strip(ha) == strip(hb)


def decode(body, hdrs):
    m = re.search(rb"charset=[\"']?([\w-]+)", hdrs.get("content-type", "").encode() + body[:2000], re.I)
    try:
        return body.decode((m.group(1).decode() if m else "utf-8"), "replace")
    except LookupError:
        return body.decode("utf-8", "replace")


def our_rules_allow(groups, path):
    rules, _ = S.rules_for(groups, UA_TOKEN)
    return S.allowed(rules, path)


def scan_host(host, pacer):
    h = Host(pacer)
    row = {"host": host, "h": hashlib.sha256((SALT + host).encode()).hexdigest(), "scanned": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    origin = f"https://{host}"
    res, final = h.get(origin + "/robots.txt", CAPS["robots"])
    groups = []
    if res is None:
        row["stop"] = "budget"
        row["requests"] = h.used
        return row
    st, hdrs, body = res
    row["robots_status"] = st
    if isinstance(st, int) and 200 <= st < 300:
        origin = "{0.scheme}://{0.netloc}".format(urllib.parse.urlsplit(final))
        text = decode(body, hdrs)
        if re.match(r"\s*<(!doctype|html)", text, re.I):
            text = ""  # an HTML page served at /robots.txt is not a robots file
        groups, _ = S.parse_robots(text)
        row["robots"] = S.robots_signals(text) if text else None
        row["robots_template"] = S.template_of(text) if text else None
    elif st == "error" or (isinstance(st, int) and st >= 500):
        row["stop"] = "robots unreachable: treated as full disallow (RFC 9309)"
        row["requests"] = h.used
        return row
    elif isinstance(st, int) and 300 <= st < 400:
        row["stop"] = "robots.txt redirects off-site"
        row["requests"] = h.used
        return row
    # 4xx: no robots file, everything allowed
    if our_rules_allow(groups, "/"):
        res, final = h.get(origin + "/", CAPS["home"], follow=1)
        if res and isinstance(res[0], int) and 200 <= res[0] < 300:
            hst, hh, hb = res
            html = decode(hb, hh)
            row["home_status"] = hst
            row["html"] = S.html_signals(html, hh)
            row["genre"] = strict_genre(html)
        elif res:
            row["home_status"] = res[0]
    else:
        row["home_skipped"] = "our UA is disallowed"
    if our_rules_allow(groups, "/ai.txt"):
        res, _ = h.get(origin + "/ai.txt", CAPS["ai"], follow=0, retry=False)
        if res:
            row["ai_txt_status"] = res[0]
            row["ai_txt_optout"] = bool(isinstance(res[0], int) and 200 <= res[0] < 300 and S.ai_txt_optout(decode(res[2], res[1])))
    if our_rules_allow(groups, "/.well-known/tdmrep.json"):
        res, _ = h.get(origin + "/.well-known/tdmrep.json", CAPS["tdm"], follow=0, retry=False)
        if res:
            row["tdmrep_status"] = res[0]
            row["tdmrep_optout"] = bool(isinstance(res[0], int) and 200 <= res[0] < 300 and S.tdmrep_optout(decode(res[2], res[1])))
    row["requests"] = h.used
    rb, ht = row.get("robots") or {}, row.get("html") or {}
    row["optout_ai"] = bool(rb.get("bots_full") or rb.get("content_signal_ai_train_no") or ht.get("meta_noai") or ht.get("meta_noimageai")
                            or ht.get("xrt_noai") or ht.get("tdm_meta") or ht.get("tdm_header") or row.get("ai_txt_optout") or row.get("tdmrep_optout"))
    row["star_full"] = bool(rb.get("star_full"))
    assert h.used <= MAX_PER_HOST
    return row


def pilot_hosts(limit):
    """Stratified pilot pick from the Phase A frame: round-robin across strata."""
    rows = []
    for name in ("frame-sub.jsonl",):
        p = os.path.join(WORK, name)
        for l in open(p, encoding="utf-8"):
            r = json.loads(l)
            if r["robots"] and str(r["robots"].get("status")) in ("200", "404"):
                rows.append((r["stratum"], ".".join(reversed(r["surt"].split(",")))))
    p = os.path.join(WORK, "frame-custom.jsonl")
    for l in open(p, encoding="utf-8"):
        r = json.loads(l)
        if r["platform"] and r["status"] == "200":
            rows.append((r["platform"], r["host"]))
    rng = random.Random(20261128)
    by = {}
    for s, h in rows:
        by.setdefault(s, []).append(h)
    picks = []
    strata = sorted(by)
    while len(picks) < limit and any(by.values()):
        for s in strata:
            if by[s] and len(picks) < limit:
                picks.append(by[s].pop(rng.randrange(len(by[s]))))
    return picks


def game_running():
    """True while the owner plays any game (Steam/Xbox installs, Unreal shipping builds, MSFS)."""
    try:
        import psutil
    except ImportError:
        return False
    for pr in psutil.process_iter(["name", "exe"]):
        n, e = (pr.info.get("name") or ""), (pr.info.get("exe") or "").lower()
        if r"steamapps\common" in e or "xboxgames" in e or n.lower().startswith("flightsimulator") or "-shipping" in n.lower():
            return True
    return False


def yield_to_games():
    waited = False
    while game_running():
        if not waited:
            print("game running, scan paused", file=sys.stderr, flush=True)
        waited = True
        time.sleep(60)
    if waited:
        print("scan resumed", file=sys.stderr, flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--hosts")
    ap.add_argument("--pilot", action="store_true")
    ap.add_argument("--limit", type=int, default=PILOT_MAX)
    ap.add_argument("--out", default="live-pilot.jsonl")
    ap.add_argument("--owner-approved", action="store_true", help="required for more than 50 hosts")
    a = ap.parse_args()
    if a.limit > PILOT_MAX and not a.owner_approved:
        sys.exit(f"refusing {a.limit} hosts: the full live scan waits for the owner's approval (max {PILOT_MAX} without --owner-approved)")
    hosts = pilot_hosts(a.limit) if a.pilot else [l.strip().lower() for l in open(a.hosts, encoding="utf-8") if l.strip()][: a.limit]
    out = os.path.join(WORK, a.out)
    done = {json.loads(l)["host"] for l in open(out, encoding="utf-8")} if os.path.exists(out) else set()
    pacer = Pacer(GAP)
    with open(out, "a", encoding="utf-8", newline="\n") as fh:
        for i, host in enumerate(hosts):
            if host in done:
                continue
            if i % 10 == 0:
                yield_to_games()
            row = scan_host(host, pacer)
            fh.write(json.dumps(row) + "\n")
            fh.flush()
            print(f"{i + 1}/{len(hosts)} requests={row['requests']} optout={row.get('optout_ai')}", file=sys.stderr, flush=True)


if __name__ == "__main__":
    main()
