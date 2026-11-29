# Files that would become public

Staging list for the proposed public repository `pissoffai-lab` (https://github.com/justicedudley/pissoffai-lab).
Nothing here has been pushed or published. This file is for the owner's review and can be deleted before publishing.

## Owner decision: the protection engine

`engine/hostile.ts` is pissoffAI's protection engine at the measured version (byte-identical output to commit 151e5dd).
`python lab/reproduce.py full` needs it to rebuild the protected pages; `python lab/reproduce.py verify` does not.

- **To keep it private:** delete the `engine/` folder (and, if wanted, `shared/bots.json`, which only the engine reads).
  Everything else still works, and `full` stops with a clear message before the engine step.
- If it stays public, note that `LICENSE` (MIT) would cover it, and that `lab/README.md` (the lab notes, needed by
  `verify`) also describes how the decoy is placed (engine changelog). Consider both together.

## Every file

| File | Bytes | What | Notes |
|---|---|---|---|
| `README.md` | 7.6 KB | plain-words summary, how to cite, how to reproduce | |
| `METHODOLOGY.md` | 19 KB | methodology v1.0.0 | |
| `LICENSE` | 1.2 KB | MIT, for the code | |
| `LICENSE-DATA` | 1.1 KB | CC BY 4.0, for the data and text | notice plus the full CC BY 4.0 legal code |
| `CITATION.cff` | 1.3 KB | citation metadata | no DOI yet |
| `.zenodo.json` | 1.4 KB | Zenodo metadata | |
| `.gitignore`, `.gitattributes` | | | |
| `PUBLIC-FILES.md` | | this list | delete before publishing |
| `data/DATASHEET.md` | 5.9 KB | what the dataset is, fields, licence, limits | |
| `data/pages.csv` | 334 KB | 999 pages: URL, crawl, WARC file, offset/length or record id, SHA-256, platform, genre | third-party URLs from Common Crawl, no content |
| `data/results.csv` | 7.6 MB | 89,910 rows: page x engine x pipeline x visitor, word counts, survival, payload share, drop reason, timing | no text |
| `data/weights.csv` | 286 KB | 4,995 rows: bytes added and transform time per page and level | |
| `data/render.csv` | 49 KB | 910 rows: visible change checks for 229 sampled pages | |
| `lab/README.md` | 24 KB | the lab notes (results, engine changelog, image studies, six-page study) | see the engine decision |
| `lab/reproduce.py` | 18 KB | `verify` / `full` / `write` | |
| `lab/export_data.py` | 6.7 KB | writes `data/` from the benchmark outputs | |
| `lab/results-bench-main.json` | 160 KB | old engine results | |
| `lab/results-bench-new.json` | 160 KB | new engine results | |
| `lab/results-bench-trafilatura-settings.json` | 41 KB | trafilatura default / recall results | |
| `lab/results-weights-new.json` | 1 KB | weight summary | |
| `lab/results-render-noscripts.json` | 107 KB | render check, page scripts off | page ids only |
| `lab/results-render-scripts.json` | 104 KB | render check, page scripts on (referenced by the lab notes) | page ids only |
| `lab/results-render-scripts-recheck.json` | 5.7 KB | 3x3 re-render of that run | page ids only |
| `lab/results-stats.json` | 20 KB | sample sizes and confidence intervals | |
| `lab/bench/bench.py` | 8.9 KB | benchmark: every page x variant x pipeline | |
| `lab/bench/pipelines.py` | 7.3 KB | the pipeline replicas | |
| `lab/bench/report.py` | 3.5 KB | README tables | |
| `lab/bench/stats.py` | 7.5 KB | Wilson and bootstrap intervals | |
| `lab/bench/variants.mjs` | 2 KB | renders each visitor's copy with the engine | |
| `lab/bench/weights.py` | 1.4 KB | weight summary | |
| `lab/bench/render_check.py` | 8.1 KB | headless Chrome visible-change check | Windows paths for Chrome and temp |
| `lab/bench/render_recheck.py` | 2.1 KB | 3x3 re-render of flagged pages | |
| `lab/corpus/cc_index.py` | 3.7 KB | corpus step 1: Common Crawl index sampling | |
| `lab/corpus/cc_fetch.py` | 6 KB | corpus step 2: range-request fetch | |
| `lab/corpus/cc_warc_scan.py` | 5.1 KB | corpus top-up from WARC scans | |
| `lab/corpus/finalize.py` | 3.1 KB | corpus step 3: hashes and genre rule | |
| `lab/corpus/refetch.py` | 3.9 KB | rebuild the corpus from the manifest | |
| `lab/corpus/manifest.jsonl` | 491 KB | the page list (same facts as `data/pages.csv`) | |
| `lab/samples/artist.html` | 2.2 KB | our own fictional test artist page (corpus page `sample-artist`) | |
| `engine/hostile.ts` | 11.8 KB | the protection engine | **owner decision** |
| `shared/bots.json` | 4.1 KB | AI robot list the engine reads (the same list is public on pissoffai.com/robots) | only needed with the engine |

## Not included on purpose

- Page HTML and extracted text (third-party content; anyone can fetch the pages from Common Crawl by `data/pages.csv`).
- The five saved Wikipedia sample pages (CC BY-SA; cannot be re-fetched byte for byte, so `full` reports them).
- The corpus-wide MinHash dedup inputs (need the text).
- The image studies' inputs and scripts (`lab/images/`), the Gate study (`lab/gate/`), the six-page study scripts, the
  site, the edge worker, the plugins and anything with credentials.
- `scripts/test-engine.mjs` and `lab/bench/regressions.json` (the engine's regression test; depends on the site repo).

## Commit identity

The local commit uses the git identity `justicedudley <justicedudley@gmail.com>`. That email becomes public with the
history. To publish under another address (for example hello@pissoffai.com), re-commit before the first push.
