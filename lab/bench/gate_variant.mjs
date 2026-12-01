// Bench visitor "level 3 + browser check (Gate), scraper that does not run page scripts".
// What that client receives is decided in edge/proxy.ts (gateStep): a page load without a valid Gate cookie gets
// gate.challengePage(token) with status 200, in "all" mode always, in "suspicious" mode when the request looks
// automated (datacenter network, no Accept-Language, a Chrome user agent without Sec-Fetch-Mode) or the user agent is
// classified "other-bot". The cookie is only set after the check page's script posts a solved puzzle, so a client
// that runs no page script gets the check page for every URL, never the site's HTML. Hardened: the cookie also needs the
// layout answer (rendered widths) and the browser's Origin; the no-JavaScript Continue path is a separate row (README). This script writes that page,
// built by the real edge functions, once per corpus page, next to the untouched page (L0) the bench compares with.
// Usage: node lab/bench/gate_variant.mjs <corpus-dir> <out-dir>
import { copyFileSync, existsSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { bindingOf, challengePage, issueToken, layoutFor } from "../../edge/gate.ts";

const [corpus, out] = process.argv.slice(2);
export const VARIANT = "L3-gate-noscript";
const UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/158.0.0.0 Safari/537.36";
const ids = readFileSync(join(corpus, "manifest.jsonl"), "utf8").split("\n").filter((l) => l.trim()).map((l) => JSON.parse(l).id);
for (const v of ["L0", VARIANT]) mkdirSync(join(out, v), { recursive: true });
// A lab-only secret and a documentation address (RFC 5737): the token only has to be well formed.
const binding = await bindingOf("203.0.113.7", UA);
let bytes = 0;
for (const id of ids) {
  const l0 = join(out, "L0", id + ".html");
  if (!existsSync(l0)) copyFileSync(join(corpus, "html", id + ".html"), l0);
  // Hardened Gate (2026-11-30): each check page carries its own layout challenge, made from the secret and the token.
  const token = await issueToken("lab-only-secret", binding, Date.now());
  const page = challengePage(token, await layoutFor("lab-only-secret", token), "/" + id);
  bytes = Buffer.byteLength(page);
  writeFileSync(join(out, VARIANT, id + ".html"), page);
}
console.log(`gate variant: ${ids.length} pages -> ${join(out, VARIANT)} (check page ${bytes} bytes)`);
