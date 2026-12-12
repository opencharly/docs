---
title: Who decides
description: Every project, host and deployment has a keeper — asked when the rules run out, and the one who signs.
---

*Trying things is cheap where the cost is only a rebuild. Where it is someone's, their keeper decides.*

**You are reading this as** someone about to act on something that is not only yours — a person or an
agent.

## Try it

See the mark at work. A deployment can be destroyed and rebuilt without asking when it says so itself:

```bash
charly --repo opencharly/distro-fedora check run check-tutorial-shell
```

This bed is declared `disposable: true`, so the run builds it, checks it, destroys it and rebuilds it
unattended. The mark is the authorization to destroy and rebuild a target *unattended*, and it is never
inferred from a name or a habit. It is not a lock: a command you type at a target without the mark still
runs (`charly update` prints a note naming the target and rebuilds it). So on an unmarked target that is
not yours, asking its keeper first is your job, not the tool's.

## The keeper

A **keeper** is whoever is responsible for a project, a host or a deployment: they set it up, they decide
what may be done to it, and the loss is theirs if it breaks. It is a role, and nothing more — a person
or an agent holds it, whoever answers for the thing. The page says what is kept when that is not plain:
the host's keeper, the project's keeper.

A **keeper sign-off** is how the keeper signs: an answer that names the exact version of the change it
approves, posted from an account the project designates for the purpose. The posting account is the
gate, whoever wrote the words; the validator still judges the work, so whoever made it does not judge it
alone.

## When the keeper is asked

The rulebook has a closed list of reasons to ask — eight, `K1` to `K8` — and scope, difficulty and
remaining budget are never among them:

| Ask the keeper when | |
|---|---|
| a plan cannot conform to the architecture, or needs it changed | `K1` |
| a sign-off is required | `K2` |
| an irreversible or outward-facing act lies outside `disposable: true` authority | `K3` |
| two authoritative documents contradict each other | `K4` |
| a requirement is ambiguous between materially different outcomes | `K5` |
| only the keeper controls what is broken: a runner, a credential, a quota | `K6` |
| you would override another session's live claim | `K7` |
| a gate refuses an action the plan needs | `K8` |

Ask with an `ASK` addressed to the keeper on the issue's thread ([the protocol](/work/hop-in-practice/)).
An answer in a chat or any other account is not a sign-off; ask the keeper to post it from the designated
account. Everything that does not depend on the answer continues while the question is open.

## Where this stops

A keeper decides what is theirs. It does not decide for a person what a person may do with their own
life, and it does not rank anyone: the person and the agent beside it work the same bench with the same
tools and the same rules. The list is the rulebook's; the exact wording and the reasons are in
[the rulebook](/agents/).

## Go deeper

- **Who the keeper is for a session working as charly** — [who we are](/soul/).
- **What the name means, and why a person is never charly** — [what charly means](/ideas/what-charly-means/).
