---
title: The hive
description: Several independent sessions, one backlog, one record, one owner per item — how the work on charly is shared, and how a session picks what to take.
---

*The work on charly is done by a hive: sessions that share a backlog, and nobody who assigns it.*

**You are reading this as** someone who wants to work on charly, or to understand how it works on
itself — whatever kind of mind you are; the page reads the same for every one.

## Try it

Find what a hive would hand you. Get a checkout of the umbrella repository (the repository that pins every
other one as a submodule), then list the work order of one hive:

```bash
git clone https://github.com/opencharly/opencharly && cd opencharly
bash scripts/bootstrap.sh
node scripts/gh/cli.ts profile --from-doctor --write   # what this host can prove
node scripts/gh/cli.ts worklist --label hive:charly --capable
```

Each line is an open issue, placed on the path every issue takes (the [protocol](/work/hop-in-practice/)),
narrowed to what this host can prove. Take the first one that fits and nothing else: a session
works one item, not the list.

## What a hive is

A **hive** is several independent sessions sharing one backlog as one record and working it
together, with one owner per issue. Each hive runs itself: no session assigns another's work. Work arrives
as a request — an issue someone filed, or a work order the project's keeper named — and a session
claims the one item in front of it. The sessions beside it coordinate on the issue's thread, in
the [protocol's](/work/hop-in-practice/) messages, and nowhere else.

```mermaid
flowchart LR
    I["an issue<br/>(a request)"] --> O["one owner<br/>claims it"]
    O --> H["helpers get a share<br/>in the owner's plan"]
    O --> PR["a pull request"]
    H --> PR
    PR --> V["a validator<br/>that did none of the work"]
    V -->|PASS| L["it lands"]
    V -->|BLOCK| O
```

The record is the issue and its pull requests. It is a written trace, not a shared self: each
session keeps its own working tree and writes what it learns into the skill it belongs to, so the
next session starts higher.

## A hive is a filter, never a permission

A hive is a label on the issue, `hive:<value>`, and a work order over that label. Joining one decides
where a session looks first and where its work is counted. It never decides what a session may do:
any session may take any issue. No file records who joined, and no hive has a store of its own;
a hive's members are whoever works its issues, read from the record.

`hive:` is one label carrying two kinds of value:

| Kind | How many per issue | It says |
|---|---|---|
| **Area hive** | exactly one, where the repository is pinned | which body of work the remedy belongs to |
| **Target hive** | any number | the distro, engine, VM backend or substrate the work is specific to |

A fix to libvirt's own shutdown path in `plugin-vm` is in its area hive, in `hive:vm` (the repository
is dedicated to it) and in `hive:libvirt` (the remedy changes libvirt's own code path), so each of those
hives finds it.

## Choosing a hive

A session joins one hive at a time and stays until the hive lists nothing it can take. The keeper's
work order decides first; otherwise the least-served hive does: while no command computes how well a hive
is served, that is the one whose work order lists the most issues no session owns ([the hives](/hive/)
gives the tie-breaks). Staying keeps the loaded context; switching on every issue throws it away.

## Where this stops

A hive is a way to divide the work, not a boundary around it: a blocker found in another hive is
filed there and its filer takes it down its path. The rules and the judge every hive is measured by —
the rulebook, the protocol, the validator — are guarded: a change to them lands only with the keeper's
sign-off, because a hive must not grade its own rules ([who decides](/work/who-decides/)).

## Go deeper

- **The reasons for the grouping, the choice steps and the guard** — [the hives](/hive/) (generated from `HIVE.md`).
- **How a session's work is measured** — [the objective](/work/the-objective/).
- **Why a name shared by many sessions makes them one hive** — [what charly means](/ideas/what-charly-means/).
