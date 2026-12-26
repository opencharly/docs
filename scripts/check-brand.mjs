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
const LOST = 90; // a detail that differs by less is a softer shade, not a loss
const PATCH = 11; // the side of the square, in pixels of the sheet, that is looked at on its own
const MAX_PATCH = 0.06; // share of wrong pixels in the worst square; a lost nose or a streak is over it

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

/**
 * The worst square of the drawing. An average over the whole figure hides a lost nose. What crops.json
 * says is drawn anew (eyes, eyebrow, nose) or is a flaw of the sheet is meant to differ and is left out.
 */
async function worst({ sheet, box, eyes = [], brow, nose, flaw }, svg) {
  const [w, h] = [box[2] - box[0], box[3] - box[1]];
  const k = Math.max(1, Math.round(w / 200)); // the large Charly is looked at in the size of the others
  const [W, H] = [Math.round(w / k), Math.round(h / k)];
  const raw = (img) => img.flatten({ background: GROUND }).resize(W, H, { fit: 'fill' }).blur(0.6).removeAlpha().raw().toBuffer();
  const [a, b] = await Promise.all([
    raw(sharp(await sharp(`${root}assets/brand/${sheet}`).extract({ left: box[0], top: box[1], width: w, height: h }).png().toBuffer())),
    raw(sharp(await sharp(Buffer.from(svg.replaceAll('currentColor', '#1C191A')), { density: 144 }).resize(w * 2, h * 2, { fit: 'fill' }).png().toBuffer())),
  ]);
  const anew = eyes.map(([x1, y1, x2, y2, low]) => [x1 - 4, Math.min(y1, y2) - 6, x2 + 5, low + 3]);
  if (flaw) anew.push(flaw);
  for (const line of [brow?.slice(0, 6), nose]) {
    if (!line) continue;
    const [xs, ys] = [0, 1].map((odd) => line.filter((_, i) => i % 2 === odd));
    anew.push([Math.min(...xs) - 3, Math.min(...ys) - 3, Math.max(...xs) + 3, Math.max(...ys) + 3]);
  }
  // A pixel is wrong if its colour is nowhere within 2 pixels of its place in the other picture: a
  // soft edge that lies a little aside is no fault, a lost line and a stray rim are.
  const missing = (from, to, x, y) => {
    const i = (y * W + x) * 3;
    for (let v = Math.max(0, y - 2); v <= Math.min(H - 1, y + 2); v++) for (let u = Math.max(0, x - 2); u <= Math.min(W - 1, x + 2); u++) {
      const j = (v * W + u) * 3;
      if (Math.max(Math.abs(from[i] - to[j]), Math.abs(from[i + 1] - to[j + 1]), Math.abs(from[i + 2] - to[j + 2])) <= LOST) return false;
    }
    return true;
  };
  const far = new Uint8Array(W * H);
  for (let i = 0; i < far.length; i++) {
    const [x, y] = [i % W, Math.floor(i / W)];
    if (anew.some(([l, t, r, u]) => x > l && x < r && y > t && y < u)) continue;
    far[i] = missing(a, b, x, y) || missing(b, a, x, y);
  }
  let top = { share: 0 };
  for (let y = 0; y + PATCH <= H; y += 3) for (let x = 0; x + PATCH <= W; x += 3) {
    let n = 0;
    for (let v = y; v < y + PATCH; v++) for (let u = x; u < x + PATCH; u++) n += far[v * W + u];
    if (n / PATCH ** 2 > top.share) top = { share: n / PATCH ** 2, x, y };
  }
  return { ...top, all: far.reduce((n, v) => n + v, 0) / far.length };
}

async function problems(name, svg) {
  const found = [];
  const spot = await worst(crops[name], svg);
  const share = spot.all;
  if (share > MAX_WRONG) found.push(`${(share * 100).toFixed(1)} % of its pixels differ from the original`);
  for (const wing of crops[name].wings ?? []) {
    const lost = await wrong(crops[name], svg, wing);
    if (lost > MAX_WING) found.push(`${(lost * 100).toFixed(1)} % of a wing differs: its corners are part of the brand`);
  }
  if (spot.share > MAX_PATCH) found.push(`${(spot.share * 100).toFixed(0)} % of the square at ${spot.x},${spot.y} differs from the original`);
  if (svg.length > MAX_BYTES) found.push(`${svg.length} bytes, more than ${MAX_BYTES}`);
  if (/<image|data:/.test(svg)) found.push('embeds a bitmap');
  return { share, spot, found };
}

const read = (name) => readFileSync(`${root}public/brand/${name}.svg`, 'utf8');

if (process.argv.includes('--self-test')) {
  const good = read('welcome');
  const cases = {
    'the drawing itself': [good, 0],
    'a drawing with its honey painted black': [good.replaceAll(/fill="#FDB515"/gi, 'fill="#000"'), 1],
    'a drawing that lost half of its smile': [good.replace('</svg>', '<circle cx="430" cy="386" r="30" fill="#FDB515"/></svg>'), 1],
    'another figure': [read('search'), 1],
    'a drawing with a stray green rim': [good.replace('</svg>', '<path d="M360 432h60" stroke="#64AE12" stroke-width="10"/></svg>'), 1],
    'an embedded bitmap': [good.replace('</svg>', '<image href="x.png"/></svg>'), 1],
    'a file that is too large': [good + ' '.repeat(MAX_BYTES), 1],
    'the large Charly': [read('hero'), 0, 'hero'],
    'the large Charly with one round wing': [read('hero').replace('</svg>', '<ellipse cx="150" cy="650" rx="135" ry="145" fill="#F9EBD7" stroke="#2A2627" stroke-width="14"/></svg>'), 2, 'hero'],
  };
  let bad = 0;
  for (const [what, [svg, expected, name = 'welcome']] of Object.entries(cases)) {
    const { found } = await problems(name, svg);
    const ok = expected ? found.length >= expected : !found.length;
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
  const { share, spot, found } = await problems(name, read(name));
  if (!new RegExp(`(?:pose=["']|art: '|\\['|brand/)${name}(?:\\.svg|['"])`).test(sources)) found.push('no page or component uses it');
  failed += found.length > 0;
  console.log(`${found.length ? 'FAIL' : 'ok  '} ${name.padEnd(16)} ${(share * 100).toFixed(2)} % worst square ${(spot.share * 100).toFixed(0)} % ${spot.share ? `at ${spot.x},${spot.y}` : ''} ${found.join('; ')}`);
}
const extra = readdirSync(`${root}public/brand`).filter((f) => f.endsWith('.svg') && !(f.slice(0, -4) in crops));
if (extra.length) { failed++; console.log(`FAIL not in crops.json: ${extra.join(', ')}`); }
process.exit(failed ? 1 : 0);
