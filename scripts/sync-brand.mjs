// sync-brand.mjs — fetches the drawings and icons this site shows from opencharly/asset-charly, their home.
//
//   node scripts/sync-brand.mjs            bring every file in public/brand/ up to date
//   node scripts/sync-brand.mjs wave ...   add a drawing as well
//
// Writes public/brand/ and scripts/brand.json, the list check-brand.mjs compares the folder with.
import { createHash } from 'node:crypto';
import { readdirSync, writeFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';

const root = fileURLToPath(new URL('../', import.meta.url));
const home = 'https://raw.githubusercontent.com/opencharly/asset-charly/main/brand';
const files = [...new Set([...readdirSync(`${root}public/brand`), ...process.argv.slice(2).map((n) => `${n}.svg`)])].sort();
const got = await Promise.all(files.map(async (name) => {
  const answer = await fetch(`${home}/${name.endsWith('.svg') ? 'drawings' : 'icons'}/${name}`);
  if (!answer.ok) throw new Error(`${name}: ${answer.status} ${answer.statusText}`);
  return [name, Buffer.from(await answer.arrayBuffer())];
}));
for (const [name, data] of got) writeFileSync(`${root}public/brand/${name}`, data);
const list = Object.fromEntries(got.map(([name, data]) => [name, createHash('sha256').update(data).digest('hex')]));
writeFileSync(`${root}scripts/brand.json`, `${JSON.stringify(list, null, 2)}\n`);
console.log(`${files.length} files from opencharly/asset-charly`);
