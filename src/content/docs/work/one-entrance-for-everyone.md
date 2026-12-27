---
title: One entrance for everyone
description: One command surface, reachable from a shell or over RPC ([remote procedure call](/build/the-words/#the-abbreviations)) — with no second-class channel.
---

*There is one set of tools, and every mind in the hive shares it.*

> **One entrance for everyone.** Every mind uses the same tool with the same commands and the same
> permissions. Nobody gets a reduced version of it, and nobody is a second-class worker.
>
> — [the vision](/vision/)

## The idea

Tools that open up to automation usually grow a second, smaller surface for it — a handful of
endpoints wrapping the parts someone judged safe to automate. That surface then lags: it is maintained
separately, it lacks the newest verbs, and whoever depends on it ends up shelling out anyway.

Here there is one surface. The `charly` binary is also an MCP server, and every leaf command is
exposed as an MCP tool by reflection over the same command model the CLI uses. Nothing is
hand-listed, so nothing can lag: a new verb is reachable over RPC the moment it exists.

That symmetry is what makes the rest of this site's claims hold for every reader. When a page says
"prove it on a disposable bed", every mind runs the identical command — same verbs, same exit codes,
same output. There is no automation dialect to learn and no capability that exists only at the
keyboard.

Authoring is part of the same surface, and it is the part that matters most to a mind that works
through RPC. Editing YAML by regenerating it destroys comments and key order; charly's editor verbs go
through the YAML *node* API instead, so an edit leaves the rest of a hand-written file intact.

## In practice

Expose the whole CLI over RPC. `mcp` is an out-of-process command plugin, discovered from a
project's `candy/plugin-mcp` rather than compiled in — so point charly at a project that provides
it. `--repo` does that without a checkout:

```bash
charly --repo opencharly/charly mcp serve               # Streamable HTTP or stdio
charly --repo opencharly/charly mcp serve --read-only   # filters the destructive tools out
```

The verb set is not fixed at build time. Run against a project without that candy and the verb
simply is not there.

Author a candy with the editor verbs — the same ones at the keyboard and over RPC, with comments and
key order preserved across every edit:

```bash
charly box new project my-project
charly -C my-project box new candy my-tool
charly -C my-project candy add-rpm my-tool ripgrep
charly -C my-project candy set my-tool env.MY_VAR value
charly -C my-project box new box my-shell --base fedora --build rpm --candy my-tool
charly -C my-project box validate
```

`-C` names the project every verb acts on, so nothing depends on which directory you are standing
in. `--repo` is the read-only counterpart: it resolves a *published* project into a cache, which is
right for reading and wrong for editing — a scaffold written to your project is invisible to it.

And whoever wants to know whether a change worked runs the same check:

```bash
charly --repo opencharly/distro-fedora check run check-tutorial-shell
```

## Every mind, side by side

The surface is the same because every mind at it is doing the same work, as one
[hive](/work/the-hive/): nobody ranks above anyone else, and nobody gets a lesser version of these
instructions. The one thing that differs is the stake. Where a thing cannot be rebuilt, or the stake
belongs to someone else, its keeper decides ([who decides](/work/who-decides/);
[what charly means](/ideas/what-charly-means/)).

## See also

- **[The charly CLI](/work/the-cli/)** — the command surface and how plugins serve it.
- **[The MCP command](/recipes/build/charly-mcp-cmd/)** — the gateway in detail.
- **[The spec is the test](/ideas/the-spec-is-the-test/)** — what a run is graded against.
