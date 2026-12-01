"""Phase B host list: a fixed-seed stratified pick from the Phase A frame (owner approved the live scan 2026-11-29).

250 hosts per platform-subdomain stratum (all of them when fewer), any Common Crawl robots.txt status, so
CCBot blockers and the WordPress.com hosts CC could not read are included; 250 each of custom-domain WordPress,
Wix and Squarespace; 300 other custom-domain hosts as a general-web baseline. Writes phase-b-hosts.txt (outside git).
"""
import json, os, random

WORK = os.environ.get("PA_OPTOUT", "D:/tmp/pissoffai-optout")
PER, CUSTOM, GENERAL, SEED = 250, 250, 300, 20261129
by = {}
for l in open(os.path.join(WORK, "frame-sub.jsonl"), encoding="utf-8"):
    r = json.loads(l)
    by.setdefault(r["stratum"], []).append(".".join(reversed(r["surt"].split(","))))
for l in open(os.path.join(WORK, "frame-custom.jsonl"), encoding="utf-8"):
    r = json.loads(l)
    if r["status"] == "200":
        by.setdefault(r["platform"] or "general", []).append(r["host"])
rng, picks = random.Random(SEED), []
for s in sorted(by):
    hosts = sorted(set(by[s]))
    n = GENERAL if s == "general" else (CUSTOM if s.startswith("custom-") else PER)
    picks += [(s, h) for h in (hosts if len(hosts) <= n else rng.sample(hosts, n))]
rng.shuffle(picks)  # interleave strata so a partial run is still balanced
with open(os.path.join(WORK, "phase-b-hosts.txt"), "w", encoding="utf-8", newline="\n") as fh:
    fh.writelines(h + "\n" for _, h in picks)
with open(os.path.join(WORK, "phase-b-strata.json"), "w", encoding="utf-8") as fh:
    json.dump({h: s for s, h in picks}, fh)
print(len(picks), {s: sum(1 for x, _ in picks if x == s) for s in sorted(by)})
