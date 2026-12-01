"""Gate lab: real clients against lab/gate/harness.mjs (the edge with the Gate on, on localhost).

Clients:
  requests          Python requests with complete Chrome-like headers (no JavaScript)
  puppeteer-like    headless Chrome with --enable-automation, driven over the DevTools protocol with Runtime enabled
                    (what Puppeteer and Playwright do by default)
  stealth           headless Chrome without the automation flag (--disable-blink-features=AutomationControlled), a normal
                    Chrome user agent, driven without the Runtime domain (what Patchright-style tools do)
For each: did it get the real page, the check, or the decoy; the verdict and signals the edge saw; time to pass.
Then the stealth client crawls 150 pages with its cookie to show the per-session cap.

Usage: python lab/gate/clients.py <harness-log> <out.json> [--port 8790]
"""
import json
import os
import subprocess
import sys
import tempfile
import time
import urllib.request

import websocket

CHROME = "C:/Program Files/Google/Chrome/Application/chrome.exe"
PORT = int(sys.argv[sys.argv.index("--port") + 1]) if "--port" in sys.argv else 8790
BASE = f"http://127.0.0.1:{PORT}"


def chrome_version():
    out = subprocess.run(["powershell", "-NoProfile", "-Command", f"(Get-Item '{CHROME}').VersionInfo.ProductVersion"], capture_output=True, text=True).stdout.strip()
    return out or "131.0.0.0"


UA = f"Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/{chrome_version()} Safari/537.36"
BROWSER_HEADERS = {"User-Agent": UA, "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8", "Accept-Language": "en-US,en;q=0.9",
                   "Sec-Fetch-Mode": "navigate", "Sec-Fetch-Dest": "document", "Sec-Fetch-Site": "none", "Sec-Fetch-User": "?1", "Upgrade-Insecure-Requests": "1"}


def kind(html):
    if "Checking your browser" in html:
        return "challenge"
    if "Marta Lindqvist" in html and "celadon" in html:
        return "real"
    if "not available for machine learning" in html:
        return "decoy-only"
    return "other"


class CDP:
    def __init__(self, port, runtime):
        for _ in range(100):
            try:
                tabs = json.load(urllib.request.urlopen(f"http://127.0.0.1:{port}/json"))
                break
            except Exception:
                time.sleep(0.2)
        page = next(t for t in tabs if t["type"] == "page")
        self.ws = websocket.create_connection(page["webSocketDebuggerUrl"], timeout=60, suppress_origin=True)
        self.n = 0
        self.call("Page.enable")
        if runtime:
            self.call("Runtime.enable")

    def call(self, method, **params):
        self.n += 1
        my = self.n
        self.ws.send(json.dumps({"id": my, "method": method, "params": params}))
        while True:
            m = json.loads(self.ws.recv())
            if m.get("id") == my:
                return m.get("result", {})

    def html(self):
        root = self.call("DOM.getDocument", depth=-1)["root"]["nodeId"]
        return self.call("DOM.getOuterHTML", nodeId=root).get("outerHTML", "")


def browser(name, flags, runtime, crawl=0):
    port = 9400 + hash(name) % 100
    prof = tempfile.mkdtemp(prefix="pa-gate-", dir="D:/tmp")
    proc = subprocess.Popen([CHROME, "--headless=new", f"--remote-debugging-port={port}", f"--user-data-dir={prof}", "--no-first-run",
                             "--disable-gpu", "--mute-audio", *flags, "about:blank"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                            creationflags=0x00004000)
    res = {"client": name, "flags": flags, "runtime_domain": runtime}
    try:
        tab = CDP(port, runtime)
        t0 = time.time()
        tab.call("Page.navigate", url=f"{BASE}/")
        got = "challenge"
        while time.time() - t0 < 60:
            time.sleep(0.5)
            got = kind(tab.html())
            if got != "challenge":
                break
        res.update(first_page=got, seconds_to_pass=round(time.time() - t0, 2))
        if crawl:
            seen = {}
            for i in range(crawl):
                tab.call("Page.navigate", url=f"{BASE}/?p={i}")
                time.sleep(0.15)
                k = "challenge"
                for _ in range(40):
                    k = kind(tab.html())
                    if k != "other":
                        break
                    time.sleep(0.05)
                seen.setdefault(k, []).append(i + 1)
            res["crawl"] = {k: {"pages": len(v), "first": v[0]} for k, v in seen.items()}
    finally:
        proc.kill()
    return res


def plain_requests():
    import requests

    s = requests.Session()
    r = s.get(f"{BASE}/", headers=BROWSER_HEADERS, timeout=30)
    return {"client": "requests", "first_page": kind(r.text), "note": "no JavaScript: the check page is all it can ever get"}


def main(logpath, out):
    results = [plain_requests(),
               browser("puppeteer-like", ["--enable-automation"], runtime=True),
               browser("stealth", ["--disable-blink-features=AutomationControlled", f"--user-agent={UA}"], runtime=False, crawl=150)]
    time.sleep(1)
    checks = [json.loads(l) for l in open(logpath, encoding="utf-8") if '"kind": "check"' in l or '"kind":"check"' in l]
    json.dump({"chrome": UA, "results": results, "checks": checks}, open(out, "w"), indent=1)
    print(json.dumps(results, indent=1))
    for c in checks:
        print(c["verdict"], c["signals"])


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
