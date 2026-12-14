// hive.mjs — the ONE manifest of the site's structure. See STYLE.md "The hive".
//
// The site is a hive: every page is a cell, and cells sit in combs. A comb groups the pages of one
// DEPTH, the three depths GUIDANCE.md sets: the door (do something that works), the why (the
// reasons) and the how (the rules and the measured configuration). Everything that knows the
// structure derives from this file — the sidebar (astro.config.mjs), the comb header (PageTitle),
// the comb hub pages (CombHub) and the home page's honeycomb (Hero) — so the structure is written
// down exactly once.
//
// Plain JavaScript on purpose: astro.config.mjs imports it at config load, before Vite.

/**
 * @typedef {'door' | 'why' | 'how'} Depth
 * @typedef {object} Comb
 * @property {string} id       slug and content directory (src/content/docs/<id>/)
 * @property {string} name     the comb's name
 * @property {Depth} depth     what the comb's pages do for the reader
 * @property {string} art      public/brand/<art>.webp — the comb's illustration
 * @property {string} lead     one line: what a reader gets here
 * @property {string[]} pages  page slugs inside <id>/, in reading order
 */

/** @type {Record<Depth, string>} What each depth is, as the reader meets it. */
export const depths = {
  door: 'Do first',
  why: 'Why',
  how: 'How',
};

/** @type {Comb[]} The hand-written combs, in the order a reader walks them. */
export const combs = [
  {
    id: 'start', name: 'Start here', depth: 'door', art: 'packaging',
    lead: 'Install charly, run it, break something on a throwaway copy, and see the proof.',
    pages: ['install', 'quickstart'],
  },
  {
    id: 'ideas', name: 'Why it works this way', depth: 'why', art: 'tooling',
    lead: 'The ideas behind charly, each with something you can run.',
    pages: [
      'what-charly-means', 'the-box-is-the-boundary', 'disposability-is-the-license', 'prove-the-risky-thing-first', 'the-spec-is-the-test',
      'one-description-any-room', 'the-schema-comes-first', 'every-find-gets-its-dance', 'the-comb-never-lies',
      'reproducible-not-merely-successful', 'rebuild-beats-patch', 'boxes-all-the-way-down',
    ],
  },
  {
    id: 'work', name: 'The hive at work', depth: 'how', art: 'agents',
    lead: 'How the minds of a hive work one backlog together, and what to do when it breaks.',
    pages: ['the-hive', 'hop-in-practice', 'who-decides', 'the-objective', 'you-and-your-agents', 'the-cli', 'agent-verbs', 'troubleshooting'],
  },
  {
    id: 'build', name: 'Build and ship', depth: 'how', art: 'forge',
    lead: 'Write a candy, write a plugin, and ship the same box as a pod, a VM or a cluster workload.',
    pages: ['the-words', 'authoring-a-candy', 'authoring-a-plugin', 'vms', 'kubernetes'],
  },
];

/**
 * The comb a content entry id belongs to; `null` for the home page, the generated documents and
 * the reference.
 * @param {string} id content collection id, e.g. `build/authoring-a-candy`
 */
export function combFor(id) {
  const head = id.split('/')[0];
  return combs.find((c) => c.id === head) ?? null;
}

/** A recipe CARD is a skill page, `recipes/<family>/<skill>`; deeper ids are its detail pages. */
export const isRecipeCard = (id) => id.startsWith('recipes/') && id.split('/').length === 3;
