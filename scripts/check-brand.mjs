// check-brand.mjs — every traced figure still looks like the art it was traced from.
//
// Renders each public/brand/<name>.svg of assets/brand/crops.json over the page cream, does the same
// with its crop of the supplied sheet, and compares them pixel by pixel. Fails on a figure that
// differs, wings that lost their near-hexagon corners, a missing or oversized file, an embedded
// bitmap, and an SVG that no source file names.
//
//   node scripts/check-brand.mjs              check every figure
//   node scripts/check-brand.mjs --self-test  prove the check can fail
import { readFileSync, readdirSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import sharp from 'sharp';

const root = fileURLToPath(new URL('../', import.meta.url));
const crops = JSON.parse(readFileSync(`${root}assets/brand/crops.json`, 'utf8'));
const GROUND = '#FFF9F0'; // the sticker edge has the same colour, so it does not count as a difference
const MAX_BYTES = 90 * 1024;
const FAR = 60; // a pixel further than this from the original, on any channel, is wrong
const MAX_WRONG = 0.02; // share of wrong pixels; a good trace of the soft sheets stays under 1.5 %
const MAX_WING = 0.03; // the same, over each wing of the large Charly; a rounded wing is over 20 %
const WIDTH = 240;

const pixels = (img) => img.flatten({ background: GROUND }).resize({ width: WIDTH, height: WIDTH, fit: 'fill' }).blur(1).removeAlpha().raw().toBuffer();

/** The share of pixels where the drawing differs from its crop, over the whole box or one part of it. */
async function wrong({ sheet, box }, svg, part = box) {
  const area = (from) => ({ left: part[0] - from[0], top: part[1] - from[1], width: part[2] - part[0], height: part[3] - part[1] });
  const drawn = await sharp(Buffer.from(svg.replaceAll('currentColor', '#1C191A')))
    .resize({ width: box[2] - box[0], height: box[3] - box[1], fit: 'fill' }).png().toBuffer();
  const cut = await Promise.all([
    sharp(`${root}assets/brand/${sheet}`).extract(area([0, 0])).png().toBuffer(),
    sharp(drawn).extract(area(box)).png().toBuffer(),
  ]);
  const [a, b] = await Promise.all(cut.map((img) => pixels(sharp(img))));
  let far = 0;
  for (let i = 0; i < a.length; i += 3) far += Math.max(Math.abs(a[i] - b[i]), Math.abs(a[i + 1] - b[i + 1]), Math.abs(a[i + 2] - b[i + 2])) > FAR;
  return far / (a.length / 3);
}

async function problems(name, svg) {
  const found = [];
  const share = await wrong(crops[name], svg);
  if (share > MAX_WRONG) found.push(`${(share * 100).toFixed(1)} % of its pixels differ from the original`);
  for (const wing of crops[name].wings ?? []) {
    const lost = await wrong(crops[name], svg, wing);
    if (lost > MAX_WING) found.push(`${(lost * 100).toFixed(1)} % of a wing differs: its corners are part of the brand`);
  }
  if (svg.length > MAX_BYTES) found.push(`${svg.length} bytes, more than ${MAX_BYTES}`);
  if (/<image|data:/.test(svg)) found.push('embeds a bitmap');
  return { share, found };
}

const read = (name) => readFileSync(`${root}public/brand/${name}.svg`, 'utf8');

if (process.argv.includes('--self-test')) {
  const good = read('welcome');
  const cases = {
    'the drawing itself': [good, 0],
    'a drawing with its honey painted black': [good.replaceAll(/fill="#FDB515"/gi, 'fill="#000"'), 1],
    'another figure': [read('search'), 1],
    'an embedded bitmap': [good.replace('</svg>', '<image href="x.png"/></svg>'), 1],
    'a file that is too large': [good + ' '.repeat(MAX_BYTES), 1],
    'the large Charly': [read('hero'), 0, 'hero'],
    'the large Charly with one round wing': [read('hero').replace('</svg>', '<ellipse cx="150" cy="650" rx="135" ry="145" fill="#F9EBD7" stroke="#2A2627" stroke-width="14"/></svg>'), 2, 'hero'],
  };
  let bad = 0;
  for (const [what, [svg, expected, name = 'welcome']] of Object.entries(cases)) {
    const { found } = await problems(name, svg);
    const ok = found.length === expected;
    bad += !ok;
    console.log(`${ok ? 'ok  ' : 'FAIL'} ${what}: ${found.join('; ') || 'accepted'}`);
  }
  process.exit(bad ? 1 : 0);
}

const sources = readdirSync(`${root}src`, { recursive: true, withFileTypes: true })
  .filter((f) => f.isFile() && /\.(astro|mjs|mdx?|css)$/.test(f.name))
  .map((f) => readFileSync(`${f.parentPath}/${f.name}`, 'utf8')).join('\n') + readFileSync(`${root}scripts/build-brand.mjs`, 'utf8');
let failed = 0;
for (const name of Object.keys(crops)) {
  const { share, found } = await problems(name, read(name));
  if (!new RegExp(`(?:pose=["']|art: '|\\['|brand/)${name}(?:\\.svg|['"])`).test(sources)) found.push('no page or component uses it');
  failed += found.length > 0;
  console.log(`${found.length ? 'FAIL' : 'ok  '} ${name.padEnd(16)} ${(share * 100).toFixed(2)} % ${found.join('; ')}`);
}
const extra = readdirSync(`${root}public/brand`).filter((f) => f.endsWith('.svg') && !(f.slice(0, -4) in crops));
if (extra.length) { failed++; console.log(`FAIL not in crops.json: ${extra.join(', ')}`); }
process.exit(failed ? 1 : 0);
