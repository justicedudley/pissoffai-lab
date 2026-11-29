# pissoffAI lab

We run web pages through the same open-source tooling public LLM datasets use, then measure what makes a page useless to them.
Two studies live here: the 999-page benchmark (2026-11-26, current) and the original six-page study (2026-11-20, kept as history).

## The 999-page benchmark (2026-11-26)

### Corpus
- 999 English pages of the kind our customers run: artist portfolios, photography and writing sites. Source: Common Crawl
  crawl **CC-MAIN-2026-43** (October 2026), read straight from the public WARC files on data.commoncrawl.org. No live site was fetched.
- Platforms: WordPress 293, Squarespace 234, Carrd 150, Webflow 107, Neocities 72, Wix 53, GitHub Pages 33, Cargo 28, Blogger 23,
  plus the 6 original lab pages. Genres (strict keyword rule): art 574, photography 257, writing 168.
- How pages were picked (fixed seeds, `lab/corpus/`):
  1. `cc_index.py`: the CDX index for hosted-platform subdomains (`*.squarespace.com`, `*.wixsite.com`, `*.carrd.co`, `*.cargo.site`,
     `*.webflow.io`, `*.neocities.org`, `*.github.io`, `*.blogspot.com`), 4-10 random index pages per platform, status 200, HTML, English.
  2. `cc_fetch.py`: one HTTP range request per capture, at most 2 pages per host per round.
  3. `cc_warc_scan.py`: the first 150 MB of 22 random WARC files, platform detected from the HTML (custom-domain WordPress,
     Squarespace, Webflow, Cargo). This is where self-hosted WordPress comes from. (The first scan rounds had a broken
     `lang=` check, so non-English pages could enter; the pipelines' language filters then exclude them as "no trainable text".)
  4. `finalize.py`: re-checks every SHA-256 and applies the strict genre rule. `lab/corpus/manifest.jsonl` lists every page with its
     URL, WARC file, offset/length or record id and SHA-256, so the corpus can be rebuilt byte for byte. The HTML is not in git.
- Not representative of the whole web, and not weighted by platform market share. Wix pages in Common Crawl are rare (53 found).

### Pipelines (`lab/bench/pipelines.py`)
Each pipeline is an extractor plus the filters a public dataset runs after it. Approximations are marked.

| Name | Extractor | Then |
|---|---|---|
| FineWeb | trafilatura 2.3.1, `favor_precision=True, include_comments=False, deduplicate=True`, caches reset per page | fastText lid.176 English >= 0.65, Gopher repetition, Gopher quality, C4 quality (no terminal-punctuation rule), FineWeb quality |
| DCLM-style (approx.) | resiliparse 2.0.1 `extract_plain_text(main_content=True)` | fastText >= 0.65, Gopher repetition, Gopher quality, C4 quality (no punct rule). DCLM's fastText quality classifier is not run |
| C4 (approx.) | resiliparse whole-page text (`main_content=False`), standing in for Common Crawl WET text | langdetect English >= 0.99, C4 quality (with punct rule), C4 bad words. Corpus-wide 3-sentence dedup not run |
| Pile-CC-style (approx.) | jusText 3.0.2, English stoplist | fastText >= 0.65. Pile-CC's quality classifier not run |
| Nemotron-CC-style (approx.) | jusText | fastText >= 0.65 and the FineWeb heuristic stack. Nemotron's classifier ensemble not run |
| Reader | readability-lxml 0.9 (Mozilla Readability port), then markdownify | no filters (the "reader mode" path LLM tools and agents use) |
| Markdown | markdownify 1.2.4 of the whole `<body>`, scripts/styles removed | no filters |
| Markdown + filters | the same markdown | fastText >= 0.65 and the FineWeb heuristic stack |

Filters are datatrove 0.10.1 at default thresholds. Language ID: fasttext-predict 0.9.2.4 with `lid.176.bin`
(SHA-256 7e69ec5451bc261cc7844e49e4792a85d7f09c06789ec800fc4a44aec362764e). Python 3.13.14.

### What is measured (`lab/bench/bench.py`)
- For each page, `variants.mjs` renders what each visitor receives from the engine: no protection (L0), level 1-2 and level 3 to a
  scraper whose user agent looks like a browser, level 3 to a verified search engine, level 5 to an unverified bot.
- **Real text reaching training**: for each pipeline, the text it keeps from the unprotected page is the reference. For a protected
  copy we count the share of that reference (distinct word 5-grams) still present in what the pipeline keeps. Pages where the pipeline
  keeps nothing even unprotected are excluded (column "pages with trainable text"). Totals are weighted by words.
- **Payload share**: of the training text a pipeline still collects from protected pages, the share that is ours (repeats counted).
- **Corpus dedup**: MinHash with FineWeb's parameters (5-grams, 14 buckets x 8 hashes) across all kept documents.
- **False harm** (`render_check.py`, `render_recheck.py`): headless Chrome, network blocked, file:// only. For a stratified sample (25
  pages per platform) it compares the untouched page with each protected copy: visible text (`innerText`), the accessibility tree
  (role + name of every non-ignored node) and a 1280x1600 screenshot. Every flagged page is then rendered 3 more times each way; a
  change counts only if no protected render matches any untouched render.
- **Weight**: raw and gzip bytes added, transform time (`weights.py`).

### Results

Level 3, scraper posing as a browser. 999 pages.

| Pipeline | Pages with trainable text | Real text reaching training, old engine | New engine | Share of the new engine's training text that is our payload |
|---|---|---|---|---|
| FineWeb (trafilatura + Gopher/C4/FineWeb filters) | 402 | 15.7% | **0.0%** | n/a |
| DCLM-style (resiliparse + heuristics) | 436 | 5.2% | **0.3%** | 0.2% |
| C4 (whole-page text + C4 filters) | 592 | 54.5% | **0.0%** | 90.8% |
| Nemotron-CC-style (jusText + heuristics) | 481 | 99.3% | **0.0%** | n/a |
| HTML to markdown + FineWeb filters | 89 | 0.0% | **0.0%** | n/a |
| Reader (Mozilla Readability port), no filters | 947 | 4.7% | **0.0%** | 100.0% |
| Pile-CC-style (jusText), no filters | 664 | 100.0% | **99.9%** | 41.2% |
| HTML to markdown, no filters | 996 | 99.9% | **99.8%** | 51.7% |

New engine, level 3, real text reaching training, by platform (pages with trainable text in brackets).

| Platform | FineWeb | DCLM-style | C4 | Nemotron-CC-style | HTML to markdown + FineWeb filters | Reader |
|---|---|---|---|---|---|---|
| blogger | 0.0% (9) | 0.0% (10) | 0.0% (10) | 0.0% (12) |  | 0.0% (23) |
| cargo | 0.0% (10) | 0.0% (7) | 0.0% (14) | 0.0% (11) |  | 0.5% (25) |
| carrd | 0.0% (43) | 0.0% (44) | 0.0% (99) | 0.0% (77) | 0.0% (8) | 0.0% (143) |
| plain-github | 0.0% (14) | 0.0% (13) | 0.0% (19) | 0.0% (16) | 0.0% (5) | 0.1% (32) |
| plain-neocities | 0.0% (43) | 0.0% (49) | 0.0% (31) | 0.0% (47) | 0.0% (23) | 0.0% (70) |
| samples | 0.0% (1) | 0.0% (2) | 0.0% (3) | 0.0% (6) | 0.0% (1) | 0.0% (6) |
| squarespace | 0.0% (95) | 0.0% (100) | 0.0% (137) | 0.0% (108) | 0.0% (14) | 0.0% (221) |
| webflow | 0.0% (42) | 0.0% (51) | 0.0% (80) | 0.0% (44) | 0.0% (14) | 0.0% (100) |
| wix | 0.0% (13) | 0.0% (16) | 0.0% (18) | 0.0% (14) | 0.0% (5) | 0.0% (52) |
| wordpress | 0.0% (132) | 1.0% (144) | 0.0% (181) | 0.0% (146) | 0.0% (19) | 0.0% (275) |

New engine, every level (real text reaching training).

| Visitor | FineWeb | DCLM-style | C4 | Nemotron-CC-style | HTML to markdown + FineWeb filters | Reader | Pile-CC-style | HTML to markdown, no filters |
|---|---|---|---|---|---|---|---|---|
| No protection | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% |
| Level 2, scraper posing as a browser | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% |
| Level 3-4, scraper posing as a browser | 0.0% | 0.3% | 0.0% | 0.0% | 0.0% | 0.0% | 99.9% | 99.8% |
| Level 3, verified search engine (not a training pipeline; shows what Google keeps) | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% |
| Level 5, unverified bot | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% | 0.0% |

Payload share is "n/a" where the pipeline keeps nothing at all. Full numbers, including drop reasons and per-platform rows for every
variant: `results-bench-main.json` (engine at origin/main, 2026-11-26) and `results-bench-new.json` (this branch).

**Sample sizes and 95% confidence intervals (methodology v1.0.0, `METHODOLOGY.md`).** The same runs, with the number of
pages behind each figure. Generated by `python lab/bench/stats.py --markdown` from `data/results.csv`; checked by
`python lab/reproduce.py verify`.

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

**Other trafilatura settings (2026-11-27, `results-bench-trafilatura-settings.json`).** Pipelines that run trafilatura at its default
settings or with `favor_recall` (RefinedWeb-style and recall-oriented builders), then the FineWeb heuristic stack: real text reaching
training at level 3 is 0.0% for both (408 and 398 pages with trainable text; every protected page dropped by Gopher repetition).
Run: `python lab/bench/bench.py <variants> out.json --pipes trafilatura-default,trafilatura-recall`.

**Cannot be beaten by design.** A pipeline with no quality filter that keeps every paragraph (Pile-CC-style jusText, raw markdown)
always gets the real text if it can see it. The payload then makes up 41-52% of what it collects from protected pages, which costs
the collector but does not remove the real words. A scraper that renders pages in a real browser sees exactly what people see (the
render check confirms the visible text is unchanged), so it also gets the real text at levels 1-4. Levels 2+ still turn away known
AI crawlers by name, and level 5 gives unverified bots only the decoy.

**Levels 1 and 2** add nothing a pipeline reads: a scraper posing as a browser gets 100% of the real text. That is by design (no
hidden content, so no search risk). Level 2 turns away named AI crawlers (403) and offers rule breakers the maze link.

**Weight (median per page, new engine).** Level 3: 584 bytes gzipped (4.3 KB raw, 5.4% of the HTML), about 1 ms to transform. Levels 1-2
and verified search engines: 57-140 bytes gzipped. Full table: `results-weights-new.json`.

**No visible change (render check, 229 sampled pages, 25 per platform, new engine).** With page scripts off (what our markup and
stylesheet alone change), the visible text was identical on all 227 pages that rendered (2 timed out), at every level. The
accessibility tree differed on 2 pages and the first-screen picture on 4 pages at level 3; level 1 and the level 3 search-engine
version, which change only tags in `<head>`, were flagged on as many pages, and every page flagged at level 3 was also flagged for
one of those two controls. We read these as render timing noise, not as a change we cause. With page scripts on, pages that build
random content (rotating posts, live widgets) differ from themselves, so that run (`results-render-scripts.json`, with a 3x3
`results-render-scripts-recheck.json`) cannot separate our effect from noise; it flagged level 1 as often as level 3. Not covered:
scripts on the live site that look for `article`, `h1` or `.post-content` and might pick up the hidden decoy, and CSS rules like
`:first-child` on the element the decoy is placed in (no such case appeared in the sample). Results: `results-render-noscripts.json`. The check ran on the engine after step 6; step 7 only adds more paragraphs inside the same
hidden block.


### Engine changelog (level 3, scraper posing as a browser, real text reaching training)
Steps 1-4 were measured on 398 pages (the corpus while it was being built), steps 5-7 and the totals on all 999 pages.

| # | Change | Gain |
|---|---|---|
| 0 | Closing tags found without lowercasing the page. `"İ".toLowerCase()` is two code units, so inserts landed inside `</body>` and people saw "Archivey>" (found by the render check on Wikipedia "Ceramic art") | visible bug fixed |
| 0b | No hidden maze link for verified search engines at levels 2-3 (Google's spam policy names hidden links) | search engines get the original body byte for byte |
| 1 | Decoy class contains "art-content", which trafilatura's first-choice selector matches (it beat our decoy on WordPress `entry-content`) | FineWeb 20.2% -> 0.0% |
| 2 | No `<article>`/`<main>`: payload goes before `</body>` | C4 43.4% -> 0.0% |
| 3 | Numbered long "archive notes" that jusText keeps | Nemotron-style 98.9% -> 0.4% |
| 4 | Decoy first inside `role="main"` / `<main>` (resiliparse keeps only that region; every Carrd site) | DCLM 5.4% -> 1.2% |
| 5 | Decoy first inside a `post-content`/`main-content`/`article-body`/`article-text` element (resiliparse picks those) | DCLM 1.2% -> 0.3% |
| 6 | Decoy carries `itemprop="articleBody"` inside its own `itemscope` (Readability takes articleBody first; Blogger) | Reader 4.3% -> 0.0% |
| 7 | Archive notes sized to 35% of the page's words instead of 25% (the leaking pages sat just under Gopher's duplicate n-gram limits) | Nemotron-style 0.5% -> 0.0% |
| | **All, 999 pages** | FineWeb 15.7% -> 0.0%, C4 54.5% -> 0.0%, Nemotron-style 99.3% -> 0.0%, Reader 4.7% -> 0.0%, DCLM 5.2% -> 0.3% |

Each step has a test in `scripts/test-engine.mjs` on an original fixture page (`lab/samples/wordpress-entry.html`,
`carrd-role-main.html`, `theme-post-content.html`, `blogger-articlebody.html`) that runs the real pipelines; the fixtures reproduce
each leak on the engine before the step. Step 7 could not be reproduced on an original page (it depends on each page's own
wording), so the test also re-runs the benchmark pages that leaked on earlier engines (`lab/bench/regressions.json`, up to 40 per
pipeline, 158 pages) through the real pipelines whenever the local corpus exists; it fails on the engine before step 7 (8 pages).

Tried and rejected (against the engine after step 6): a half-size payload (decoy 30% of words, notes 15%, no capitals or duplicate lines): FineWeb 0.0% -> 18.2%,
Nemotron-style 0.5% -> 65.8%, Reader 0.0% -> 16.3%. Commas in the decoy line, an id on the decoy, other heading levels: no gain on
Readability.

### Images
**Stamp** (`lab/images/stamp_survival.py`, `results-stamp.json`). The Stamp's XMP packet (`plus:DataMining` = PROHIBITED, `dc:rights`)
is in the original file, but the default resize-and-save of img2dataset's OpenCV path (opencv 5.1.0), Pillow 13.0.0 (also when passing
EXIF through) and sharp 0.34.5 all strip it, in JPEG and PNG. Only sharp's explicit `keepMetadata()` keeps it. So the stamp is a signal
a crawler can read when it fetches the original file, not something that survives into an image dataset.

**Edge header** (`img2dataset_headers.py`, `results-img2dataset-headers.json`). img2dataset 1.47.0, the downloader behind LAION-5B,
DataComp and COYO, run with default settings against a localhost server: it downloads the picture with no header, and skips it when
the response carries our edge's `X-Robots-Tag: noai, noimageai` (also `noai` or `noimageai` alone, and after another directive). A
header scoped to another bot (`otherbot: noai`) does not stop it. Anyone can turn the check off with one flag
(`--disallowed_header_directives`); the default is what public dataset runs used.

**Shuffle** (`image_bench.py`, `results-image-bench.json`). 240 public-domain works from the Art Institute of Chicago open API
(landscapes, portraits, photographs, watercolours, drawings, woodblock prints, vases, still lifes; `manifest.jsonl`, images outside
git), caption = the work's title, standing in for alt text. Each picture is scrambled with a Python port of `lib/shuffle.ts`
(`shuffle.py`; the run checks its random numbers against the TypeScript), saved as JPEG 92 like the tool, resized the way img2dataset
does by default (256 px, keep ratio, border), then scored with OpenAI CLIP ViT-B/32 (open_clip 4.2.2, the model LAION-5B filtered
with; English pairs kept at image-caption similarity >= 0.28) and LAION's linear aesthetic head on the same embeddings
(sa_0_4_vit_b_32_linear; LAION-Aesthetics subsets keep scores >= 5 and up).

| Plan setting | Of 102 originals that pass LAION's CLIP filter, still pass | Of 125 originals with aesthetic >= 5, still >= 5 | Median CLIP similarity to the original picture |
|---|---|---|---|
| none (original) | 102 | 125 | 1.00 |
| 4x4 (reference only, no plan uses it) | 15 | 0 | 0.81 |
| Free/Artist: 8x8 | 1 | 0 | 0.73 |
| Studio: 16x16 + mirror | 1 | 0 | 0.68 |
| Publisher: 24x24 + mirror + invert | 0 | 0 | 0.63 |

Shuffled copies are useless to LAION-style filtering. They are not untraceable: CLIP still finds them fairly close to the original
(0.63-0.73), though pHash, the usual duplicate check, puts them 30 bits away (no match). Scrambled pictures only reach a scraper that
downloads the file; the page's script (`s.js`, level 4 and up) puts them back together for anyone who runs it, including robots that
run a full browser. Watermark detectors were not run.

### Not proven
- Public tools only. AI companies do not publish their pipelines; private extractors, classifiers or browser rendering may differ.
- DCLM's, Pile-CC's and Nemotron's model-based quality classifiers and C4's corpus-wide sentence dedup were not run.
- No model was trained. We measure what text gets through the cleaning tools, not what a model learns.
- English pages from one crawl; platforms are not weighted by market share; Wix, Cargo and Blogger samples are small.
- Pages were rendered offline (no network), so script-built content the crawl did not capture is not in the visual check.

### Reproduce
Every published number of the 999-page benchmark, from the public dataset alone (standard library only):
`python lab/reproduce.py verify`. Rebuild from the pages: `python lab/reproduce.py full` (`--limit N` for a quick check).
Method, statistics and limits: `METHODOLOGY.md`. Dataset: `data/` (`data/DATASHEET.md`), exported by `lab/export_data.py`.
The steps by hand:
```
python -m venv D:/tmp/pissoffai-lab/venv
venv/Scripts/pip install trafilatura==2.3.1 datatrove==0.10.1 resiliparse==2.0.1 jusText==3.0.2 readability-lxml==0.9 \
  markdownify==1.2.4 fasttext-predict==0.9.2.4 langdetect xxhash warcio truststore psutil websocket-client nltk spacy
curl -o D:/tmp/pissoffai-lab/models/lid.176.bin https://dl.fbaipublicfiles.com/fasttext/supervised-models/lid.176.bin
python lab/corpus/cc_index.py                       # PA_ROUND / PA_PAGES for later rounds
python lab/corpus/cc_fetch.py 150 <platforms>
PA_SEED=1 python lab/corpus/cc_warc_scan.py 10 150 150
python lab/corpus/finalize.py
node lab/bench/variants.mjs engine/hostile.ts D:/tmp/pissoffai-lab/corpus D:/tmp/pissoffai-lab/full-new
python lab/bench/bench.py D:/tmp/pissoffai-lab/full-new lab/results-bench-new.json --workers 8
python lab/bench/report.py lab/results-bench-main.json lab/results-bench-new.json
python lab/export_data.py && python lab/bench/stats.py && python lab/reproduce.py write
python lab/bench/render_check.py D:/tmp/pissoffai-lab/full-new render-0.json --per-platform 25 --shard 0/4   # 4 shards, then --merge
python lab/bench/render_recheck.py D:/tmp/pissoffai-lab/full-new render.json recheck.json
node scripts/test-engine.mjs
```
Corpus HTML: `PA_CORPUS` (default `D:/tmp/pissoffai-lab/corpus`). Runs used 8 worker processes at below-normal priority.

## The original six-page study (2026-11-20, history)

- Pages: one artist portfolio page + five Wikipedia art articles (lab/samples)
- Rule reference: shared/filters-spec.md (exact rules and thresholds read from datatrove, C4, trafilatura, resiliparse and DCLM source)
- Not yet covered: language ID (fastText does not build here), MinHash dedup, resiliparse (DCLM), image pipelines

Setup: `python -m venv venv && venv/Scripts/pip install trafilatura datatrove nltk spacy requests aiohttp fasteners`

## Findings (2026-11-20, FineWeb settings)

1. **Small hidden notes do nothing to training.** Our original hidden "nonsense" (4 short lines) is never extracted. It only reaches AI agents reading raw HTML. (`experiments.py`)
2. **Extractors drop the usual hiding methods.** trafilatura removes `aria-hidden`, inline `display:none`, inline `visibility:hidden`, `<noscript>` and "hidden"-style classes inside the main content. A neutral class hidden by a stylesheet survives (neither trafilatura nor resiliparse computes CSS).
3. **Decoy takeover: 6/6.** A stylesheet-hidden decoy `<article>` placed before the content, sized to ~60% of the page's words, makes trafilatura harvest the decoy instead of the real text on all six pages. The result fails Gopher quality, Gopher repetition and FineWeb quality. (`compact.py`)
4. **Compact payload inside the main content: 6/6 dropped.** A hash run, one lorem-ipsum line with a curly brace, a few ALL-CAPS lines and short duplicate lines, placed inside `<article>`/`<main>`, gets the whole page rejected by C4, Gopher quality, Gopher repetition and FineWeb quality. The same block at the end of `<body>` does nothing (outside the extracted region). (`compact.py`)
5. **Engine level 3 (decoy + compact), all six pages:** an AI scraper posing as a browser harvests none of the real text and the page fails three filters; a verified search engine gets the untouched page. (`scripts/test-engine.mjs`)

Re-run 2026-11-26 with the same scripts and versions: same findings. `results.json` (experiments.py) and `results-real.json` (real_pages.py) were regenerated then, so both files now match the FineWeb settings above.

Correction: an earlier run (default trafilatura settings, shared dedup cache) reported some "no main text" results; those were a cache artefact and are superseded by the table above.

## Caveats
- One extractor family and one filter stack. Private pipelines may differ; resiliparse (DCLM) and language ID are next.
- robots.txt `Disallow` for CCBot keeps future pages out of every Common Crawl dataset outright; the decoy matters for crawlers that ignore robots.txt or buy data.
- Hidden text can be treated as spam by search engines. Levels 1-3 never send the decoy to verified search crawlers.
