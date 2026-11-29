# pissoffAI lab: methodology

**Version 1.0.0, 29 November 2026.** Author: Justice McCracken, pissoffAI. Contact: hello@pissoffai.com.
This document is versioned with semantic versioning (see the version history at the end). Cite the version you used.

## In plain words

Before an AI model learns from the web, its builders run every page through free tools that pull out the main text and
throw away anything that looks like junk. We took 999 real artist, photography and writing pages from Common Crawl (the
public copy of the web most AI text collections start from), ran each one through open-source copies of eight of those
tool chains, and measured how much of each page's own words still reached the text a builder would train on: first as
the page is, then as pissoffAI serves it to different kinds of visitor.

With our current engine at level 3, for a scraper that pretends to be a normal browser, no page leaked any of its own
words through four of the filtered tool chains, one page leaked through a fifth, and seven of 947 pages leaked a little
through the "reader mode" tool. Two kinds of tool chain still get almost all the words, and nothing hidden in a page can
stop them: ones with no quality filter, and scrapers that run a real browser. All numbers below come with how many pages
they rest on and a 95% confidence interval, and every one of them can be recomputed with one command.

## What version 1.0.0 covers

| Part | In the public dataset | Recomputed by `python lab/reproduce.py verify` |
|---|---|---|
| Corpus: 999 pages, where each one lives in Common Crawl, its SHA-256 | `data/pages.csv` | page, platform and genre counts |
| Text benchmark: every page x engine x pipeline x visitor | `data/results.csv` | every cell of `lab/results-bench-main.json`, `lab/results-bench-new.json`, `lab/results-bench-trafilatura-settings.json`, the README tables, the confidence intervals |
| Weight: bytes added and transform time per page and level | `data/weights.csv` | `lab/results-weights-new.json` and the README figures |
| False harm: visible change in a browser, 229 sampled pages | `data/render.csv` | `lab/results-render-noscripts.json` summary and the README figures |

Not covered by this version: the image studies (Stamp, edge header, Shuffle), the browser Gate (`lab/gate/`), the
original six-page study, the corpus-wide MinHash dedup figures (they need the extracted text, which we do not publish),
and the gain listed for each step in the engine changelog (those were measured on intermediate engines, steps 1-4 on the
398 pages the corpus had at the time; only the totals line equals the published tables).

## 1. Corpus and sampling

- **Source.** Common Crawl crawl CC-MAIN-2026-43 (October 2026), read from the public WARC files on
  data.commoncrawl.org. No live website was fetched for the 993 Common Crawl pages.
- **Who.** English pages of the kind pissoffAI's customers run: artist portfolios, photography and writing sites.
- **Platforms.** WordPress 293, Squarespace 234, Carrd 150, Webflow 107, Neocities 72, Wix 53, GitHub Pages 33,
  Cargo 28, Blogger 23, and 6 lab sample pages (our own test artist page, and five Wikipedia art articles saved on
  20 November 2026 for the first study). **Genres** (strict keyword rule): art 574, photography 257, writing 168.
- **How pages were picked** (scripts in `lab/corpus/`, fixed seeds 20261126 and up):
  1. `cc_index.py` reads the Common Crawl index for hosted-platform subdomains (`*.squarespace.com`, `*.wixsite.com`,
     `*.carrd.co`, `*.cargo.site`, `*.webflow.io`, `*.neocities.org`, `*.github.io`, `*.blogspot.com`): 4-10 random
     index pages per platform, status 200, HTML, English.
  2. `cc_fetch.py` fetches each capture with one HTTP range request, at most 2 pages per host per round.
  3. `cc_warc_scan.py` reads the first 150 MB of 22 random WARC files and detects the platform from the HTML
     (custom-domain WordPress, Squarespace, Webflow, Cargo). Self-hosted WordPress comes from here. The first scan rounds
     had a broken language check, so some non-English pages entered; the pipelines' own language filters then count
     them as "no trainable text".
  4. `finalize.py` re-checks every SHA-256 and applies the strict genre rule (a page needs 6 or more keyword points,
     a title hit counts 5).
- **The page list is the authority.** Sampling ran in several rounds while the scripts were being fixed, so re-running the
  sampling scripts will not give the same 999 pages. `lab/corpus/manifest.jsonl` (and `data/pages.csv`) lists every page
  with its URL, WARC file, offset and length or WARC record id, and SHA-256. `lab/corpus/refetch.py` rebuilds the corpus
  from that list and checks every hash.
- **The SHA-256** is of the page as decoded text saved as UTF-8 (the charset from the HTTP header or the page, or UTF-8),
  not of the raw WARC bytes.
- **Not representative of the web.** Platforms are not weighted by market share, Wix pages are rare in Common Crawl (53
  found), and Cargo, Blogger and GitHub Pages samples are small. Results describe this sample of creators' sites.

## 2. The engine and the visitors

`lab/bench/variants.mjs` passes every page through the protection engine (`engine/hostile.ts`, function `transform`)
and saves what each visitor would receive:

| Variant | Who | Level |
|---|---|---|
| L0 | anyone, no protection | none |
| L1-browser, L2-browser, L3-browser | a scraper whose user agent looks like a normal browser | 1, 2, 3 (level 4 sends the same text to such a scraper) |
| L3-search | a verified search engine | 3 |
| L5-bot | an unverified bot | 5 |

The text benchmark runs L0, L2-browser, L3-browser, L3-search and L5-bot (L1 changes only tags in `<head>`, which no
pipeline reads; it is in the weight and render checks).

Two engines were measured on the same pages:

- **Old engine**: commit `5036706398db3a22ca0b3e7bf8968e57f1e91422` (main on 26 November 2026, before the lab-driven
  fixes). Results: `lab/results-bench-main.json`, engine `old` in `data/results.csv`.
- **New engine**: commit `151e5dd424f5eebc2d5d08cfb54c42d91f3a22d2` (26 November 2026). Results:
  `lab/results-bench-new.json`, engine `new`. Later commits up to the date of this document change only code outside
  `transform`; re-rendering all 999 pages with the engine at this version gives byte-identical files.

## 3. Pipelines

Each pipeline is an extractor followed by the filters a public dataset runs after it (`lab/bench/pipelines.py`). Where
we could not run part of a published recipe, the pipeline is marked as an approximation.

| Name | Extractor | Then |
|---|---|---|
| FineWeb | trafilatura, `favor_precision=True, include_comments=False, deduplicate=True`, caches reset for every page | fastText lid.176 English >= 0.65, Gopher repetition, Gopher quality, C4 quality (no terminal-punctuation rule), FineWeb quality |
| DCLM-style (approx.) | resiliparse `extract_plain_text(main_content=True)` | fastText >= 0.65, Gopher repetition, Gopher quality, C4 quality (no punctuation rule). DCLM's fastText quality classifier not run |
| C4 (approx.) | resiliparse whole-page text (`main_content=False`), standing in for Common Crawl WET text | langdetect English >= 0.99, C4 quality (with punctuation rule), C4 bad words. Corpus-wide 3-sentence dedup not run |
| Pile-CC-style (approx.) | jusText, English stoplist | fastText >= 0.65. Pile-CC's quality classifier not run |
| Nemotron-CC-style (approx.) | jusText | fastText >= 0.65 and the FineWeb filter stack. Nemotron's classifier ensemble not run |
| Reader | readability-lxml (Mozilla Readability port), then markdownify | no filters (the "reader mode" path AI tools and agents use) |
| HTML to markdown | markdownify of the whole `<body>`, scripts and styles removed | no filters |
| HTML to markdown + filters | the same markdown | fastText >= 0.65 and the FineWeb filter stack |
| trafilatura default / favor_recall | trafilatura at default settings, or with `favor_recall=True` | the FineWeb filter stack (RefinedWeb-style and recall-oriented builders) |

Filters are datatrove's at their default thresholds.

**Exact software.** Python 3.13.14; trafilatura 2.3.1; datatrove 0.10.1; Resiliparse 2.0.1; jusText 3.0.2;
readability-lxml 0.9; lxml 6.1.3; lxml_html_clean 0.4.6; markdownify 1.2.4; fasttext-predict 0.9.2.4 with `lid.176.bin`
(SHA-256 `7e69ec5451bc261cc7844e49e4792a85d7f09c06789ec800fc4a44aec362764e`); langdetect 1.0.9; nltk 3.10.4;
spacy 3.8.18; xxhash 4.1.0; warcio 1.8.2. Node.js 24.14.1 for the engine. Headless Google Chrome for the render check.
Runs used 8 worker processes at below-normal priority on Windows 11.

## 4. What we measure

All counts are of words split on white space; overlaps are of distinct word 5-grams (lower case, letters, digits and
apostrophes).

- **Pages with trainable text (n).** For each pipeline, pages where it keeps some text from the unprotected page (L0).
  Pages where a pipeline keeps nothing even unprotected (too short, not English, failed a filter) cannot leak through
  that pipeline and are left out of its numbers. This is why n differs by pipeline.
- **Real text survival (per page).** The text a pipeline keeps from the unprotected page is the page's "real text" for
  that pipeline. For a protected copy: the share of the real text's distinct 5-grams still present in what the pipeline
  keeps (column `real_survival`).
- **Real text reaching training (headline, per pipeline).** Survival weighted by words:
  sum(base_words x real_survival) / sum(base_words) over the n pages, where base_words is the size of the page's real
  text. Big pages count more. This is the number in the README tables.
- **Pages leaking.** Pages with real_survival > 0: any of the real text got through. Stricter than the weighted share:
  a page counts even if one 5-gram survives. (At level 3 the count is the same with a 5% threshold.)
- **Payload share.** Of all the text a pipeline still collects from protected pages, the share that is not from the real
  page (repeats counted).
- **Drop reason.** The first filter that rejected the page, or empty if it was kept.
- **False harm** (`render_check.py`, `render_recheck.py`): for 25 random pages per platform (seed 20261126, 229 pages),
  headless Chrome with the network blocked and page scripts off loads the untouched page and each protected copy and
  compares the visible text (`innerText`), the accessibility tree (role and name of every node a screen reader gets) and a
  1280 x 1600 screenshot. The untouched page is rendered twice first; a check whose untouched renders differ from each
  other is not scored for that page. The published figures (page scripts off) are from this pass. For the run with page
  scripts on, every flagged page was rendered 3 more times each way and a change counted only if no protected render
  matched any untouched render; that run could not separate our effect from pages that change themselves, and is not
  part of the headline.
- **Weight** (`weights.py`): bytes added per page, the gzip bytes added (on every 4th page of the list, 250 pages) and
  the time the transform took.

## 5. Statistics

`lab/bench/stats.py` computes, for every engine x pipeline x visitor:

- **n** and the number of pages leaking, with a **95% Wilson score interval** for the share of pages leaking. Wilson
  intervals behave well when the count is 0 or n, where the usual "plus or minus" interval breaks down. With 0 leaks in n
  pages the upper bound is about 3.8/n: 0 of 402 pages means the true leak rate for pages like these is at most 0.9%.
- **Real text reaching training** with a **95% page-level percentile bootstrap interval**: the n pages are resampled
  with replacement 10,000 times and the word-weighted share is recomputed each time; the interval runs from the 250th to
  the 9,750th of the sorted values. Pages, not words, are resampled, because words on one page are not independent.
- **Fixed seeds.** Each cell uses its own random stream seeded with `20261129:<engine>:<pipeline>:<visitor>`, drawn with
  Python's `random.Random.random()`, which Python guarantees to repeat for a given seed. Sums use `math.fsum`. The
  intervals are therefore identical on every machine and Python version.
- **When nothing leaks**, every resample is 0, so the bootstrap interval has no spread. It says nothing about pages we did
  not test; read the Wilson bound on pages leaking instead.
- The intervals describe sampling error for pages like the ones in this corpus. They do not cover the other limits below
  (other pipelines, other kinds of site, a later engine).

<!-- stats:headline -->
Level 3, scraper posing as a browser. n = pages where the pipeline keeps some text from the unprotected page.
Pages leaking = pages where any of that real text still reaches training, with a 95% Wilson interval. Real text
reaching training is weighted by words, with a 95% page-level bootstrap interval (10,000 resamples, seed 20261129).
When no page leaks, the bootstrap has no spread and the Wilson bound is the honest upper limit.

| Pipeline | n | Pages leaking, new engine | Real text reaching training, new engine | Pages leaking, old engine | Real text reaching training, old engine |
|---|---|---|---|---|---|
| FineWeb | 402 | 0 of 402 (at most 0.9%) | 0.00% (no spread: every page 0.00%) | 72 of 402 = 17.9% (14.5%-22.0%) | 15.68% (8.79%-25.56%) |
| DCLM-style | 436 | 1 of 436 = 0.2% (0.0%-1.3%) | 0.29% (0.00%-1.01%) | 50 of 436 = 11.5% (8.8%-14.8%) | 5.17% (3.08%-8.14%) |
| C4 | 592 | 0 of 592 (at most 0.6%) | 0.00% (no spread: every page 0.00%) | 285 of 592 = 48.1% (44.1%-52.2%) | 54.55% (38.63%-67.34%) |
| Nemotron-CC-style | 481 | 0 of 481 (at most 0.8%) | 0.00% (no spread: every page 0.00%) | 479 of 481 = 99.6% (98.5%-99.9%) | 99.32% (97.64%-99.99%) |
| HTML to markdown + FineWeb filters | 89 | 0 of 89 (at most 4.1%) | 0.00% (no spread: every page 0.00%) | 0 of 89 (at most 4.1%) | 0.00% (no spread: every page 0.00%) |
| Reader, no filters | 947 | 7 of 947 = 0.7% (0.4%-1.5%) | 0.01% (0.00%-0.04%) | 40 of 947 = 4.2% (3.1%-5.7%) | 4.73% (1.99%-8.60%) |
| Pile-CC-style, no filters | 664 | 664 of 664 (at least 99.4%) | 99.94% (99.92%-99.96%) | 664 of 664 (at least 99.4%) | 99.97% (99.95%-99.99%) |
| HTML to markdown, no filters | 996 | 991 of 996 = 99.5% (98.8%-99.8%) | 99.77% (99.72%-99.80%) | 991 of 996 = 99.5% (98.8%-99.8%) | 99.89% (99.86%-99.91%) |
| trafilatura default + FineWeb filters | 408 | 0 of 408 (at most 0.9%) | 0.00% (no spread: every page 0.00%) | not run | not run |
| trafilatura favor_recall + FineWeb filters | 398 | 0 of 398 (at most 1.0%) | 0.00% (no spread: every page 0.00%) | not run | not run |

Level 5, unverified bot, new engine: 0 pages leaking across the 8 pipelines (n = 89 to 996 per pipeline).
<!-- /stats:headline -->

How to read it: the old engine let real text through on 72 of 402 pages for FineWeb; the new engine on none of them, and
the interval says the true rate for pages like these is at most 0.9%. The Reader figure rounds to 0.0% in the README
table, but 7 of 947 pages still leaked a little, which is why we report both measures.

## 6. Limits, stated plainly

- **Pipelines we cannot beat.** A pipeline with no quality filter that keeps every paragraph (Pile-CC-style jusText,
  raw HTML to markdown) gets the real text whenever it can see it. Our payload then makes up 41-52% of what it collects
  from protected pages, which costs the collector but does not take the real words away.
- **Scrapers that render pages in a real browser** see what people see, so they get the real text at levels 1-4. Level 2
  and up still turn away AI crawlers that give their name, and level 5 gives unverified bots only the decoy.
- **Private pipelines are unknown.** We ran public, open-source tools only. AI companies do not publish their own
  extractors, classifiers or rendering setups, and we did not test them.
- **Parts of public recipes were not run**: DCLM's, Pile-CC's and Nemotron's model-based quality classifiers and C4's
  corpus-wide sentence dedup.
- **No model was trained.** We measure what text gets through the cleaning tools, not what a model would learn from it.
- **One crawl, English only, creators' sites only**, not weighted by platform market share; small samples for Wix,
  Cargo, Blogger and GitHub Pages.
- **The render check ran offline with page scripts off.** It shows what our markup and stylesheet change. Content that
  page scripts build, and scripts on a live site that look for `article`, `h1` or `.post-content`, are not covered.
- **Results are for these engine versions.** A later engine needs a new run.

## 7. Reproducing

```
python lab/reproduce.py verify      # standard library only; reads data/*.csv; about 2 minutes
python lab/reproduce.py full        # rebuild from the pages: needs the pinned packages, Node.js 23+ and engine/hostile.ts
python lab/reproduce.py full --limit 20   # the same for the first 20 pages, a quick check
```

`verify` recomputes every number listed in "What version 1.0.0 covers" from `data/*.csv` alone and compares it with the
published results files, the tables and figures in `lab/README.md`, and the confidence-interval block above. It exits
with an error on any mismatch.

`full` rebuilds the corpus from Common Crawl where pages are missing (`lab/corpus/refetch.py`), renders every visitor
variant with the engine, runs the pipelines, then the report, statistics and export, into `build/`, and compares the
rebuilt rows with `data/results.csv` (every field except the machine-dependent timing). It does not rebuild the old
engine's rows (check out commit `5036706` and pass `--engine`), the five Wikipedia sample pages (Wikipedia changes; the
saved copies can be supplied through `PA_SAMPLES`), or the render check (needs Chrome:
`python lab/bench/render_check.py <variants> out.json --per-platform 25 --no-js`).

Setup for `full`:

```
python -m venv venv
venv/Scripts/pip install trafilatura==2.3.1 datatrove==0.10.1 resiliparse==2.0.1 jusText==3.0.2 readability-lxml==0.9 \
  lxml==6.1.3 lxml_html_clean==0.4.6 markdownify==1.2.4 fasttext-predict==0.9.2.4 langdetect==1.0.9 nltk==3.10.4 \
  spacy==3.8.18 xxhash==4.1.0 warcio==1.8.2 truststore psutil websocket-client
curl -o models/lid.176.bin https://dl.fbaipublicfiles.com/fasttext/supervised-models/lid.176.bin
```

## 8. Data and licence

The dataset (`data/`, described in `data/DATASHEET.md`) holds no page HTML and no extracted text: only where each page
lives in Common Crawl, its hash, labels and our measurements. The pages themselves belong to their authors; anyone can
fetch them from Common Crawl under Common Crawl's terms of use. Our data is released under CC BY 4.0, our code under the
MIT licence.

## 9. How to cite

McCracken, J. (2026). *pissoffAI lab: what reaches AI training data from creators' websites* (Version 1.0.0)
[Methodology and dataset]. pissoffAI. https://pissoffai.com/research

DOI: coming soon (Zenodo).

## Version history

| Version | Date | Changes |
|---|---|---|
| 1.0.0 | 2026-11-29 | First versioned release: 999-page text benchmark (engine runs of 26 November 2026), sample sizes and 95% confidence intervals for every headline number, public dataset (`data/`), one-command verification. |

Earlier, unversioned lab notes (the six-page study of 20 November 2026 and the first 999-page results of 26 November
2026) are kept in `lab/README.md`. Their numbers are unchanged in 1.0.0.
