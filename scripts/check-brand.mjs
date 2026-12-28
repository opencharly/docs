// check-brand.mjs — every traced figure still looks like the art it was traced from.
//
// Renders each public/brand/<name>.svg of assets/brand/crops.json over the page cream, does the same
// with its crop of the supplied sheet, and compares them pixel by pixel. Fails on a figure that
// differs, wings that lost their near-hexagon corners, a lost face or second wing, a missing or
// oversized file, an embedded bitmap, and an SVG that crops.json does not name.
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
const MAX_WING = 0.03; // share of wrong pixels over each wing of the large Charly; a rounded wing is over 20 %
const WIDTH = 240;
const LOST = 90; // a detail that differs by less is a softer shade, not a loss
const PATCH = 11; // the side of the square, in pixels of the sheet, that is looked at on its own
const MAX_PATCH = 0.06; // share of wrong pixels in the worst square; a lost nose or a streak is over it

const pixels = (img) => img.flatten({ background: GROUND }).resize({ width: WIDTH, height: WIDTH, fit: 'fill' }).blur(1).removeAlpha().raw().toBuffer();

/** The share of pixels where the drawing differs from its crop, over one part of the box. */
async function wrong({ sheet, box }, svg, part) {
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

/** Paint over what reaches into the crop from the figures beside this one: it is not part of the drawing. */
function without_neighbours(a, there, W, H) {
  const seen = new Uint8Array(W * H), todo = [];
  const visit = (x, y) => { const i = y * W + x; if (x >= 0 && y >= 0 && x < W && y < H && !seen[i] && there[i] > 100) { seen[i] = 1; todo.push(i); } };
  for (let x = 0; x < W; x++) { visit(x, 0); visit(x, H - 1); }
  for (let y = 0; y < H; y++) { visit(0, y); visit(W - 1, y); }
  for (const i of todo) { const [x, y] = [i % W, Math.floor(i / W)]; visit(x - 1, y); visit(x + 1, y); visit(x, y - 1); visit(x, y + 1); }
  const ground = Buffer.from(GROUND.slice(1), 'hex');
  for (const i of todo) for (let v = -3; v <= 3; v++) for (let u = -3; u <= 3; u++) {
    const [x, y] = [i % W + u, Math.floor(i / W) + v];
    if (x >= 0 && y >= 0 && x < W && y < H) ground.copy(a, (y * W + x) * 3);
  }
}

/**
 * The worst square of the drawing. An average over the whole figure hides a lost nose. What crops.json
 * says is drawn anew (the shared face, the second wing, some props) is meant to differ and is left out.
 */
async function worst({ sheet, box, face, wing, behind = [], alone, flaw, plain = [], strokes = [] }, svg) {
  const [w, h] = [box[2] - box[0], box[3] - box[1]];
  const k = Math.max(1, Math.round(w / 200)); // the large Charly is looked at in the size of the others
  const [W, H] = [Math.round(w / k), Math.round(h / k)];
  const raw = (img) => img.flatten({ background: GROUND }).resize(W, H, { fit: 'fill' }).blur(0.6).removeAlpha().raw().toBuffer();
  const cut = await sharp(`${root}assets/brand/${sheet}`).ensureAlpha().extract({ left: box[0], top: box[1], width: w, height: h }).png().toBuffer();
  const [a, b, there] = await Promise.all([
    raw(sharp(cut)),
    raw(sharp(await sharp(Buffer.from(svg.replaceAll('currentColor', '#1C191A')), { density: 144 }).resize(w * 2, h * 2, { fit: 'fill' }).png().toBuffer())),
    sharp(cut).resize(W, H, { fit: 'fill' }).extractChannel(3).raw().toBuffer(),
  ]);
  const anew = [...plain.map((area) => area.slice(0, 4)), ...(flaw ? [flaw] : [])];
  if (face) {
    const [, x1, y1, x2, y2] = face;
    const size = Math.hypot(x2 - x1, y2 - y1) / 46; // 46: the width of the face in trace-brand.py
    const [mx, my] = [(x1 + x2) / 2, (y1 + y2) / 2];
    anew.push([mx - 36 * size, my - 28 * size, mx + 36 * size, my + 48 * size]);
  }
  // Drawn by hand over the trace: every number in a path is a point or a curve near it.
  for (const [, wide, path] of strokes) {
    const n = path.match(/-?[\d.]+/g).map(Number);
    const [xs, ys] = [0, 1].map((odd) => n.filter((_, i) => i % 2 === odd));
    anew.push([Math.min(...xs) - wide, Math.min(...ys) - wide, Math.max(...xs) + wide, Math.max(...ys) + wide]);
  }
  if (alone) without_neighbours(a, there, W, H);
  // A wing the sheet leaves out grows out of the back: where "behind" says, or at the place winged() in
  // trace-brand.py works out.
  const joints = behind.map(([, sx, sy, tall]) => [sx, sy, tall]);
  if (wing) {
    const [, x1, y1, x2, y2] = face;
    const tall = Math.hypot(x2 - x1, y2 - y1) / 46;
    const [, sx = (x1 + x2) / 2 + Math.sign(x2 - x1) * 17.5 * tall, sy = (y1 + y2) / 2 + 45 * tall] = wing;
    joints.push([sx, sy, tall]);
  }
  const added = (x, y) => joints.some(([sx, sy, tall]) => Math.hypot(x * k - sx, y * k - sy) < 58 * tall + 4);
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
  // What is drawn anew cannot be compared, so it is looked for: ink at both ends of the eyelids, and
  // a piece of the second wing where the sheet has none.
  const at = (x, y) => b.subarray((y * W + x) * 3, (y * W + x) * 3 + 3);
  const lost = [];
  if (face) for (const [ex, ey] of [[face[1], face[2]], [face[3], face[4]]]) {
    let ink = false;
    for (let v = -3; v <= 3; v++) for (let u = -3; u <= 3; u++) ink ||= Math.max(...at(Math.round(ex / k) + u, Math.round(ey / k) + v)) < 90;
    if (!ink) lost.push(`no eye at ${ex},${ey}`);
  }
  if (joints.length) {
    let cream = 0;
    for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
      const c = at(x, y);
      cream += there[y * W + x] < 200 && added(x, y) && Math.max(Math.abs(c[0] - 249), Math.abs(c[1] - 235), Math.abs(c[2] - 215)) < 12;
    }
    if (cream < 10) lost.push(`the second wing shows on ${cream} pixels only`);
  }
  const far = new Uint8Array(W * H);
  for (let i = 0; i < far.length; i++) {
    const [x, y] = [i % W, Math.floor(i / W)];
    if (anew.some(([l, t, r, u]) => x * k > l && x * k < r && y * k > t && y * k < u)) continue;
    if (there[i] < 200 && added(x, y)) continue; // the second wing, which the sheet leaves out
    far[i] = missing(a, b, x, y) || missing(b, a, x, y);
  }
  let top = { share: 0 };
  for (let y = 0; y + PATCH <= H; y += 3) for (let x = 0; x + PATCH <= W; x += 3) {
    let n = 0;
    for (let v = y; v < y + PATCH; v++) for (let u = x; u < x + PATCH; u++) n += far[v * W + u];
    if (n / PATCH ** 2 > top.share) top = { share: n / PATCH ** 2, x, y };
  }
  return { ...top, lost, all: far.reduce((n, v) => n + v, 0) / far.length };
}

async function problems(name, svg) {
  const found = [];
  const spot = await worst(crops[name], svg);
  for (const wing of crops[name].wings ?? []) {
    const lost = await wrong(crops[name], svg, wing);
    if (lost > MAX_WING) found.push(`${(lost * 100).toFixed(1)} % of a wing differs: its corners are part of the brand`);
  }
  if (spot.share > MAX_PATCH) found.push(`${(spot.share * 100).toFixed(0)} % of the square at ${spot.x},${spot.y} differs from the original`);
  found.push(...spot.lost);
  if (svg.length > MAX_BYTES) found.push(`${svg.length} bytes, more than ${MAX_BYTES}`);
  if (/<image|data:/.test(svg)) found.push('embeds a bitmap');
  return { spot, found };
}

/** The SVGs that crops.json does not name. */
const strays = (files) => files.filter((f) => f.endsWith('.svg') && !(f.slice(0, -4) in crops));

const read = (name) => readFileSync(`${root}public/brand/${name}.svg`, 'utf8');

if (process.argv.includes('--self-test')) {
  const good = read('welcome');
  const cases = {
    'the drawing itself': [good, 0],
    'a drawing with its honey painted black': [good.replaceAll(/fill="#FDB515"/gi, 'fill="#000"'), 1],
    'a drawing that lost half of a stripe': [good.replace('</svg>', '<circle cx="400" cy="585" r="34" fill="#FDB515"/></svg>'), 1],
    'another figure': [read('search'), 1],
    'a drawing with a stray green rim': [good.replace('</svg>', '<path d="M330 640h60" stroke="#64AE12" stroke-width="10"/></svg>'), 1],
    'a drawing that lost a piece of a line': [good.replace('</svg>', '<path d="M292 120L292 176" stroke="#2A2627" stroke-width="16"/></svg>'), 1],
    'a drawing without its second wing': [good.replace('</svg>', '<path d="M440 256h336v290h-336Z" fill="#050404"/></svg>'), /second wing/],
    'the flying Charly': [read('fly'), 0, 'fly'],
    'the flying Charly without the far wing': [read('fly').replace('</svg>', '<circle cx="390" cy="190" r="190" fill="#050404"/></svg>'), /second wing/, 'fly'],
    'a drawing without a face': [good.replace(/<g transform="matrix.*?<\/g>/s, ''), /no eye/],
    'an embedded bitmap': [good.replace('</svg>', '<image href="x.png"/></svg>'), 1],
    'a file that is too large': [good + ' '.repeat(MAX_BYTES), 1],
    'the large Charly': [read('hero'), 0, 'hero'],
    'an expression with a scrap of its neighbour': [read('mood-cool').replace('</svg>', '<ellipse cx="600" cy="1050" rx="50" ry="24" fill="#2A2627"/></svg>'), /differs/, 'mood-cool'],
    'an expression without its second wing': [read('mood-doubt').replace('</svg>', '<path d="M590 590h238v361h-238Z" fill="#050404"/></svg>'), /second wing/, 'mood-doubt'],
    'the large Charly with one round wing': [read('hero').replace('</svg>', '<ellipse cx="150" cy="650" rx="135" ry="145" fill="#F9EBD7" stroke="#2A2627" stroke-width="14"/></svg>'), 2, 'hero'],
  };
  let bad = 0;
  for (const [what, [svg, expected, name = 'welcome']] of Object.entries(cases)) {
    const { found } = await problems(name, svg);
    const ok = expected instanceof RegExp ? found.some((f) => expected.test(f)) : expected ? found.length >= expected : !found.length;
    bad += !ok;
    console.log(`${ok ? 'ok  ' : 'FAIL'} ${what}: ${found.join('; ') || 'accepted'}`);
  }
  const [stray, ...more] = strays(['welcome.svg', 'favicon-32.png', 'stranger.svg']);
  const ok = stray === 'stranger.svg' && !more.length;
  bad += !ok;
  console.log(`${ok ? 'ok  ' : 'FAIL'} an SVG that crops.json does not name: ${stray ?? 'accepted'}`);
  process.exit(bad ? 1 : 0);
}

let failed = 0;
for (const name of Object.keys(crops)) {
  const { spot, found } = await problems(name, read(name));
  failed += found.length > 0;
  console.log(`${found.length ? 'FAIL' : 'ok  '} ${name.padEnd(16)} ${(spot.all * 100).toFixed(2)} % worst square ${(spot.share * 100).toFixed(0)} % ${spot.share ? `at ${spot.x},${spot.y}` : ''} ${found.join('; ')}`);
}
const extra = strays(readdirSync(`${root}public/brand`));
if (extra.length) { failed++; console.log(`FAIL not in crops.json: ${extra.join(', ')}`); }
process.exit(failed ? 1 : 0);
