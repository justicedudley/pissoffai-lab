# Datasheet: pissoffAI lab text benchmark, version 1.2.0

Version 1.0.0 released 29 November 2026, version 1.1.0 (`data/v1.1/`, below) 30 November 2026 (measured 29 November),
version 1.2.0 (`data/v1.2/gate/`, below) 1 December 2026, by pissoffAI (Justice McCracken, hello@pissoffai.com). Method: `METHODOLOGY.md`. The opt-out study (`lab/optout/`, below) is
a separate dataset in the same release.

## What it is

Measurements of how much of a web page's own text reaches the training text of open-source AI data pipelines, for
3,641 artist, photography and writing pages from two Common Crawl snapshots (999 in version 1.0, 2,642 more in version
1.1), with and without pissoffAI's protection engine. There is **no
page HTML and no extracted text** in this dataset: only where each page lives in Common Crawl, its hash, labels and our
numbers. Every published figure of the benchmark can be recomputed from these files with
`python lab/reproduce.py verify`.

## Files (version 1.0, `data/`)

### `pages.csv` (999 rows, one per page)

| Field | Meaning |
|---|---|
| `id` | page id: `<platform>-<first 12 hex digits of sha256>`, or `sample-...` for the lab samples |
| `url` | the address Common Crawl captured (for the Wikipedia samples, the article address) |
| `crawl` | Common Crawl crawl id (`CC-MAIN-2026-43`); empty for the 6 samples |
| `warc` | path of the WARC file on `https://data.commoncrawl.org/` |
| `offset`, `length` | byte range of the gzip-compressed WARC record (pages found through the index) |
| `record_id` | WARC-Record-ID (pages found by scanning WARC files; no offset was recorded for these) |
| `sha256` | SHA-256 of the page as decoded text saved as UTF-8 (charset from the HTTP header or page, else UTF-8) |
| `bytes` | size of that UTF-8 text |
| `platform` | wordpress, squarespace, carrd, webflow, plain-neocities, wix, plain-github, cargo, blogger, samples |
| `genre` | art, photo or writing (strict keyword rule, `lab/corpus/finalize.py`) |
| `source` | `commoncrawl` (index + range request), `commoncrawl-warc-scan`, `pissoffai-sample` (our own test page), `wikipedia-2026-11-20` |

### `results.csv` (89,910 rows, one per page x engine x pipeline x visitor)

| Field | Meaning |
|---|---|
| `engine` | `old` (commit 5036706, before the lab-driven fixes) or `new` (commit 151e5dd); see METHODOLOGY section 2 |
| `page_id` | `pages.csv` id |
| `pipeline` | fineweb, dclm, c4, pilecc, nemotron, reader, markdown, markdown+filters, and for the new engine also trafilatura-default, trafilatura-recall |
| `variant` | what the visitor received: `L0` (no protection), `L2-browser`, `L3-browser` (scraper posing as a browser), `L3-search` (verified search engine), `L5-bot` (unverified bot) |
| `extracted_words` | words the extractor pulled out, before filters |
| `final_words` | words left after the filters (0 when the page was dropped) |
| `base_words` | `final_words` of the same page and pipeline at L0: the size of the page's real trainable text. 0 means the pipeline keeps nothing from this page even unprotected, so the page is left out of that pipeline's numbers |
| `real_survival` | share of the real text's distinct word 5-grams still present in this variant's training text (empty when `base_words` is 0) |
| `payload_share` | share of this variant's training text that is not from the real page (empty when nothing was kept) |
| `drop` | first filter that rejected the page (name: rule), `no text extracted`, `language (<score>)`, or empty if kept |
| `ms` | time the pipeline took on this page, in milliseconds (depends on the machine; not used for any claim) |

### `weights.csv` (4,995 rows, one per page x visitor)

`page_id`, `variant` (L1-browser, L2-browser, L3-browser, L3-search, L5-bot), `html_bytes` (original page),
`bytes_added` (negative at level 5, where the bot gets only a decoy), `transform_ms` (Node.js, one run),
`gzip_bytes_added` (gzip level 6, protected minus original), `in_gzip_sample` (1 for the 250 pages, every 4th in list
order, that the published gzip medians use).

### `render.csv` (910 rows, one per sampled page x visitor)

229 pages (25 random per platform, all 6 samples), headless Chrome, network blocked, page scripts off. `error` is 1 for
the 2 pages that timed out. `text_same`, `ax_same`, `shot_same`: 1 if the protected page's visible text, accessibility
tree or first-screen screenshot matched the untouched page, 0 if it differed, empty if the untouched page did not render the same way twice (not scored).

## How it was collected

Pages: Common Crawl CC-MAIN-2026-43 (October 2026), sampled through the Common Crawl index for hosted-platform
subdomains and by scanning the start of 22 random WARC files for custom-domain sites, then filtered to English
artist, photography and writing pages (`lab/corpus/`). Measurements: `lab/bench/` on 26 November 2026 (render check
27 November 2026). Full detail and software versions: `lab/METHODOLOGY.md`.

## Version 1.1: `data/v1.1/` (measured 29 November 2026)

Version 1.1 adds benchmark 2 (a second corpus) and engine step 8 (insertion points found by a small HTML scanner
instead of text search, `lab/README.md`, engine changelog). The files in `data/` above are version 1.0 and are not
changed. Same fields as above, plus an `engine` column in `weights.csv` and `render.csv`. Engine labels:
`step7` = the engine of version 1.0 (the `new` engine above), `step8` = the engine after step 8. Ten pipelines (the
eight above plus trafilatura-default and trafilatura-recall).

- `data/v1.1/corpus-2/`: 2,642 English artist, photography and writing pages from Common Crawl CC-MAIN-2026-47, one
  page per site, none on a host of the 999-page corpus (`lab/corpus-2/`, sampling counts in
  `lab/corpus-2/sampling.json`). `pages.csv`; `results.csv`, `weights.csv` and `render.csv` for both `step7` and
  `step8`. `pages.csv` rows found by the WARC scan carry both `offset`/`length` and `record_id`. The render check
  covers 215 sampled pages per engine (25 per platform, Cargo 15); `step8`: 2 timed out.
- `data/v1.1/corpus-1/`: the 999 pages of version 1.0 (`data/pages.csv`) with `step8` only; their `step7` rows are the
  `new` rows of `data/results.csv`. `results.csv`, `weights.csv`, `render.csv` (229 sampled pages, 25 per platform; 2 timed out and 2 were not rendered because the run was stopped while paused for a game, all 4 with `error` 1).

`python lab/reproduce.py verify` recomputes, from these files alone, `lab/results-bench-2026-11.json` (corpus 2,
`step7`), `lab/results-bench-v1.1-corpus-2.json` and `lab/results-bench-v1.1-corpus-1.json` (`step8`), the statistics
(`lab/results-stats-2026-11.json`, both engines on corpus 2; `lab/results-stats-v1.1-corpus-1.json`; both corpora
together on `step8`, `lab/results-stats-v1.1-combined.json`), the weight and render summaries for each engine and corpus
(`lab/results-weights-*.json`, `lab/results-render-2026-11.json`, `lab/results-render-v1.1-corpus-*.json`), and the
three version 1.1 tables in `lab/README.md`. Method: version 1.1.0
of `lab/METHODOLOGY.md`. Cargo has only 15 pages in corpus 2.

## Version 1.2: `data/v1.2/gate/` (measured 1 December 2026)

Level 3 with pissoffAI's browser check on (the default from level 3), for a scraper that fetches HTML and runs no page
script (visitor `L3-gate-noscript`): such a client receives the check page for every URL, never the page. Same fields
as `results.csv` above, engine label `gate` (the engine plays no part: the check page is the same for every page), ten
pipelines, visitors `L0` (the untouched page, the reference) and `L3-gate-noscript`. No `pages.csv`: the pages are
those of `data/pages.csv` (`corpus-1/`, 999 pages) and `data/v1.1/corpus-2/pages.csv` (`corpus-2/`, 2,642 pages).

- `data/v1.2/gate/corpus-1/results.csv`, `data/v1.2/gate/corpus-2/results.csv`: one row per page x pipeline x visitor.

`python lab/reproduce.py verify` recomputes `lab/results-bench-gate-corpus-1.json`, `lab/results-bench-gate-corpus-2.json`,
`lab/results-stats-gate.json` and the browser-check table in `lab/README.md` from these files alone, and checks that no
row of `L3-gate-noscript` carries any real word. The result is true by construction (the client is never sent the page);
the intervals only say how many pages were run. Method: version 1.2.0 of `METHODOLOGY.md`, section 2.

## Version 1.2: the opt-out study, `lab/optout/` (measured 6 to 30 November 2026)

A separate dataset: whether websites on 13 website builders, and random websites as the general web, ask AI training
crawlers to stay out (robots.txt rules, `Content-Signal`, `noai`/`noimageai` tags and headers, TDMRep, ai.txt). Method:
`METHODOLOGY.md`, section 10, and `lab/optout/PLAN.md`.

- `lab/optout/results-phaseA.json`, `results-phaseA.md`: the Common Crawl part (CC-MAIN-2026-47, robots.txt fetched 6
  to 13 November 2026, plus home-page copies where Common Crawl has one). Totals and Wilson intervals per builder, the
  general-web baseline (38,091 sites), the platform templates found, and one row per sampled site (11,907): its builder
  stratum, robots.txt status and the signals found.
- `lab/optout/results-phaseB.json`, `results-phaseB.md`: the live check of 3,749 sites (29 and 30 November 2026, at most 4
  requests per site): totals and intervals per builder, signal counts, what could not be measured and why, and one row
  per site.
- **No host names and no page text.** Each row names its site only by `sha256("pissoffai-optout-2026:" + host)`. The
  signals are public robots.txt and header facts. The raw host list is kept outside this repository and is not
  published.
- Produced by `phase_a.py` (with `cc.py`, `signals.py`) and `phase_b_frame.py`, `scan_live.py`, `phase_b_report.py`.
  `python lab/reproduce.py verify` does not recompute these files: rerunning them needs Common Crawl (part A) or live
  sites (part B), and live sites change.
- Licence: CC BY 4.0, like the rest of the data. Credit "pissoffAI lab" and the version. To have a site's row removed,
  write to hello@pissoffai.com with its address; we remove the row whose code matches.
- Limits: asking is a request, not a lock (we measure whether a site asks, not whether any crawler obeys); all kinds of
  sites, not only artists; builders not weighted by size; WordPress.com not measurable (429 in Common Crawl, 403 live);
  one snapshot in time.

## Licence and terms

- This dataset (the CSV files and this datasheet): **CC BY 4.0**. Credit "pissoffAI lab" and the version.
- The pages themselves are not included and belong to their authors. They can be fetched from Common Crawl
  (`lab/corpus/refetch.py`) under the Common Crawl terms of use (https://commoncrawl.org/terms-of-use). The
  Wikipedia sample pages are CC BY-SA and were saved from Wikipedia on 20 November 2026; they are not in Common Crawl.
- Page URLs are public addresses from Common Crawl. Some are personal sites. To have a page removed from the list, write
  to hello@pissoffai.com.

## Limits

- Not a random sample of the web or of creators' sites: platforms are not weighted by market share, and Wix, Cargo,
  Blogger and GitHub Pages are small samples. English only, one crawl per corpus.
- The pipelines are open-source replicas, some approximate (see METHODOLOGY section 3). No AI company's private
  pipeline was tested and no model was trained.
- `ms` and `transform_ms` are single-run timings on one busy Windows machine.
- The corpus-wide MinHash dedup results in `lab/results-bench-*.json` (`_dedup_fineweb`) need the extracted text and
  cannot be recomputed from this dataset.
- Five Wikipedia sample pages cannot be fetched again byte for byte (Wikipedia changes).
