# Datasheet: pissoffAI lab text benchmark, version 1.0.0

Released 29 November 2026 by pissoffAI (Justice McCracken, hello@pissoffai.com). Method: `lab/METHODOLOGY.md`.

## What it is

Measurements of how much of a web page's own text reaches the training text of open-source AI data pipelines, for 999
artist, photography and writing pages from Common Crawl, with and without pissoffAI's protection engine. There is **no
page HTML and no extracted text** in this dataset: only where each page lives in Common Crawl, its hash, labels and our
numbers. Every published figure of the benchmark can be recomputed from these files with
`python lab/reproduce.py verify`.

## Files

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

## Licence and terms

- This dataset (the CSV files and this datasheet): **CC BY 4.0**. Credit "pissoffAI lab" and the version.
- The pages themselves are not included and belong to their authors. They can be fetched from Common Crawl
  (`lab/corpus/refetch.py`) under the Common Crawl terms of use (https://commoncrawl.org/terms-of-use). The
  Wikipedia sample pages are CC BY-SA and were saved from Wikipedia on 20 November 2026; they are not in Common Crawl.
- Page URLs are public addresses from Common Crawl. Some are personal sites. To have a page removed from the list, write
  to hello@pissoffai.com.

## Limits

- Not a random sample of the web or of creators' sites: platforms are not weighted by market share, and Wix, Cargo,
  Blogger and GitHub Pages are small samples. English only, one crawl.
- The pipelines are open-source replicas, some approximate (see METHODOLOGY section 3). No AI company's private
  pipeline was tested and no model was trained.
- `ms` and `transform_ms` are single-run timings on one busy Windows machine.
- The corpus-wide MinHash dedup results in `lab/results-bench-*.json` (`_dedup_fineweb`) need the extracted text and
  cannot be recomputed from this dataset.
- Five Wikipedia sample pages cannot be fetched again byte for byte (Wikipedia changes).
