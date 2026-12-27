// hive.mjs — the ONE manifest of the site's structure. See STYLE.md, "The path".
//
// The site is one path in five stages, and a reader can stop after any of them. The menu
// (astro.config.mjs), the label above a title (PageTitle), a stage's overview (StageOverview) and the home
// page (Hero) all read this file. A page is named by its full path, so it can move to another stage
// without changing its address. Plain JavaScript, because astro.config.mjs imports it before Vite runs.

/** The one line that goes with the name. */
export const tagline = 'The hive coding tool';

/**
 * @typedef {string | { page: string, label: string }} Page  a content id, with a menu label where the title is too long
 * @typedef {object} Stage
 * @property {string} id       the content id of the stage's overview page
 * @property {string} name     the stage's name in the menu
 * @property {string} art      public/brand/<art>.svg — Charly's pose for this stage
 * @property {string} can      what the reader can do afterwards: "You can …"
 * @property {string} lead     one or two sentences at the top of the overview
 * @property {Page[]} pages    its pages, in reading order
 * @property {boolean} [numbered]  its pages are lessons that build on each other, so they carry a number
 */

/** @type {Stage[]} */
export const stages = [
  {
    id: 'start', name: 'Start', art: 'welcome', numbered: true,
    can: 'build a box, step inside and prove that it works.',
    lead: 'Install charly, then use it on a box that already exists.',
    pages: ['start/install', 'start/quickstart'],
  },
  {
    id: 'build', name: 'Build', art: 'boxes', numbered: true,
    can: 'make a box of your own and run it where you need it.',
    lead: 'Write your first candy. Then take the same box to a virtual machine or a cluster.',
    pages: ['build/authoring-a-candy', 'build/vms', 'build/kubernetes', 'build/authoring-a-plugin', 'build/the-words'],
  },
  {
    id: 'work', name: 'Work together', art: 'comb', numbered: true,
    can: 'share the work with others and with your agents.',
    lead: 'How several minds share the open work without getting in each other’s way.',
    pages: ['work/you-and-your-agents', 'work/the-hive', 'work/hop-in-practice', 'work/who-decides', 'work/the-objective'],
  },
  {
    id: 'ideas', name: 'Why', art: 'idea',
    can: 'explain to someone else why charly works this way.',
    lead: 'The reasons. None of these pages is needed to use charly. Read them in any order.',
    pages: [
      'ideas/what-charly-means', 'ideas/the-box-is-the-boundary', 'ideas/disposability-is-the-license',
      'ideas/rebuild-beats-patch', 'ideas/reproducible-not-merely-successful', 'ideas/one-description-any-room',
      'ideas/the-spec-is-the-test', 'ideas/prove-the-risky-thing-first', 'ideas/the-schema-comes-first',
      'ideas/every-find-gets-its-dance', 'ideas/the-comb-never-lies', 'ideas/boxes-all-the-way-down',
      { page: 'vision', label: 'The vision' }, { page: 'soul', label: 'Who we are' },
      { page: 'teaching', label: 'How charly is taught' }, { page: 'grievances', label: 'What it is reacting to' },
    ],
  },
  {
    id: 'start/look-up', name: 'Look up', art: 'read',
    can: 'find any command, box, word or rule.',
    lead: 'Everything in full. Nobody reads this from start to end; search it when you need one detail.',
    pages: [
      'work/troubleshooting', 'work/the-cli', 'work/agent-verbs',
      { page: 'recipes', label: 'All skills' }, { page: 'reference/providers', label: 'All words and their plugins' },
      { page: 'agents', label: 'The rulebook' }, { page: 'design', label: 'The architecture' },
      { page: 'hop', label: 'The Hive Optimization Protocol' }, { page: 'contributing', label: 'Contributing' },
    ],
  },
];

const pageId = (page) => (typeof page === 'string' ? page : page.page);

/** The stage's pages as { id, label }, the label undefined where the page's own title is used. */
export const pagesOf = (stage) => stage.pages.map((p) => ({ id: pageId(p), label: p.label }));

/**
 * Where a page stands on the path: its stage and its number in it (0 for the overview). A generated page that no
 * stage lists belongs to the last one, Look up, and has no number.
 */
export function placeOf(id) {
  for (const stage of stages) {
    if (stage.id === id) return { stage, number: 0 };
    const i = stage.pages.findIndex((p) => pageId(p) === id);
    if (i >= 0) return { stage, number: i + 1 };
  }
  return { stage: stages.at(-1), number: undefined };
}
