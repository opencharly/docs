---
title: Rebuild beats patch
description: When a fresh box costs what a patch costs, patching the wrong design stops being the pragmatic choice.
---

*When charly can rebuild a box for the price of a patch, a wrong design starts over.*

> **Free to build new comb.** When a chamber itself is wrong — the wrong candies, a missing one,
> pieces that will not fit — the mind builds a fresh chamber instead of making do. A chamber is only a
> description, so building the right one from scratch costs no more than patching the wrong one, and a
> clean rebuild always beats a workaround.
>
> — [the vision](/vision/)

## The idea

Most workaround culture is an economic response to a real constraint. When rebuilding the place you
work in costs an afternoon, patching around a flaw is genuinely the rational choice — and the patches
accumulate into the thing everyone is afraid to touch.

Change the cost and the calculus inverts. A box here is a declarative candy list, and a candybox
is disposable by construction, so building the *right* box costs roughly what patching the wrong
one costs. Once that is true, the workaround stops being pragmatic and starts being simply worse:
it carries the flaw forward, and it makes the recipe describe something other than what is
running.

The rule that follows: when the composition is wrong — a missing candy, the wrong mix, two that do
not compose — change the recipe and rebuild. Do not paper over it inside the running box, because
a fix applied to a running candybox is a fix that disappears on the next rebuild while the recipe
still describes the broken thing.

This is the same instinct as [reproducible, not merely successful](/ideas/reproducible-not-merely-successful/),
from the other end. That page is about the recipe continuing to produce the same box; this one is
about the recipe remaining the *only* description of it.

## In practice

Add the missing concern as a candy, compose it, rebuild — in a project of your own:

```bash
charly box new project my-project                              # a project to own
charly -C my-project box new candy my-tool                     # scaffold the candy
charly -C my-project box new box my-shell --base fedora --build rpm --candy my-tool
charly -C my-project box validate                              # the gate
charly -C my-project box build my-shell                        # a fresh box, not a patched one
```

`-C` names the project each verb acts on, so the sequence runs from anywhere. `--repo` is the
read-only counterpart — it resolves a *published* project into a cache, so a scaffold written to
your project is invisible to it. Editing verbs and `--repo` never belong in the same sequence.

Five commands, a few minutes, and the recipe still describes exactly what is running. Compare the
alternative — installing the tool inside the running container by hand — which works until the
next `charly update` destroys it, and which leaves the box's own definition quietly wrong in the
meantime.

The scaffolded candy will not pass the gate until it declares what it does and how to check it, so
even the quick fix arrives documented and verifiable. That is
[the schema gate](/ideas/the-schema-comes-first/) doing its job.

## Where this stops

A rebuild is only cheap for what the description contains. Data is in no description: it needs a backup, and not a better
candy. And where other people rely on something that is running, a rebuild interrupts them, however little it costs you. Its
keeper decides when ([who decides](/work/who-decides/)).

<details>
<summary>Where are the details?</summary>

- **[Authoring a candy](/build/authoring-a-candy/)** — the scaffold-to-composed walkthrough.

</details>

## Next

[Reproducible, not merely successful](/ideas/reproducible-not-merely-successful/): why the second run counts.
