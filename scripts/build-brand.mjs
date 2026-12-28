// build-brand.mjs — the favicons and the social card, drawn from the traced figures.
//
//   node scripts/build-brand.mjs
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import sharp from 'sharp';
import { tagline } from '../src/hive.mjs';

const out = fileURLToPath(new URL('../public/brand/', import.meta.url));
const svg = (name) => Buffer.from(readFileSync(`${out}${name}.svg`, 'utf8').replaceAll('currentColor', '#2A2627'));
const clear = { r: 0, g: 0, b: 0, alpha: 0 };

for (const size of [16, 32, 48, 180]) {
  // An app icon has no transparency; the small ones keep the head's own shape.
  const icon = size === 180
    ? sharp({ create: { width: 180, height: 180, channels: 4, background: '#FDB515' } })
      .composite([{ input: await sharp(svg('head')).resize(148, 148, { fit: 'contain', background: clear }).png().toBuffer() }])
    : sharp(svg('head')).resize(size, size, { fit: 'contain', background: clear });
  await icon.png().toFile(`${out}favicon-${size}.png`);
}

const line = Buffer.from(`<svg xmlns="http://www.w3.org/2000/svg" width="620" height="60"><text x="0" y="42" font-family="JetBrains Mono, monospace" font-size="36" fill="#2A2627">${tagline}</text></svg>`);
await sharp({ create: { width: 1200, height: 630, channels: 3, background: '#FFF9F0' } })
  .composite([
    { input: await sharp(svg('hero')).resize({ height: 540 }).png().toBuffer(), left: 70, top: 45 },
    { input: await sharp(svg('wordmark')).resize({ width: 600 }).png().toBuffer(), left: 540, top: 220 },
    { input: line, left: 548, top: 365 },
  ]).png({ palette: true }).toFile(`${out}social.png`);
console.log('Drew four favicons and the social card.');
