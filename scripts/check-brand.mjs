// check-brand.mjs — public/brand/ holds the files of opencharly/asset-charly that the site shows, and nothing else.
//
// The drawings are made and compared with their originals in opencharly/asset-charly. Here they are copies, listed with
// their checksums in scripts/brand.json by scripts/sync-brand.mjs. Fails on a copy that was edited here, a missing or an
// unlisted file, and, in a finished build, on a drawing that no page shows.
//
//   node scripts/check-brand.mjs              after a build: check every file
//   node scripts/check-brand.mjs --self-test  prove the check can fail
import { createHash } from 'node:crypto';
import { existsSync, readdirSync, readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';

const root = fileURLToPath(new URL('../', import.meta.url));
const sha = (data) => createHash('sha256').update(data).digest('hex');

/** What is wrong with `files` ({ name: content }), given the list and the names the site shows. */
function problems(files, list, shown) {
  const found = [];
  for (const [name, sum] of Object.entries(list)) {
    if (!(name in files)) found.push(`${name} is missing`);
    else if (sha(files[name]) !== sum) found.push(`${name} differs from its original; change it in opencharly/asset-charly, then run scripts/sync-brand.mjs`);
    if (!shown.has(name)) found.push(`no page shows ${name}`);
  }
  for (const name of Object.keys(files)) if (!(name in list)) found.push(`${name} is not in scripts/brand.json; add it with scripts/sync-brand.mjs`);
  return found;
}

/** The names of brand files in the built pages and styles, and those a component draws into the page itself. */
function used(dir, pattern, found = new Set()) {
  for (const entry of readdirSync(dir, { withFileTypes: true })) {
    const path = `${dir}/${entry.name}`;
    if (entry.isDirectory()) used(path, pattern, found);
    else if (/\.(html|css|astro)$/.test(entry.name)) for (const m of readFileSync(path, 'utf8').matchAll(pattern)) found.add(m[1]);
  }
  return found;
}

if (process.argv.includes('--self-test')) {
  const list = { 'a.svg': sha('a'), 'b.svg': sha('b') }, both = new Set(['a.svg', 'b.svg']);
  const cases = {
    'the listed files, all shown': [{ 'a.svg': 'a', 'b.svg': 'b' }, both, null],
    'a file edited here': [{ 'a.svg': 'a', 'b.svg': 'B' }, both, /b\.svg differs/],
    'a missing file': [{ 'a.svg': 'a' }, both, /b\.svg is missing/],
    'a file that is not listed': [{ 'a.svg': 'a', 'b.svg': 'b', 'c.svg': 'c' }, both, /c\.svg is not in/],
    'a drawing no page shows': [{ 'a.svg': 'a', 'b.svg': 'b' }, new Set(['a.svg']), /no page shows b\.svg/],
  };
  let bad = 0;
  for (const [what, [files, shown, expected]] of Object.entries(cases)) {
    const found = problems(files, list, shown);
    const ok = expected ? found.length === 1 && expected.test(found[0]) : !found.length;
    bad += !ok;
    console.log(`${ok ? 'ok  ' : 'FAIL'} ${what}: ${found.join('; ') || 'accepted'}`);
  }
  process.exit(bad ? 1 : 0);
}

if (!existsSync(`${root}dist`)) {
  console.error('No dist/: run `npm run build` first.');
  process.exit(1);
}
const list = JSON.parse(readFileSync(`${root}scripts/brand.json`, 'utf8'));
const files = Object.fromEntries(readdirSync(`${root}public/brand`).map((name) => [name, readFileSync(`${root}public/brand/${name}`)]));
const shown = new Set([...used(`${root}dist`, /\/brand\/([\w-]+\.\w+)/g), ...used(`${root}src/components`, /public\/brand\/([\w-]+\.\w+)/g)]);
const found = problems(files, list, shown);
for (const line of found) console.log(`FAIL ${line}`);
console.log(`${Object.keys(list).length} brand files, ${found.length} problems`);
process.exit(found.length ? 1 : 0);
