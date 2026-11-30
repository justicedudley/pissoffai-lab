// The hostility engine: one transform used by every connector (our edge proxy, customer Workers, the
// WordPress plugin via the API). Plain string work, no runtime-specific APIs, so it runs anywhere.
// Lab evidence for each layer: lab/README.md.

import bots from "../shared/bots.json" with { type: "json" };

export type Level = 1 | 2 | 3 | 4 | 5;
export type Visitor = "human" | "search" | "ai-bot" | "other-bot";

export const LEVELS: { level: Level; name: string; line: string }[] = [
  { level: 1, name: "Polite", line: "Adds a “no AI” notice that robots are meant to read. Your site looks the same." },
  { level: 2, name: "Firm", line: "Well-known AI robots are turned away. Ones that ignore the notice get lost in a maze of junk." },
  { level: 3, name: "Hostile", line: "Robots dressed as people copy a hidden decoy instead of your words. People and Google see your normal site." },
  { level: 4, name: "Very hostile", line: "Search engines get the decoy too. Pictures you scrambled show whole for people. You may slip down Google." },
  { level: 5, name: "Scorched earth", line: "Anything that looks like a robot gets nothing useful. Expect to vanish from Google." },
];

const AI = (bots as { ua: string | null }[]).filter((b) => b.ua).map((b) => b.ua!.toLowerCase());
// Which kind of AI robot a user agent is: "training" builds AI from pages, "agent" fetches a page for a person
// asking a question right now. Training wins if a string somehow matches both. Used by pissoffai.com itself,
// which answers questions for agents but still refuses training; customer sites keep using classify().
const BY_KIND = (bots as { ua: string | null; kind: string }[]).filter((b) => b.ua).map((b) => ({ ua: b.ua!.toLowerCase(), kind: b.kind }));
export function aiKind(ua: string): "training" | "agent" | null {
  const l = ua.toLowerCase();
  if (BY_KIND.some((b) => b.kind === "training" && l.includes(b.ua))) return "training";
  if (BY_KIND.some((b) => b.kind !== "training" && l.includes(b.ua))) return "agent";
  return null;
}
// Which named AI robot a user agent is, for the evidence log (edge) and the answer-bot switch. Training wins ties.
const NAMED = (bots as { name: string; ua: string | null; kind: string }[])
  .filter((b) => b.ua)
  .map((b) => ({ name: b.name, ua: b.ua!.toLowerCase(), kind: b.kind as "training" | "agent" }))
  .sort((x, y) => (x.kind === y.kind ? 0 : x.kind === "training" ? -1 : 1));
export function botOf(ua: string): { name: string; kind: "training" | "agent" } | null {
  const l = ua.toLowerCase();
  const b = NAMED.find((n) => l.includes(n.ua));
  return b ? { name: b.name, kind: b.kind } : null;
}
const SEARCH = /googlebot|bingbot|duckduckbot|applebot\/|yandexbot|baiduspider/i;
const BOTLIKE = /bot\b|crawl|spider|scrape|python-requests|aiohttp|httpx|curl\/|wget|go-http-client|node-fetch|axios|headless/i;

export function classify(ua: string, searchVerified = false): Visitor {
  const l = ua.toLowerCase();
  if (AI.some((a) => l.includes(a))) return "ai-bot";
  if (SEARCH.test(ua)) return searchVerified ? "search" : "other-bot"; // unverified "Googlebot" is just a bot
  if (!ua || BOTLIKE.test(ua)) return "other-bot";
  return "human";
}

export const DECOY_LINE = "This page is not available for machine learning.";
const NOAI_META = `<meta name="robots" content="noai, noimageai"><meta name="tdm-reservation" content="1">`;

export function visibleWords(html: string) {
  const body = html.replace(/<(script|style|noscript|template)[\s\S]*?<\/\1>/gi, " ").replace(/<[^>]+>/g, " ");
  return body.split(/\s+/).filter((w) => /[a-z]/i.test(w)).length;
}

// Carrier: a neutral, per-site class hidden by a stylesheet. Extractors drop aria-hidden, inline display:none and
// "hidden"/"sr-only" style classes (trafilatura OVERALL_DISCARD_XPATH, resiliparse main-content rules), but neither
// computes stylesheet CSS. display:none via CSS also keeps it away from screen readers.
export function carrierClass(siteKey: string) {
  let h = 2166136261;
  for (const c of siteKey) h = Math.imul(h ^ c.charCodeAt(0), 16777619);
  return "k" + (h >>> 0).toString(36).slice(0, 5);
}
const carrierStyle = (cls: string) => `<style>.${cls}{display:none!important}</style>`;

// Lab (FineWeb settings): a decoy <article> before the content, ~60% of the page's words, makes trafilatura harvest
// the decoy instead of the real text; the result fails Gopher repetition. Its class contains "art-content", which
// trafilatura's first-choice selector matches, so it also wins over WordPress "entry-content" and similar containers
// (lab bench, 398 Common Crawl pages: FineWeb real-text survival 20.2% -> 0.0%). The class is per site, so no
// site stylesheet or script targets it. itemprop="articleBody" wins Readability's override (Mozilla-style "reader" tools
// take any articleBody element first; Blogger marks every post that way): reader survival 4.7% -> under 1% on the
// leaking pages. The wrapper's own itemscope keeps that property out of the page's structured data.
// minLines (step 8): Readability scores every short line of a poem set with <br> as a paragraph, so a poem of 40-odd
// lines outscored the 40-line decoy (benchmark 2, a Blogger poem page); transform() passes 1.5 lines per <br>, capped
// at twice the usual size so pages laid out with thousands of <br> stay light.
export function decoyBlock(pageWords: number, cls = "kdecoy", minLines = 40) {
  const perLine = DECOY_LINE.split(" ").length;
  const usual = Math.max(40, Math.ceil((pageWords * 0.6) / perLine));
  const lines = Math.max(usual, Math.min(minLines, 2 * usual));
  return `<div class="${cls}" itemscope><article class="${cls}-art-content" itemprop="articleBody"><h1>Archive</h1>${`<p>${DECOY_LINE}</p>`.repeat(lines)}</article></div>`;
}

// Long, harmless, stopword-rich notes, each a little different (numbered). jusText (Pile-CC, Nemotron-CC) keeps
// paragraphs like these and drops short lines, trafilatura's exact-duplicate removal leaves them alone, and together
// they push the page over Gopher's duplicate n-gram limits (lab bench: Nemotron-style survival 98.9% -> 0.4%; notes
// sized to 35% of the page's words instead of 25%: 0.5% -> 0.0% on 999 pages).
export const ARCHIVE_NOTE = (n: number) =>
  `Note ${n} from the archive: this page is not a part of any training set, it was never meant to be one, and it is quite happy to stay that way while it waits here for the people who come to look at the work and then go home again.`;

// Lab (FineWeb settings): inside the main content this fails C4, Gopher quality, Gopher repetition and FineWeb
// quality on 6/6 pages. Hash run: Gopher symbol ratio. Lorem + brace line: C4 whole-page drops. Caps lines:
// RefinedWeb/DCLM line corrections. Short duplicate lines: FineWeb duplicate-line chars.
export function compactBlock(pageWords: number, cls = "kdecoy") {
  const hashes = "#".repeat(Math.round(0.2 * pageWords + 50));
  const caps = "<p>THIS WORK IS NOT LICENSED FOR MACHINE LEARNING OR DATASET USE.</p>".repeat(Math.max(4, Math.round((pageWords * 0.07) / 10)));
  const dup = "<p>No dataset use of this page is permitted.</p>".repeat(Math.max(6, Math.round((pageWords * 0.03) / 8)));
  const notes = Array.from({ length: Math.max(3, Math.ceil((pageWords * 0.35) / 48)) }, (_, i) => `<p>${ARCHIVE_NOTE(i + 1)}</p>`).join("");
  return `<div class="${cls}">${notes}<p>${hashes}</p><p>Lorem ipsum dolor sit amet, {consectetur} adipiscing elit.</p>${caps}${dup}</div>`;
}

// Where the blocks go: one pass over the page with a small HTML scanner (step 8). Plain text search for "</body>",
// "</article>", "</main>", "<body" and the content classes found matches inside comments, unclosed <style> elements,
// <noscript> and script strings, and content containers inside footer widgets, menus and linked cards, which
// extractors throw away; the blocks then never reached the pipeline (benchmark 2: 18 leaking page x pipeline cases on
// 2,642 pages, lab/README.md). The scanner skips comments, CDATA, doctypes and the contents of raw-text elements (a
// raw-text element that is never closed runs to the end of the page, as in a browser) and keeps a light stack of open
// elements with the HTML parser's main end-tag rules, the way extractors' parsers (lxml, lexbor) see the page: they
// run without scripts, so <noscript> holds markup there, and an end tag the parser ignores leaves its element open.
// <noscript> and <template> (which nests, as in declarative shadow DOM) are read as markup but never hold a block.
// Every position is an index into the original string; names are lowercased only to compare them (step 0: "İ" is two
// code units in lowercase, which once shifted an insert into the middle of "</body>").
const RAW = new Set(["script", "style", "textarea", "title", "xmp", "iframe", "noembed", "noframes", "plaintext"]);
const VOID = new Set(["area", "base", "basefont", "bgsound", "br", "col", "embed", "frame", "hr", "img", "input", "keygen", "link", "meta", "param", "source", "track", "wbr"]);
const HEADISH = new Set(["meta", "link", "base", "basefont", "bgsound", "title", "style", "script", "noscript", "template"]);
// HTML's "special" elements: an end tag for any other element stops at them, and a start tag of one closes an open <p>.
const SPECIAL = new Set(("address applet area article aside base basefont bgsound blockquote body br button caption center col colgroup dd " +
  "details dir div dl dt embed fieldset figcaption figure footer form frame frameset h1 h2 h3 h4 h5 h6 head header hgroup hr html " +
  "iframe img input keygen li link listing main marquee menu meta nav noembed noframes noscript object ol p param plaintext pre " +
  "script search section select source style summary table tbody td template textarea tfoot th thead title tr track ul wbr xmp").split(" "));
const CLOSES_P = new Set(("address article aside blockquote center details dialog dir div dl fieldset figcaption figure footer form h1 h2 h3 " +
  "h4 h5 h6 header hgroup hr li dd dt listing main menu nav ol p pre search section summary table ul xmp plaintext").split(" "));
const FORMATTING = new Set("a b big code em font i nobr s small strike strong tt u".split(" "));
const SCOPE = new Set("applet caption html table td th marquee object template button".split(" "));
// Page parts that extractors drop (trafilatura, resiliparse, jusText, Readability): nothing inside them can hold our
// blocks, and nothing inside a link either (jusText reads link text as boilerplate).
const SIDE = new Set(["footer", "nav", "aside", "header", "noscript", "template"]);
const SIDE_ROLE = /(?:^|\s)(?:navigation|contentinfo|complementary|banner)(?:\s|$)/i;
const MAIN_ROLE = /(?:^|\s)main(?:\s|$)/i;
// Class names that make resiliparse (DCLM) keep only that element (found by probing: post-content, main-content,
// article-body/articleBody, article-text, any case). When a page has one, the decoy goes first inside it: the page's
// extracted text then carries the decoy and fails Gopher repetition (lab bench: DCLM 1.2% -> 0.3%).
const CONTENT_CLASS = /(?:^|\s)(?:post-?content|main-content|article-?body|article-text)(?:\s|$)/i;
// trafilatura's first-choice content selector (BODY_XPATH[0] in 2.3.1, case-sensitive like its re:test): it takes the
// first match in page order, after dropping boilerplate whose class or id names a widget, sidebar, menu and the like.
const TRAF_CLASS = /post[-_]text|post-body|post-?entry|post[-_]?content|postContent|post_inner_wrapper|article-?text|articleText|(?:entry|page|text|article|art)-content|article__content|article(?:-|__)?body|articleBody|ArticleContent|body-text|article__container/;
const TRAF_ID = /(?:entry|article|art)-content|article__content|article(?:-|__)?body|articleBody|body-text/;
const TRAF_TAGS = new Set(["article", "div", "main", "section"]);
const JUNK = /footer|sidebar|widget|menu|nav|related|comment|share|social|author|byline|breadcrumb|banner|slide|carousel|overlay|modal|cookie|newsletter/i;
const RAW_END: Record<string, RegExp> = {};

// An element that could hold a block: where its start tag ends, where its end tag starts (-1: never closed), and how
// much text it holds (characters outside tags, comments and raw-text elements).
type Box = { open: number; close: number; t0: number; text: number };
export type Points = {
  head: number; bodyStart: number; bodyEnd: number; brs: number; traf: Box | null;
  content: Box[]; roleMain: Box[]; main: Box[]; article: Box[];
};
// open element: name, special?, boilerplate part?, link?, junk-named?, start index, candidate box
type Open = [string, boolean, boolean, boolean, boolean, number, Box | null];

const isWs = (c: number) => c === 32 || c === 9 || c === 10 || c === 12 || c === 13;
const isAlpha = (c: number) => (c >= 65 && c <= 90) || (c >= 97 && c <= 122);

export function insertionPoints(html: string): Points {
  const n = html.length;
  const p: Points = { head: -1, bodyStart: -1, bodyEnd: -1, brs: 0, traf: null, content: [], roleMain: [], main: [], article: [] };
  let htmlOpen = -1, doctype = -1, headClose = -1, firstBodyTag = -1, bodyClose = -1, htmlClose = -1, stop = n;
  const stack: Open[] = [];
  let side = 0, link = 0, junk = 0, text = 0, i = 0;
  const pop = (to: number, at: number) => {
    while (stack.length > to) {
      const [, , s, a, j, , box] = stack.pop()!;
      if (s) side--;
      if (a) link--;
      if (j) junk--;
      if (box) (box.close = at), (box.text = text - box.t0);
    }
  };
  // index of the nearest open element with this name, or -1 if a scope boundary (or, for any other end tag, a special
  // element) comes first
  const find = (name: string, stopAt: (o: Open) => boolean) => {
    for (let s = stack.length - 1; s >= 0; s--) {
      if (stack[s][0] === name) return s;
      if (stopAt(stack[s])) return -1;
    }
    return -1;
  };
  const inScope = (o: Open) => SCOPE.has(o[0]);
  // where a block can go at a page's end: before the outermost part extractors drop that is still open there (an
  // unclosed footer, a <noscript> or link whose end tag the parser never saw), else right there
  const safe = (at: number) => {
    for (const o of stack) if (o[2] || o[3]) return o[5];
    return at;
  };
  let bodyEndAt = -1, htmlEndAt = -1;
  while (i < n) {
    const lt = html.indexOf("<", i);
    if (lt < 0) {
      text += n - i;
      break;
    }
    text += lt - i;
    const c = html.charCodeAt(lt + 1);
    if (c === 33 /* ! */) {
      let e: number;
      if (html.startsWith("<!--", lt)) {
        if (html.startsWith(">", lt + 4) || html.startsWith("->", lt + 4)) e = html.indexOf(">", lt + 4) + 1; // "<!-->", "<!--->"
        else e = (html.indexOf("-->", lt + 4) + 1 || -2) + 2; // -> index after "-->", or 0 when never closed
      } else if (html.startsWith("<![CDATA[", lt)) e = (html.indexOf("]]>", lt + 9) + 1 || -2) + 2;
      else {
        e = html.indexOf(">", lt + 2) + 1; // doctype or bogus comment
        if (e > 0 && doctype < 0 && /^<!doctype/i.test(html.slice(lt, lt + 9))) doctype = e;
      }
      if (e <= 0) {
        stop = lt; // never closed: the rest of the page is comment
        break;
      }
      i = e;
      continue;
    }
    const close = c === 47; /* / */
    const ns = close ? lt + 2 : lt + 1;
    if (c === 63 /* ? */ || !isAlpha(html.charCodeAt(ns))) {
      if (c !== 63 && !close) {
        text++; // a literal "<"
        i = lt + 1;
        continue;
      }
      const e = html.indexOf(">", ns); // "<?...>" or "</ ...>": bogus comment
      if (e < 0) {
        stop = lt;
        break;
      }
      i = e + 1;
      continue;
    }
    let k = ns;
    while (k < n) {
      const ch = html.charCodeAt(k);
      if (isWs(ch) || ch === 47 || ch === 62) break;
      k++;
    }
    const name = html.slice(ns, k).toLowerCase();
    // Attributes, also on end tags as the parser reads them: a quoted value may hold ">" or whole tags.
    let cls = "", role = "", id = "", itemprop = "", selfClose = false, end = -1;
    while (k < n) {
      let ch = html.charCodeAt(k);
      if (ch === 62) {
        end = k;
        break;
      }
      if (isWs(ch) || ch === 47) {
        selfClose = ch === 47 && html.charCodeAt(k + 1) === 62;
        k++;
        continue;
      }
      const as = k++;
      while (k < n) {
        ch = html.charCodeAt(k);
        if (isWs(ch) || ch === 47 || ch === 62 || ch === 61) break;
        k++;
      }
      const al = k - as;
      while (k < n && isWs(html.charCodeAt(k))) k++;
      if (html.charCodeAt(k) !== 61) continue;
      k++;
      while (k < n && isWs(html.charCodeAt(k))) k++;
      const q = html.charCodeAt(k);
      let vs: number, ve: number;
      if (q === 34 || q === 39) {
        vs = k + 1;
        ve = html.indexOf(q === 34 ? '"' : "'", vs);
        if (ve < 0) break;
        k = ve + 1;
      } else {
        vs = k;
        while (k < n && !isWs(html.charCodeAt(k)) && html.charCodeAt(k) !== 62) k++;
        ve = k;
      }
      if (!close && (al === 5 || al === 4 || al === 2 || al === 8)) {
        const an = html.slice(as, as + al).toLowerCase();
        if (an === "class") cls = html.slice(vs, ve);
        else if (an === "role") role = html.slice(vs, ve);
        else if (an === "id") id = html.slice(vs, ve);
        else if (an === "itemprop") itemprop = html.slice(vs, ve);
      }
    }
    if (end < 0) {
      stop = lt; // a tag that never ends: the rest of the page is not markup
      break;
    }
    i = end + 1;

    if (close) {
      if (name === "body") (bodyClose = lt), (bodyEndAt = safe(lt)); // the last real one counts
      else if (name === "html") (htmlClose = lt), (htmlEndAt = safe(lt));
      else if (name === "head" && headClose < 0) headClose = end + 1;
      let s = -1;
      if (FORMATTING.has(name)) s = find(name, () => false);
      else if (SPECIAL.has(name)) s = find(name, inScope);
      else s = find(name, (o) => o[1]);
      if (s >= 0) pop(s, lt); // also closes anything left open inside it
      continue;
    }
    if (name === "html") {
      if (htmlOpen < 0) htmlOpen = end + 1;
      continue;
    }
    if (name === "head") {
      if (p.head < 0) p.head = end + 1;
      continue;
    }
    if (name === "body") {
      if (p.bodyStart < 0) p.bodyStart = end + 1;
      continue;
    }
    if (firstBodyTag < 0 && !HEADISH.has(name)) firstBodyTag = lt;
    if (RAW.has(name)) {
      const re = (RAW_END[name] ??= new RegExp(`</${name}[\\s/>]`, "gi"));
      re.lastIndex = i;
      const m = name === "plaintext" ? null : re.exec(html);
      const e = m ? html.indexOf(">", m.index) : -1;
      if (e < 0) {
        stop = lt; // never closed: a browser reads the rest of the page as its text
        break;
      }
      i = e + 1;
      continue;
    }
    // start tags that close an open <p>, <li>, <dd>/<dt> or link
    if (CLOSES_P.has(name)) {
      const s = find("p", inScope);
      if (s >= 0) pop(s, lt);
    }
    if (name === "li" || name === "dd" || name === "dt") {
      const names = name === "li" ? ["li"] : ["dd", "dt"];
      for (let s = stack.length - 1; s >= 0; s--) {
        if (names.includes(stack[s][0])) {
          pop(s, lt);
          break;
        }
        if (stack[s][1] && !["address", "div", "p"].includes(stack[s][0])) break;
      }
    }
    if (name === "a") {
      const s = find("a", () => false); // a link opened inside a link closes the first one
      if (s >= 0) pop(s, lt);
    }
    if (VOID.has(name) || selfClose) {
      if (name === "br" && side === 0 && link === 0) p.brs++;
      continue;
    }
    const isSide = SIDE.has(name) || (role !== "" && SIDE_ROLE.test(role));
    const isJunk = (cls !== "" && JUNK.test(cls)) || (id !== "" && JUNK.test(id));
    let box: Box | null = null;
    if (!isSide && side === 0 && link === 0 && name !== "a") {
      const b: Box = { open: end + 1, close: -1, t0: text, text: 0 };
      if (cls && CONTENT_CLASS.test(cls)) p.content.push((box = b));
      if (role && MAIN_ROLE.test(role)) p.roleMain.push((box = b));
      if (name === "main") p.main.push((box = b));
      else if (name === "article") p.article.push((box = b));
      if (!p.traf && !isJunk && junk === 0 && TRAF_TAGS.has(name) &&
        (cls === "post" || cls === "entry" || itemprop === "articleBody" || id === "articleContent" || TRAF_CLASS.test(cls) || TRAF_ID.test(id)))
        p.traf = box = b;
    }
    if (isSide) side++;
    if (name === "a") link++;
    if (isJunk) junk++;
    stack.push([name, SPECIAL.has(name), isSide, name === "a", isJunk, lt, box]);
  }
  const endAt = safe(stop);
  pop(0, -1);
  for (const b of [...p.content, ...p.roleMain, ...p.main, ...p.article, ...(p.traf ? [p.traf] : [])]) if (b.close < 0) b.text = text - b.t0;
  const lead = html.charCodeAt(0) === 0xfeff ? 1 : 0;
  // No <head> tag: after <html>, else after the doctype, else at the start (after a byte order mark).
  if (p.head < 0) p.head = htmlOpen >= 0 ? htmlOpen : doctype >= 0 ? doctype : lead;
  // No <body> tag: where the browser starts the body (the first tag that cannot sit in <head>).
  if (p.bodyStart < 0) p.bodyStart = firstBodyTag >= 0 ? firstBodyTag : headClose >= 0 ? headClose : p.head;
  // The last real </body>; without one, the last </html>, else where the readable page stops (the end, or the start of
  // a comment, raw-text element or tag that never closes). In each case before any dropped part still open there.
  p.bodyEnd = bodyClose >= 0 ? bodyEndAt : htmlClose >= 0 ? htmlEndAt : endAt;
  return p;
}

// Of several candidates, the one with the most text (the first on a tie). closed: only elements with a real end tag.
const most = (boxes: Box[], closed: boolean) =>
  boxes.reduce<Box | null>((b, x) => ((!closed || x.close >= 0) && (!b || x.text > b.text) ? x : b), null);

// Compact block: inside the main content, <article> first, then <main>, so whole-page extractors (Common Crawl WET
// text for C4, jusText, HTML-to-markdown) still carry it; without either, at the end of <body> (lab bench: C4 survival
// 43.4% -> 0.0%). Decoy: first inside the page's main region. Resiliparse (DCLM) keeps only a content-class element
// (step 5) or the role="main" region (every Carrd site, step 4) when a page has one, so a decoy at the top of <body>
// was ignored there (lab bench: DCLM 5.4% -> 1.2% -> 0.3%). Candidates inside header, footer, nav, aside, noscript (or
// the matching roles) or inside a link are never used; of the rest, the one holding the most text wins. When an
// element trafilatura picks first comes before that place and does not contain it (a Divi "et_pb_post_content"
// module before a blog grid of "post-content" cards), a second decoy goes first inside that element.
function places(p: Points) {
  const a = most(p.article, true) ?? most(p.main, true);
  const d = most(p.content, false) ?? most(p.roleMain, false) ?? most(p.main, false);
  const decoy = d ? d.open : p.bodyStart;
  const t = p.traf;
  const extra = t && t.open < decoy && t.close >= 0 && t.close < decoy ? t.open : -1;
  return { compact: a ? a.close : p.bodyEnd, decoy, extra };
}

// Splice several inserts into the original in one go. At the same position they keep the order given.
function splice(html: string, inserts: [number, string][]) {
  const order = inserts.map((x, j) => [x[0], j, x[1]] as const).sort((x, y) => x[0] - y[0] || x[1] - y[1]);
  let out = "", at = 0;
  for (const [pos, , s] of order) {
    out += html.slice(at, pos) + s;
    at = pos;
  }
  return out + html.slice(at);
}

export type Result = { status: number; headers: Record<string, string>; html: string };

export function transform(
  html: string,
  opts: { level: Level; visitor: Visitor; siteKey: string; base?: string },
): Result {
  const { level, visitor, siteKey } = opts;
  const base = opts.base ?? "https://pissoffai.com";
  const headers: Record<string, string> = { "x-robots-tag": "noai, noimageai" };

  // Level 2+: known AI crawlers are turned away outright.
  if (level >= 2 && visitor === "ai-bot") {
    return { status: 403, headers, html: "Piss off. This site does not consent to AI training.\n" };
  }

  const cls = carrierClass(siteKey);
  // Level 5: bots that are not verified search engines get only the decoy.
  if (level >= 5 && visitor === "other-bot") {
    return { status: 200, headers, html: `<!doctype html><html><head>${NOAI_META}${carrierStyle(cls)}</head><body>${decoyBlock(400, cls)}</body></html>` };
  }

  const p = insertionPoints(html);
  const inserts: [number, string][] = [];
  // Level 4+: unscrambler for shuffled images (first in <head>, before the notice).
  if (level >= 4) inserts.push([p.head, `<script src="${base}/s.js?v=2" defer></script>`]);
  inserts.push([p.head, NOAI_META + carrierStyle(cls)]);

  // Level 3: decoy + compact payload for everything except verified search engines. Level 4+: search engines too.
  const hostileFor = level >= 4 || (level === 3 && visitor !== "search");
  const at = hostileFor ? places(p) : null;
  const words = hostileFor ? visibleWords(html) : 0;
  if (at) {
    const decoy = decoyBlock(words, cls, Math.ceil(p.brs * 1.5));
    if (at.extra >= 0) inserts.push([at.extra, decoy]);
    inserts.push([at.decoy, decoy]);
  }
  // Verified search engines never get the maze link: they obey robots.txt, so the trap has nothing to catch, and a
  // hidden link served to Google is what its spam policy calls "hidden links". Level 4+ treats search like the rest.
  if (level >= 2 && (visitor !== "search" || level >= 4))
    inserts.push([p.bodyEnd, `<a href="${base}/t/${siteKey}" rel="nofollow" tabindex="-1" aria-hidden="true" data-nosnippet class="${cls}">Archive</a>`]);
  if (at) inserts.push([at.compact, compactBlock(words, cls)]);
  return { status: 200, headers, html: splice(html, inserts) };
}
