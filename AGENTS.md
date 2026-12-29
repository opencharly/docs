# AGENTS.md — opencharly/docs

The standalone documentation site for OpenCharly, published at **opencharly.ai**.
Starlight on Astro, deployed by Cloudflare Pages; the repo's deploy workflow is the SOLE owner of
check, build and publish. Half of the pages are generated from other opencharly repositories. This
repo records no commit of them: it follows their default branches.

Canonical files:

- the repo's deploy workflow (`.github/workflows/`) — the link check, the comparison of changed
  generated pages and the Cloudflare Pages deploy.
- `astro.config.mjs` — the Starlight config.
- `.github/docs-corpus/regenerate.sh` — writes the generated pages from the newest state of their
  sources; the workflow and a person run the same script.
- `package.json` — the Astro/Starlight toolchain and the `astro build` script.
- `src/hive.mjs` — the one manifest of the site's structure (the stages and their pages);
  `STYLE.md` is the standard for the path, the shape of a page and the look.
- `src/content/docs/{start,ideas,work,build}/` — hand-authored pages. The directory is a page's
  address; its stage is in `src/hive.mjs`.
- `public/brand/` — copies of the drawings and icons the site shows. Their home is `opencharly/asset-charly`;
  `scripts/sync-brand.mjs` fetches them and lists them in `scripts/brand.json`.
- `src/content/docs/index.md`, one page per root document of the umbrella (`soul.md`,
  `hive.md`, …), `reference/**`, `recipes/**` — GENERATED pages (each carries a `DO-NOT-EDIT`
  header).
- `README.md` — user overview only; never agent guidance.

## Load these skills first (R0)

- `/charly-build:docs` — the `charly docs generate` verb that emits this site's
  generated half.
- `/charly-tools:docs-site` — the `docs-site` candy (the Astro toolchain) and the
  `check-docs` bed that builds and serves this site.
- `/charly-internals:marketplace` — when the change touches the skill corpus this site
  publishes.

## Build / validate / test

- `npm ci && npm run build` — the local Astro build.
  The npm is declared once, in `package.json` `engines`, and `.npmrc`'s `engine-strict` makes npm refuse to
  install or regenerate the lockfile under any other; the node is declared once, in `.node-version`, and
  carries the npm CI runs (`mise exec node@$(cat .node-version) -- npm ci`).
- `node scripts/check-mermaid.mjs` — after a build: fails on a mermaid fence shown as a code block
  (the `astro-mermaid` integration draws every fence in the browser) and on a large chunk that is
  not mermaid's engine.
- `node scripts/check-contrast.mjs` and `node scripts/check-brand.mjs` — the colours of both themes against
  WCAG AA, and every file in `public/brand/` against its checksum in `scripts/brand.json`. The second also needs a build, because
  it fails on a file that no page shows. Both take `--self-test`.
- `node scripts/check-structure.mjs` — after a build: the home page, the label above each title and the buttons to the
  previous and next page follow `src/hive.mjs`. It takes `--self-test`.
- `python3 .github/scripts/check_dependency_advisories.py` — the
  dependency-advisory gate. It audits the tree the committed lockfile resolves
  (the same tree `npm ci` installs) and FAILS on a known advisory in the
  **production** tree or the **dev** tree. The deploy workflow runs it, its
  self-test, and the mutation harness that proves the self-test can fail.
- The merge gate is the **org-wide** `charly/pr-validator` (required check
  `validate / validate`, defined in `opencharly/.github`); this repo carries no
  per-repo candy gate.
- `python3 .github/scripts/check_links.py dist` — after a build: fails on a link of the finished site
  that leads to no page, file or anchor, or that has no name. It takes `--self-test`.
- The deploy workflow runs on every push to `main` and every PR: the checks above, the Astro build,
  the deploy. On a PR that changes a generated page it also runs `regenerate.sh` and FAILS unless the
  committed pages are exactly what the generator writes (`check_drift.sh`). A PR that changes no
  generated page runs no generator.

## Modify this repo

- Hand-authored pages (`start/`, `ideas/`, `work/`, `build/`) are edited here directly, in the
  shape `STYLE.md` gives a page of that stage.
- Generated pages are never edited here: `index.md` projects the charly `README.md`; every other
  root-level page projects one `*.md` at the umbrella root; `reference/**` projects the charly
  repository; `recipes/**` projects the marketplace corpus. Edit the source. Once it has merged, run
  `bash .github/docs-corpus/regenerate.sh` and land everything it writes in one PR:
  when a source moves before that PR merges, run it again.
- The home page has two parts: `src/components/Hero.astro`, edited here, and below it the generated
  text of the charly `README.md`.

## Landing

- PR-only. Every change lands through a pull request; the org-required
  `charly/pr-validator` validates the diff and body and arms native auto-merge on
  PASS. Direct pushes to `main` are blocked.
- History is `git log`: the squash commit carries the PR's title and body, at the
  CalVer tag `tag-on-merge` mints.
- The authoritative rulebook is the umbrella `AGENTS.md` in
  `opencharly/opencharly` and `charly/AGENTS.md` in the charly repo. Do not
  restate its rules here.
