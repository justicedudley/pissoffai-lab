// Bench step 1: render every corpus page through the engine at each level, as each kind of visitor would
// receive it. Writes <out>/<variant>/<id>.html and <out>/weights.jsonl (bytes added, transform time).
// Usage: node lab/bench/variants.mjs <engine.ts> <corpus-dir> <out-dir>
import { mkdirSync, readFileSync, writeFileSync, existsSync } from "node:fs";
import { join, resolve } from "node:path";
import { pathToFileURL } from "node:url";

const [enginePath, corpus, out] = process.argv.slice(2);
const { transform } = await import(pathToFileURL(resolve(enginePath)).href);
// [variant, level, visitor]. "browser" = an AI pipeline whose user agent looks like a normal browser.
export const VARIANTS = [
  ["L0", 0, "human"],
  ["L1-browser", 1, "human"],
  ["L2-browser", 2, "human"],
  ["L3-browser", 3, "human"],
  ["L3-search", 3, "search"],
  ["L4-search", 4, "search"],
  ["L5-bot", 5, "other-bot"],
];
const ids = [];
for (const m of ["manifest.jsonl"]) {
  const p = join(corpus, m);
  if (existsSync(p)) for (const l of readFileSync(p, "utf8").split("\n")) if (l.trim()) ids.push(JSON.parse(l));
}
for (const [v] of VARIANTS) mkdirSync(join(out, v), { recursive: true });
const weights = [];
for (const rec of ids) {
  const html = readFileSync(join(corpus, "html", rec.id + ".html"), "utf8");
  const siteKey = rec.id.split("-").pop();
  const row = { id: rec.id, platform: rec.platform, bytes: Buffer.byteLength(html) };
  for (const [v, level, visitor] of VARIANTS) {
    let h = html;
    if (level > 0) {
      const t0 = process.hrtime.bigint();
      const r = transform(html, { level, visitor, siteKey });
      row[`${v}_ms`] = Number(process.hrtime.bigint() - t0) / 1e6;
      h = r.html;
    }
    row[`${v}_added`] = Buffer.byteLength(h) - row.bytes;
    writeFileSync(join(out, v, rec.id + ".html"), h);
  }
  weights.push(JSON.stringify(row));
}
writeFileSync(join(out, "weights.jsonl"), weights.join("\n") + "\n");
console.log(`variants: ${ids.length} pages x ${VARIANTS.length} -> ${out}`);
