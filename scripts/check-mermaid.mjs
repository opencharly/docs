// check-mermaid.mjs — every ```mermaid fence in the content is rendered as a diagram.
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

if (leftover.length > 0) {
  console.error(`check-mermaid: ${leftover.length} page(s) show a mermaid fence as a code block:\n  ${leftover.join('\n  ')}`);
  process.exit(1);
}
if (fences.length > 0 && rendered.length === 0) {
  console.error(`check-mermaid: ${fences.length} source page(s) hold a mermaid fence, but the build emitted no diagram`);
  process.exit(1);
}
console.log(`check-mermaid: ${rendered.length} page(s) carry a diagram, ${fences.length} source page(s) hold a fence, no fence left as code`);
