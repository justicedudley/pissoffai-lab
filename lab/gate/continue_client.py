"""Gate lab: the no-JavaScript "Continue" path, as a scraper would use it, against lab/gate/harness.mjs (the real edge with
the Gate on, on localhost). Python requests with complete Chrome-like headers, no JavaScript:

  1. GET a page: the check page. Press Continue at once (before the 3-second wait): no pass.
  2. Wait 3 seconds, press Continue: a "limited" pass. Read pages until the edge answers 429 (slow down).
  3. Drop the cookie and repeat (a new check page, a new wait, a new pass), as a scraper would, until even a fresh pass
     only gets 429: the per-address cap.

Everything happens inside one 10-minute window, from one address (127.0.0.1). Counts what was served: real level-3
pages, check pages, 429s. Usage: python lab/gate/continue_client.py <out.json> [--port 8791] [--passes 12]
"""
import html
import json
import re
import sys
import time

import requests

PORT = int(sys.argv[sys.argv.index("--port") + 1]) if "--port" in sys.argv else 8791
PASSES = int(sys.argv[sys.argv.index("--passes") + 1]) if "--passes" in sys.argv else 12
BASE = f"http://127.0.0.1:{PORT}"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36"
HEADERS = {"User-Agent": UA, "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8", "Accept-Language": "en-US,en;q=0.9",
           "Sec-Fetch-Mode": "navigate", "Sec-Fetch-Dest": "document", "Sec-Fetch-Site": "none", "Sec-Fetch-User": "?1", "Upgrade-Insecure-Requests": "1"}
FORM = {"Content-Type": "application/x-www-form-urlencoded", "Origin": BASE, "Sec-Fetch-Mode": "navigate", "Sec-Fetch-Dest": "document"}


def kind(r):
    if r.status_code == 429:
        return "slow-down"
    t = r.text
    if "Checking your browser" in t:
        return "challenge"
    if "Marta Lindqvist" in t and "celadon" in t:
        return "real"
    if "not available for machine learning" in t:
        return "decoy-only"
    return "other"


def form_of(page):
    m = re.search(r'name="t" value="([^"]+)"', page)
    r = re.search(r'name="r" value="([^"]+)"', page)
    return {"t": html.unescape(m.group(1)), "nojs": "1", "r": html.unescape(r.group(1)) if r else "/"}


def press_continue(s, page, wait):
    time.sleep(wait)
    r = s.post(f"{BASE}/.well-known/pissoffai-gate", data=form_of(page), headers={**HEADERS, **FORM}, allow_redirects=False, timeout=30)
    m = re.match(r"__poa_gate=([^;]+)", r.headers.get("set-cookie") or "")
    if m:
        # The edge marks the cookie Secure (the site is https); the harness is plain http on localhost, so set it by hand.
        s.cookies.set("__poa_gate", m.group(1))
    return r.status_code, bool(m)


def main(out):
    t0 = time.time()
    res = {"client": "requests, complete Chrome headers, no JavaScript, presses Continue", "ua": UA, "passes": []}
    s = requests.Session()
    first = s.get(f"{BASE}/?p=0", headers=HEADERS, timeout=30)
    res["first_page"] = kind(first)
    status, got = press_continue(s, first.text, 0)
    res["continue_before_wait"] = {"status": status, "pass_issued": got}
    page_no = 1
    for n in range(PASSES):
        s = requests.Session()  # drop the old cookie, as a scraper would once it is capped
        check = s.get(f"{BASE}/?p={page_no}", headers=HEADERS, timeout=30)
        status, got = press_continue(s, check.text, 3.2)
        served = {}
        if got:
            for _ in range(60):
                r = s.get(f"{BASE}/?p={page_no}", headers=HEADERS, timeout=30)
                page_no += 1
                k = kind(r)
                served[k] = served.get(k, 0) + 1
                if k == "slow-down":
                    served["retry_after_s"] = int(r.headers.get("retry-after", "0"))
                    break
        res["passes"].append({"pass": n + 1, "check_page": kind(check), "continue_status": status, "pass_issued": got, "served": served})
        if served.get("real", 0) == 0:
            break
    real = sum(p["served"].get("real", 0) for p in res["passes"])
    res["summary"] = {"real_pages": real, "passes_used": len(res["passes"]), "seconds": round(time.time() - t0, 1),
                      "real_pages_first_pass": res["passes"][0]["served"].get("real", 0) if res["passes"] else 0}
    json.dump(res, open(out, "w", encoding="utf-8", newline="\n"), indent=1)
    print(json.dumps(res["summary"]), json.dumps(res["continue_before_wait"]))
    for p in res["passes"]:
        print(p)


if __name__ == "__main__":
    main(sys.argv[1])
