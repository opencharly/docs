// check-structure.mjs — after a build: the pages follow the stages of src/hive.mjs.
//
// Reads the finished pages in dist/. The home page is Charly's own and has no outline, because that would list
// the headings of the closed README; it loads two pictures at once and the others when they are needed. The label
// above a title names the page's stage, with its number where the stage is numbered; an overview has no label and
// lists its pages, numbered where the stage is. A button to a stage's overview has the stage's name. In the menu
// every stage is a group with its overview and its pages, and only the first one is open. The old address of a
// page that moved leads to a page that exists.
//
//   node scripts/check-structure.mjs              check the built site
//   node scripts/check-structure.mjs --self-test  prove the check can fail
import { readdirSync, readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { pagesOf, stages, tagline } from '../src/hive.mjs';

const dist = fileURLToPath(new URL('../dist/', import.meta.url));
const lookUp = stages.at(-1);
const ids = readdirSync(dist, { recursive: true }).filter((f) => f.endsWith('.html')).map((f) => f.replace(/(^|\/)index\.html$|\.html$/, ''));
const read = (id) => readFileSync(`${dist}${id === '404' ? '404.html' : `${id}/index.html`}`, 'utf8');
const text = (html) => html.replace(/<[^>]*>/g, '').trim();
const labelOf = (html) => { const found = html.match(/<p class="oc-place.*?<\/p>/s); return found && { text: text(found[0]), to: found[0].match(/href="([^"]*)"/)?.[1] }; };

/** The label each page must have, by its id: null for an overview. A page that no stage lists belongs to Look up. */
const expected = new Map(stages.flatMap((stage) => [
  [stage.id, null],
  ...pagesOf(stage).map(({ id }, i) => [id, { text: stage.numbered ? `${stage.name} · ${i + 1} of ${stage.pages.length}` : stage.name, to: `/${stage.id}/` }]),
]));

const titleOf = (id) => text(read(id).match(/<h1[^>]*>.*?<\/h1>/s)[0]);

/** Nothing when both are the same, else both from shortly before the place where they part. */
function same(what, ...both) {
  const [got, want] = both.map((v) => JSON.stringify(v) ?? 'missing');
  if (got === want) return [];
  let at = 0;
  while (got[at] === want[at]) at++;
  const part = (v) => (at > 30 ? '…' : '') + v.slice(Math.max(0, at - 30), at + 30);
  return [`${what} ${part(got)}, want ${part(want)}`];
}

/** A stage's pages with the titles a reader sees: the label of src/hive.mjs, or the page's own title. */
const listed = (stage) => pagesOf(stage).map(({ id, label }) => ({ to: `/${id}/`, title: label ?? titleOf(id) }));

/** The list an overview shows. */
function listProblems(stage, html) {
  const [, tag, items] = html.match(/<(ol|ul) class="oc-pages.*?>(.*?)<\/\1>/s) ?? [];
  const got = [...(items ?? '').matchAll(/<li.*?href="([^"]*)".*?<\/li>/gs)].map(([li, to]) => ({
    n: text(li.match(/<span class="oc-pages__n.*?<\/span>/s)?.[0] ?? ''), to, title: text(li.match(/<strong.*?<\/strong>/s)[0]), says: text(li.match(/<span class="oc-pages__d.*?<\/span>/s)[0]) !== '',
  }));
  return same('its list is', { tag, got }, { tag: stage.numbered ? 'ol' : 'ul', got: listed(stage).map((page, i) => ({ n: stage.numbered ? `${i + 1}` : '', ...page, says: true })) });
}

/** The groups of the menu, one for each stage, as the home page shows them. */
function menuProblems(html) {
  const menu = html.slice(html.indexOf('id="starlight__sidebar"'), html.indexOf('<main')).replace(/<script.*?<\/script>|<svg.*?<\/svg>/gs, '');
  const groups = menu.split(/(?=<details)/).filter((part) => /href="[^"]*"[^>]*>\s*<span[^>]*>Overview</.test(part));
  const got = groups.map((part) => ({ name: text(part.match(/<summary.*?<\/summary>/s)[0]), open: /^<details[^>]* open/.test(part), pages: [...part.matchAll(/<a href="([^"]*)".*?<\/a>/gs)].map(([a, to]) => ({ to, title: text(a) })) }));
  return stages.flatMap((stage, i) => same(`the menu's group ${stage.name} is`, got[i], { name: stage.name, open: i === 0, pages: [{ to: `/${stage.id}/`, title: 'Overview' }, ...listed(stage)] }));
}

function problems(id, html) {
  const found = [];
  const readme = html.match(/<details class="oc-everything[^>]*>/)?.[0];
  const own = html.includes('class="oc-home');
  if (id === '') {
    if (!own) found.push('the home page is not Charly’s own');
    if (!html.includes(tagline)) found.push('the home page lacks the tagline');
    for (const { name, id: to } of stages) if (!html.includes(`href="/${to}/"`)) found.push(`the home page does not lead to ${name}`);
    if (html.includes('<starlight-toc')) found.push('the home page has an outline');
    if (!readme) found.push('the README of the home page is not folded');
    else if (/ open/.test(readme)) found.push('the README of the home page is open');
    const eager = [...html.matchAll(/<img class="oc-charly[^>]*src="([^"]*)"[^>]*loading="eager"/g)].map((m) => m[1]);
    found.push(...same('the pictures it loads at once are', eager, ['/brand/head.svg', '/brand/hero.svg']), ...menuProblems(html));
    return found;
  }
  const moved = html.match(/<meta http-equiv="refresh" content="0;url=\/([^"]*?)\/"/);
  if (moved) {
    if (expected.has(id)) found.push('is a redirect, and a stage lists it as a page');
    if (!ids.includes(moved[1])) found.push(`leads to /${moved[1]}/, which is not built`);
    return found;
  }
  if (own) found.push('shows the home page');
  if (readme) found.push('folds its text away');
  if (id === '404') return found;
  const want = expected.has(id) ? expected.get(id) : { text: lookUp.name, to: `/${lookUp.id}/` };
  const label = labelOf(html);
  if (label?.text !== want?.text || label?.to !== want?.to) found.push(`label ${JSON.stringify(label)}, want ${JSON.stringify(want)}`);
  const overview = stages.find((s) => s.id === id);
  if (overview) found.push(...listProblems(overview, html));
  for (const [, to, name] of html.matchAll(/<a href="\/([^"]*?)\/" rel="(?:prev|next)".*?<span class="link-title[^>]*>(.*?)<\/span>/gs)) {
    const stage = stages.find((s) => s.id === to);
    if (stage && name !== stage.name) found.push(`the button to ${stage.name} says ${name}`);
  }
  return found;
}

if (process.argv.includes('--self-test')) {
  const swap = (id, from, to) => { const html = read(id); if (!html.match(from)) throw new Error(`${id || 'the home page'} has no ${from}`); return [id, html.replace(from, to)]; };
  const label = /<p class="oc-place.*?<\/p>/s;
  const [first] = pagesOf(stages[0]);
  const loose = stages.find((s) => !s.numbered);
  const redirect = (to) => `<meta http-equiv="refresh" content="0;url=/${to}/">`;
  const cases = {
    'another home page': swap('', 'class="oc-home', 'class="hero'),
    'a home page without the tagline': swap('', new RegExp(tagline, 'g'), ''),
    'a home page that leaves out a stage': swap('', new RegExp(`href="/${lookUp.id}/"`, 'g'), ''),
    'a home page with an outline': swap('', '</body>', '<starlight-toc></starlight-toc></body>'),
    'a home page with the README open': swap('', /(<details class="oc-everything[^>]*)>/, '$1 open>'),
    'a home page with the README unfolded': swap('', '<details class="oc-everything', '<div class="'),
    'a lesson that folds its text away': swap(first.id, '<main', '<details class="oc-everything"><main'),
    'a home page that loads every picture at once': swap('', /loading="lazy"/g, 'loading="eager"'),
    'a menu with a second open group': swap('', /<details(?=[^>]*>\s*<summary[^>]*>(?:\s*<[^>]*>)*\s*Build<)/, '<details open'),
    'a menu with a page’s own title in place of its label': swap('', /(id="starlight__sidebar".*?)All skills/s, '$1Recipe cards'),
    'an overview that numbers no lesson': swap(stages[0].id, /<span class="oc-pages__n.*?<\/span>/gs, ''),
    'an overview that lists lessons without an order': swap(stages[0].id, /<ol class="oc-pages(.*?)<\/ol>/s, '<ul class="oc-pages$1</ul>'),
    'an overview that numbers loose pages': swap(loose.id, /(<ul class="oc-pages.*?<a [^>]*>)/s, '$1<span class="oc-pages__n">1</span>'),
    'an overview that says nothing about a page': swap(loose.id, /(<span class="oc-pages__d[^>]*>)[^<]*/, '$1'),
    'an overview with a page’s own title in place of its label': swap(lookUp.id, /(<strong[^>]*>)All skills/, '$1Recipe cards'),
    'a missing address that shows the home page': swap('404', 'class="hero', 'class="oc-home'),
    'an overview with a label': [stages[0].id, read(stages[0].id) + read(first.id).match(label)[0]],
    'a lesson without its label': swap(first.id, label, ''),
    'a lesson without its number': swap(first.id, /<span[^>]*> · 1 of \d+<\/span>/, ''),
    'a label that leads elsewhere': swap(first.id, /(<p class="oc-place[^>]*><a href=")[^"]*/, '$1/'),
    'a skill with a number': swap('recipes', /(<p class="oc-place.*?<\/a>)/s, '$1 · undefined of 9'),
    'a redirect to a page that is not there': ['old', redirect('nowhere')],
    'a lesson that is only a redirect': [first.id, redirect(lookUp.id)],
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
