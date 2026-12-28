---
title: The box is the boundary
description: Safety lives at the walls of the running candybox — never in a shrunken toolset.
---

*Safety lives in the walls of the running candybox, not in a shrunken toolset.*

> **Guard the entrance, not the bees.** Safety lives at the walls of the chamber: unprivileged
> containers, isolated virtual machines, encrypted storage. Inside, everything is yours. A chamber you
> can hand over whole beats a sandbox you keep emptying.
>
> — [the vision](/vision/)

## The idea

The usual way to give a mind a place to work is subtractive. You start from a shell and take things
away: fewer commands, no network, no package installs, no root. Safety is bought by removing
capability, and most of the usefulness leaves with it. Worse, the subtraction never finishes — every
incident adds another entry to the deny-list, and the list is a running guess about which capabilities
are dangerous.

Candyboxing inverts the direction. The boundary is a **candybox** — a running, isolated thing
with kernel-enforced walls: a rootless container, a VM, or a check bed. Inside it, every mind
gets the *entire* toolset: a package manager, a compiler, nested containers, a browser,
root if the box grants it.

The practical rule that follows is the one worth remembering: **never secure by whitelisting
commands.** Trust the walls, not the tools. A whitelist has to predict which command is
dangerous. A wall does not have to predict anything.

Note the word: the boundary belongs to the **candybox**, not the box. The box is the image sitting
in storage — an inert artifact with no boundary at all. The candybox is what you get when that
image is *running* somewhere isolated. See [the words](/build/the-words/) if that
distinction is new.

## In practice

The [`tutorial-shell`](/reference/box/fedora/tutorial-shell/) box is an ordinary box, and this is
what handing one over looks like:

```bash
charly --repo opencharly/distro-fedora box build tutorial-shell
charly --repo opencharly/distro-fedora shell tutorial-shell
```

You are now inside the candybox. There is no command filter between you and the system — `dnf`
works, so does `rg`, so does anything else you install. The container runs rootless as uid 1000
with no `--privileged` and no added capabilities; the walls are the container's, not a policy
layer's.

Scale that up and nothing about the model changes, only the contents. The
[`charly-arch`](/recipes/coder/charly-arch/) box carries the full charly toolchain, the GitHub CLI,
Go and the GPU stack, and still runs at uid 1000 with the same absence of a command allowlist. It
also runs *nested* rootless containers inside itself, without additive capabilities.

## Where this stops

Walls hold what is inside, and nothing else. A folder, a password or a network that you hand in is within reach of whoever
works there. So decide what goes in, and not what may be typed.

The walls are not all equally thick, either. A container shares the kernel, the core of the operating system, with the
machine it runs on. A virtual machine has its own.

<details>
<summary>Where are the details?</summary>

- **[The words](/build/the-words/)** — box vs candybox, defined.
- **[Disposable-flag semantics](/recipes/internals/disposable/)** — the authorization rules in full.

</details>

## Next

[Disposability is the license](/ideas/disposability-is-the-license/): why being wrong may be cheap.
