---
title: The comb never lies
description: Documentation speaks in the present tense, and a running system always outranks a page describing it.
---

*The written record is kept in the present tense; when the running system and a page disagree, the system wins.*

> **The comb never lies.** A lesson is worth nothing until it is written down, and written down true.
> Everything the hive writes speaks in the present tense: the moment a chamber contradicts a page, the
> page is wrong, and it is corrected everywhere the claim appears. Bees stop dancing for flowers that
> have dried up. What *happened* belongs in the record each change leaves behind (its description,
> kept in the project's history), never on the page, and anything a mind remembers is a claim like any
> other: checked before it is trusted. Kept this way the comb never gets stale, and everyone starts
> from everything learned before them.
>
> — [the vision](/vision/)

## The idea

Stale documentation is worse than none. Absent docs make you go and look; wrong docs make you
confident. And the cost compounds — every task that starts from a wrong page inherits the error,
including the tasks that then write more pages.

Three rules keep the corpus honest.

**A running system outranks a page.** When a live bed contradicts a document, the document is
wrong. Not "possibly out of date" — wrong, and corrected the same day. The reasoning is simple:
the bed just ran.

**Present tense only.** Documentation describes how things work *now*. What happened — past
changes, retired names, completed migrations — lives in `git log`, never on a reference
page. A page that narrates its own history is a page that will eventually describe something that
no longer exists.

**Fix the claim, not the sentence.** A false statement is rarely in one place. Correcting the one
you happened to find, and leaving three paraphrases of it elsewhere, converts a visible error into
an invisible one. The sweep is keyed to the claim, in every wording it appears in.

The structural answer to all three is the one this site is built on: **do not write down what can
be projected.** A copy has to be corrected by hand. A projection is written again from its source. The
reference and recipe halves of this site are generated from the sources they describe, so one run of
the generator brings the largest part of it up to date.

## In practice

The mechanism is a generator and a comparison. A change to this site that touches a generated page is
checked by its `deploy.yml` workflow: it fetches the newest state of every source, writes the generated
pages again (`charly docs generate`), and fails if the result differs from what was committed. So a
generated page that someone edited by hand cannot land.

The comparison has a limit: it does not notice by itself that a source has moved on. If someone changes a
candy's `description:`, its page follows with the next regeneration. The commands are named here because
the tenet is about how this site stays honest, not because you run them: `charly docs` is an
out-of-process plugin supplied by the charly project itself, so it is not part of an installed
`charly`.

The same discipline covers the examples on this site. The box quoted throughout these pages —
[`tutorial-shell`](/reference/box/fedora/tutorial-shell/) — is not illustrative YAML; it is a real
box with a real bed in the acceptance roster:

```bash
charly --repo opencharly/distro-fedora check run check-tutorial-shell
```

If the documented example ever stops building or stops composing, that bed fails. A reader is not
the failure detector.

## Where this stops

The comparison finds a page that differs from its source. It cannot find a false sentence on a page written by hand, like this
one. Only a reader can. If you find one, [tell us](https://github.com/opencharly/docs/issues): a false page is a defect, and it
gets fixed.

<details>
<summary>Where are the details?</summary>

- **[The docs command](/recipes/build/docs/)** — the generator itself.

</details>

## Next

[Boxes all the way down](/ideas/boxes-all-the-way-down/): charly inside its own box.
