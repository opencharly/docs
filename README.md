# opencharly/docs

The documentation site for [OpenCharly](https://github.com/opencharly/charly) — the hive
coding tool for you and your agents. Published at **[opencharly.ai](https://opencharly.ai)**.

Built with [Starlight](https://starlight.astro.build/) on Astro, deployed by Cloudflare Pages on
every push to `main`.

The site follows its sources: [`deploy.yml`](.github/workflows/deploy.yml) checks and builds what this
repo holds and publishes it. No other repository's commit is recorded here.

## Half of this repo is generated

The site has two halves, and they are maintained very differently.

**Hand-written** — the pages a website needs and a repository does not have:

```
src/content/docs/start/    install, quickstart
src/content/docs/build/    your own candy, virtual machines, Kubernetes, plugins, the words
src/content/docs/work/     agents, the hive, who decides, the CLI, troubleshooting
src/content/docs/ideas/    why charly works this way
```

**Generated** — everything that already exists in another opencharly repository, projected rather than
copied, because a copy drifts:

```
src/content/docs/index.md               charly's README.md (the home page)
src/content/docs/<name>.md              one page per root document of opencharly/opencharly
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
2. Here, run the generator. It clones the newest state of all sources into the directory you name and
   writes the pages:

   ```bash
   bash .github/docs-corpus/regenerate.sh /var/tmp/docs-sources
   ```

3. Open a pull request with everything it wrote. The deploy workflow runs the same script and fails
   unless the result is the same.

A pull request that changes only hand-written pages needs none of this.

The home page is one of the generated ones — it is projected from charly's `README.md`. To
change the front page, change the README.
