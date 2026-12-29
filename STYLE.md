# OpenCharly website style guide

> The standard for the site at https://opencharly.ai: the path a reader takes, the shape of a page,
> and the look. What to teach and which words to use is [GUIDANCE.md](https://github.com/opencharly/opencharly/blob/main/GUIDANCE.md);
> why it is taught in this order is [TEACHING.md](https://github.com/opencharly/opencharly/blob/main/TEACHING.md).

## The path

The site is one path in five stages: **Start**, **Build**, **Work together**, **Why** and **Look up**. A reader can
stop after any stage and has something useful. `src/hive.mjs` holds the stages, what a reader can do after each, and
the order of their pages. The menu, the label above a title, each stage's overview and the home page read it. Rules:

- A new hand-written page goes into one stage, in the place where a reader needs it.
- A page keeps its address when it moves to another stage.
- The home page shows Charly, four steps and the five stages. The generated README stays closed below them.
- Only *Start* is open in the menu.

## The shape of a page

**A lesson** (Start, Build, Work together) has these parts, in this order:

1. One italic line that begins with "Afterwards": what the reader will be able to do or will know.
2. `## Try it`: the smallest command that works, with its real output.
3. `## What happened`: an explanation of just that, and nothing more.
4. `## Where this stops`: the limit, on the same page as the promise.
5. `## More detail`: closed `<details>` sections, each titled with the reader's question or situation.
6. `## Next`: one link.

**A why-page** argues: *The idea*, *In practice*, where it stops, one next link.
**A reference page** is complete and dry.

Rules for all of them:

- Every command has been run as it stands on the page. A page about using charly needs the released program and
  nothing else; one about working on charly says what it needs. An output is pasted, never invented; `…` stands for
  lines left out.
- A page explains a product word where a reader first needs it, and brings in few at once. Which words the product
  has, and which it does not use, is DESIGN.md's table of terms.
- Removing a detail from the open part of a page means moving it into a closed section or to the page that
  owns it. Nothing gets lost.

## The voice

- Short sentences, common words, no filler. Friendly, never instead of the answer.
- The name goes with **one** line: "The hive coding tool". The word *hive* appears where it says something,
  never as decoration.
- Bee pictures in words belong on the home page, in the frame of the site and on why-pages. Lessons and
  reference use plain words. No picture renames a product word.

## Charly

Charly is a flat cartoon bee: honey yellow, dark outline, relaxed eyes, quite sure of itself. The face is the same
in every pose: open eyes with large pupils, drawn as soft ovals and never as perfect circles. Only the sixteen
expressions, the files named `mood-…`, show another one, because that is what they are for. The wings are
**nearly hexagons**: a nod to the most efficient shape there is, drawn by hand and not constructed. Keep their
corners; never round them off and never make them regular. There are two of them, of one size, and both grow out of the
back between the shoulders. What a prop covers stays covered; no wing floats beside the body to be seen.

- [`opencharly/asset-charly`](https://github.com/opencharly/asset-charly) is the home of the brand: the supplied sheets, every
  pose and expression, the logo, the icons and the 3D model, with the scripts that make and check them. Change a drawing there.
- `public/brand/` holds copies of the files this site shows, and no others. `node scripts/sync-brand.mjs` overwrites
  them with the originals, and `node scripts/sync-brand.mjs wave` adds the drawing `wave`, for a page to show as
  `<img src="/brand/wave.svg" alt="">`. The copies are up to date when the script leaves `git status` as it is.
- After a build, `node scripts/check-brand.mjs` fails on a copy that is not the listed original, and on one that no page shows.
- Every pose and every expression in `asset-charly` is there to use. Each stage has its own on this site, and on a
  lesson *Try it* and *Where this stops* have a small one. Everywhere else, no picture is better than one that says nothing.
- The logo is the supplied lettering with its honey underline. It takes the text colour of the theme.
- The hive icons are the eight area hives. A hive named after another project gets none, because that project's logo is not ours.

## The look

| | Cream | Charcoal |
|---|---|---|
| Page, panel | `#FFF9F0`, `#F9EBD7` | `#1C191A`, `#2A2627` |
| Text | `#2A2627` | `#F9EBD7` |
| Links, focus | `#8A4B00` | `#FDB515` |
| Main button | `#FDB515` with `#2A2627` text | the same |

- The theme follows the reader's system; the picker overrides it.
- Honey `#FDB515` and amber `#F79400` are fills. On cream they are too light for text.
- **Inter** for text, **JetBrains Mono** for code and small labels.
- Round corners, one thin outline, honey underlines. No gradients, glows or shadows.
- Motion is small and decorative, and stops when the reader's system asks for reduced motion.

## Before a change lands

`npm run build`, then `node scripts/check-structure.mjs`, `node scripts/check-contrast.mjs`,
`node scripts/check-brand.mjs`, `node scripts/check-mermaid.mjs` and `python3 .github/scripts/check_links.py dist`. Look at the changed pages at
390 and 1440 pixels, in both themes, with the keyboard only and at 200 % zoom. Give each changed lesson to a reader
who has not seen it, and let them do it.

Generated pages (`index.md`, the root documents, `reference/`, `recipes/`) are never edited here: their sources
own them.
