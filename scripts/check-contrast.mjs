// check-contrast.mjs — WCAG AA contrast for the theme's text and UI pairs, in both shifts.
//
// The tokens are READ from src/styles/opencharly.css (the one copy of the palette), resolved
// through var() references, and every pair below is checked against its WCAG 2.x threshold:
// 4.5:1 for body text, 3:1 for large text and UI marks. Exit 1 when any pair fails.
//
//   node scripts/check-contrast.mjs            report every pair
//   node scripts/check-contrast.mjs --self-test prove the check can fail
import { readFileSync } from 'node:fs';

const css = readFileSync(new URL('../src/styles/opencharly.css', import.meta.url), 'utf8').replace(/\/\*[\s\S]*?\*\//g, '');

/** Custom properties of every rule whose selector matches, merged in source order. */
function block(selector) {
  const vars = {};
  const re = /([^{}]+)\{([^{}]*)\}/g;
  for (let m; (m = re.exec(css)); ) {
    if (m[1].trim() !== selector) continue;
    for (const d of m[2].matchAll(/(--[\w-]+)\s*:\s*([^;]+);/g)) vars[d[1]] = d[2].trim();
  }
  return vars;
}

const root = block(':root');
const themes = { night: { ...root, ...block(":root[data-theme='dark']") }, day: { ...root, ...block(":root[data-theme='light']") } };

function resolve(vars, value, depth = 0) {
  if (depth > 10) throw new Error(`var() cycle at ${value}`);
  const m = /^var\((--[\w-]+)(?:,\s*(.+))?\)$/.exec(value);
  if (!m) return value;
  const next = vars[m[1]] ?? m[2];
  if (next === undefined) throw new Error(`undefined custom property ${m[1]}`);
  return resolve(vars, next, depth + 1);
}

function luminance(hex) {
  const h = hex.replace('#', '');
  if (!/^[0-9a-f]{6}$/i.test(h)) throw new Error(`not an opaque #rrggbb colour: ${hex}`);
  const [r, g, b] = [0, 2, 4].map((i) => parseInt(h.slice(i, i + 2), 16) / 255).map((c) => (c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4));
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
}
export const ratio = (a, b) => { const [x, y] = [luminance(a), luminance(b)].sort((p, q) => q - p); return (x + 0.05) / (y + 0.05); };

const BODY = 4.5, UI = 3;
// [foreground, background, threshold, what it is]
const pairs = {
  night: [
    ['--sl-color-text', '--sl-color-bg', BODY, 'body text on canvas'],
    ['--sl-color-text', '--sl-color-bg-sidebar', BODY, 'sidebar text'],
    ['--sl-color-text-accent', '--sl-color-bg', BODY, 'links on canvas'],
    ['--sl-color-text-accent', '--oc-panel', BODY, 'links on panels'],
    ['--sl-color-gray-2', '--sl-color-bg', BODY, 'secondary text'],
    ['--sl-color-gray-3', '--oc-panel', BODY, 'card descriptions, HUD labels'],
    ['--sl-color-gray-3', '--sl-color-bg', BODY, 'feed header'],
    ['--oc-graphite-950', '--oc-accent', BODY, 'primary button label'],
    ['--oc-status', '--sl-color-bg', UI, 'status LED / info mark'],
    ['--oc-ok', '--sl-color-bg', UI, 'OK mark'],
    ['--oc-halt', '--sl-color-bg', UI, 'HALT mark'],
    ['--oc-accent', '--sl-color-bg', UI, 'focus ring'],
  ],
  day: [
    ['--sl-color-text', '--sl-color-bg', BODY, 'body text on canvas'],
    ['--sl-color-text', '--sl-color-bg-sidebar', BODY, 'sidebar text'],
    ['--sl-color-text-accent', '--sl-color-bg', BODY, 'links on canvas'],
    ['--sl-color-text-accent', '--oc-panel', BODY, 'links on panels'],
    ['--sl-color-gray-2', '--sl-color-bg', BODY, 'secondary text'],
    ['--sl-color-gray-3', '--oc-panel', BODY, 'card descriptions, HUD labels'],
    ['--sl-color-gray-3', '--sl-color-bg', BODY, 'feed header'],
    ['#ffffff', '--oc-accent', BODY, 'primary button label'],
    ['--oc-status', '--sl-color-bg', UI, 'status LED / info mark'],
    ['--oc-ok', '--sl-color-bg', UI, 'OK mark'],
    ['--oc-halt', '--sl-color-bg', UI, 'HALT mark'],
    ['--oc-accent', '--sl-color-bg', UI, 'focus ring'],
  ],
};

function run() {
  let failed = 0;
  for (const [shift, list] of Object.entries(pairs)) {
    for (const [fg, bg, min, what] of list) {
      const f = fg.startsWith('--') ? resolve(themes[shift], `var(${fg})`) : fg;
      const b = bg.startsWith('--') ? resolve(themes[shift], `var(${bg})`) : bg;
      const r = ratio(f, b);
      const ok = r >= min;
      if (!ok) failed++;
      console.log(`${ok ? 'PASS' : 'FAIL'} ${shift.padEnd(5)} ${r.toFixed(2).padStart(5)}:1 (min ${min}) ${what}: ${fg} ${f} on ${bg} ${b}`);
    }
  }
  return failed;
}

if (process.argv.includes('--self-test')) {
  // The instrument must be able to go red: a known failing pair, and black/white at 21:1.
  const low = ratio('#777777', '#888888');
  const max = ratio('#000000', '#ffffff');
  if (!(low < UI) || Math.abs(max - 21) > 0.01) { console.log('self-test FAIL', low, max); process.exit(1); }
  console.log(`self-test PASS — #777 on #888 = ${low.toFixed(2)}:1 is red; black on white = ${max.toFixed(2)}:1`);
} else {
  const failed = run();
  console.log(failed ? `${failed} pair(s) below WCAG AA` : 'all pairs meet WCAG AA');
  process.exit(failed ? 1 : 0);
}
