"""False-harm check: does a protected page look and read exactly like the original in a real browser?

Loads each page in headless Chrome (network blocked, no GPU, file:// so nothing leaves the machine) and
compares, against the untouched page: the visible text (innerText), the accessibility tree (role + name of
every non-ignored node, what a screen reader gets) and a 1280x1600 screenshot of the first screen.
The untouched page is rendered twice first; pages that differ from themselves (animations, clocks, random
order) are reported as "unstable" and not scored.

Usage: python lab/bench/render_check.py <variants-dir> <out.json> [--variants L1-browser,L2-browser,L3-browser,L3-search]
       [--per-platform N] [--chrome path]
"""

import argparse
import hashlib
import json
import os
import random
import subprocess
import sys
import tempfile
import time
import urllib.request
from collections import defaultdict

import websocket

CHROME = "C:/Program Files/Google/Chrome/Application/chrome.exe"


class Tab:
    def __init__(self, port, no_js=False):
        for _ in range(50):
            try:
                tabs = json.load(urllib.request.urlopen(f"http://127.0.0.1:{port}/json"))
                break
            except Exception:
                time.sleep(0.2)
        page = next(t for t in tabs if t["type"] == "page")
        self.ws = websocket.create_connection(page["webSocketDebuggerUrl"], timeout=20, suppress_origin=True)
        self.n = 0
        for m in ("Page.enable", "Runtime.enable", "Accessibility.enable"):
            self.call(m)
        self.call("Emulation.setDeviceMetricsOverride", width=1280, height=1600, deviceScaleFactor=1, mobile=False)
        if no_js:  # isolates what our markup and stylesheet change; page scripts add random content run to run
            self.call("Emulation.setScriptExecutionDisabled", value=True)

    def call(self, method, **params):
        self.n += 1
        my = self.n
        self.ws.send(json.dumps({"id": my, "method": method, "params": params}))
        while True:
            msg = json.loads(self.ws.recv())
            if msg.get("method") == "Page.javascriptDialogOpening":  # alert()/confirm() would block the tab
                self.n += 1
                self.ws.send(json.dumps({"id": self.n, "method": "Page.handleJavaScriptDialog", "params": {"accept": True}}))
                continue
            if msg.get("id") == my:
                if "error" in msg:
                    raise RuntimeError(msg["error"])
                return msg.get("result", {})

    def load(self, path):
        self.call("Page.navigate", url="file:///" + os.path.abspath(path).replace("\\", "/"))
        deadline = time.time() + 6
        while time.time() < deadline:
            r = self.call("Runtime.evaluate", expression="document.readyState", returnByValue=True)
            if r.get("result", {}).get("value") == "complete":
                break
            time.sleep(0.2)
        time.sleep(0.6)  # let inline scripts settle

    def snapshot(self, path):
        self.load(path)
        text = self.call("Runtime.evaluate", expression="document.body ? document.body.innerText : ''", returnByValue=True)["result"].get("value", "")
        ax = self.call("Accessibility.getFullAXTree")["nodes"]
        ax_sig = [(n.get("role", {}).get("value"), (n.get("name") or {}).get("value")) for n in ax if not n.get("ignored")]
        shot = self.call("Page.captureScreenshot", format="png", clip={"x": 0, "y": 0, "width": 1280, "height": 1600, "scale": 1})["data"]
        h = lambda x: hashlib.sha256(json.dumps(x, ensure_ascii=False).encode()).hexdigest()[:16]
        return {"text": h(text), "ax": h(ax_sig), "shot": hashlib.sha256(shot.encode()).hexdigest()[:16], "words": len(text.split())}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("variants")
    ap.add_argument("out")
    ap.add_argument("--variants-list", default="L1-browser,L2-browser,L3-browser,L3-search")
    ap.add_argument("--per-platform", type=int, default=40)
    ap.add_argument("--corpus", default=os.environ.get("PA_CORPUS", "D:/tmp/pissoffai-lab/corpus"))
    ap.add_argument("--chrome", default=CHROME)
    ap.add_argument("--port", type=int, default=9333)
    ap.add_argument("--no-js", action="store_true", help="render with page scripts off")
    ap.add_argument("--shard", default="0/1", help="k/n: this process checks every n-th sampled page, offset k")
    a = ap.parse_args()
    meta = {}
    for m in ["manifest.jsonl"]:
        p = os.path.join(a.corpus, m)
        if os.path.exists(p):
            for l in open(p, encoding="utf-8"):
                if l.strip():
                    r = json.loads(l)
                    meta[r["id"]] = r
    by_plat = defaultdict(list)
    for i in sorted(meta):
        if os.path.exists(os.path.join(a.variants, "L0", i + ".html")):
            by_plat[meta[i]["platform"]].append(i)
    rng = random.Random(20261126)
    ids = []
    for plat in sorted(by_plat):
        ids += rng.sample(by_plat[plat], min(a.per_platform, len(by_plat[plat])))
    k_, n_ = (int(x) for x in a.shard.split("/"))
    ids = ids[k_::n_]
    prof = tempfile.mkdtemp(prefix="pa-chrome-", dir="D:/tmp")
    proc = subprocess.Popen([a.chrome, "--headless=new", f"--remote-debugging-port={a.port}", f"--user-data-dir={prof}",
                             "--disable-gpu", "--no-first-run", "--mute-audio", "--hide-scrollbars",
                             "--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1", "about:blank"],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=0x00004000)  # BELOW_NORMAL
    variants = a.variants_list.split(",")
    rows = []
    try:
        tab = Tab(a.port, a.no_js)
        for k, pid in enumerate(ids):
            try:
                s0 = tab.snapshot(os.path.join(a.variants, "L0", pid + ".html"))
                s0b = tab.snapshot(os.path.join(a.variants, "L0", pid + ".html"))
                row = {"id": pid, "platform": meta[pid]["platform"], "words": s0["words"],
                       "stable": {f: s0[f] == s0b[f] for f in ("text", "ax", "shot")}}
                for v in variants:
                    s = tab.snapshot(os.path.join(a.variants, v, pid + ".html"))
                    row[v] = {f: s[f] == s0[f] for f in ("text", "ax", "shot")}
                    if not all(row[v].values()):  # media/loading state can race: confirm once before counting it
                        s = tab.snapshot(os.path.join(a.variants, v, pid + ".html"))
                        row[v] = {f: row[v][f] or s[f] in (s0[f], s0b[f]) for f in ("text", "ax", "shot")}
                rows.append(row)
            except Exception as e:
                rows.append({"id": pid, "error": str(e)[:200]})
                tab = Tab(a.port, a.no_js)
            if (k + 1) % 10 == 0:
                print(f"  {k + 1}/{len(ids)} {time.strftime('%H:%M:%S')}", flush=True)
    finally:
        proc.kill()
    write(a.out, rows, variants)


def write(out, rows, variants):
    summary = {}
    for v in variants:
        for f in ("text", "ax", "shot"):
            stable = [r for r in rows if "error" not in r and r["stable"][f]]
            summary.setdefault(v, {})[f] = {"stable_pages": len(stable), "identical": sum(1 for r in stable if r[v][f]),
                                            "differs": [r["id"] for r in stable if not r[v][f]]}
    json.dump({"generated": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "pages": len(rows),
               "errors": sum(1 for r in rows if "error" in r), "summary": summary, "rows": rows},
              open(out, "w", encoding="utf-8"), indent=1)
    for v, d in summary.items():
        print(v, {f: f"{x['identical']}/{x['stable_pages']}" for f, x in d.items()})


if __name__ == "__main__":
    if sys.argv[1:2] == ["--merge"]:  # python render_check.py --merge out.json shard1.json shard2.json ...
        parts = [json.load(open(f, encoding="utf-8")) for f in sys.argv[3:]]
        write(sys.argv[2], [r for p in parts for r in p["rows"]], list(parts[0]["summary"]))
    else:
        main()
