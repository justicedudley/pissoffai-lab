# pissoffAI lab

What reaches AI training data from creators' websites. Methodology and dataset, version 1.2.0 (1 December 2026).
By Justice McCracken, pissoffAI. Contact: hello@pissoffai.com. The same study, with the same numbers, is on
https://pissoffai.com/research.

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24667608.svg)](https://doi.org/10.5281/zenodo.24667608)

## Results in plain words

We ran about 3,600 pages from real artist, photography and writing sites, taken from two Common Crawl snapshots (October
and November 2026), through copies of five public tools AI builders use to clean web text. **At pissoffAI's level 3,
0.02% of the sites' real words got through those five public AI data filters** (95% confidence interval 0.00% to 0.05%,
3,549 pages). Counting only the pages each tool kept real words from when they were unprotected, real words still got
through with pissoffAI on 0 of the 1,732 pages for FineWeb's tools, 0 of the 2,450 for C4's and 0 of the 1,914 for a
Nemotron-style setup; 2 of the 1,793 for a DCLM-style setup and 8 of the 3,507 for the reader tool.

Before an AI learns from the web, its builders run every page through free tools that pull out the text and throw away
what looks like junk. We took 3,641 real pages from Common Crawl (the public copy of the web most AI text collections
start from): 999 from the October 2026 crawl and 2,642 from the November 2026 crawl, one page per site. We ran them
through open-source copies of ten of those tool chains, with and without pissoffAI, and counted how much of each page's
own words still got through. Every number says how many pages it rests on and comes with a 95% confidence interval, and
anyone can check it with one command (`python lab/reproduce.py verify`).

### Without protection vs With pissoffAI (level 3)

Each row runs the same 3,641 real pages through a copy of a public tool AI builders use to clean web text, first
unprotected, then protected by pissoffAI at level 3, and shows how many pages still gave up real words.

**Tools that filter: what pissoffAI is built for**

| Tool | What it is | Without protection | With pissoffAI (level 3) |
|---|---|---|---|
| FineWeb | Hugging Face's public recipe: trafilatura, then Gopher, C4 and FineWeb filters | **all** the real words got through, on **1,732** pages. It drops the other 1,909 pages by itself (too little text, menus, other languages), with or without us. | **0 of those 1,732 pages** still gave up real words. 0.00% of the real words got through. 95% interval for pages: at most 0.22% |
| C4 | Google's older recipe: all the text on the page, then C4 filters | **all** the real words got through, on **2,450** pages. It drops the other 1,191 pages by itself (too little text, menus, other languages), with or without us. | **0 of those 2,450 pages** still gave up real words. 0.00% of the real words got through. 95% interval for pages: at most 0.16% |
| Nemotron style | jusText, then the same kind of filters | **all** the real words got through, on **1,914** pages. It drops the other 1,727 pages by itself (too little text, menus, other languages), with or without us. | **0 of those 1,914 pages** still gave up real words. 0.00% of the real words got through. 95% interval for pages: at most 0.20% |
| DCLM style | resiliparse, then the same kind of filters | **all** the real words got through, on **1,793** pages. It drops the other 1,848 pages by itself (too little text, menus, other languages), with or without us. | **2 of those 1,793 pages** still gave up real words. 0.08% of the real words got through. 95% interval for words: 0.00% to 0.25% |
| Reader | the "reader mode" tool AI apps use to turn a page into text | **all** the real words got through, on **3,507** pages. It drops the other 134 pages by itself (too little text, menus, other languages), with or without us. | **8 of those 3,507 pages** still gave up real words. 0.003% of the real words got through. 95% interval for words: 0.001% to 0.007% |
| trafilatura, default | trafilatura at its default settings, then the FineWeb filters | **all** the real words got through, on **1,805** pages. It drops the other 1,836 pages by itself (too little text, menus, other languages), with or without us. | **0 of those 1,805 pages** still gave up real words. 0.00% of the real words got through. 95% interval for pages: at most 0.21% |
| trafilatura, recall | trafilatura set to keep more text, then the FineWeb filters | **all** the real words got through, on **1,774** pages. It drops the other 1,867 pages by itself (too little text, menus, other languages), with or without us. | **0 of those 1,774 pages** still gave up real words. 0.00% of the real words got through. 95% interval for pages: at most 0.22% |
| Markdown with filters | the whole page as text, then the FineWeb filters | **all** the real words got through, on **378** pages. It drops the other 3,263 pages by itself (too little text, menus, other languages), with or without us. | **0 of those 378 pages** still gave up real words. 0.00% of the real words got through. 95% interval for pages: at most 1.01% |

**No filter: level 3 alone can't stop these; the browser check keeps most of them out.** They keep every paragraph of
any page they receive, so at level 3 alone real words stay in, and our decoy only makes their haul bigger and noisier.
With the browser check on, robots that don't run a real browser get only the check page (below).

| Tool | What it is | Without protection | With pissoffAI (level 3) |
|---|---|---|---|
| Pile-CC style | jusText with no quality filter after it | **all** the real words got through, on **2,732** pages. It drops the other 909 pages by itself (too little text, menus, other languages), with or without us. | **2,732 of those 2,732 pages** still gave up real words. About 99.9% of the real words got through. 95% interval for words: 99.92% to 99.95% |
| Plain markdown | the whole page turned into text, no filter | **all** the real words got through, on **3,629** pages. It drops the other 12 pages by itself (too little text, menus, other languages), with or without us. | **3,622 of those 3,629 pages** still gave up real words. About 99.8% of the real words got through. 95% interval for words: 99.78% to 99.83% |

Level 3, scraper posing as a browser, engine step 8, both runs (3,641 pages). "Without protection" counts the pages where
the tool keeps some of the site's real words from the unprotected page; the others cannot leak through it. A page counts
as giving up real words if any of its own text reaches training. Intervals: Wilson for pages, page-level bootstrap with
10,000 resamples for words. Where no page leaked, the words share has no spread, so we show the page interval instead.

<details>
<summary>History: each run on its own, and the older engine (before 26 November 2026)</summary>

| Tool | Run 1: pages that still gave up real words with pissoffAI, of those that did without | Run 2: the same | Both runs: 95% interval for the share of pages | Older engine: share of real words that got through |
|---|---|---|---|---|
| FineWeb | 0 of 402 | 0 of 1,330 | at most 0.22% | 15.68% |
| C4 | 0 of 592 | 0 of 1,858 | at most 0.16% | 54.55% |
| Nemotron style | 0 of 481 | 0 of 1,433 | at most 0.20% | 99.32% |
| DCLM style | 1 of 436 | 1 of 1,357 | 0.03% to 0.41% | 5.17% |
| Reader | 7 of 947 | 1 of 2,560 | 0.12% to 0.45% | 4.73% |
| trafilatura, default | 0 of 408 | 0 of 1,397 | at most 0.21% | not run |
| trafilatura, recall | 0 of 398 | 0 of 1,376 | at most 0.22% | not run |
| Markdown with filters | 0 of 89 | 0 of 289 | at most 1.01% | 0.00% |
| Pile-CC style | 664 of 664 | 2,068 of 2,068 | at least 99.9% | 99.97% |
| Plain markdown | 991 of 996 | 2,631 of 2,633 | 99.60% to 99.91% | 99.89% |

Run 1: 999 pages from Common Crawl's October 2026 crawl. Run 2: 2,642 pages from the November 2026 crawl, one page per
site. Both runs use today's engine (step 8). "Older engine" is the level 3 we ran until 26 November 2026, measured on run
1 only; we found why it leaked and fixed it.

</details>

**What we found, in short.**

- **FineWeb, C4, Nemotron style:** no page leaked. With samples this size, the true share of pages that leak is very
  likely under 0.22%.
- **The 10 pages still leaking.** A DCLM-style setup keeps a part of 2 WordPress pages where we place nothing (a
  page-builder article block, and an author box in the page header). The reader tool falls back to the page title on 7
  Cargo pages with almost no text, and lets part of one GitHub Pages page through.
- **Before our fixes:** on 26 November 2026, on run 1, our engine still let real words through with FineWeb on 72 of the
  402 pages that gave them up without protection (15.68% of the words), and with C4 on 285 of the 592 (54.55%). We
  published that, found why, and fixed it.
- **Run 2 found leaks, and we fixed most.** On the engine of 26 November, run 2 had 18 leaks across the tool chains we
  target, on unusual page layouts. Engine step 8 reads each page's structure before placing anything; on the same pages
  2 remain, and no page that was clean before leaks now.
- **Level 5.** Unverified bots got only the decoy: 0 pages leaking across all ten tool chains.
- **No change for people.** In a browser with page scripts off, the visible text at level 3 matched the unprotected page
  on 225 of 225 sampled pages in run 1 and 213 of 213 in run 2 (444 pages sampled, up to 25 per platform).

### With the browser check (on by default from level 3): a scraper that runs no page scripts

| Tool | Pages that gave up real words |
|---|---|
| FineWeb | **0 of 1,732** |
| C4 | **0 of 2,450** |
| Nemotron style | **0 of 1,914** |
| DCLM style | **0 of 1,793** |
| Reader | **0 of 3,507** |
| trafilatura, default | **0 of 1,805** |
| trafilatura, recall | **0 of 1,774** |
| Markdown with filters | **0 of 378** |
| Pile-CC style (no filter) | **0 of 2,732** |
| Plain markdown (no filter) | **0 of 3,629** |

Level 3 with the browser check, on by default: a scraper that doesn't run page scripts gets only the check page, so 0
real words reached any of the 10 tools on 3,641 pages, including the two that keep everything. True by construction: it
is never sent the page.

What the browser check does not stop:

- Headless Chrome, including stealth setups, gets the decoy.
- People without JavaScript can press Continue and read about 40 pages every 10 minutes. A scraper can do the same: on
  one internet address that is about 40 level-3 pages every 10 minutes across all our sites, and collectors that keep
  everything keep the real words on those. Going over closes Continue for that address for 6 hours.
- A robot driving a real browser with every sign of automation hidden, on rotating home internet addresses, still gets
  through. It is then held by the caps: 40 pages per session and 150 per internet address every 10 minutes.

Per-tool rows: `lab/README.md`, "Level 3 with the browser check"; the client runs: `lab/gate/`; the check's rules:
[METHODOLOGY.md](METHODOLOGY.md), section 2.

### Every protected site makes the others stronger

Sites linked through our edge with the browser check on (level 3 and up, where it is on by default) share what they
catch. When a visitor on one of them fails or fakes the browser check, looks like an automated browser, goes over a page
limit, or walks into our hidden robot trap, its internet address gets a strike that all of those sites see for at least
the next 6 hours. With one or two strikes it is checked on every first visit, loses the no-JavaScript pass and gets half
the usual page allowance (20 pages a visit, 75 per address). With three or more it gets a quarter, and its passes last 10
minutes instead of an hour. Across all our sites, one address can normally view at most 150 pages every 10 minutes, and
about 40 without JavaScript.

What is shared: a scrambled code made from the address, and one made from the address plus the browser's make and
connection details, using a secret key. Never the address itself, the browser name, or which sites or pages were
visited.

Limits: a robot on fresh home addresses starts with a clean record on each one, and the first visit from a new address
is judged on its own. Shared counts update in the background, so a fast burst can go a few pages over. Addresses many
people share (phone networks, campuses, VPNs), where 8 or more visitors passed as people in the last hour, never go past
the first level; every strike expires after 6 hours, and people can always pass the check. Sites protected by our
plugin, snippet or Cloudflare kit report trap hits but don't enforce the limits; only sites linked through our edge do.
AI robots that say who they are don't get strikes: they are simply turned away. These rules are checked by the edge's
own tests; the lab's client runs were made before they existed. Details: [METHODOLOGY.md](METHODOLOGY.md), section 2,
"The network defence".

### What still gets through

- Tool chains with no quality filter that keep every paragraph (Pile-CC style, plain markdown): they still got real
  words from 2,732 of the 2,732 and 3,622 of the 3,629 pages they keep words from without protection, about 99.9% and
  99.8% of the words, at level 3 alone. Our decoy makes their haul bigger and noisier, but the real words are still in
  it. With the browser check on, robots that don't run a real browser get only the check page unless they press its
  Continue button, and the rest are held to the page caps above.
- Scrapers that run a real browser see what people see. At levels 1 and 2 they get the words. From level 3 the browser
  check sends the decoy to headless Chrome, stealth setups included; a real browser driven by a robot with its
  automation hidden still passes and reads pages at the capped pace.
- Private pipelines are unknown. We tested public, open-source tools only, and no AI company's own setup.
- Some parts of public recipes were not run: the model-based quality classifiers of DCLM, Pile-CC and Nemotron, and C4's
  corpus-wide dedup.
- No model was trained. We measure what gets through the cleaning tools, not what a model learns.
- Engine step 8 was written after run 2 showed its leaks, so run 2 on step 8 is not a fresh test. The next new batch of
  pages is.
- Two crawls, English pages, creators' sites only, not weighted by how popular each platform is; Cargo samples are small
  in both runs. The browser check is not tested on phones, screen readers or privacy browsers, and its own code is part
  of the pissoffAI service, not of this repository.

## Opt-out study: how many websites ask AI not to train on them?

A separate question, added in version 1.2.0: does a site ask AI training crawlers to stay out at all? We checked the
robots.txt files and page tags of 11,907 websites on 13 website builders in Common Crawl's November 2026 crawl
(CC-MAIN-2026-47), plus 38,091 random websites as the general web, then visited 3,749 of them live on 29 and 30 November
2026. Code, plan and results: `lab/optout/`; write-up: https://pissoffai.com/research/opt-out.

- **Squarespace, Wix and Carrd:** 5 of 4,760 sites ask AI training crawlers to stay out (0.1%). That means 99.9% do not
  (95% range 99.75% to 99.96%).
- **General web:** 4.8% of 38,091 random websites in the same crawl ask (95% range 4.6% to 5.0%).
- **Live check:** 1 of 1,245 Squarespace, Wix and Carrd sites asked (0.08%, 95% range 0.01% to 0.45%). Newer opt-out
  files are almost unused: 1 site had an ai.txt and none had a TDMRep file.
- **Defaults decide:** SmugMug lets only search engines in unless the owner changes it, so 76% of SmugMug sites opt out
  (850 of 1,120); Pixpa's setting does it on 49% (20 of 41).
- **Artists only:** from live home pages, 231 sites on the builders passed our strict art, photography and writing rule.
  11 of them ask AI to stay out, 10 of those on Pixpa; on the other builders, 1 of 218 (0.5%). A small sample.
- **WordPress.com** could not be measured: Common Crawl's requests there were rate limited, and our live check was turned
  away (403) on all 250 sites we tried.

Asking counts as: robots.txt shutting out a named AI training crawler from the whole site; robots.txt letting search
engines in by name and shutting everyone else out; `Content-Signal: ai-train=no`; a `noai` or `noimageai` tag or
header; a TDMRep reservation; an ai.txt that disallows. A site that hides from every crawler, search engines included,
is not counted as an AI opt-out.

Limits: asking is a request, not a lock; we measure whether a site asks, not whether any crawler obeys. These are all
kinds of sites (shops, restaurants, blogs, unfinished sites and artists), not only artists. Builders are not weighted by
how many sites they host. Builder addresses include trial and unfinished sites; the own-domain rows show the same
picture. One snapshot in time; settings change. Ethics for the live check: our own robot name with a contact address, at
most 4 requests per site, one request every 2 seconds, robots.txt respected. Results carry only a one-way code for each
site's name, never a host list. Method: [METHODOLOGY.md](METHODOLOGY.md), section 10.

## The full table

With sample sizes and 95% confidence intervals for each corpus and both together (generated from `data/v1.1/` by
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

Everything about how pages were picked, the tools and versions, the statistics and the limits is in
[METHODOLOGY.md](METHODOLOGY.md).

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
for the browser-check results, the network defence or the opt-out study.

## Version history

| Version | Date | What changed |
|---|---|---|
| 1.2.0 | 2026-12-01 | Adds the browser check (Gate), hardened and on by default from level 3: rows for a scraper that runs no page scripts, both corpora, all ten tool chains (`data/v1.2/gate/`; 0 pages leaking, true by construction); the check's rules, caps and Continue path; client runs (headless Chrome, Continue without JavaScript, real browsers) and the limits. Adds the network defence (strikes shared across all sites linked through our edge; Continue becomes about 40 pages per address every 10 minutes across all sites) and the opt-out study (`lab/optout/`). README leads with the results in plain words, as on pissoffai.com/research. No 1.0.0 or 1.1.0 number changed. |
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
exits with an error if any differs. It does not cover the opt-out study: its results come from
`lab/optout/phase_a.py` (Common Crawl, needs `warcio` and `truststore`) and `lab/optout/phase_b_report.py` (after the
live check, `scan_live.py`), as described in `lab/optout/PLAN.md`.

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
| `lab/optout/` | version 1.2.0: the opt-out study, its plan (`PLAN.md`), code and results (`results-phaseA.*` Common Crawl part, `results-phaseB.*` live check; site names only as one-way codes) |
| `lab/README.md` | the lab notes: full results, where the leaks came from, engine changelog, image studies (not part of this dataset) |
| `lab/reproduce.py` | `verify`, `full` and `write` |
| `lab/bench/` | the pipelines, benchmark, report, statistics, weight and render checks, the browser-check rows (`gate_rows.py`, `gate_variant.mjs`) |
| `lab/corpus/`, `lab/corpus-2/` | how each corpus was sampled, the page lists (`manifest.jsonl`) and `refetch.py` |
| `lab/results-*.json` | the published results files |
| `engine/hostile.ts` | pissoffAI's protection engine at the measured version, step 8 (only `full` needs it); `shared/bots.json` is the robot list it reads |

No page HTML and no extracted text are in this repository. The pages belong to their authors and can be fetched from
Common Crawl under its terms of use. To have a page removed from the lists, write to hello@pissoffai.com.

## Licence

Code: MIT (`LICENSE`). Data (`data/`, results files, including `lab/optout/results-*`): CC BY 4.0 (`LICENSE-DATA`).

## Contact

Justice McCracken, pissoffAI, hello@pissoffai.com. Corrections and cases where it fails are welcome.
