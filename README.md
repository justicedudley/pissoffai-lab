# pissoffAI lab

What reaches AI training data from creators' websites. Methodology and dataset, version 1.2.0 (1 December 2026).
By Justice McCracken, pissoffAI. Contact: hello@pissoffai.com.

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24667608.svg)](https://doi.org/10.5281/zenodo.24667608)

## Results first

At pissoffAI's level 3, for a scraper that pretends to be a normal browser, with the current engine (step 8), on 3,641
real artist, photography and writing pages from two Common Crawl snapshots:

- **The five tool chains the engine targets together** (FineWeb, DCLM-style, C4, Nemotron-CC-style and the "reader
  mode" tool AI apps use) let through 0.02% of the pages' real words.
- **FineWeb, C4 and a Nemotron-style setup:** no page leaked any of its own words (0 of 1,732, 0 of 2,450 and 0 of
  1,914 pages). With 95% confidence, the true leak rate for pages like these is at most 0.22%, 0.16% and 0.20%.
- **trafilatura at its default settings and set to keep more text** (then the FineWeb filters): 0 of 1,805 and 0 of
  1,774 pages.
- **A DCLM-style setup:** 2 of 1,793 pages leaked, 0.08% of the words.
- **The reader tool:** 8 of 3,507 pages leaked, 0.003% of the words (7 are Cargo pages with almost no text, where the
  tool falls back to the page title).
- **Before our fixes** (our engine on 26 November 2026, first batch), the same test let real words through on 72 of 402
  pages with FineWeb and 285 of 592 pages with C4. We published that, found why, and fixed it. A second batch of pages
  then found 18 more leaks on unusual layouts; engine step 8 fixed 16 of them.
- **What level 3 alone can't beat:** tool chains with no quality filter (Pile-CC style, plain HTML to markdown) still
  get about 99.9% and 99.8% of the words of any page they receive, and scrapers that run a real browser see what people
  see.

**With the browser check (version 1.2.0).** Level 3 with the browser check, on by default: a scraper that doesn't run
page scripts gets only the check page, so 0 real words reached any of the 10 tools on 3,641 pages, including the two
that keep everything. True by construction: it is never sent the page. Its limits:

- People without JavaScript can press Continue and read 20 pages every 10 minutes. A scraper can do the same, and by
  starting new passes it reaches the cap of 150 pages per internet address every 10 minutes (143 in our test), so
  level-3 pages trickle through, and collectors that keep everything keep the real words on those.
- Headless Chrome, including stealth setups, gets the decoy.
- A robot driving a real browser with every sign of automation hidden, on rotating home internet addresses, still gets
  through. It is then held by the caps: 40 pages per session and 150 per internet address every 10 minutes.

Collectors that keep every word with no filter still get the real text from any page they receive. With the browser
check on (the default from level 3), robots that don't run a real browser get only the check page unless they press its
Continue button, and the rest are slowed to 40 pages per session and 150 per address every 10 minutes (20 per session
after Continue). A robot driving a real browser with its automation hidden, on rotating home addresses, can still read
pages at that pace. Per-tool rows: `lab/README.md`, "Level 3 with the browser check"; the check's rules:
[METHODOLOGY.md](METHODOLOGY.md), section 2.

The full table, with sample sizes and 95% confidence intervals (generated from `data/v1.1/` by
`python lab/reproduce.py write`, checked by `python lab/reproduce.py verify`):

<!-- stats:v1.1-combined -->
Level 3, scraper posing as a browser, engine step 8, both corpora: 3,641 pages (999 from CC-MAIN-2026-43 and
2,642 from CC-MAIN-2026-47, one per site). n = pages where the pipeline keeps some text from the unprotected page.
Pages leaking = pages where any of that real text still reaches training (95% Wilson interval). Real text reaching
training is weighted by words (95% page-level bootstrap, 10,000 resamples, seed 20261129).

| Pipeline | n | Pages leaking, both corpora | Real text reaching training, both corpora | Corpus 1 (999 pages) | Corpus 2 (2,642 pages) |
|---|---|---|---|---|---|
| FineWeb | 1732 | 0 of 1732 (at most 0.2%) | 0.00% (no spread: every page 0.00%) | 0 of 402, 0.00% | 0 of 1330, 0.00% |
| DCLM-style | 1793 | 2 of 1793 = 0.1% (0.0%-0.4%) | 0.08% (0.00%-0.25%) | 1 of 436, 0.29% | 1 of 1357, 0.00% |
| C4 | 2450 | 0 of 2450 (at most 0.2%) | 0.00% (no spread: every page 0.00%) | 0 of 592, 0.00% | 0 of 1858, 0.00% |
| Nemotron-CC-style | 1914 | 0 of 1914 (at most 0.2%) | 0.00% (no spread: every page 0.00%) | 0 of 481, 0.00% | 0 of 1433, 0.00% |
| HTML to markdown + FineWeb filters | 378 | 0 of 378 (at most 1.0%) | 0.00% (no spread: every page 0.00%) | 0 of 89, 0.00% | 0 of 289, 0.00% |
| Reader, no filters | 3507 | 8 of 3507 = 0.2% (0.1%-0.4%) | 0.00% (0.00%-0.01%) | 7 of 947, 0.01% | 1 of 2560, 0.00% |
| Pile-CC-style, no filters | 2732 | 2732 of 2732 (at least 99.9%) | 99.94% (99.92%-99.95%) | 664 of 664, 99.94% | 2068 of 2068, 99.94% |
| HTML to markdown, no filters | 3629 | 3622 of 3629 = 99.8% (99.6%-99.9%) | 99.81% (99.78%-99.83%) | 991 of 996, 99.76% | 2631 of 2633, 99.82% |
| trafilatura default + FineWeb filters | 1805 | 0 of 1805 (at most 0.2%) | 0.00% (no spread: every page 0.00%) | 0 of 408, 0.00% | 0 of 1397, 0.00% |
| trafilatura favor_recall + FineWeb filters | 1774 | 0 of 1774 (at most 0.2%) | 0.00% (no spread: every page 0.00%) | 0 of 398, 0.00% | 0 of 1376, 0.00% |

The five pipelines the engine targets that keep less than everything (FineWeb, DCLM-style, C4, Nemotron-CC-style, Reader) together: 0.017% of real words reach training (0.000%-0.053%; 2,474 of 14,155,672 reference words, 10 of 3549 pages).

Level 5, unverified bot, engine step 8, both corpora: 0 pages leaking across the 10 pipelines (n = 378 to 3629 per pipeline).
<!-- /stats:v1.1-combined -->

Limits, in short: public open-source tools only (AI companies do not publish their own pipelines, and we did not test
them), some recipe parts not run (model-based quality classifiers, C4's corpus-wide dedup), no model trained, two
crawls, English pages, creators' sites only. Engine step 8 was written after the second batch showed its leaks, so that
batch on step 8 is not a fresh test. The browser check is not tested on phones, screen readers or privacy browsers, and
its own code is part of the pissoffAI service, not of this repository. Everything is in [METHODOLOGY.md](METHODOLOGY.md).

## In plain words

Before an AI model learns from the web, its builders run every page through free tools that pull out the main text and
throw away anything that looks like junk. We took real artist, photography and writing pages from Common Crawl (the
public copy of the web most AI text collections start from): 999 from the October 2026 crawl and 2,642 from the
November 2026 crawl, one page per site. We ran each one through open-source copies of ten of those tool chains and
measured how much of each page's own words still reached the text a builder would train on: first as the page is, then
as pissoffAI serves it to different visitors.

## How to cite

McCracken, J. (2026). *pissoffAI lab: What reaches AI training data from creators' websites* (Version 1.2.0)
[Methodology and dataset]. pissoffAI. https://doi.org/10.5281/zenodo.24667608

```bibtex
@misc{mccracken2026pissoffailab,
  author       = {McCracken, Justice},
  title        = {pissoffAI lab: What reaches AI training data from creators' websites},
  year         = {2026},
  month        = dec,
  version      = {1.2.0},
  publisher    = {pissoffAI},
  howpublished = {Methodology and dataset},
  doi          = {10.5281/zenodo.24667608},
  url          = {https://pissoffai.com/research}
}
```

All versions (always the newest): https://doi.org/10.5281/zenodo.24667608. Version 1.1.0:
https://doi.org/10.5281/zenodo.24667609. Version 1.2.0 gets its own DOI when Zenodo archives the release.
Archived on Zenodo. `CITATION.cff` has the same details for GitHub's "Cite this repository" button. Please cite the
version you used: 1.0.0 for the first 999-page results with engine step 7, 1.1.0 for both batches with step 8, 1.2.0
for the browser-check results.

## Version history

| Version | Date | What changed |
|---|---|---|
| 1.2.0 | 2026-12-01 | Adds the browser check (Gate), hardened and on by default from level 3: a scraper that runs no page scripts, both corpora, all ten tool chains (`data/v1.2/gate/`; 0 pages leaking, true by construction); the check's rules, caps and Continue path; client runs (headless Chrome, Continue without JavaScript, real browsers) and the limits. No 1.0.0 or 1.1.0 number changed. |
| 1.1.0 | 2026-11-30 | Adds a second corpus (CC-MAIN-2026-47, 2,642 pages, one per site) and engine step 8 (structure-aware insertion points). Both corpora re-run on step 8 (`data/v1.1/`); the second corpus also with step 7. Intervals for each corpus and both together. No 1.0.0 number changed. |
| 1.0.0 | 2026-11-29 | First versioned release: 999 pages (CC-MAIN-2026-43), engine step 7, sample sizes and 95% confidence intervals, dataset, one-command check. |

## How to reproduce

Check every published number from the dataset alone. Needs only Python 3.9 or later, no packages, no page text:

```
python lab/reproduce.py verify
```

It recomputes every cell of the results files in `lab/`, the tables and figures in `lab/README.md` and the blocks above
and in `METHODOLOGY.md` from `data/*.csv` (version 1.0.0), `data/v1.1/*/*.csv` (version 1.1.0) and
`data/v1.2/gate/*/*.csv` (version 1.2.0), checks the browser-check client figures against `lab/gate/results-*.json`, and
exits with an error if any differs.

Rebuild the first corpus from the pages themselves (needs the pinned Python packages listed in METHODOLOGY.md section
7, Node.js 23 or later and `engine/hostile.ts`):

```
python lab/reproduce.py full --limit 20     # the first 20 pages, a few minutes
python lab/reproduce.py full                # all 999 pages, about 10 minutes with 8 workers
```

`full` re-fetches any missing page from Common Crawl by its address in `lab/corpus/manifest.jsonl` and checks its
SHA-256, renders what each visitor receives, runs the pipelines, then writes the report, statistics and dataset into
`build/` and compares them with `data/v1.1/corpus-1/` (engine step 8; `--against 1.0` with the step-7 engine compares
with `data/`). The second corpus is rebuilt with `lab/corpus/refetch.py --manifest lab/corpus-2/manifest.jsonl` and the
steps in `lab/README.md`. Settings: `PA_CORPUS` (where the page HTML goes, default `D:/tmp/pissoffai-lab/corpus`),
`PA_LID` (path to fastText `lid.176.bin`), `PA_SAMPLES` (saved copies of the five Wikipedia sample pages, which cannot be
fetched again byte for byte).

## What is here

| Path | What |
|---|---|
| `METHODOLOGY.md` | how pages were picked, exact tools and versions, metric definitions, statistics, limits, version history |
| `data/` | version 1.0.0 dataset (CSV, CC BY 4.0) and the datasheet: `pages.csv`, `results.csv`, `weights.csv`, `render.csv` |
| `data/v1.1/corpus-1/`, `data/v1.1/corpus-2/` | version 1.1.0: both corpora with engine step 8, the second also with step 7 |
| `data/v1.2/gate/corpus-1/`, `data/v1.2/gate/corpus-2/` | version 1.2.0: level 3 with the browser check, a scraper that runs no page scripts (visitor `L3-gate-noscript`), both corpora |
| `lab/gate/` | the browser-check client runs: scripts and results (headless Chrome, Continue without JavaScript, real browsers) |
| `lab/README.md` | the lab notes: full results, where the leaks came from, engine changelog, image studies (not part of this dataset) |
| `lab/reproduce.py` | `verify`, `full` and `write` |
| `lab/bench/` | the pipelines, benchmark, report, statistics, weight and render checks, the browser-check rows (`gate_rows.py`, `gate_variant.mjs`) |
| `lab/corpus/`, `lab/corpus-2/` | how each corpus was sampled, the page lists (`manifest.jsonl`) and `refetch.py` |
| `lab/results-*.json` | the published results files |
| `engine/hostile.ts` | pissoffAI's protection engine at the measured version, step 8 (only `full` needs it); `shared/bots.json` is the robot list it reads |

No page HTML and no extracted text are in this repository. The pages belong to their authors and can be fetched from
Common Crawl under its terms of use. To have a page removed from the lists, write to hello@pissoffai.com.

## Licence

Code: MIT (`LICENSE`). Data (`data/`, results files): CC BY 4.0 (`LICENSE-DATA`).

## Contact

Justice McCracken, pissoffAI, hello@pissoffai.com. Corrections and cases where it fails are welcome.
