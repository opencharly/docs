// sync-brand.mjs — fetches the drawings and icons this site shows from opencharly/asset-charly, their home.
//
//   node scripts/sync-brand.mjs            fetch every file in public/brand/ again
//   node scripts/sync-brand.mjs wave ...   fetch a drawing the site does not have as well
//
// Writes public/brand/ and scripts/brand.json, the list check-brand.mjs compares the folder with. If one file cannot
// be fetched, it writes nothing. The self-test of check-brand.mjs covers this script.
import { createHash } from 'node:crypto';
import { readdirSync, writeFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';

export const root = fileURLToPath(new URL('../', import.meta.url));
export const sha = (data) => createHash('sha256').update(data).digest('hex');

/** The files of the brand folder at `home`, by name. */
export async function fetched(names, home) {
  return Object.fromEntries(await Promise.all(names.map(async (name) => {
    const answer = await fetch(`${home}/${name.endsWith('.svg') ? 'drawings' : 'icons'}/${name}`);
    if (!answer.ok) throw new Error(`${name}: ${answer.status} ${answer.statusText}`);
    return [name, Buffer.from(await answer.arrayBuffer())];
  })));
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const names = [...new Set([...readdirSync(`${root}public/brand`), ...process.argv.slice(2).map((n) => `${n}.svg`)])].sort();
  const files = await fetched(names, 'https://raw.githubusercontent.com/opencharly/asset-charly/main/brand');
  for (const name of names) writeFileSync(`${root}public/brand/${name}`, files[name]);
  writeFileSync(`${root}scripts/brand.json`, `${JSON.stringify(Object.fromEntries(names.map((name) => [name, sha(files[name])])), null, 2)}\n`);
  console.log(`${names.length} files from opencharly/asset-charly`);
}
