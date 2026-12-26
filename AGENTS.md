# AGENTS.md — opencharly/docs

The standalone documentation site for OpenCharly, published at **opencharly.ai**.
Starlight on Astro, deployed by Cloudflare Pages; the repo's generation workflow
is the SOLE owner of generation, build and publish. The repo pins the
[opencharly/charly](https://github.com/opencharly/charly) source by a CI-time
commit and the
[opencharly/marketplace](https://github.com/opencharly/marketplace) corpus as a
submodule.

Canonical files:

- the repo's generation workflow (`.github/workflows/`) — the SOLE owner of
  generation, the drift gate and the Cloudflare Pages deploy; the pinned charly
  and umbrella commits live there, in its own `env:` block.
- `astro.config.mjs` — the Starlight config; its sidebar `link:` targets are
  resolved against the emitted routes by generation (a dead one fails the run).
- `.github/docs-corpus/releases.tsv` — the release lock: the release of each documented
  repository, one `<repository path><TAB><tag>` row each. A regeneration reads it and
  resolves no tag from the network; it is rewritten only by the refresh act below.
- `package.json` — the Astro/Starlight toolchain and the `astro build` script.
- `src/hive.mjs` — the one manifest of the site's structure (the stages and their pages);
  `STYLE.md` is the standard for the path, the shape of a page and the look.
- `src/content/docs/{start,ideas,work,build}/` — hand-authored pages. The directory is a page's
  address; its stage is in `src/hive.mjs`.
- `assets/brand/` — the supplied brand sheets, and `crops.json`, the figures the site cuts from them.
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
  WCAG AA, and every drawing of Charly against its original. Both take `--self-test`.
- `python3 .github/scripts/check_dependency_advisories.py` — the
  dependency-advisory gate. It audits the tree the committed lockfile resolves
  (the same tree `npm ci` installs) and FAILS on a known advisory in the
  **production** tree or the **dev** tree. The generation workflow runs it, its
  self-test, and the mutation harness that proves the self-test can fail.
- The merge gate is the **org-wide** `charly/pr-validator` (required check
  `validate / validate`, defined in `opencharly/.github`); this repo carries no
  per-repo candy gate.
- The repo's generation workflow runs the full pipeline on every push to `main`
  and every PR: clone the pinned charly, build the binary, regenerate the
  generated half, FAIL on any drift, build Astro, deploy. A drift failure means a
  regeneration must land.
- The workflow also **REPORTS each pinned input's currency** — whether the
  pinned `marketplace` commit, the pinned `charly` commit and the pinned
  umbrella commit are behind their producers' merged mains. It is reported,
  never failed: a pin that is behind is an advance available now, and the
  remedy is a regeneration PR that bumps the pin, not a gate. The drift gate
  cannot see this on its own — the PINNED sources regenerate their own (old)
  pages perfectly, so a stale pin is invisible to it. The two CI-time commits
  are recorded once, in the workflow's own `env:` block, which both the clone
  step and the report read (`.github/scripts/check_pin_currency.sh`); the
  report's own fixtures are `.github/scripts/test_check_pin_currency.sh`.

## Modify this repo

- Hand-authored pages (`start/`, `ideas/`, `work/`, `build/`) are edited here directly, in the
  shape `STYLE.md` gives a page of that stage.
- A refresh of the release lock is a regeneration PR: run the generator with
  `--releases .github/docs-corpus/releases.tsv --refresh-releases` (it resolves the newest
  release of each documented repository, rewrites the lock with exactly the repositories the
  run needed, and writes the pages those releases change), and commit both.
- Generated pages are never edited here: `index.md` projects the charly
  `README.md`; every other root-level page projects one `*.md` at the umbrella root; `reference/**` projects the pinned charly checkout; `recipes/**`
  projects the marketplace corpus. Edit the source, then land a regeneration PR
  here that bumps the pinned charly commit — the pinned umbrella commit, for a
  narrative change, and the pinned `marketplace` commit, for a corpus change —
  and carries the regenerated pages.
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
