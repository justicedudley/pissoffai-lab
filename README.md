# pissoffAI lab

What reaches AI training data from creators' websites. Methodology and dataset, version 1.0.0 (29 November 2026).
By Justice McCracken, pissoffAI. Contact: hello@pissoffai.com.

## In plain words

Before an AI model learns from the web, its builders run every page through free tools that pull out the main text and
throw away anything that looks like junk. We took 999 real artist, photography and writing pages from Common Crawl (the
public copy of the web most AI text collections start from), ran each one through open-source copies of eight of those
tool chains, and measured how much of each page's own words still reached the text a builder would train on: first as
the page is, then as pissoffAI serves it to different visitors.

What we found, at pissoffAI's level 3, for a scraper that pretends to be a normal browser:

- **FineWeb, C4 and a Nemotron-style setup:** no page leaked any of its own words (0 of 402, 0 of 592 and 0 of 481
  pages). With 95% confidence, the true leak rate for pages like these is at most 0.9%, 0.6% and 0.8%.
- **A DCLM-style setup:** 1 page of 436 leaked, 0.29% of the words.
- **The "reader mode" tool AI apps use:** 7 of 947 pages leaked a little, 0.01% of the words.
- **Before our fixes** (our engine on 26 November 2026), the same test let real words through on 72 of 402 pages with
  FineWeb and 285 of 592 pages with C4. We published that, found why, and fixed it.
- **What we can't beat:** tool chains with no quality filter (Pile-CC style, plain HTML to markdown) still got real words
  from 664 of 664 and 991 of 996 pages, and scrapers that run a real browser see what people see.
- **People see no change:** in a browser with page scripts off, the visible text was identical on all 227 sampled pages
  that rendered, at every level.

The full table, with sample sizes and 95% confidence intervals:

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

Limits, in short: public open-source tools only (AI companies do not publish their own pipelines, and we did not test
them), some recipe parts not run (model-based quality classifiers, C4's corpus-wide dedup), no model trained, one crawl,
English pages, creators' sites only. Everything is in [METHODOLOGY.md](METHODOLOGY.md).

## How to cite

McCracken, J. (2026). *pissoffAI lab: What reaches AI training data from creators' websites* (Version 1.0.0)
[Methodology and dataset]. pissoffAI. https://pissoffai.com/research

```bibtex
@misc{pissoffai_lab_2026,
  author       = {McCracken, Justice},
  title        = {pissoffAI lab: What reaches AI training data from creators' websites},
  year         = {2026},
  month        = nov,
  version      = {1.0.0},
  publisher    = {pissoffAI},
  howpublished = {Methodology and dataset},
  url          = {https://pissoffai.com/research},
  note         = {DOI coming soon}
}
```

DOI coming soon (Zenodo). `CITATION.cff` has the same details for GitHub's "Cite this repository" button. Please cite the
version you used.

## How to reproduce

Check every published number from the dataset alone. Needs only Python 3.9 or later, no packages, no page text:

```
python lab/reproduce.py verify
```

It recomputes every cell of the results files in `lab/`, the tables and figures in `lab/README.md` and the
confidence intervals above and in `METHODOLOGY.md` from `data/*.csv`, and exits with an error if any differs.

Rebuild from the pages themselves (needs the pinned Python packages listed in METHODOLOGY.md section 7, Node.js 23 or
later and `engine/hostile.ts`):

```
python lab/reproduce.py full --limit 20     # the first 20 pages, a few minutes
python lab/reproduce.py full                # all 999 pages, about 10 minutes with 8 workers
```

`full` re-fetches any missing page from Common Crawl by its address in `lab/corpus/manifest.jsonl` and checks its
SHA-256, renders what each visitor receives, runs the pipelines, then writes the report, statistics and dataset into
`build/` and compares them with `data/`. Settings: `PA_CORPUS` (where the page HTML goes, default
`D:/tmp/pissoffai-lab/corpus`), `PA_LID` (path to fastText `lid.176.bin`), `PA_SAMPLES` (saved copies of the five
Wikipedia sample pages, which cannot be fetched again byte for byte).

## What is here

| Path | What |
|---|---|
| `METHODOLOGY.md` | how pages were picked, exact tools and versions, metric definitions, statistics, limits, version history |
| `data/` | the dataset (CSV, CC BY 4.0) and its datasheet: `pages.csv`, `results.csv`, `weights.csv`, `render.csv` |
| `lab/README.md` | the lab notes: full results, engine changelog, image studies (the image studies are not part of this dataset) |
| `lab/reproduce.py` | `verify` and `full` |
| `lab/bench/` | the pipelines, benchmark, report, statistics, weight and render checks |
| `lab/corpus/` | how the corpus was sampled, the page list (`manifest.jsonl`) and `refetch.py` |
| `lab/results-*.json` | the published results files |
| `engine/hostile.ts` | pissoffAI's protection engine at the measured version (only `full` needs it); `shared/bots.json` is the robot list it reads |

No page HTML and no extracted text are in this repository. The pages belong to their authors and can be fetched from
Common Crawl under its terms of use.

## Licence

Code: MIT (`LICENSE`). Data (`data/`, results files): CC BY 4.0 (`LICENSE-DATA`).

## Contact

Justice McCracken, pissoffAI, hello@pissoffai.com. Corrections and cases where it fails are welcome.
