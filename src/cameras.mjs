// cameras.mjs — the ONE manifest of the site's structure. See STYLE.md "The camera model".
//
// opencharly.ai is the monitor wall of the Charly factory: the home page is the control room,
// every camera watches one part of the plant, and every page is a spotlight that camera turns
// on one thing. Everything that knows the structure derives from this file — the sidebar and
// its redirects (astro.config.mjs), the feed header (PageTitle), the camera switcher
// (Pagination), the hub pages (CameraHub) and the control-room wall (Hero) — so the structure
// is written down exactly once.
//
// Plain JavaScript on purpose: astro.config.mjs imports it at config load, before Vite.

/**
 * @typedef {object} Camera
 * @property {string} id       slug and content directory (src/content/docs/<id>/)
 * @property {string} name     camera name as shown on the wall
 * @property {string} family   family colour token / feed image (public/brand/<family>.webp)
 * @property {string} watches  one line: what this camera watches
 * @property {string[]} spotlights  page slugs inside <id>/, in reading order
 * @property {string[]} recipes     recipes/<dir> families this camera's spotlights lead into
 */

/** @type {Camera[]} The nine cameras, in the order a visitor walks the floor. */
export const cameras = [
  {
    id: 'dock', name: 'Loading dock', family: 'packaging',
    watches: 'charly arrives on your machine, and the first run goes down the line.',
    spotlights: ['install', 'quickstart'],
    recipes: ['distros'],
  },
  {
    id: 'drawing-office', name: 'Drawing office', family: 'tooling',
    watches: 'Where every shape is drawn once, named, and given its card.',
    spotlights: ['the-words', 'the-schema-comes-first', 'every-piece-has-a-card', 'the-cookbook-never-lies'],
    recipes: ['authoring', 'candy-cli', 'image'],
  },
  {
    id: 'forge', name: 'Forge', family: 'forge',
    watches: 'One recipe of candies, forged into a box for every destination.',
    spotlights: ['one-recipe-many-molds', 'reproducible-not-merely-successful', 'authoring-a-candy'],
    recipes: ['build', 'cache', 'coder', 'languages', 'tools'],
  },
  {
    id: 'inspection', name: 'Inspection bay', family: 'proof',
    watches: 'Nothing leaves the line on faith: every box is proven on a bed built to be destroyed.',
    spotlights: ['prove-the-risky-thing-first', 'the-spec-is-the-test', 'disposability-is-the-license', 'rebuild-beats-patch', 'troubleshooting'],
    recipes: ['check', 'crabbox', 'feature', 'review'],
  },
  {
    id: 'perimeter', name: 'Perimeter', family: 'security',
    watches: 'The walls of the running candybox — the boundary that makes handing over everything safe.',
    spotlights: ['the-box-is-the-boundary'],
    recipes: ['bpf', 'cardwire', 'infrastructure'],
  },
  {
    id: 'shipping', name: 'Shipping dock', family: 'network',
    watches: 'The same box, shipped as a pod, a VM, a host install or a cluster workload.',
    spotlights: ['vms', 'kubernetes'],
    recipes: ['core', 'fireactions', 'firecracker', 'kubernetes', 'kubevirt', 'local', 'pod', 'pod-verbs', 'vm'],
  },
  {
    id: 'operator', name: 'Operator deck', family: 'agents',
    watches: 'You and your agents at the same controls, through the same command surface.',
    spotlights: ['you-and-your-agents', 'agents', 'the-cli'],
    recipes: ['agent', 'ai-toolkit', 'automation', 'hermes', 'ollama', 'openclaw', 'openwebui', 'pipeline', 'qdrant', 'strata'],
  },
  {
    id: 'machine-shop', name: 'Machine shop', family: 'runtime',
    watches: 'A small core, and every machine on the floor a plugin — down to the factory in its own box.',
    spotlights: ['authoring-a-plugin', 'boxes-all-the-way-down'],
    recipes: ['internals'],
  },
  {
    id: 'media-room', name: 'Media room', family: 'media',
    watches: 'Desktops, streams, speech and images — the boxes people look at and listen to.',
    spotlights: [],
    recipes: ['comfyui', 'immich', 'punktfunk', 'qwen3-tts', 'selkies'],
  },
];

/** Every hand-authored page that moved into a camera: old route → new route (STYLE.md). */
export const moved = {
  'start/install': 'dock/install',
  'start/quickstart': 'dock/quickstart',
  'concepts/00-vocabulary': 'drawing-office/the-words',
  'concepts/01-the-box-is-the-boundary': 'perimeter/the-box-is-the-boundary',
  'concepts/02-one-recipe-many-molds': 'forge/one-recipe-many-molds',
  'concepts/03-every-piece-has-a-card': 'drawing-office/every-piece-has-a-card',
  'concepts/04-you-and-your-agents': 'operator/you-and-your-agents',
  'concepts/05-prove-the-risky-thing-first': 'inspection/prove-the-risky-thing-first',
  'concepts/06-the-spec-is-the-test': 'inspection/the-spec-is-the-test',
  'concepts/07-the-schema-comes-first': 'drawing-office/the-schema-comes-first',
  'concepts/08-reproducible-not-merely-successful': 'forge/reproducible-not-merely-successful',
  'concepts/09-disposability-is-the-license': 'inspection/disposability-is-the-license',
  'concepts/10-the-cookbook-never-lies': 'drawing-office/the-cookbook-never-lies',
  'concepts/11-rebuild-beats-patch': 'inspection/rebuild-beats-patch',
  'concepts/12-boxes-all-the-way-down': 'machine-shop/boxes-all-the-way-down',
  'guides/agents': 'operator/agents',
  'guides/authoring-a-candy': 'forge/authoring-a-candy',
  'guides/authoring-a-plugin': 'machine-shop/authoring-a-plugin',
  'guides/kubernetes': 'shipping/kubernetes',
  'guides/the-cli': 'operator/the-cli',
  'guides/troubleshooting': 'inspection/troubleshooting',
  'guides/vms': 'shipping/vms',
};

/** Two-digit camera number, 01-based in wall order. */
export const camNumber = (camera) => String(cameras.indexOf(camera) + 1).padStart(2, '0');

/**
 * The camera a content entry id belongs to — a camera's own pages, or a recipe family it
 * holds. `null` for the control room, the parts archive and the off-feed narrative.
 * @param {string} id content collection id, e.g. `forge/authoring-a-candy`, `recipes/check/vnc`
 */
export function cameraFor(id) {
  const [head, second] = id.split('/');
  if (head === 'recipes') return cameras.find((c) => c.recipes.includes(second)) ?? null;
  return cameras.find((c) => c.id === head) ?? null;
}

/**
 * Fail closed on coverage: every recipe family on disk belongs to exactly one camera, and no
 * camera names a family that does not exist. A new marketplace family therefore stops the
 * build instead of silently vanishing from the sidebar.
 * @param {string[]} onDisk the directory names under src/content/docs/recipes/
 */
export function assertRecipeCoverage(onDisk) {
  const owners = new Map();
  for (const c of cameras) for (const r of c.recipes) owners.set(r, [...(owners.get(r) ?? []), c.id]);
  const problems = [];
  for (const dir of onDisk) {
    const o = owners.get(dir) ?? [];
    if (o.length !== 1) problems.push(`recipes/${dir} is assigned to ${o.length ? o.join(', ') : 'no camera'}`);
  }
  for (const r of owners.keys()) if (!onDisk.includes(r)) problems.push(`a camera names recipes/${r}, which does not exist`);
  if (problems.length) throw new Error(`cameras.mjs recipe coverage — ${problems.join('; ')}. Assign each recipe family to exactly one camera.`);
}

/** A recipe CARD is a skill page, `recipes/<family>/<skill>`; deeper ids are its detail pages. */
export const isRecipeCard = (id) => id.startsWith('recipes/') && id.split('/').length === 3;
