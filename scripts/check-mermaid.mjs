// check-mermaid.mjs — every ```mermaid fence in the content is rendered as a diagram, and the size
// limit raised for mermaid's engine hides no other large chunk.
//
// astro-mermaid turns a mermaid fence into a `<pre class="mermaid">` the browser draws. A fence
// the integration did not take is highlighted as an ordinary code block (`data-language="mermaid"`),
// so a page would show diagram source instead of the diagram. This gate fails on any such block in
// the built site (`dist/`), and on a site where the integration emitted no diagram at all while the
// content still holds a fence.
import { readdirSync, readFileSync, statSync } from 'node:fs';
import { join } from 'node:path';

const dist = new URL('../dist/', import.meta.url).pathname;
const content = new URL('../src/content/docs/', import.meta.url).pathname;

/** @param {string} dir @param {(f: string) => boolean} keep @returns {string[]} */
function walk(dir, keep) {
  return readdirSync(dir).flatMap((name) => {
    const path = join(dir, name);
    return statSync(path).isDirectory() ? walk(path, keep) : keep(path) ? [path] : [];
  });
}

const leftover = walk(dist, (f) => f.endsWith('.html')).filter((f) => readFileSync(f, 'utf8').includes('data-language="mermaid"'));
const fences = walk(content, (f) => /\.mdx?$/.test(f)).filter((f) => /^```mermaid\b/m.test(readFileSync(f, 'utf8')));
const rendered = walk(dist, (f) => f.endsWith('.html')).filter((f) => readFileSync(f, 'utf8').includes('<pre class="mermaid"'));

// The build's own chunk-size warning is raised to MERMAID_ENGINE_CHUNK_KB (astro.config.mjs) for
// mermaid's lazily loaded engine. A raised limit would also hide a large chunk of the site itself,
// so this gate keeps the rule for everything else: a chunk over the default warning size must be
// part of mermaid's engine (its text names mermaid or elk), and none may pass the raised limit.
const DEFAULT_WARNING_KB = 500;
const MERMAID_ENGINE_CHUNK_KB = 1600;
const oversized = walk(dist, (f) => f.endsWith('.js'))
  .map((f) => ({ f, kb: statSync(f).size / 1000 }))
  .filter(({ f, kb }) => kb > DEFAULT_WARNING_KB && (kb > MERMAID_ENGINE_CHUNK_KB || !/mermaid|elk/.test(readFileSync(f, 'utf8'))));

if (oversized.length > 0) {
  console.error(`check-mermaid: chunk(s) over ${DEFAULT_WARNING_KB} kB that are not mermaid's engine, or over ${MERMAID_ENGINE_CHUNK_KB} kB:\n  ${oversized.map(({ f, kb }) => `${f} (${Math.round(kb)} kB)`).join('\n  ')}`);
  process.exit(1);
}
if (leftover.length > 0) {
  console.error(`check-mermaid: ${leftover.length} page(s) show a mermaid fence as a code block:\n  ${leftover.join('\n  ')}`);
  process.exit(1);
}
if (fences.length > 0 && rendered.length === 0) {
  console.error(`check-mermaid: ${fences.length} source page(s) hold a mermaid fence, but the build emitted no diagram`);
  process.exit(1);
}
console.log(`check-mermaid: ${rendered.length} page(s) carry a diagram, ${fences.length} source page(s) hold a fence, no fence left as code`);
