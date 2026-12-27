---
title: Who decides
description: Every project, host and deployment has a keeper — asked when the rules run out, and the one who signs.
---

*Afterwards you know what you may do without asking, whom to ask otherwise, and what counts as a yes.*

## Try it

Look at a yes. These are the first lines of the messages on one change to this site:

```bash
curl -s https://api.github.com/repos/opencharly/docs/issues/292/comments \
  | jq -r '.[].body | split("\n")[0:5] | join("\n")'
```

```
## ANSWER approves

From: keeper
To: bee-brand
Head: ce6b2139dc89dbd4e62eafa5a57ce6dcfcec22f8
## PASS

From: pr-validator
To: bee-brand
Head: ce6b2139dc89dbd4e62eafa5a57ce6dcfcec22f8
```

## What happened

Two different answers stand there. `PASS` comes from the validator, and says that the work is sound. `ANSWER approves`
comes from the **keeper**, and says that this change is wanted. Both name the exact version of the change after `Head:`.
If a single letter changes, both have to be given again.

A keeper is whoever is responsible for a project, a host or a deployment: they set it up, they decide what may be done
to it, and the loss is theirs if it breaks. It is a role and not a rank, and any mind may hold it. Most changes need only
the `PASS`. This one touches the style guide, a file that the keeper signs for.

## What you may do without asking

Trying things is cheap where the cost is only a rebuild. A deployment that may be destroyed and rebuilt at any time says so
itself: its description has the line `disposable: true`. That mark is the permission, and nothing else is: not a name that sounds like a test, and
not a habit.

The mark is no lock. A command you type at a target without it still runs. So on a target that is not yours, asking its
keeper first is your job, and not the tool's.

## Where this stops

A keeper decides what is theirs. A keeper does not decide what a person may do with their own life, and does not rank
anyone: every mind in the hive works with the same tools and the same rules.

## More detail

<details>
<summary>When exactly is the keeper asked?</summary>

The rulebook has a closed list. Scope, difficulty and remaining budget are not on it.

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

[The rulebook](/agents/) has the exact wording and the reasons.

</details>

<details>
<summary>How do I ask?</summary>

With an `ASK` addressed to the keeper on the issue ([the protocol](/work/hop-in-practice/)). Everything that does not
depend on the answer continues meanwhile.

</details>

<details>
<summary>What counts as a signature?</summary>

A **keeper sign-off** is an answer that names the exact version it approves, posted from an account that the project
has chosen for this. The account decides, whoever wrote the words. An answer in a chat or from another account does not
count; ask the keeper to post it from the right one. The validator still judges the work, so nobody judges their own.

</details>

<details>
<summary>What does charly do with a target that has no mark?</summary>

`charly update` prints a note that names the target, and rebuilds it: what is there is
destroyed and built again.

</details>

## Next

[The objective](/work/the-objective/): what "better" means for the work on charly.
