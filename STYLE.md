# OpenCharly website style guide

> This document governs the Astro/Starlight site at https://opencharly.ai: how it looks, how it is
> structured, and how it speaks. Canonical artwork: the supplied OpenCharly assetboard.

## Design identity

OpenCharly is **the hive coding tool for you and your agents.** The website is that hive's
front door. A hive is several independent sessions sharing one backlog as one record, with one
owner per work item; each hive runs itself, and many hives make one family (GUIDANCE.md, *hive*
and *The hive image*). The site is built the same way: **every
page is a cell, and cells sit in combs.** A comb is a group of pages that do the same thing for the
reader.

The visual language is **graphite and honey**: a dark, quiet floor, hairlines, mono labels,
hexagons as the mark of a cell, and honey-amber for what you can act on. The only warm light on the
page is the original artwork, shown on a black plate.

The metaphor lives in the chrome, the why-pages and the pages generated from the READMEs (the
home page among them), and only the pictures GUIDANCE.md's *The hive image* lists, each paired
with the product word it stands for. The how-pages — the reference, the recipes — keep the plain
words. The words of the product are exactly the words the guidance page defines
(candy, box, candybox, plan, check bed, target, keeper): no page renames a product word to fit the
hive. The tone is friendly, curious and warm: a bee pun now and then is welcome, and may play on a
product word (beekeepers really do feed their bees candy), but never renames one. No page uses the
words GUIDANCE.md's tone rules exclude, *queen* among them, or reaches for an assimilating
collective, even to deny it.

## The hive

The site's structure is written down once, in `src/hive.mjs`: the sidebar, the comb header, the
comb overview pages and the home page's honeycomb all read it.

A comb has a **depth**, the three depths of GUIDANCE.md (*Which page teaches what*):

| Depth | The reader | Combs |
| --- | --- | --- |
| **Do first** (the door) | does something that works before reading why it is safe | Start here |
| **Why** | learns the reasons and the idea | Who we are, the vision, how charly is taught, what it is reacting to; Why it works this way |
| **How** | needs the rules and the measured configuration | The hive at work; Build and ship; the rulebook and architecture; the host references; the reference |

| Surface | What it is | Where it lives |
| --- | --- | --- |
| **Home** | the main plate, the welcome, the honeycomb of the four hand-written combs, the counts | `src/components/Hero.astro` (body generated from `charly/README.md`) |
| **Comb** | one hand-written group of pages: Start here, Why it works this way, The hive at work, Build and ship | one entry in `src/hive.mjs`, one sidebar group, one content directory |
| **Overview** | a comb's first page: what the comb is for and its cells in reading order | `src/content/docs/<comb>/index.mdx` + `src/components/CombHub.astro` |
| **Cell** | one page of a comb | `src/content/docs/<comb>/<page>.md`, listed in the comb's `pages` |
| **Documents** | every `*.md` at the umbrella root, one generated page each | the generated half of the content tree |
| **Reference** | the CLI, candies, boxes, plugins, the provider index and the recipe cards | `reference/**`, `recipes/**` (generated) |

Rules:

- **A new hand-written page is a cell of the comb that fits its depth**, listed in that comb's
  `pages`. A new comb is a new entry in `src/hive.mjs` with an illustration.
- **A page teaches at one depth.** A door page does something and explains each word on first use;
  a why page argues and does not walk through commands; a how page states rules and does not
  argue. Where a page needs another depth it points to it.
- Sidebar entries for hand-written pages are `slug:` items (Starlight fails the build on a slug with
  no page). Entries for generated documents are literal `link:` targets, which the generator's
  sidebar gate resolves against the pages it emits.
- A page that moves takes a new address; every in-site link is updated in the same change and the
  generator's link gate fails on one left behind. No redirect is kept.

## Logo, mascot and illustrations

Use the original gold crown with coloured droplets and the original OpenCharly wordmark. **Never
redraw the logo as flat SVG geometry.** The supplied Charly illustrations are the canonical
mascot (cream armour, copper mechanisms, black faceplate, amber eyes), so keep their proportions
and materials.

Artwork is **framed, never altered**:

- The crown and wordmark sit on a black plaque with an amber corner tick (`SiteTitle`), black inside
  in both shifts because the crops carry a black ground.
- The hero scene is the home page's main plate; the waving mascot sits beside the welcome.
- Each of the nine family illustrations belongs to one comb or home cell. It is shown at its native
  size on a black plate (hexagon-clipped on the home page), because these crops are small
  reference-board pixels and are never enlarged.
- "A kinder internet" stays as the signature on the main plate.

## Palette

| Token | Night shift (default) | Day shift | Purpose |
| --- | --- | --- | --- |
| Canvas | `#0A0C0F` + faint 32px grid | `#F4F6F8` + light grid | page background |
| Nav / sidebar | `#0F1216` | `#FFFFFF` / `#EEF1F4` | chrome |
| Panel | `#161A20` | `#FFFFFF` | cards, counts |
| Hairline | `#2A313B` | `#C9D1DB` | borders |
| Text | `#E6E9EE` | `#11151B` | body |
| Honey amber | `#FFB020` | `#8F5400` | links, focus, primary button, hexagons |
| Info cyan | `#22D3EE` | `#0E7490` | note asides |
| OK / Danger | `#34D399` / `#F87171` | `#047857` / `#B91C1C` | tip and danger asides |
| Crown gold | `#D4AF37` | same | only next to the logo |

The nine family colours are kept exactly (`--oc-family-*`). They mark and index; they are never
page backgrounds. Derived colours are implementation choices, not new brand swatches. Every text
and UI pair meets WCAG AA (4.5:1 for body text, 3:1 for large text and UI), and
`scripts/check-contrast.mjs` proves it.

## Typography

**Space Grotesk** for headings and the hero, **Inter** for body text and UI, and **JetBrains
Mono** for code, labels, eyebrows and table headers. All three load through Starlight's `head`
entries. Mono labels are uppercase with wide tracking. No serif anywhere.

## Interface vocabulary

| Element | Use |
| --- | --- |
| **Plate** (`.oc-plate`) | the black frame around every artwork |
| **Comb label** (`PageTitle`) | above every title: `⬢ BUILD AND SHIP › HOW` (Reference or Document outside the combs) |
| **Cell** (`.oc-cell`, `.oc-cells`) | the cards on the home page and on comb overviews |
| **Hexagon** (`.oc-hex`) | the mark of a cell, in the comb label and the eyebrows |
| **Glow** (`.oc-cell-head`) | a soft light behind the title block; everything else stays dark |
| **Dash** | the thin amber dash under the header |
| **Asides** | note = cyan, tip = green, caution = amber with a hazard edge, danger = red |
| **Counts** | the numbers on the home page. **A displayed number is always computed from the content collection at build time, never typed.** |

## Voice

- **Say what charly is, and why, in the words GUIDANCE.md defines.** A page uses one word for one
  thing: *keeper* for whoever answers for a project, a host or a deployment (never operator or
  maintainer), *agent* for a mind made by training and *person* for a mind that was born (never
  model or human), *charly* in lower case.
- **Do first, explain after; say the limit with the promise.** "Break it safely" is true of a
  target marked `disposable: true` and false of a production host; a page says both halves in the
  same place.
- **Warm, direct, a little cheeky** when the moment allows it, never instead of the answer. Candy
  nouns are product words and stay. Imagery from kitchens and confectionery is not used in prose.
- **Quotes stay quotes.** The tenet blockquotes on idea pages quote VISION.md verbatim. A quote is
  changed only by changing its source.
- Each hand-written page opens with one italic line that says what the page is for.
- No page ranks a person against an agent, or gives one of them a lesser version of the same
  instructions.

## Motion and accessibility

- Motion is CSS-only, slow and decorative; every decorative layer is `aria-hidden` or a
  pseudo-element.
- `prefers-reduced-motion` stops all of it. Print hides the decorative layers.
- **Night shift is the default.** An unset preference renders dark regardless of the OS scheme
  (`ThemeProvider`/`ThemeSelect` overrides). A choice made in the picker (Default · Night · Day)
  is stored and wins.

## Website rules

- Keep navigation, search, code blocks and generated reference pages intact.
- Do not edit a generated page by hand: `index.md`, the documents of the umbrella root, `reference/**`
  and `recipes/**` carry a `DO-NOT-EDIT` header. The home body comes from `charly/README.md`.
- Avoid neon gradients, glassmorphism, stock robot icons and generic SaaS blobs.
- Use responsive raster formats for illustrations. SVG is only for authentic source vectors or
  simple functional UI symbols, never for a redraw of the official logo.

## Implementation and source limits

`src/styles/opencharly.css` defines the tokens, the Starlight colour mapping, the canvas, the
interface vocabulary, focus, reduced motion and print. The component overrides are `Hero`,
`SiteTitle`, `PageTitle`, `ThemeProvider` and `ThemeSelect`; `CombHub` is a site component.
Starlight retains its navigation, search, sidebar, pagination, code controls and the generated
documents.

The keeper approved extraction from the flattened **1774 × 887 RGB assetboard**.
`assets/brand/assetboard.png` is the sole source copy. The dimensions printed inside the board
describe unavailable originals; they are not the dimensions or transparency of these supplied
pixels. All extracted assets preserve the black background. Do not remove it with colour keying,
redraw the logo, or enlarge the source and imply added detail.

Run `node scripts/extract-brand.mjs` after `npm ci` to reproduce `public/brand/`. The script is the
canonical crop manifest, with pixel coordinates excluding printed filenames, family labels and
swatches. It exports:

- Crown (216 × 178), wordmark (462 × 88), the main-plate hero (826 × 300) and the waving mascot
  (305 × 291) as WebP.
- Nine family illustrations (190 × 152; packaging 184 × 152) as WebP, with HTML labels supplied
  separately for accessibility.
- Smaller 400px and 640px hero variants, without upscaling.
- Opaque 16px, 32px, 48px and 180px PNG favicons from the crown. Padding accommodates the crown's
  original aspect ratio.
- A 1200 × 630 PNG social card composed from native-size crops on black, without enlarging their
  pixels.

The hero is capped at its source width, the mascot at 190 CSS pixels, family artwork at its native
width, and the header wordmark below its native dimensions. These are intentionally compact web
assets from a reference board. Future higher-resolution source art should replace the canonical
board and the crop manifest together.

## Quality bar

The site includes plain English labels (search, theme picker) and a custom recovery page built with
StarlightPage. The recovery route owns the 404 output, links home and to installation, and is
excluded from search indexing.

Check WCAG AA contrast (`node scripts/check-contrast.mjs`), keyboard and focus states, both shifts,
mobile layouts, 200% zoom, reduced motion, reproducible asset extraction and
`npm ci && npm run build`. Verify the favicon and social metadata in the built HTML. Generated
content stays owned by its generation workflow, and the repository's PR-only validation policy is
kept.
