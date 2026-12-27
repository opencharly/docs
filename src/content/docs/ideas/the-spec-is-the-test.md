---
title: The spec is the test
description: What a candy should do is written as a runnable acceptance plan, baked into the image and executed against the live deployment.
---

*Every candy brings its own acceptance plan, and charly runs it against the live deployment.*

> **Taste the honey.** What a good chamber is gets written down as a runnable acceptance plan, not
> left to opinion. Checks a machine can run prove what is measurable; for "is it actually right?", a
> curious mind tastes the live chamber against the plan and judges.
>
> — [the vision](/vision/)

## The idea

A specification that is only prose decays quietly. Nothing executes it, so nothing tells you the
day it stops being true.

Every candy here writes its specification as a runnable **plan** instead — an ordered list of
steps, each carrying exactly one intent:

| Intent | Meaning |
|---|---|
| `run:` | changes state (the install timeline) |
| `check:` | an idempotent probe — deterministic, and optional (D-VAL-1) |
| `agent-run:` | an agent-performed action that may mutate |
| `agent-check:` | an agent grades the live deployment; an unparseable or timed-out grader **fails** the step |
| `include:` | compose another entity's plan |

Two properties make this more than a test suite. First, a candy must ship a non-empty
`description:` — `charly box validate` refuses it otherwise — and its `check:` steps, when it has
them, are its acceptance (D-VAL-1); a candy without them is proven by the checks of the stacks that
compose it.

Second, the plan is **baked into the image** as an OCI label, so it travels with the artifact. A
pulled image can be checked without its source repository — the thing that claims a behaviour also
carries the means to test that claim.

The `agent-check:` steps cover what deterministic probes cannot express — "does the desktop
actually render correctly", "can a client really open a session". An agent probes the live
deployment and judges. That half stays opt-in; the deterministic half never is.

## In practice

The [ripgrep candy's plan](/reference/candy/github-com-opencharly-layer-ripgrep/ripgrep/)
is a real one. Note that it does not merely assert the binary exists — it asserts the tool
*behaves*, including the negative case: the binary lands at a fixed path, `rg --version` reports a
parseable version, a present pattern prints the matching line, and an absent pattern exits
non-zero.

Run the plan against the built image, in a disposable throwaway container:

```bash
charly --repo opencharly/distro-fedora check box tutorial-shell
```

```
  PASS  check the rg binary is installed at /usr/bin/rg
  PASS  check rg reports a parseable ripgrep version on stdout  exit=0
  PASS  check rg prints the matching line for a pattern present in piped input  exit=0
  PASS  check rg exits 1 (no match) when the pattern is absent, never matching spuriously  exit=0
  ...
  SKIP  check service=sshd  context [runtime] not active in box mode

24 steps: 19 passed, 0 failed, 5 skipped
```

Steps marked `context: [runtime]` skip here by design — a service cannot be running in an image.
Run the same plan against a *live* deployment and they execute, with deploy-time variables
(`${HOST_PORT:N}`, `${VOLUME_PATH:name}`) resolved at execution time so one check survives port
remaps:

```bash
charly check live <deployment>
```

## Where this stops

A check proves what it asks, and nothing else. All of them can pass while something is broken that nobody wrote a check for.
When you find such a thing, the check for it belongs in the candy, so that it is found the next time.

<details>
<summary>Where are the details?</summary>

- **[The verb catalog](/recipes/check/check/verb-catalog/)** — every deterministic probe.
- **[Live probe verbs](/recipes/check/check/live-probe-verbs/)** — the browser, Wayland, D-Bus, VNC and cluster probes.

</details>

## Next

[Prove the risky thing first](/ideas/prove-the-risky-thing-first/): what to try before you plan.
