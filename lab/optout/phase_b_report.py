"""Phase B report: aggregates the live scan (live-phaseB.jsonl) into results-phaseB.json and results-phaseB.md.

Public output carries hashed host names only. Strata come from phase-b-strata.json (written by phase_b_frame.py).
A site counts as measured when its robots.txt answered (200, 404 or 410) or was parsed; robots.txt that redirected off-site
or could not be reached is reported separately. Opt-out = the same signals as Phase A (named AI training bot fully
blocked, search-only allowlist, Content-Signal ai-train=no, noai/noimageai meta or X-Robots-Tag, TDMRep meta/header)
plus what only a live visit sees: /ai.txt with a Disallow and /.well-known/tdmrep.json reserving rights.
"""
import json, os, sys
from collections import Counter, defaultdict
from math import sqrt

WORK = os.environ.get("PA_OPTOUT", "D:/tmp/pissoffai-optout")
HERE = os.path.dirname(os.path.abspath(__file__))


def wilson(k, n, z=1.96):
    if not n:
        return [None, None]
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(max(0.0, c - h) * 100, 2), round(min(1.0, c + h) * 100, 2)]


def signals(r):
    rb, ht = r.get("robots") or {}, r.get("html") or {}
    return {
        "robots_named_bots": bool(rb.get("bots_full")),
        "robots_allowlist": bool(rb.get("allowlist")),
        "content_signal": bool(rb.get("content_signal_ai_train_no")),
        "page_tag": bool(ht.get("meta_noai") or ht.get("meta_noimageai") or ht.get("xrt_noai")),
        "tdmrep_page": bool(ht.get("tdm_meta") or ht.get("tdm_header")),
        "ai_txt": bool(r.get("ai_txt_optout")),
        "tdmrep_file": bool(r.get("tdmrep_optout")),
    }


def main():
    strata = json.load(open(os.path.join(WORK, "phase-b-strata.json"), encoding="utf-8"))
    rows = [json.loads(l) for l in open(os.path.join(WORK, "live-phaseB.jsonl"), encoding="utf-8") if l.strip()]
    by = defaultdict(lambda: {"n": 0, "optout": 0, "signals": Counter(), "portfolios": 0, "portfolio_optout": 0,
                              "whole_site_block": 0, "not_measured": Counter()})
    out_rows = []
    total_requests = 0
    max_requests = 0
    for r in rows:
        s = strata.get(r["host"], "unknown")
        b = by[s]
        total_requests += r.get("requests", 0)
        max_requests = max(max_requests, r.get("requests", 0))
        if r.get("robots") is None and r.get("robots_status") not in (200, 404, 410):
            b["not_measured"][str(r.get("stop") or r.get("robots_status"))] += 1
            continue
        sig = signals(r)
        opt = any(sig.values())
        b["n"] += 1
        b["optout"] += opt
        for k, v in sig.items():
            b["signals"][k] += v
        b["whole_site_block"] += bool(r.get("star_full")) and not sig["robots_allowlist"]
        if r.get("genre"):
            b["portfolios"] += 1
            b["portfolio_optout"] += opt
        out_rows.append({"h": r["h"], "stratum": s, "optout_ai": opt, "genre": r.get("genre"), **sig})
    res = {}
    for s, b in sorted(by.items()):
        res[s] = {"sites": b["n"], "optout": b["optout"], "share": round(100 * b["optout"] / b["n"], 2) if b["n"] else None,
                  "ci95": wilson(b["optout"], b["n"]), "signals": dict(b["signals"]),
                  "whole_site_block": b["whole_site_block"], "portfolios": b["portfolios"],
                  "portfolio_optout": b["portfolio_optout"], "portfolio_ci95": wilson(b["portfolio_optout"], b["portfolios"]),
                  "not_measured": dict(b["not_measured"])}
    ssw = [s for s in res if s in ("squarespace", "custom-squarespace", "wixsite", "custom-wix", "carrd")]
    k = sum(res[s]["optout"] for s in ssw)
    n = sum(res[s]["sites"] for s in ssw)
    builders = [s for s in res if s not in ("general", "unknown")]
    pk = sum(res[s]["portfolio_optout"] for s in builders)
    pn = sum(res[s]["portfolios"] for s in builders)
    allsig = Counter()
    for s in res:
        allsig.update(res[s]["signals"])
    summary = {
        "squarespace_wix_carrd": {"sites": n, "optout": k, "share": round(100 * k / n, 2), "ci95": wilson(k, n)},
        "builder_portfolios_live_genre": {"sites": pn, "optout": pk, "ci95": wilson(pk, pn),
                                          "note": "genre from the live home page (strict rule); unweighted across builders"},
        "signals_all_measured_sites": dict(allsig),
        "hosts_scanned": len(rows), "requests_total": total_requests, "requests_max_per_host": max_requests,
    }
    doc = {"study": "pissoffAI opt-out study, Phase B (live check)", "frame": "lab/optout/phase_b_frame.py, seed 20261129",
           "scanned": [min(r["scanned"] for r in rows), max(r["scanned"] for r in rows)],
           "user_agent": "pissoffAI-research/1.0 (+https://pissoffai.com/lab; hello@pissoffai.com)",
           "summary": summary, "by_stratum": res, "rows_note": "h = SHA-256 of a salted host name; no host names published",
           "rows": out_rows}
    json.dump(doc, open(os.path.join(HERE, "results-phaseB.json"), "w", encoding="utf-8", newline="\n"), indent=1)
    lines = ["# Phase B results (live check)", "",
             f"Scanned {doc['scanned'][0]} to {doc['scanned'][1]}, {len(rows)} sites, {total_requests} requests, at most {max_requests} per site.", "",
             "| Stratum | Sites measured | AI opt-out | Share (95% CI) | ai.txt | TDMRep file | page tag | Portfolios (live genre) | Portfolio opt-out |",
             "| --- | ---: | ---: | --- | ---: | ---: | ---: | ---: | ---: |"]
    for s, v in res.items():
        sg = v["signals"]
        lines.append(f"| {s} | {v['sites']} | {v['optout']} | {v['share']}% ({v['ci95'][0]} to {v['ci95'][1]}) | {sg.get('ai_txt', 0)} | "
                     f"{sg.get('tdmrep_file', 0)} | {sg.get('page_tag', 0)} | {v['portfolios']} | {v['portfolio_optout']} |")
    sw = summary["squarespace_wix_carrd"]
    lines += ["", f"Squarespace, Wix and Carrd: {sw['optout']} of {sw['sites']} opt out ({sw['share']}%, 95% CI {sw['ci95'][0]} to {sw['ci95'][1]}).",
              f"Builder portfolios (live genre): {pk} of {pn}.", f"Signals across all measured sites: {dict(allsig)}."]
    open(os.path.join(HERE, "results-phaseB.md"), "w", encoding="utf-8", newline="\n").write("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    sys.exit(main())
