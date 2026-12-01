"""pissoffAI benchmark: every corpus page x every engine variant x every training pipeline.

For each pipeline, the page as served without protection (L0) defines the "real text" that pipeline would
train on. For each protected variant we measure how much of that real text still reaches the training set,
and what share of the training text is our injected payload. Then a corpus-level MinHash dedup with
FineWeb's parameters (5-grams, 14 buckets x 8 hashes) shows what survives near-duplicate removal.

Usage: python lab/bench/bench.py <variants-dir> <out.json> [--workers N] [--limit N] [--rows rows.jsonl]
       [--variants L0,L3-gate-noscript]   (the first is the unprotected reference)
"""

import argparse
import json
import os
import re
import struct
import sys
import time
from collections import defaultdict
from multiprocessing import Pool

sys.path.insert(0, os.path.dirname(__file__))

VARIANTS = ["L0", "L2-browser", "L3-browser", "L3-search", "L5-bot"]
PIPES = ["fineweb", "dclm", "c4", "pilecc", "nemotron", "reader", "markdown", "markdown+filters"]
WORD = re.compile(r"[a-z0-9']+")


def shingle_list(text, n=5):
    w = WORD.findall(text.lower())
    return [" ".join(w[i : i + n]) for i in range(max(0, len(w) - n + 1))]


def shingles(text, n=5):
    return set(shingle_list(text, n))


def minhash(text, buckets=14, per=8):
    import xxhash

    sh = shingles(text, 5)
    if not sh:
        return None
    sig = []
    for k in range(buckets * per):
        sig.append(min(xxhash.xxh64_intdigest(s.encode(), seed=k) for s in sh))
    return [struct.pack(f"{per}Q", *sig[b * per : (b + 1) * per]).hex() for b in range(buckets)]


def low_priority():
    try:
        import psutil

        psutil.Process().nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
    except Exception:
        pass


def page_task(args):
    vdir, pid, pipes, variants = args
    from pipelines import run_pipeline

    rows = []
    for pipe in pipes:
        base = None
        for v in variants:
            path = os.path.join(vdir, v, pid + ".html")
            html = open(path, encoding="utf-8", errors="replace").read()
            t0 = time.perf_counter()
            r = run_pipeline(pipe, html)
            ms = (time.perf_counter() - t0) * 1000
            final_list = shingle_list(r["final"])
            final_sh = set(final_list)
            if v == variants[0]:
                base = (shingles(r["extracted"]), final_sh, len(r["final"].split()))
            ref_all, ref_final, base_words = base
            # payload share counts repeats: a decoy line said 200 times is 200 lines of training text
            real_in_final = sum(1 for s in final_list if s in ref_all)
            rows.append({
                "id": pid, "pipe": pipe, "variant": v, "ms": round(ms, 1),
                "extracted_words": len(r["extracted"].split()), "final_words": len(r["final"].split()),
                "drop": r["drop"], "base_words": base_words,
                # share of the real trainable text (L0 final) still present in this variant's training text
                "real_survival": (len(final_sh & ref_final) / len(ref_final)) if ref_final else None,
                # share of this variant's training text that is NOT from the real page (our payload)
                "payload_share": (1 - real_in_final / len(final_list)) if final_list else None,
                "minhash": minhash(r["final"]) if pipe == "fineweb" and r["final"] else None,
            })
    return rows


def dedup_keep(rows):
    """FineWeb-style: documents sharing any full bucket are one cluster; keep the first of each cluster."""
    parent = {}

    def find(x):
        while parent.setdefault(x, x) != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    seen = {}
    for i, r in enumerate(rows):
        for b, h in enumerate(r["minhash"]):
            key = (b, h)
            if key in seen:
                parent[find(i)] = find(seen[key])
            else:
                seen[key] = i
    keep = set()
    clusters = defaultdict(list)
    for i in range(len(rows)):
        clusters[find(i)].append(i)
    for members in clusters.values():
        keep.add(min(members))
    return keep, len(clusters)


def aggregate(rows, meta):
    out = {}
    groups = defaultdict(list)
    for r in rows:
        groups[(r["pipe"], r["variant"], "all")].append(r)
        groups[(r["pipe"], r["variant"], meta[r["id"]]["platform"])].append(r)
    for (pipe, v, plat), rs in sorted(groups.items()):
        protectable = [r for r in rs if r["base_words"] > 0]
        base = sum(r["base_words"] for r in protectable)
        surv = sum(r["base_words"] * (r["real_survival"] or 0) for r in protectable)
        fw = sum(r["final_words"] for r in rs)
        payload = sum(r["final_words"] * (r["payload_share"] or 0) for r in rs)
        drops = defaultdict(int)
        for r in protectable:
            if r["drop"]:
                drops[r["drop"].split(":")[0].split(" (")[0]] += 1
        out.setdefault(pipe, {}).setdefault(v, {})[plat] = {
            "pages": len(rs),
            "pages_with_trainable_text_unprotected": len(protectable),
            "real_words_unprotected": base,
            "real_text_survival": round(surv / base, 4) if base else None,
            "pages_any_real_text_kept": sum(1 for r in protectable if (r["real_survival"] or 0) > 0.05),
            "pages_dropped": sum(1 for r in protectable if r["drop"]),
            "training_words": fw,
            "payload_share_of_training_text": round(payload / fw, 4) if fw else None,
            "drop_reasons": dict(drops),
            "ms_per_page": round(sum(r["ms"] for r in rs) / len(rs), 1),
        }
    # corpus-level near-dup removal, FineWeb pipeline, as if every page in the corpus used this variant
    dd = {}
    for v in VARIANTS:
        rs = [r for r in rows if r["pipe"] == "fineweb" and r["variant"] == v and r["minhash"]]
        if not rs:
            continue
        keep, n_clusters = dedup_keep(rs)
        kept = [rs[i] for i in keep]
        base_all = sum(r["base_words"] for r in rows if r["pipe"] == "fineweb" and r["variant"] == v)
        surv = sum(r["base_words"] * (r["real_survival"] or 0) for r in kept)
        fw = sum(r["final_words"] for r in kept)
        payload = sum(r["final_words"] * (r["payload_share"] or 0) for r in kept)
        dd[v] = {"docs_before": len(rs), "docs_after": len(kept), "clusters": n_clusters,
                 "real_text_survival_after_dedup": round(surv / base_all, 4) if base_all else None,
                 "payload_share_after_dedup": round(payload / fw, 4) if fw else None}
    out["_dedup_fineweb"] = dd
    return out


def versions():
    import importlib.metadata as md

    v = {}
    for p in ["trafilatura", "datatrove", "resiliparse", "jusText", "readability-lxml", "markdownify", "fasttext-predict", "lxml", "xxhash"]:
        try:
            v[p] = md.version(p)
        except Exception:
            v[p] = "?"
    v["python"] = sys.version.split()[0]
    return v


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("variants_dir", metavar="variants")
    ap.add_argument("out")
    ap.add_argument("--corpus", default=os.environ.get("PA_CORPUS", "D:/tmp/pissoffai-lab/corpus"))
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--rows", default="")
    ap.add_argument("--pipes", default="", help="comma-separated subset of pipelines")
    ap.add_argument("--variants", default="", help="comma-separated visitors to run, the unprotected page first")
    a = ap.parse_args()
    meta = {}
    for m in ["manifest.jsonl"]:
        p = os.path.join(a.corpus, m)
        if os.path.exists(p):
            for l in open(p, encoding="utf-8"):
                if l.strip():
                    r = json.loads(l)
                    meta[r["id"]] = r
    ids = sorted(i for i in meta if os.path.exists(os.path.join(a.variants_dir, VARIANTS[0], i + ".html")))
    if a.limit:
        ids = ids[: a.limit]
    if a.pipes:
        global PIPES
        PIPES[:] = a.pipes.split(",")
    if a.variants:
        VARIANTS[:] = a.variants.split(",")
    low_priority()
    t0 = time.time()
    rows = []
    with Pool(a.workers, initializer=low_priority) as pool:
        for i, rs in enumerate(pool.imap_unordered(page_task, [(a.variants_dir, pid, list(PIPES), list(VARIANTS)) for pid in ids], chunksize=2)):
            rows += rs
            if (i + 1) % 100 == 0:
                print(f"  {i + 1}/{len(ids)} pages, {time.time() - t0:.0f}s", flush=True)
    if a.rows:
        with open(a.rows, "w", encoding="utf-8") as fh:
            for r in rows:
                fh.write(json.dumps({k: v for k, v in r.items() if k != "minhash"}) + "\n")
    res = {"generated": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "pages": len(ids), "versions": versions(),
           "seconds": round(time.time() - t0), "results": aggregate(rows, meta)}
    json.dump(res, open(a.out, "w", encoding="utf-8"), indent=1)
    print(f"done: {len(ids)} pages in {res['seconds']}s -> {a.out}")


if __name__ == "__main__":
    main()
