// check-structure.mjs — after a build: the pages follow the stages of src/hive.mjs.
//
// Reads the finished pages in dist/. The home page is Charly's own and has no outline, because that would list
// the headings of the closed README. The label above a title names the page's stage, with its number where the
// stage is numbered; an overview has no label. A button to a stage's overview has the stage's name.
//
//   node scripts/check-structure.mjs              check the built site
//   node scripts/check-structure.mjs --self-test  prove the check can fail
import { readdirSync, readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { pagesOf, stages, tagline } from '../src/hive.mjs';

const dist = fileURLToPath(new URL('../dist/', import.meta.url));
const lookUp = stages.at(-1);
const text = (html) => html.replace(/<[^>]*>/g, '').trim();
const labelOf = (html) => { const found = html.match(/<p class="oc-place.*?<\/p>/s); return found && { text: text(found[0]), to: found[0].match(/href="([^"]*)"/)?.[1] }; };

/** The label each page must have, by its id: null for an overview. A page that no stage lists belongs to Look up. */
const expected = new Map(stages.flatMap((stage) => [
  [stage.id, null],
  ...pagesOf(stage).map(({ id }, i) => [id, { text: stage.numbered ? `${stage.name} · ${i + 1} of ${stage.pages.length}` : stage.name, to: `/${stage.id}/` }]),
]));

function problems(id, html) {
  const found = [];
  const own = html.includes('class="oc-home');
  if (id === '') {
    if (!own) found.push('the home page is not Charly’s own');
    if (!html.includes(tagline)) found.push('the home page lacks the tagline');
    for (const { name, id: to } of stages) if (!html.includes(`href="/${to}/"`)) found.push(`the home page does not lead to ${name}`);
    if (html.includes('<starlight-toc')) found.push('the home page has an outline');
    return found;
  }
  if (own) found.push('shows the home page');
  if (id === '404') return found;
  const want = expected.has(id) ? expected.get(id) : { text: lookUp.name, to: `/${lookUp.id}/` };
  const label = labelOf(html);
  if (label?.text !== want?.text || label?.to !== want?.to) found.push(`label ${JSON.stringify(label)}, want ${JSON.stringify(want)}`);
  for (const [, to, name] of html.matchAll(/<a href="\/([^"]*?)\/" rel="(?:prev|next)".*?<span class="link-title[^>]*>(.*?)<\/span>/gs)) {
    const stage = stages.find((s) => s.id === to);
    if (stage && name !== stage.name) found.push(`the button to ${stage.name} says ${name}`);
  }
  return found;
}

const ids = readdirSync(dist, { recursive: true }).filter((f) => f.endsWith('.html')).map((f) => f.replace(/(^|\/)index\.html$|\.html$/, ''));
const read = (id) => readFileSync(`${dist}${id === '404' ? '404.html' : `${id}/index.html`}`, 'utf8');

if (process.argv.includes('--self-test')) {
  const swap = (id, from, to) => { const html = read(id); if (!html.match(from)) throw new Error(`${id || 'the home page'} has no ${from}`); return [id, html.replace(from, to)]; };
  const label = /<p class="oc-place.*?<\/p>/s;
  const [first] = pagesOf(stages[0]);
  const cases = {
    'another home page': swap('', 'class="oc-home', 'class="hero'),
    'a home page without the tagline': swap('', new RegExp(tagline, 'g'), ''),
    'a home page that leaves out a stage': swap('', new RegExp(`href="/${lookUp.id}/"`, 'g'), ''),
    'a home page with an outline': swap('', '</body>', '<starlight-toc></starlight-toc></body>'),
    'a missing address that shows the home page': swap('404', 'class="hero', 'class="oc-home'),
    'an overview with a label': [stages[0].id, read(stages[0].id) + read(first.id).match(label)[0]],
    'a lesson without its label': swap(first.id, label, ''),
    'a lesson without its number': swap(first.id, /<span[^>]*> · 1 of \d+<\/span>/, ''),
    'a label that leads elsewhere': swap(first.id, /(<p class="oc-place[^>]*><a href=")[^"]*/, '$1/'),
    'a skill with a number': swap('recipes', /(<p class="oc-place.*?<\/a>)/s, '$1 · undefined of 9'),
    'a button that says Overview': swap(first.id, /(rel="prev".*?<span class="link-title[^>]*>)[^<]*/s, '$1Overview'),
  };
  let bad = 0;
  for (const [what, [id, html]] of Object.entries(cases)) {
    const found = problems(id, html);
    bad += !found.length;
    console.log(`${found.length ? 'ok  ' : 'FAIL'} ${what}: ${found.join('; ') || 'accepted'}`);
  }
  process.exit(bad ? 1 : 0);
}

const missing = [...expected.keys()].filter((id) => !ids.includes(id));
const wrong = [...missing.map((id) => [id, ['is not built']]), ...ids.map((id) => [id, problems(id, read(id))]).filter(([, found]) => found.length)];
for (const [id, found] of wrong) console.log(`FAIL /${id}: ${found.join('; ')}`);
console.log(`check-structure: ${ids.length} pages, ${wrong.length} of them wrong`);
process.exit(wrong.length ? 1 : 0);
