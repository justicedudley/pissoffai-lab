"""Re-check pages that render_check.py flagged: render the untouched page and each protected variant N times; a
field counts as changed only if no protected render matches any untouched render (timing noise cannot do that).

Usage: python lab/bench/render_recheck.py <variants-dir> <render.json> <out.json> [--n 3] [--port 9350]
"""
import json
import os
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(__file__))
from render_check import CHROME, Tab  # noqa: E402

vdir, src, out = sys.argv[1:4]
n = int(sys.argv[sys.argv.index("--n") + 1]) if "--n" in sys.argv else 3
port = int(sys.argv[sys.argv.index("--port") + 1]) if "--port" in sys.argv else 9350
r = json.load(open(src, encoding="utf-8"))
todo = {}
for v, d in r["summary"].items():
    for f, x in d.items():
        for pid in x["differs"]:
            todo.setdefault(pid, set()).add(v)
prof = tempfile.mkdtemp(prefix="pa-chrome-", dir="D:/tmp")
proc = subprocess.Popen([CHROME, "--headless=new", f"--remote-debugging-port={port}", f"--user-data-dir={prof}", "--disable-gpu",
                         "--no-first-run", "--mute-audio", "--hide-scrollbars", "--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1", "about:blank"],
                        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=0x00004000)
res = {}
try:
    tab = Tab(port)
    for pid, vs in sorted(todo.items()):
        base = [tab.snapshot(os.path.join(vdir, "L0", pid + ".html")) for _ in range(n)]
        res[pid] = {}
        for v in sorted(vs):
            snaps = [tab.snapshot(os.path.join(vdir, v, pid + ".html")) for _ in range(n)]
            res[pid][v] = {f: any(s[f] == b[f] for s in snaps for b in base) for f in ("text", "ax", "shot")}
        print(pid, res[pid], flush=True)
finally:
    proc.kill()
persist = {f"{v}/{f}": sorted(p for p, d in res.items() if v in d and not d[v][f]) for v in r["summary"] for f in ("text", "ax", "shot")}
json.dump({"n": n, "pages_rechecked": len(res), "still_different": persist, "rows": res}, open(out, "w", encoding="utf-8"), indent=1)
print(json.dumps(persist, indent=1))
