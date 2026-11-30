# Files that would become public

Staging list for the proposed public repository `pissoffai-lab` (https://github.com/justicedudley/pissoffai-lab),
version 1.1.0. Nothing here has been pushed or published, and there is no remote. This file is for the owner's review
and can be deleted before publishing.

## Owner decision: the protection engine

`engine/hostile.ts` is pissoffAI's protection engine at the measured version, engine step 8 (byte-identical to commit
e4889df on branch engine-step8). `python lab/reproduce.py full` needs it to rebuild the protected pages;
`python lab/reproduce.py verify` does not.

- **To keep it private:** delete the `engine/` folder (and, if wanted, `shared/bots.json`, which only the engine reads).
  Everything else still works, and `full` stops with a clear message before the engine step.
- If it stays public, note that `LICENSE` (MIT) would cover it, and that `lab/README.md` (the lab notes, needed by
  `verify`) also describes how the decoy is placed (engine changelog, "Where the leaks came from"). Consider both together.
- Not included: the engine's test fixtures (`lab/samples/*.html` other than `artist.html`, `lab/samples/bench2/`),
  `scripts/test-engine.mjs` and `lab/bench/repro_bench2.py`. The lab notes name them; add them if the engine goes public.

## Checks run on this folder

- `python lab/reproduce.py verify` passes on this tree (48 checks: version 1.0.0 and 1.1.0), and exits 1 when a data value is changed.
- No page HTML: the only `.html` file is `lab/samples/artist.html`, our own fictional test page. The CSV and JSON files
  hold URLs, hashes, labels and numbers, no page text.

## Every file (64)

| File | Size | What | Notes |
|---|---|---|---|
| `.gitattributes` | 19 B |  |  |
| `.gitignore` | 39 B |  |  |
| `.zenodo.json` | 1.6 KB | Zenodo metadata, version 1.1.0 |  |
| `CITATION.cff` | 1.5 KB | citation metadata, version 1.1.0, released 2026-11-30 | no DOI yet |
| `LICENSE` | 1.2 KB | MIT, for the code |  |
| `LICENSE-DATA` | 19.4 KB | CC BY 4.0, for the data and text | notice plus the full CC BY 4.0 legal code |
| `METHODOLOGY.md` | 28.7 KB | methodology v1.1.0 (with the v1.0.0 content and version history) |  |
| `PUBLIC-FILES.md` | 5.2 KB | this list | delete before publishing |
| `README.md` | 9.5 KB | results first, plain words, how to cite, version history, how to reproduce |  |
| `data/DATASHEET.md` | 8.1 KB | what the dataset is (v1.0 and v1.1), fields, licence, limits |  |
| `data/pages.csv` | 326.6 KB | v1.0: 999 pages: URL, crawl, WARC file, offset/length or record id, SHA-256, platform, genre | third-party URLs from Common Crawl, no content |
| `data/render.csv` | 48.2 KB | v1.0: visible change checks, 229 sampled pages |  |
| `data/results.csv` | 7.2 MB | v1.0: page x engine (old, new = step 7) x pipeline x visitor | no text |
| `data/v1.1/corpus-1/render.csv` | 53.1 KB | v1.1: corpus 1 render check, step 8 |  |
| `data/v1.1/corpus-1/results.csv` | 4.2 MB | v1.1: corpus 1 with engine step 8 | no text; pages as in data/pages.csv |
| `data/v1.1/corpus-1/weights.csv` | 309.0 KB | v1.1: corpus 1 weight, step 8 |  |
| `data/v1.1/corpus-2/pages.csv` | 840.8 KB | v1.1: corpus 2, 2,642 pages, one per site | third-party URLs from Common Crawl, no content |
| `data/v1.1/corpus-2/render.csv` | 100.8 KB | v1.1: corpus 2 render check, both engines |  |
| `data/v1.1/corpus-2/results.csv` | 22.2 MB | v1.1: corpus 2 with engines step 7 and step 8 | no text |
| `data/v1.1/corpus-2/weights.csv` | 1.6 MB | v1.1: corpus 2 weight, both engines |  |
| `data/weights.csv` | 279.8 KB | v1.0: bytes added and transform time per page and level |  |
| `engine/hostile.ts` | 25.2 KB | the protection engine, step 8 (commit e4889df) | **owner decision** |
| `lab/README.md` | 52.0 KB | the lab notes: results, where the leaks came from, engine changelog, image studies, six-page study | describes how the engine places its blocks; see the engine decision |
| `lab/bench/bench.py` | 8.6 KB | code |  |
| `lab/bench/pipelines.py` | 7.1 KB | code |  |
| `lab/bench/render_check.py` | 9.2 KB | code |  |
| `lab/bench/render_recheck.py` | 2.1 KB | code |  |
| `lab/bench/report.py` | 3.4 KB | code |  |
| `lab/bench/stats.py` | 16.0 KB | code |  |
| `lab/bench/variants.mjs` | 2.0 KB | code |  |
| `lab/bench/weights.py` | 1.3 KB | code |  |
| `lab/corpus-2/build.py` | 24.0 KB | corpus 2 sampling (index, fetch, WARC scan, fill, finalize) |  |
| `lab/corpus-2/manifest.jsonl` | 1.2 MB | corpus 2 page list (same facts as data/v1.1/corpus-2/pages.csv) |  |
| `lab/corpus-2/sampling.json` | 3.0 KB | corpus 2 sampling counts |  |
| `lab/corpus/cc_fetch.py` | 5.9 KB | code |  |
| `lab/corpus/cc_index.py` | 3.6 KB | code |  |
| `lab/corpus/cc_warc_scan.py` | 5.0 KB | code |  |
| `lab/corpus/finalize.py` | 3.1 KB | code |  |
| `lab/corpus/manifest.jsonl` | 479.3 KB | corpus 1 page list (same facts as data/pages.csv) |  |
| `lab/corpus/refetch.py` | 4.0 KB | code |  |
| `lab/export_data.py` | 8.2 KB | code |  |
| `lab/reproduce.py` | 28.4 KB | code |  |
| `lab/results-bench-2026-11.json` | 180.3 KB | published results file |  |
| `lab/results-bench-main.json` | 156.4 KB | published results file |  |
| `lab/results-bench-new.json` | 156.1 KB | published results file |  |
| `lab/results-bench-trafilatura-settings.json` | 39.9 KB | published results file |  |
| `lab/results-bench-v1.1-corpus-1.json` | 195.6 KB | published results file |  |
| `lab/results-bench-v1.1-corpus-2.json` | 179.9 KB | published results file |  |
| `lab/results-render-2026-11.json` | 97.5 KB | published results file | page ids only |
| `lab/results-render-noscripts.json` | 104.6 KB | published results file | page ids only |
| `lab/results-render-scripts-recheck.json` | 5.6 KB | published results file | page ids only |
| `lab/results-render-scripts.json` | 101.8 KB | published results file | page ids only |
| `lab/results-render-v1.1-corpus-1.json` | 103.1 KB | published results file | page ids only |
| `lab/results-render-v1.1-corpus-2.json` | 97.6 KB | published results file | page ids only |
| `lab/results-stats-2026-11.json` | 223.2 KB | published results file |  |
| `lab/results-stats-v1.1-combined.json` | 11.7 KB | published results file |  |
| `lab/results-stats-v1.1-corpus-1.json` | 120.3 KB | published results file |  |
| `lab/results-stats.json` | 19.9 KB | published results file |  |
| `lab/results-weights-2026-11.json` | 1.0 KB | published results file |  |
| `lab/results-weights-new.json` | 1.0 KB | published results file |  |
| `lab/results-weights-v1.1-corpus-1.json` | 1.0 KB | published results file |  |
| `lab/results-weights-v1.1-corpus-2.json` | 1.0 KB | published results file |  |
| `lab/samples/artist.html` | 2.2 KB | our own fictional test artist page (corpus page sample-artist) | our text, not a third-party page |
| `shared/bots.json` | 4.0 KB | AI robot list the engine reads (the same list is public on pissoffai.com/robots) | only needed with the engine |
