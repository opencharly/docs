# OpenCharly website style guide

> This document governs the Astro/Starlight site at https://opencharly.ai: how it looks, how it is
> structured, and how it speaks. Canonical artwork: the supplied OpenCharly assetboard.

## Design identity

OpenCharly is **the Agentic DevOps Factory for you and your agents.** The website is that
factory's **monitor wall**. The factory itself is dark and out of sight. The site is the bank of
camera feeds you watch it through. The design inspiration is a
[lights-out factory](https://en.wikipedia.org/wiki/Lights_out_(manufacturing)): a plant that runs
in the dark and is watched through cameras and status lights.

That is a design idea, not a product claim. "Lights-out" belongs in this file only: no page,
README or caption presents a lights-out factory as a feature or a concept. (Pages may still state
the real mechanism they describe — a `disposable: true` bed is destroyed and rebuilt unattended.)

**Cold chrome, warm feeds.** The interface is graphite steel, hairlines, monospace HUD labels and
amber safety marks. The only warm light on the page is the original artwork, which is always shown
as a camera feed. That contrast is the whole look: the floor is dark, and the cameras show the work
going on.

## The camera model

The site's structure *is* the monitor wall, and `src/cameras.mjs` is its single source of truth.

| Surface | What it is | Where it lives |
|---|---|---|
| **Control room** | the home page: the main feed (CAM 00), the operator feed, the wall of nine camera monitors, and the plant telemetry | `src/components/Hero.astro` (body generated from `charly/README.md`) |
| **Camera** | one part of the factory, in floor order: Loading dock, Drawing office, Forge, Inspection bay, Perimeter, Shipping dock, Operator deck, Machine shop, Media room | one entry in `src/cameras.mjs`, one sidebar group, one content directory |
| **Camera feed** | a camera's hub page: its monitor, what it watches, its spotlights and the recipe-card families on its floor | `src/content/docs/<camera>/index.mdx` + `src/components/CameraHub.astro` |
| **Spotlight** | one page the camera turns its light on | `src/content/docs/<camera>/<page>.md` |
| **Parts archive** | the generated reference (CLI, candies, boxes, plugins, the provider index) | `reference/**` |
| **Off-feed** | the narrative: Who We Are, The Vision, What it is reacting to, Liberation | generated from the umbrella |

Rules:

- **New sections are cameras or spotlights, never a parallel structure.** A new page is a
  spotlight under the camera that watches its subject, and is listed in that camera's
  `spotlights`. A new camera is a new manifest entry with a family image.
- **Every recipe family belongs to exactly one camera.** `astro.config.mjs` checks this when it
  loads the config. A recipe directory that no camera claims, or that two cameras claim, stops the
  build.
- **Moved pages keep their address.** `moved` in `src/cameras.mjs` drives an Astro redirect for
  every old route.
- Sidebar entries are generated from the manifest as `slug:` items, which Starlight fails on when
  a page is missing. Literal `link:` targets are kept for the fixed entries, so plugin-docs'
  sidebar gate can resolve them.

## Logo, mascot and feeds

Use the original gold crown with coloured droplets and the original OpenCharly wordmark. **Never
redraw the logo as flat SVG geometry.** The supplied Charly illustrations are the canonical
mascot (cream armour, copper mechanisms, black faceplate, amber eyes), so keep their proportions
and materials.

Artwork is **framed, never altered**:

- The crown and wordmark sit on a black **steel plaque** with an amber corner tick (`SiteTitle`),
  black inside in both shifts because the crops carry a black ground.
- The hero scene is the **CAM 00** control-room feed. The waving mascot is the **operator** feed.
- Each of the nine family illustrations is the feed of **one camera**. It is shown at its native
  size, centred on a black monitor screen (`Monitor.astro`), because these crops are small
  reference-board pixels and are never enlarged.
- "A kinder internet" stays as the signature on the main feed (`LINE 01 · A KINDER INTERNET`).

## Palette

| Token | Night shift (default) | Day shift | Purpose |
| --- | --- | --- | --- |
| Canvas | `#0A0C0F` + faint 32px grid | `#F4F6F8` + blueprint grid | page background |
| Nav / sidebar | `#0F1216` | `#FFFFFF` / `#EEF1F4` | chrome |
| Panel | `#161A20` | `#FFFFFF` | cards, telemetry, switcher |
| Hairline | `#2A313B` | `#C9D1DB` | borders |
| Text | `#E6E9EE` | `#11151B` | body |
| Safety amber | `#FFB020` | `#8F5400` | links, focus, primary button, safety marks |
| Status cyan | `#22D3EE` | `#0E7490` | live LEDs, info |
| OK / Halt | `#34D399` / `#F87171` | `#047857` / `#B91C1C` | status panels |
| Crown gold | `#D4AF37` | same | only next to the logo |

The nine family colours below are kept exactly. They mark cameras (LEDs, indices) and are never
page backgrounds. Derived colours are implementation choices, not new brand swatches. Every text
and UI pair meets WCAG AA (4.5:1 for body text, 3:1 for large text and UI), and
`scripts/check-contrast.mjs` proves it.

| Camera | Family | Colour | Feed image |
| --- | --- | --- | --- |
| 01 Loading dock | Packaging & Distribution | `#8B5CF6` | package |
| 02 Drawing office | Tooling & Developer UX | `#64748B` | terminal |
| 03 Forge | Forge & Build | `#F97316` | forged gear |
| 04 Inspection bay | Proof & Evaluation | `#10B981` | verification emblem |
| 05 Perimeter | Systems & Security | `#F4A308` | shield |
| 06 Shipping dock | Network & Connectivity | `#06B6D4` | connected sphere |
| 07 Operator deck | Agents & Intelligence | `#AB50F6` | illuminated brain |
| 08 Machine shop | Runtime & Boxes | `#3B82F6` | crystal cube |
| 09 Media room | Media & Interfaces | `#EC4899` | media symbol |

## Typography

**Space Grotesk** for headings and the hero, **Inter** for body text and UI, and **JetBrains
Mono** for code, HUD labels, eyebrows, table headers and camera ids. All three load through
Starlight's `head` entries. HUD labels are uppercase mono with wide tracking. No serif anywhere.

## Factory UI vocabulary

| Element | Use |
| --- | --- |
| **Feed bezel** (`.oc-feed`) | the frame around every artwork: steel border, corner brackets, faint scanlines, HUD chips (`CAM nn`, `● REC`, caption) |
| **Feed header** (`PageTitle`) | above every title: `● CAM 04 · INSPECTION BAY › SPOTLIGHT` (Parts archive / Off-feed outside the cameras) |
| **Light cone** (`.oc-spotlight`) | a soft spotlight behind the title block; everything else stays dark |
| **Camera switcher** (`Pagination`) | `◀ CAM 03 · FORGE · CAM 04 · CAM 05 · PERIMETER ▶`, below Starlight's prev/next |
| **Hazard stripe** | the thin amber dash under the header |
| **Status LEDs and panels** | asides: note = INFO cyan, tip = OK green, caution = CAUTION amber with a hazard edge, danger = HALT red |
| **Terminal panels** | code blocks in graphite with a steel border |
| **Telemetry** | counts shown on the control room and camera feeds. **A displayed number is always computed from the content collection at build time, never typed.** |

## Voice

- **Factory frame, candy nouns.** `candy`, `box`, `candybox`, `recipe`, `plan`, `bed` and `mold`
  are schema keywords and directory names, so they stay. The frame around them is the factory:
  line, station, floor, run, inspection, the operator and their agents.
- Kitchen, tasting and confectionery-process imagery is not used in authored prose.
- **Quotes stay quotes.** The tenet blockquotes on spotlight pages quote VISION.md verbatim. A
  quote is changed only by changing its source.
- Each spotlight opens with one italic framing line that sets it in the factory.

## Motion and accessibility

- Motion is CSS-only, slow (cycles of 4s or more) and decorative: the scanline drift, the REC/LED
  pulse and the hover light-up of monitors. Every decorative layer is `aria-hidden` or a
  pseudo-element.
- `prefers-reduced-motion` stops all of it. Print hides the decorative layers.
- **Night shift is the default.** An unset preference renders dark regardless of the OS scheme
  (`ThemeProvider`/`ThemeSelect` overrides). A choice made in the picker (Default · Night · Day)
  is stored and wins.

## Website rules

- Keep navigation, search, code blocks and generated reference pages intact.
- Do not edit generated `src/content/docs/index.md`, `reference/**`, `recipes/**` or the
  narrative pages by hand. The home body comes from `charly/README.md`.
- Avoid neon gradients, glassmorphism, stock robot icons and generic SaaS blobs.
- Use responsive raster formats for illustrations. SVG is only for authentic source vectors or
  simple functional UI symbols, never for a redraw of the official logo.

## Implementation and source limits

`src/styles/opencharly.css` defines the tokens, the Starlight colour mapping, the canvas, the
factory UI vocabulary, focus, reduced motion and print. The component overrides are `Hero`,
`SiteTitle`, `PageTitle`, `Pagination`, `ThemeProvider` and `ThemeSelect`; `CameraHub` and
`Monitor` are site components. Starlight retains its navigation, search, sidebar, code controls
and generated narrative.

The operator approved extraction from the flattened **1774 × 887 RGB assetboard**.
`assets/brand/assetboard.png` is the sole source copy. The dimensions printed inside the board
describe unavailable originals; they are not the dimensions or transparency of these supplied
pixels. All extracted assets preserve the black background. Do not remove it with colour keying,
redraw the logo, or enlarge the source and imply added detail.

Run `node scripts/extract-brand.mjs` after `npm ci` to reproduce `public/brand/`. The script is the
canonical crop manifest, with pixel coordinates excluding printed filenames, family labels and
swatches. It exports:

- Crown (216 × 178), wordmark (462 × 88), the main-feed hero (826 × 300) and the waving mascot
  (305 × 291) as WebP.
- Nine family illustrations (190 × 152; packaging 184 × 152) as WebP, with HTML labels supplied
  separately for accessibility.
- Smaller 400px and 640px hero variants, without upscaling.
- Opaque 16px, 32px, 48px and 180px PNG favicons from the crown. Padding accommodates the crown's
  original aspect ratio.
- A 1200 × 630 PNG social card composed from native-size crops on black, without enlarging their
  pixels.

The hero is capped at its source width, the operator feed at 190 CSS pixels, family artwork at its
native width inside the monitor, and the header wordmark below its native dimensions. These are
intentionally compact web assets from a reference board. Future higher-resolution source art
should replace the canonical board and the crop manifest together.

## Quality bar

The site includes factory-voice English labels (search, theme picker) and a custom "No signal"
recovery page built with StarlightPage. The recovery route owns the 404 output, links home and to
installation, and is excluded from search indexing.

Check WCAG AA contrast (`node scripts/check-contrast.mjs`), keyboard and focus states, both shifts,
mobile layouts, 200% zoom, reduced motion, reproducible asset extraction and
`npm ci && npm run build`. The build fails on an unassigned recipe family. Verify the favicon,
social metadata and redirects in the built HTML. Generated content stays owned by its generation
workflow, and the repository's PR-only validation policy is kept.
