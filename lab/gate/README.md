# The browser check (Gate): client runs (version 1.2.0)

pissoffAI's browser check runs at the edge, from level 3 up, on by default since 1 December 2026. Its rules are in
`METHODOLOGY.md`, section 2; its code and its edge tests are part of the pissoffAI service and are not in this repository.
These are the clients we pointed at it: the edge with the check in its default mode ("all"), in front of a fixed test
page, on localhost (Chrome 158, Windows 11). `python lab/reproduce.py verify` checks the figures quoted in
`lab/README.md` against the result files here.

| Client | Layout answer | Result | File |
|---|---|---|---|
| Python `requests` with complete Chrome headers, no JavaScript | none | the check page only | `results-clients-hardened.json` |
| The same, pressing Continue at once | none | no pass (the 3-second wait) | `results-continue.json` |
| The same, pressing Continue after 3 s and starting a new pass whenever it is capped | none | the normal level-3 page, 20 per pass, then a 429; 143 level-3 pages in 9 passes before the cap of 150 per address held | `results-continue.json` |
| Headless Chrome driven like Puppeteer (`--enable-automation`, DevTools Runtime domain on) | correct | caught by its signals: the decoy | `results-clients-hardened.json`, `results-hardened.json` |
| Headless Chrome in "stealth" mode (`--disable-blink-features=AutomationControlled`, a normal user agent, no Runtime domain), 150-page crawl | correct | caught by its signals: the decoy on all 150 pages | `results-clients-hardened.json`, `results-hardened.json` |
| Real Chrome, Edge and Firefox windows, fresh profiles, no automation | correct | through, as people; the check took 65-86 ms | `results-hardened.json` (30 November 2026) |

`clients.py` and `continue_client.py` are the client scripts. They talk to the edge harness of the service repository on
localhost and need it to run. The real-browser run opens visible windows and was not repeated for 1.2.0.

What this shows and does not show:

- A client that runs no page script never receives the page unless it presses Continue. Continue is a rate, not a wall.
  At the time of this run it was 20 pages per pass and, by starting new passes, up to 150 pages per address every 10
  minutes (every request with a pass counts toward that cap, capped ones included, so 7 capped answers left 143). Since
  the network defence (`METHODOLOGY.md`, section 2) it is about 40 pages per address every 10 minutes across all passes
  and all sites linked through our edge, and going over closes Continue for that address for 6 hours (checked by the
  edge's own tests, not re-run here). A collector that keeps everything keeps the real words on those pages.
- Headless Chrome lays the page out and answers the layout challenge; it is caught by its automation signals, not by
  the layout.
- A robot driving a real browser with every sign of automation hidden, on rotating home internet addresses, still gets
  through. It is then held by the caps: 40 pages per session and 150 per internet address every 10 minutes (the 150
  counted across all our sites; caps halved or quartered once the address has strikes).
- Not tested: phones, screen readers, privacy browsers (Brave, Tor), VPN users at scale.
