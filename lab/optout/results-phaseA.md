# Phase A results (Common Crawl CC-MAIN-2026-47)

AI training opt-out = a named AI training bot fully blocked in robots.txt, an allowlist robots.txt (search
engines let in by name, everything else shut out), `Content-Signal: ai-train=no`, `noai`/`noimageai` (meta or
X-Robots-Tag) or a TDMRep reservation on the homepage. A whole-site `User-agent: *` block that also shuts
out search engines is not counted (last column).

Frame hosts = every sampled host on the platform with a robots.txt answer in the crawl, any genre. This
column is free of the capture bias. Portfolios = hosts whose homepage capture passes the strict genre
rule. Common Crawl only captures pages from sites that let CCBot in, and most AI block lists name CCBot,
so the portfolio column is biased low by design; 'Corrected' adds CCBot blockers at the platform's genre
rate. The source column splits the frame's opt-outs into platform setting / hand-written / page markup.

| Platform | Frame hosts | Opt-out, all hosts (95% CI) | Portfolios (n) | Opt-out, portfolios | 95% CI | Corrected | Platform setting / hand-written / page | Whole-site block |
| --- | ---: | ---: | ---: | ---: | --- | ---: | --- | ---: |
| squarespace | 1157 | 0.3% (0.1 to 0.9) | 123 | 0.0% | 0.0 to 3.0 | 0.3% | 3 / 0 / 1 | 0.0% |
| wixsite | 1197 | 0.0% (0.0 to 0.3) | 60 | 0.0% | 0.0 to 6.0 | 0.0% | 0 / 0 / 0 | 0.0% |
| carrd | 1006 | 0.0% (0.0 to 0.4) | 108 | 0.0% | 0.0 to 3.4 | 0.0% | 0 / 0 / 0 | 0.0% |
| cargo | 150 | 0.0% (0.0 to 2.5) | 13 | 0.0% | 0.0 to 22.8 | 0.0% | 0 / 0 / 0 | 0.0% |
| webflow | 1198 | 0.2% (0.0 to 0.6) | 49 | 0.0% | 0.0 to 7.3 | 0.1% | 0 / 2 / 0 | 0.0% |
| neocities | 1182 | 3.6% (2.7 to 4.9) | 28 | 0.0% | 0.0 to 12.1 | 3.4% | 0 / 40 / 3 | 0.0% |
| github-pages | 871 | 0.3% (0.1 to 1.0) | 15 | 0.0% | 0.0 to 20.4 | 0.3% | 0 / 3 / 0 | 0.0% |
| blogger | 941 | 2.9% (2.0 to 4.1) | 75 | 0.0% | 0.0 to 4.9 | 3.6% | 27 / 0 / 0 | 0.0% |
| wordpress.com | 0 | n/a | 0 | n/a | | | | |  (robots.txt not fetchable by CC: {'429': 1200})
| adobe-portfolio | 944 | 0.0% (0.0 to 0.4) | 175 | 0.0% | 0.0 to 2.1 | 0.0% | 0 / 0 / 0 | 0.0% |
| smugmug | 1120 | 75.9% (73.3 to 78.3) | 0 | n/a |  | n/a | 850 / 0 / 0 | n/a |
| pixpa | 41 | 48.8% (34.3 to 63.5) | 3 | 0.0% | 0.0 to 56.2 | 57.1% | 20 / 0 / 0 | 0.0% |
| custom-squarespace | 700 | 0.1% (0.0 to 0.8) | 63 | 0.0% | 0.0 to 5.7 | 0.1% | 1 / 0 / 0 | 0.0% |
| custom-wix | 700 | 0.0% (0.0 to 0.5) | 35 | 0.0% | 0.0 to 9.9 | 0.0% | 0 / 0 / 0 | 0.0% |
| custom-wordpress | 700 | 3.3% (2.2 to 4.9) | 20 | 0.0% | 0.0 to 16.1 | 1.9% | 8 / 15 / 0 | 0.0% |

Overall, unweighted: 0 of 767 portfolios (0.0%, 95% CI 0.0 to 0.5).
Overall, weighted by Common Crawl frontier size: 0.0% (no opt-out observed, so only the Wilson interval above applies).
Corrected for CCBot blockers (pooled, expected counts): 1.3% of about 799 portfolios.
All frame hosts, any genre: 973 of 11907 with an AI opt-out; by source {'platform': 909, 'page-markup': 4, 'hand-written': 60}; by type {'named-bots': 90, 'page-markup': 4, 'allowlist': 877, 'content-signal': 2}.
Including whole-site blocks: 0.0% (95% CI 0.0 to 0.5).
Where portfolio opt-outs come from: {}.
General web baseline (robots.txt only, 38091 random hosts, no genre filter): 4.8% (95% CI 4.6 to 5.0).

Limits: One Common Crawl snapshot (CC-MAIN-2026-47, fetched 6 to 13 November 2026). Platforms are not weighted by market share; the weighted figure uses Common Crawl frontier host counts. Platform subdomains stand in for each platform; custom-domain platforms are detected from robots.txt shape only. Portfolios need a homepage capture, so sites that block CCBot are under-counted; see the corrected column. HTML signals are read from the homepage only; ai.txt and tdmrep.json need the live Phase B scan. robots.txt rules are requests, not locks; an opt-out signal is not proof any crawler obeys it.
