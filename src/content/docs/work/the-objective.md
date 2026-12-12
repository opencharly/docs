---
title: The objective
description: What the hive optimizes — coverage and width of the work, its cost and its generality — and how it is read from the record.
---

*A hive that improves its own rules needs a stated objective, or it only gets busier.*

**You are reading this as** someone who wants to know what "better" means for the work on charly.

## Try it

List the hives and what each one covers, in a checkout of the org's `.github` repository (its label taxonomy holds them):

```bash
jq -r '.labels[] | select(.axis == "hive") | "\(.name)\t\(.test)"' labels/taxonomy.json
```

Each line is one hive and the test for an issue to belong to it. The objective is read over these
cells.

## The objective

The hive changes the rulebook, the skills and the protocol's tooling — the program that does the
changing — and proves each change on an instance it builds and removes. It rewards **breadth over
throughput**: it prefers the least-served part of the work to the oldest item, and it keeps an archive
whose lineage shows which changes to the hive itself made it better.

What it measures comes from the org's own issues: a demand grid of the closed label axes, and the
shares read from it. The measures are coverage, width, cost, generality and self-improvement; the
[objective page](/dgm/) defines each. Charly measures charly: there is no external benchmark, so
comparisons are made inside one hive over the same window, against the rule ids of one pinned rulebook.

## The archive is the record

A candidate that lost survives as a filed issue with its analysis and the spikes that refuted it, and
in the pull request that landed instead. It does not survive as a branch, a flag or a second code path.
A failed candidate cannot be resumed, only rebuilt from what its record states — which is why every
spike round is posted, not remembered.

## Where this stops

The objective lets an agent improve the hive. It does not let an agent rewrite the constitution: where
the question is what the product should be, only the keeper's signature decides
([who decides](/work/who-decides/)). Where it is reproducible, the gate is the proof.

## Go deeper

- **The whole page: the grid, the measures and the recursion** — [the objective](/dgm/).
- **How sessions are divided** — [the hive](/work/the-hive/).
