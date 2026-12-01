# pissoffAI lab: methodology

**Version 1.2.0, 1 December 2026.** Author: Justice McCracken, pissoffAI. Contact: hello@pissoffai.com.
This document is versioned with semantic versioning (see the version history at the end). Cite the version you used.
Version 1.2.0 adds the browser check (the "Gate"), hardened and on by default from level 3: what a scraper that runs no
page scripts receives, through all ten tool chains on both corpora, and what real clients got when pointed at it.
Version 1.1.0 added a second corpus (2,642 pages from a newer crawl, one page per site) and engine step 8, and re-ran
both corpora on step 8. Everything versions 1.0.0 and 1.1.0 published is kept and still checked.

## In plain words

Before an AI model learns from the web, its builders run every page through free tools that pull out the main text and
throw away anything that looks like junk. We took 3,641 real artist, photography and writing pages from two Common Crawl
snapshots (the public copy of the web most AI text collections start from): 999 from October 2026 and 2,642 from
November 2026, one page per site. We ran each one through open-source copies of ten of those tool chains and measured how
much of each page's own words still reached the text a builder would train on: first as the page is, then as pissoffAI
serves it to different kinds of visitor.

With the current engine (step 8) at level 3, for a scraper that pretends to be a normal browser, the five tool chains
the engine targets (FineWeb, DCLM-style, C4, Nemotron-CC-style and the "reader mode" tool) let through 0.02% of the
pages' real words. FineWeb, C4 and Nemotron-CC-style let real words through on none of the pages they could use (0 of
1,732, 0 of 2,450 and 0 of 1,914; with samples this size the true share is very likely under 0.25%), DCLM-style on 2
of 1,793 and the reader tool on 8 of 3,507. Two kinds of tool chain still get almost all the words, and nothing hidden
in a page can stop them: ones with no quality filter, and scrapers that run a real browser. All numbers below come with
how many pages they rest on and a 95% confidence interval, and every one of them can be recomputed with one command.

Version 1.2.0 adds pissoffAI's browser check, on by default from level 3. With it, a scraper that doesn't run page
scripts gets only the check page, so 0 real words reached any of the 10 tool chains on 3,641 pages, including the two
that keep everything. That is true by construction: it is never sent the page. People without JavaScript can press
Continue and read about 40 pages every 10 minutes; a scraper can do the same, about 40 level-3 pages every 10 minutes
per internet address across all our sites (pressing Continue again does not reset it, and going over closes Continue
for that address for 6 hours), and collectors that keep everything keep the real words on those pages. Headless
Chrome, stealth setups included, gets the decoy. A robot driving a real browser with every sign of automation hidden,
on rotating home internet addresses, still gets through and is then held by the caps (40 pages per session and 150 per
address every 10 minutes).

Version 1.2.0 also describes the network defence (sites linked through our edge share strikes against an address) and
adds a separate opt-out study: how many websites on 13 website builders ask AI training crawlers to stay out (section
10).

## What version 1.2.0 covers

| Part | In the public dataset | Recomputed by `python lab/reproduce.py verify` |
|---|---|---|
| **1.0.0** Corpus 1: 999 pages, where each one lives in Common Crawl, its SHA-256 | `data/pages.csv` | page, platform and genre counts |
| **1.0.0** Text benchmark, corpus 1, engines `old` and `new` (step 7): every page x engine x pipeline x visitor | `data/results.csv` | every cell of `lab/results-bench-main.json`, `lab/results-bench-new.json`, `lab/results-bench-trafilatura-settings.json`, the README tables, the confidence intervals |
| **1.0.0** Weight and false harm, corpus 1, step 7 | `data/weights.csv`, `data/render.csv` | `lab/results-weights-new.json`, `lab/results-render-noscripts.json` and the README figures |
| **1.1.0** Corpus 2: 2,642 pages, one per site | `data/v1.1/corpus-2/pages.csv` | page and platform counts against `lab/corpus-2/sampling.json`, the manifest's hashes, one page per host |
| **1.1.0** Text benchmark, corpus 2, engines `step7` and `step8` | `data/v1.1/corpus-2/results.csv` | every cell of `lab/results-bench-2026-11.json` (step 7) and `lab/results-bench-v1.1-corpus-2.json` (step 8), `lab/results-stats-2026-11.json`, the README block |
| **1.1.0** Text benchmark, corpus 1, engine `step8` | `data/v1.1/corpus-1/results.csv` (pages as in `data/pages.csv`) | every cell of `lab/results-bench-v1.1-corpus-1.json`, `lab/results-stats-v1.1-corpus-1.json`, the README block |
| **1.1.0** Both corpora together, step 8 (the figures on pissoffai.com/lab) | the two files above | `lab/results-stats-v1.1-combined.json`, the both-corpora block below and in the README, the figures quoted in plain words |
| **1.1.0** Weight and false harm, both corpora, each engine | `data/v1.1/*/weights.csv`, `data/v1.1/*/render.csv` | `lab/results-weights-*.json`, `lab/results-render-2026-11.json`, `lab/results-render-v1.1-corpus-*.json` |
| **1.2.0** Level 3 with the browser check, a scraper that runs no page scripts (visitor `L3-gate-noscript`), both corpora, all ten pipelines | `data/v1.2/gate/corpus-1/results.csv`, `data/v1.2/gate/corpus-2/results.csv` (pages as in `data/pages.csv` and `data/v1.1/corpus-2/pages.csv`) | every cell of `lab/results-bench-gate-corpus-1.json` and `-corpus-2.json`, `lab/results-stats-gate.json`, the browser-check block in `lab/README.md`, 0 leaking pages, the same n per pipeline as the level-3 table |
| **1.2.0** Browser-check clients: headless Chrome, a script that presses Continue, real browsers | `lab/gate/results-clients-hardened.json`, `lab/gate/results-continue.json`, `lab/gate/results-hardened.json` | the client figures quoted in `lab/README.md` against those files |

Not covered by `verify`: the opt-out study (section 10; its numbers come from `lab/optout/phase_a.py` and
`lab/optout/phase_b_report.py`, and its results files are published as they came out). Not covered by this version: the
image studies (Stamp, edge header, Shuffle), the browser check's own code and its edge
tests (part of the pissoffAI service, not of this repository; section 2 states the rules they enforce), the
original six-page study, the corpus-wide MinHash dedup figures (they need the extracted text, which we do not publish),
and the gain listed for each step in the engine changelog (those were measured on intermediate engines, steps 1-4 on the
398 pages the corpus had at the time; only the totals line equals the published tables).

## 1. Corpus and sampling

### Corpus 1 (version 1.0.0)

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

### Corpus 2 (added in version 1.1.0)

- **Source.** Common Crawl crawl CC-MAIN-2026-47 (November 2026, the newest main crawl on 29 November 2026), read from
  the public files on data.commoncrawl.org. No live website was fetched.
- **One page per site.** 2,642 English pages; no two share a host, and no host of corpus 1 is used. Same strict genre
  rule (art 1,569, photography 486, writing 587). English = the index's language field contains `eng` (index route) and
  fastText lid.176 gives English >= 0.65 on the visible text (both routes).
- **Platforms** (target 400; Neocities and GitHub Pages capped at 150): WordPress 400, Squarespace 400, Wix 400, Webflow
  400, Blogger 400, Carrd 327, Neocities 150, GitHub Pages 150, Cargo 15. Carrd stops at 327 because every `*.carrd.co`
  host in the crawl's index was tried; Cargo stops at 15 because the index holds 102 `*.cargo.site` hosts and 17 scanned
  WARC files added 11 custom-domain sites. WordPress comes entirely from the WARC scan (self-hosted sites), because
  `*.wordpress.com` blocks Common Crawl's crawler.
- **How pages were picked** (`lab/corpus-2/build.py`, seed 20261129): the index blocks are read from data.commoncrawl.org
  directly; hosts in a fixed random order, up to 2 captures tried per host, the first that passes the rule kept; then a
  scan of 17 WARC files in a fixed random order fills platforms still short. Every count is in
  `lab/corpus-2/sampling.json`; `lab/corpus-2/manifest.jsonl` and `data/v1.1/corpus-2/pages.csv` list every page with
  its WARC file, offset, length and SHA-256, and `lab/corpus/refetch.py --manifest lab/corpus-2/manifest.jsonl` rebuilds
  the HTML byte for byte.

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

### The browser check (added in version 1.2.0)

pissoffAI's browser check (the "Gate") runs at the edge before the engine, from level 3 up, and is on by default. Its
code is part of the pissoffAI service; these are the rules it enforces (service commit `12f1a3b`, 30 November 2026):

- **Who is checked.** In the default mode ("all"), every page load without a valid pass, so every new visitor about
  once an hour. Verified search engines are never checked; link-preview fetchers get only the page's `<head>`. Site
  owners can choose "only visitors that look automated" (a datacenter network, no `Accept-Language`, a Chrome user agent
  without `Sec-Fetch-Mode`, or a bot user agent) or turn it off.
- **The check page** (about 4.5 KB, no third party). Its script solves a light SHA-256 puzzle (14 leading zero bits),
  lays out nested boxes generated for that visit from a server secret and the visit's token (widths in px, % and
  `calc()`, some set through CSS custom properties, each with an earlier rule that a later one overrides), and reports
  their rendered widths with a set of automation signals. The edge recomputes the expected widths from the secret; the
  answer is never in the page. Every width is a whole number of CSS pixels and no `em` unit is used, so zoom and
  minimum font settings cannot change it.
- **An answer is accepted only** with the browser's own `Origin` for the site, the solved puzzle and the right layout
  answer, from the same /24 (IPv4) or /48 (IPv6) network and user agent the token was issued to, between 20 ms and 5
  minutes after the token was issued. Refused in the service's tests: replayed signals without the layout answer, a
  layout answer of 0 (what a JavaScript runtime without a layout engine, such as jsdom, reports), a wrong guess, a missing
  or foreign `Origin`, an instant answer, a token older than 5 minutes, a token used from another network, a tampered
  token and an edited cookie.
- **The pass** is an HMAC-signed cookie, valid one hour, bound to that network and user agent: "human" (the normal page
  at the site's level), "automation" (the decoy-only page, as at level 5) or "limited" (Continue, below). Strong signals
  decide alone (`navigator.webdriver`, "HeadlessChrome" in the user agent or client-hint brands, a DevTools-protocol
  tripwire); weak ones count only in pairs (software WebGL, a 0x0 window in a visible tab, an 800x600 screen, a page
  wider than its screen, no languages, Chrome without plugins).
- **Continue, for people without JavaScript.** Pressed at least 3 seconds after the check page was served, it gives a
  "limited" pass: the normal level-3 page, 40 pages per 10 minutes. Since the network defence (below), that 40 is also a
  budget per IP address (per /64 for IPv6) across all passes and all sites, so pressing Continue again does not reset it.
- **Page caps** (HTML page views only; pictures, styles, scripts and files never count): 40 per pass, counted on each
  edge server, and 150 per IP address (per /64 for IPv6) per 10 minutes across all passes and all sites, counted in a
  shared store. Over any cap the edge answers 429 with a short "slow down" page and `Retry-After`, never the content.
  Every page request with a pass counts, a capped one included. Each edge server reads the shared counts in the
  background, so a fast burst can go a few pages over a budget. If the shared store cannot be reached, the edge falls
  back to per-pass and per-server counting (before the network defence, that was the only counting: a client could
  press Continue again for a new pass, see the client runs below).

### The network defence (added in version 1.2.0)

Every site linked through our edge with the browser check on shares what it catches (`edge/reputation.ts`,
`edge/proxy.ts`). A **strike** is recorded against a visitor's address when, on any such site, it fails or fakes the
browser check (wrong layout answer, bad puzzle, wrong origin, stale or foreign token), the check's signals say
"automated browser", it goes over a page budget, or it follows the hidden maze link (pissoffai.com's trap page reports
it). Named AI robots that say who they are, verified search engines and link previews never get strikes: the robots are
simply refused. Strikes count for 6 hours each. With 1 or 2 live strikes an address gets no Continue pass, is checked on
every first visit (even on sites set to check only automated-looking visitors), and has its page caps halved (20 per
pass, 75 per address); with 3 or more, a quarter (10 and 37) and passes that last 10 minutes instead of an hour. The
check itself is never closed.

What is stored: keyed hashes (HMAC-SHA256 with a secret key) of the address, and of the address together with the
browser family and major version, the TLS cipher-list hash and the HTTP version; counts and times. Never the address,
the user agent, or which sites or pages were visited. Strikes are kept 6 hours, page counters 10 minutes.

Limits: a robot on fresh residential addresses starts with a clean record on each one, and a first visit from a new
address is judged on its own. Addresses many people share (phone networks, campuses, VPN exits) where 8 or more
visitors passed the check as people in the last hour never go past the first level, and people can always pass the
JavaScript check. Only sites linked through our edge with the check on enforce any of this; sites using the plugin,
snippet or Cloudflare kit only report maze-link hits. The network budgets are verified by the edge's own tests (two
sites on two edge instances sharing one budget), not by a lab client run. The edge code (`edge/*.ts`) is part of the
pissoffAI service, not of this repository.

**Visitor L3-gate-noscript.** A scraper at level 3 that fetches HTML and runs no page script. Without a pass, every page
load is answered with the check page, so `lab/bench/gate_variant.mjs` writes, for every corpus page, the check page as
the edge's own functions build it (a fresh token and layout per page, with a lab-only secret). The engine plays no part
in that answer. The bench runs L0 and L3-gate-noscript through all ten pipelines on both corpora, and
`lab/bench/gate_rows.py` computes the same statistics as section 5. **The result is true by construction**: the client
is never sent the page, so it depends neither on the pages nor on the engine, and the intervals only say how many pages
were run. The run shows that no pipeline finds text in the check page worth keeping; it does not test the check against
a scraper that tries to get past it. That is what the client runs are for.

**Client runs** (`lab/gate/`; the edge with the check in "all" mode in front of a fixed test page on localhost, Chrome
158, Windows 11): on 1 December 2026, Python `requests` with complete Chrome headers, headless Chrome driven like
Puppeteer (`--enable-automation`, DevTools Runtime domain on) and in "stealth" mode
(`--disable-blink-features=AutomationControlled`, a normal user agent, no Runtime domain) crawling 150 pages
(`clients.py`), and a `requests` client that presses Continue and starts a new pass each time it is capped
(`continue_client.py`, one address, one 10-minute window; run before the network defence, when Continue was 20 pages per
pass: it collected 143 level-3 pages in 9 passes before the 150-per-address cap; the shared Continue budget now stops
this at about 40); on 30 November 2026, real Chrome, Edge and Firefox windows
with fresh profiles (`results-hardened.json`; not re-run for 1.2.0, as it needs a visible desktop).

Two engines were measured on the same pages:

- **Old engine**: commit `5036706398db3a22ca0b3e7bf8968e57f1e91422` (main on 26 November 2026, before the lab-driven
  fixes). Results: `lab/results-bench-main.json`, engine `old` in `data/results.csv`.
- **New engine** (engine step 7): commit `151e5dd424f5eebc2d5d08cfb54c42d91f3a22d2` (26 November 2026). Results:
  `lab/results-bench-new.json`, engine `new`. Later commits up to `6599d08` change only code outside `transform`;
  re-rendering all 999 pages with the engine at those commits gives byte-identical files. Version 1.1.0 calls this engine
  `step7` in `data/v1.1/corpus-2/`.
- **Engine step 8** (added in 1.1.0): commit `e4889df0795d25a810160b0662c2a6c46797206f` (29 November 2026). Insertion
  points come from a small HTML scanner instead of text search: it skips comments and raw-text elements, never places a
  block inside `<noscript>`, `<template>`, a header, footer, nav, aside or link, follows the parser's end-tag rules, adds a
  second decoy inside trafilatura's first-choice element when that comes earlier, and sizes the decoy to at least 1.5
  lines per `<br>`. It fixes 16 of the 18 leaks corpus 2 found with step 7 (lab notes, "Where the leaks came from").
  Results: `lab/results-bench-v1.1-corpus-1.json`, `lab/results-bench-v1.1-corpus-2.json`, engine `step8`.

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
- **Weight** (`weights.py`): bytes added per page, the gzip bytes added (on every 4th page of the list, 250 pages; on
  corpus 2 every 13th, 204 pages) and the time the transform took.
- **Version 1.1.0 render check** (`render_check.py --no-js`, same sampling rule and seed, 25 pages per platform, fewer
  where a platform has fewer): run on both corpora with engine step 8, and on corpus 2 with step 7. A page whose renders
  time out twice (Chrome restarted in between) is reported as an error and not scored; the machine was busy, so timed-out
  pages were retried with a 90-second limit. Result with step 8: visible text identical on every page that rendered, at
  every level (225 of 229 sampled pages in corpus 1, where 2 timed out and 2 were not rendered because the run was
  stopped while paused for a game; 213 of 215 in corpus 2, 2 timed out).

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
- **Both corpora together** (version 1.1.0): the same intervals over the 3,641 pages of both corpora (engine step 8),
  computed from both results files at once. The two corpora were sampled differently (corpus 2 has one page per site and
  more Wix, Webflow and Blogger), so the combined figures describe the two samples together, not the web. Each corpus
  alone is shown next to them.
- **Five pipelines combined.** The share of real words reaching training through FineWeb, DCLM-style, C4,
  Nemotron-CC-style and Reader together: for each page, the words of every one of those pipelines' real text (pages a
  pipeline keeps nothing from add nothing) and the part of them still reaching training, weighted by words, with the same
  page-level bootstrap (a resampled page carries all its pipelines).
- The intervals describe sampling error for pages like the ones in these corpora. They do not cover the other limits
  below (other pipelines, other kinds of site, a later engine).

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

**Version 1.1.0, both corpora, engine step 8** (generated by `python lab/reproduce.py write`, checked by `verify`):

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

The 10 pages still leaking are explained in the lab notes ("Version 1.1"): DCLM-style keeps a region that holds no block
on 2 WordPress pages (an Elementor post-content widget, and an author box in a `<header>`, where the engine never puts
blocks); Reader returns the `<title>` of 7 Cargo pages with 2 to 13 words, and part of one GitHub Pages page.

## 6. Limits, stated plainly

- **Pipelines we cannot beat.** A pipeline with no quality filter that keeps every paragraph (Pile-CC-style jusText,
  raw HTML to markdown) gets the real text whenever it can see it: about 99.9% and 99.8% of the words on both corpora.
  Our payload then makes up 37-52% of what it collects from protected pages, which costs the collector but does not take
  the real words away. With the browser check on (the default from level 3), a scraper that runs no page script is sent
  the check page instead of the page: 0 of 2,732 and 0 of 3,629 pages (visitor L3-gate-noscript). That is the check
  refusing the client, not the engine beating the pipeline. Such a scraper can still press Continue: about 40 level-3
  pages per address every 10 minutes across all sites linked through our edge (before the network defence, 20 per pass
  and new passes up to the cap of 150 per address; 143 measured in one window); a no-filter collector keeps the real
  words on those pages.
- **Scrapers that render pages in a real browser** see what people see, so they get the real text at levels 1 and 2.
  From level 3 the browser check sends headless Chrome, stealth setups included, the decoy. A real browser driven by a
  robot with every sign of automation hidden, on rotating home internet addresses, still gets through, and is then held
  by the caps: 40 pages per session and 150 per address every 10 minutes (the 150 counted across all our sites; caps
  halved or quartered once the address has strikes, see the network defence in section 2). The layout answer
  proves that a layout engine ran, not that a person is there; the verdict rests on the signals the page reports. Level
  2 and up still turn away AI crawlers that give their name, and level 5 gives unverified bots only the decoy.
- **The browser check is not tested on phones, screen readers, privacy browsers (Brave, Tor) or VPN users at scale.**
- **Private pipelines are unknown.** We ran public, open-source tools only. AI companies do not publish their own
  extractors, classifiers or rendering setups, and we did not test them.
- **Parts of public recipes were not run**: DCLM's, Pile-CC's and Nemotron's model-based quality classifiers and C4's
  corpus-wide sentence dedup.
- **No model was trained.** We measure what text gets through the cleaning tools, not what a model would learn from it.
- **Two crawls, English only, creators' sites only**, not weighted by platform market share; small samples for Cargo
  in both corpora (28 and 15 pages) and for Wix, Blogger and GitHub Pages in corpus 1. Engine step 8 was written after
  corpus 2's leaks were found, so corpus 2's step-8 numbers are not a fresh out-of-sample test; the next new corpus is.
- **The render check ran offline with page scripts off.** It shows what our markup and stylesheet change. Content that
  page scripts build, and scripts on a live site that look for `article`, `h1` or `.post-content`, are not covered.
- **Results are for these engine versions.** A later engine needs a new run. Version 1.1.0 keeps the 1.0.0 numbers
  (engine step 7, corpus 1) unchanged and adds the step-8 runs next to them; version 1.2.0 changes neither.

## 7. Reproducing

```
python lab/reproduce.py verify      # standard library only; reads data/*.csv, data/v1.1/*/*.csv, data/v1.2/gate/*/*.csv
python lab/reproduce.py full        # rebuild from the pages: needs the pinned packages, Node.js 23+ and engine/hostile.ts
python lab/reproduce.py full --limit 20   # the same for the first 20 pages, a quick check
```

`verify` recomputes every number listed in "What version 1.2.0 covers" from `data/*.csv`, `data/v1.1/*/*.csv` and
`data/v1.2/gate/*/*.csv` alone (and the browser-check client figures from `lab/gate/results-*.json`)
and compares it with the published results files, the tables and figures in `lab/README.md`, and the blocks above. It
exits with an error (status 1) on any mismatch.

`full` rebuilds the corpus from Common Crawl where pages are missing (`lab/corpus/refetch.py`), renders every visitor
variant with the engine, runs the pipelines, then the report, statistics and export, into `build/`, and compares the
rebuilt rows with `data/v1.1/corpus-1/results.csv` (engine step 8; every field except the machine-dependent timing;
`--against 1.0` with the step-7 engine from commit `151e5dd` passed as `--engine` compares with `data/results.csv`). It
does not rebuild corpus 2 (`lab/corpus-2/build.py`, then the same steps), the old
engine's rows (check out commit `5036706` and pass `--engine`), the five Wikipedia sample pages (Wikipedia changes; the
saved copies can be supplied through `PA_SAMPLES`), or the render check (needs Chrome:
`python lab/bench/render_check.py <variants> out.json --per-platform 25 --no-js`). The browser-check rows
(`data/v1.2/gate/`) are rebuilt with `lab/bench/gate_variant.mjs`, which needs the check page's builder from the
pissoffAI service (`edge/gate.ts`, not in this repository), then `bench.py --variants L0,L3-gate-noscript` and
`gate_rows.py`; the client runs need that service's edge as well.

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
MIT licence. The opt-out study's results files (`lab/optout/results-*.json`, `results-*.md`) are data under CC BY 4.0 as
well; they hold no host names, only one-way codes (section 10).

## 9. How to cite

McCracken, J. (2026). *pissoffAI lab: what reaches AI training data from creators' websites* (Version 1.2.0)
[Methodology and dataset]. pissoffAI. https://doi.org/10.5281/zenodo.24667608

```
@misc{mccracken2026pissoffailab,
  author       = {McCracken, Justice},
  title        = {pissoffAI lab: what reaches AI training data from creators' websites},
  year         = {2026},
  version      = {1.2.0},
  publisher    = {pissoffAI},
  howpublished = {Methodology and dataset},
  doi          = {10.5281/zenodo.24667608},
  url          = {https://pissoffai.com/research}
}
```

DOI: all versions https://doi.org/10.5281/zenodo.24667608 (resolves to the newest); version 1.1.0
https://doi.org/10.5281/zenodo.24667609; version 1.2.0 gets its own DOI when Zenodo archives the release. Cite version
1.0.0 only for the 999-page results with engine step 7.

## 10. The opt-out study (added in version 1.2.0)

A separate question from sections 1 to 6: how many websites ask AI training crawlers to stay out at all? Code, plan and
results are in `lab/optout/` (`PLAN.md` has every detail); the plain-words write-up is
https://pissoffai.com/research/opt-out. Results files: `results-phaseA.json` and `.md` (Common Crawl part),
`results-phaseB.json` and `.md` (live check). Per-site rows carry only a one-way code for the site's name,
`sha256("pissoffai-optout-2026:" + host)`; no host list is published.

**What counts as asking** (`signals.py`; bot names and kinds from `shared/bots.json`):

- robots.txt shuts out at least one named AI training crawler (GPTBot, ClaudeBot, CCBot, Google-Extended and others)
  from the whole site, matched as RFC 9309 says (the bot's own group, exact product token, case-insensitive, groups
  merged, longest rule wins, Allow wins ties; "whole site" = `/` and a deep probe path both disallowed);
- robots.txt lets search engines in by name and shuts everyone else out (an allowlist, as SmugMug's default does);
- a `Content-Signal:` line with `ai-train=no`;
- a `noai` or `noimageai` tag on the home page, or the same in an `X-Robots-Tag` header;
- a TDMRep reservation (`tdm-reservation: 1`) on the home page, in a header or in `/.well-known/tdmrep.json`;
- an `/ai.txt` file with a non-empty `Disallow` (live check only).

A site that hides from every crawler, search engines included (`User-agent: *` with `Disallow: /`), is counted apart,
not as an AI opt-out: that is a different choice, common on unfinished and test sites. Blocks of answer bots
(ChatGPT-User, PerplexityBot and the like) and partial blocks are reported, not counted. Each opt-out is also sorted by
where it comes from: a platform or CDN setting (known markers, such as Squarespace's generated file, Pixpa's, SmugMug's,
Cloudflare's managed robots.txt, and robots.txt bodies found unchanged on 5 or more sites of one builder, each listed
with its count), a tag in the page, or written by hand. That split is a lower bound on platform settings.

**Frame and sample (Common Crawl part, `cc.py`, `phase_a.py`).** Common Crawl fetches `/robots.txt` for every site it
plans to crawl and keeps the answer, including for sites that then shut it out, so a frame built from those fetches
does not leave out the sites that opt out (a frame built from page copies would). Crawl CC-MAIN-2026-47 (fetched 6 to
13 November 2026). Strata: about 1,200 random sites per builder address (`name.squarespace.com`, `wixsite.com`,
`carrd.co`, `cargo.site`, `webflow.io`, `neocities.org`, `github.io`, `blogspot.com`, `wordpress.com`, Adobe Portfolio,
SmugMug, Pixpa; all sites when a builder has fewer), read from random blocks of the URL index with a cap per block; up
to 700 sites per builder on their own domain names (Squarespace, Wix, WordPress), recognised by the builder's robots.txt
pattern in 60 random robotstxt files; and every site in those files, 38,091, as the general web. Fixed random seeds. No
site was visited for this part. 11,907 builder sites in all.

**Live check (`phase_b_frame.py`, `scan_live.py`, `phase_b_report.py`, 29 and 30 November 2026).** 3,749 of those
sites, about 250 per builder (seed 20261129), visited for what Common Crawl cannot see: ai.txt, TDMRep files, current
headers and the live home page (also used to sort sites by kind with the lab's strict art, photography and writing rule,
`lab/corpus/finalize.py: strict_genre`).

**Statistics.** Shares with 95% Wilson intervals, per builder and pooled. Builders are not weighted by how many sites they
host. Index blocks are contiguous ranges, so the sample is clustered; hosts per block are capped and many blocks are
read to keep that effect small.

**Ethics.** The Common Crawl part touched no one's site, only Common Crawl's public bucket at 2 to 4 requests per second
in total. The live check used our own robot name with a contact address,
`pissoffAI-research/1.0 (+https://pissoffai.com/lab; hello@pissoffai.com)`, at most 4 requests per site (robots.txt,
home page, `/ai.txt`, `/.well-known/tdmrep.json`; 13,721 in all), 1 request every 2 seconds across the whole scan, at most
one retry, small byte limits, no forms, logins or images, and each site's robots.txt respected for our robot name. We
keep signals per site, not page text, and publish only hashed site names. A reader can still test a site they already
know, since the signals are public robots.txt facts; we never publish a host list.

**Results, in short.** Squarespace, Wix and Carrd: 5 of 4,760 sites ask AI training crawlers to stay out (0.1%; 99.9%
do not, 95% range 99.75% to 99.96%). General web: 4.8% of 38,091 (4.6% to 5.0%). Live check: 1 of 1,245 Squarespace, Wix
and Carrd sites (0.08%, 0.01% to 0.45%); ai.txt on 1 site and TDMRep files on none of the 3,749. SmugMug's default
makes 76% of its sites opt out (850 of 1,120); Pixpa 49% (20 of 41), from its setting. Artists only (live home pages
passing the strict rule): 11 of 231 ask, 10 of them on Pixpa; on the other builders, 1 of 218 (0.5%). Per builder:
`results-phaseA.md` and `results-phaseB.md`.

**Limits.** Asking is a request, not a lock: we measure whether a site asks, not whether any crawler obeys. These are
all kinds of sites (shops, restaurants, blogs, unfinished sites and artists), not only artists. The artist-only sample
is small and the rule is strict: it misses most portfolios built by page scripts, and Common Crawl's own page copies
cannot answer it, since it only saves pages from sites that let its robot in. WordPress.com could not be measured:
Common Crawl's requests there were rate limited (429 on all 1,200), and the live check was turned away (403) on all 250
sites tried. Builder addresses include trial and unfinished sites; the own-domain rows show the same picture. Common
Crawl's frontier is its own view of the web, not the whole web. English keywords in the genre rule. One snapshot in
time; settings change.

## Version history

| Version | Date | Changes |
|---|---|---|
| 1.2.0 | 2026-12-01 | Adds the browser check (Gate), hardened and on by default from level 3: visitor L3-gate-noscript (a scraper that runs no page scripts) on both corpora through all ten pipelines (`data/v1.2/gate/`; 0 pages leaking, true by construction), the check's rules, caps and Continue path, client runs (headless Chrome, Continue without JavaScript, real browsers) and their limits; the network defence (strikes shared across all sites linked through our edge; Continue becomes about 40 pages per address every 10 minutes across all sites); the opt-out study (section 10, `lab/optout/`); `verify` covers 1.0.0, 1.1.0 and 1.2.0. No 1.0.0 or 1.1.0 number changed. |
| 1.1.0 | 2026-11-30 | Adds corpus 2 (CC-MAIN-2026-47, 2,642 pages, one per site) and engine step 8 (structure-aware insertion points); both corpora re-run on step 8 (`data/v1.1/`); corpus 2 also with step 7; intervals for each corpus and both together, and the five targeted pipelines combined; render check and weight for both corpora; `verify` covers 1.0.0 and 1.1.0. No 1.0.0 number changed. |
| 1.0.0 | 2026-11-29 | First versioned release: 999-page text benchmark (engine runs of 26 November 2026), sample sizes and 95% confidence intervals for every headline number, public dataset (`data/`), one-command verification. |

Earlier, unversioned lab notes (the six-page study of 20 November 2026 and the first 999-page results of 26 November
2026) are kept in `lab/README.md`. Their numbers are unchanged in 1.0.0, 1.1.0 and 1.2.0.
