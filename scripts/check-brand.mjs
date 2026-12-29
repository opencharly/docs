// check-brand.mjs — public/brand/ holds the files of opencharly/asset-charly that the site shows, and nothing else.
//
// The drawings are made and compared with their originals in opencharly/asset-charly. Here they are copies, listed with
// their checksums in scripts/brand.json by scripts/sync-brand.mjs. Fails on a copy that was edited here, a missing or an
// unlisted file, and, in a finished build, on a drawing that no page shows.
//
//   node scripts/check-brand.mjs              after a build: check every file
//   node scripts/check-brand.mjs --self-test  prove that this check, and the fetching in sync-brand.mjs, can fail
import { readdirSync, readFileSync } from 'node:fs';
import { createServer } from 'node:http';
import { fetched, root, sha } from './sync-brand.mjs';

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
    else for (const m of readFileSync(path, 'utf8').matchAll(pattern)) found.add(m[1]);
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
  // A brand folder with one drawing and one icon, behind a real address.
  const folder = { '/drawings/a.svg': 'a', '/icons/b.png': 'b' };
  const server = createServer(({ url }, answer) => { answer.statusCode = url in folder ? 200 : 404; answer.end(folder[url]); });
  await new Promise((ready) => server.listen(0, '127.0.0.1', ready));
  const home = `http://127.0.0.1:${server.address().port}`;
  for (const [what, names, expected] of [
    ['a drawing and an icon, each from its folder', ['a.svg', 'b.png'], 'a.svg=a, b.png=b'],
    ['a name that has no original', ['a.svg', 'c.svg'], 'c.svg: 404 Not Found'],
  ]) {
    const got = await fetched(names, home).then((files) => Object.entries(files).map((file) => file.join('=')).join(', '), (error) => error.message);
    bad += got !== expected;
    console.log(`${got === expected ? 'ok  ' : 'FAIL'} ${what}: ${got}`);
  }
  server.close();
  process.exitCode = bad ? 1 : 0;
} else {
  const list = JSON.parse(readFileSync(`${root}scripts/brand.json`, 'utf8'));
  const files = Object.fromEntries(readdirSync(`${root}public/brand`).map((name) => [name, readFileSync(`${root}public/brand/${name}`)]));
  const shown = new Set([...used(`${root}dist`, /\/brand\/([\w-]+\.\w+)/g), ...used(`${root}src/components`, /public\/brand\/([\w-]+\.\w+)/g)]);
  const found = problems(files, list, shown);
  for (const line of found) console.log(`FAIL ${line}`);
  console.log(`${Object.keys(list).length} brand files, ${found.length} problems`);
  process.exitCode = found.length ? 1 : 0;
}
