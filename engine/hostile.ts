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
export function decoyBlock(pageWords: number, cls = "kdecoy") {
  const perLine = DECOY_LINE.split(" ").length;
  const lines = Math.max(40, Math.ceil((pageWords * 0.6) / perLine));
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

// Index of the first (or last) closing tag, case-insensitive. Never search a lowercased copy: toLowerCase() can
// change the string's length ("İ" becomes two code units), which shifted inserts into the middle of "</body>" and
// made hidden text visible (lab/bench/render_check.py, Wikipedia "Ceramic art": "İznik").
function closeIndex(html: string, tag: string, last: boolean) {
  const re = new RegExp(`</${tag}\\s*>`, "gi");
  let i = -1;
  for (let m = re.exec(html); m; m = re.exec(html)) {
    i = m.index;
    if (!last) break;
  }
  return i;
}

// Main content guess: inside <article> or <main> if present, else at the end of <body> so whole-page extractors
// (Common Crawl WET text for C4, jusText, HTML-to-markdown) still carry it (lab bench: C4 survival 43.4% -> 0.0%).
function intoMain(html: string, block: string) {
  for (const tag of ["article", "main"]) {
    const i = closeIndex(html, tag, false);
    if (i >= 0) return html.slice(0, i) + block + html.slice(i);
  }
  return beforeClose(html, "body", block);
}

// Class names that make resiliparse (DCLM) keep only that element (found by probing: post-content, main-content,
// article-body/articleBody, article-text, any case). When a page has one, the decoy goes first inside it: the page's
// extracted text then carries the decoy and fails Gopher repetition (lab bench: DCLM 1.2% -> 0.3%).
const CONTENT_CLASS =
  /<[a-z][a-z0-9]*\b[^>]*\bclass\s*=\s*["'](?:[^"']*\s)?(?:post-?content|main-content|article-?body|article-text)(?:\s[^"']*)?["'][^>]*>/i;

// Decoy position: first inside the page's main region. Resiliparse (DCLM) keeps only the role="main" region when a
// page has one (every Carrd site), so a decoy at the top of <body> was ignored there (lab bench: DCLM 5.4% -> 1.2%).
// Searched only after the <body> tag, so markup quoted inside head scripts cannot match.
function intoMainStart(html: string, block: string) {
  const body = /<body\b[^>]*>/i.exec(html);
  const from = body ? body.index + body[0].length : 0;
  const rest = html.slice(from);
  const m =
    CONTENT_CLASS.exec(rest) ?? /<[a-z][a-z0-9]*\b[^>]*\brole\s*=\s*["']?main\b[^>]*>/i.exec(rest) ?? /<main\b[^>]*>/i.exec(rest);
  if (!m) return afterOpen(html, "body", block);
  const at = from + m.index + m[0].length;
  return html.slice(0, at) + block + html.slice(at);
}

const afterOpen = (html: string, tag: string, insert: string) => {
  const m = new RegExp(`<${tag}\\b[^>]*>`, "i").exec(html);
  return m ? html.slice(0, m.index + m[0].length) + insert + html.slice(m.index + m[0].length) : insert + html;
};
const beforeClose = (html: string, tag: string, insert: string) => {
  const i = closeIndex(html, tag, true);
  return i < 0 ? html + insert : html.slice(0, i) + insert + html.slice(i);
};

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
  let out = afterOpen(html, "head", NOAI_META + carrierStyle(cls));
  // Verified search engines never get the maze link: they obey robots.txt, so the trap has nothing to catch, and a
  // hidden link served to Google is what its spam policy calls "hidden links". Level 4+ treats search like the rest.
  if (level >= 2 && (visitor !== "search" || level >= 4)) out = beforeClose(out, "body", `<a href="${base}/t/${siteKey}" rel="nofollow" tabindex="-1" aria-hidden="true" data-nosnippet class="${cls}">Archive</a>`);

  // Level 3: decoy + compact payload for everything except verified search engines. Level 4+: search engines too.
  const hostileFor = level >= 4 || (level === 3 && visitor !== "search");
  if (hostileFor) {
    const words = visibleWords(html);
    out = intoMain(out, compactBlock(words, cls));
    out = intoMainStart(out, decoyBlock(words, cls));
  }

  // Level 4+: unscrambler for shuffled images.
  if (level >= 4) out = afterOpen(out, "head", `<script src="${base}/s.js?v=2" defer></script>`);

  // Level 5: bots that are not verified search engines get only the decoy.
  if (level >= 5 && visitor === "other-bot") {
    out = `<!doctype html><html><head>${NOAI_META}${carrierStyle(cls)}</head><body>${decoyBlock(400, cls)}</body></html>`;
  }
  return { status: 200, headers, html: out };
}
