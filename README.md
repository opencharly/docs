# opencharly/docs

The documentation site for [OpenCharly](https://github.com/opencharly/charly) — the hive
coding tool. Published at **[opencharly.ai](https://opencharly.ai)**.

Built with [Starlight](https://starlight.astro.build/) on Astro, deployed by Cloudflare Pages on
every push to `main`.

The site follows its sources: [`deploy.yml`](.github/workflows/deploy.yml) checks and builds what this
repo holds and publishes it. No other repository's commit is recorded here.

## Half of this repo is generated

The site has two halves, and they are maintained very differently.

**Hand-written** — the pages a website needs and a repository does not have:

```
src/content/docs/start/    install, quickstart, look up
src/content/docs/build/    your own candy, virtual machines, Kubernetes, plugins, the words
src/content/docs/work/     the shared tools, the hive, who decides, the CLI, troubleshooting
src/content/docs/ideas/    why charly works this way
```

[`src/hive.mjs`](src/hive.mjs) puts them in reading order, and [`STYLE.md`](STYLE.md) is the standard for
how a page teaches and how the site looks. The drawings and icons in `public/brand/` are copies from
[`opencharly/asset-charly`](https://github.com/opencharly/asset-charly), their home; a check fails on one that differs from its
listed original.

**Generated** — every page whose text already exists in another opencharly repository, projected rather than
copied, because a copy drifts:

```
src/content/docs/index.md               charly's README.md (the home page)
src/content/docs/<name>.md              one page per root document of opencharly/opencharly (VISION.md: vision.md)
src/content/docs/reference/cli/         one page per command word
src/content/docs/reference/candy/       every defined candy
src/content/docs/reference/box/         every defined box
src/content/docs/reference/plugin/      every plugin candy: providers, placement, CUE schema
src/content/docs/reference/providers.md  every reserved word → the plugin serving it
src/content/docs/recipes/               every skill in the standalone marketplace corpus
```

Every generated file carries a `DO-NOT-EDIT` header. **Do not edit them** — the next
regeneration overwrites the whole tree.

## Regenerating

1. Change the source (a candy's `description:`, a skill, a root document, charly's README) in its own
   repository and let that change merge.
2. Here, run the generator. It clones the default branches of all sources and writes the pages. You
   can run it again at any time:

   ```bash
   bash .github/docs-corpus/regenerate.sh
   ```

3. Open a pull request with everything it wrote. Because it changes generated pages, the deploy
   workflow runs the same script for it and fails unless the result is the same.

A change to a source reaches the site only this way. A pull request that changes only hand-written pages
runs no generator and needs no regeneration.

The home page has two parts: [`src/components/Hero.astro`](src/components/Hero.astro), written here, and
below it the text of charly's `README.md`, generated.
