---
title: One description, any chamber
description: A candy list composes into an image — and the same list installs onto a host, a VM, or a cluster.
---

*One list of candies becomes a box — and the same list ships to every destination charly serves.*

> **One description, any chamber.** The same description builds a container, a virtual machine, a
> cluster or a plain host. Write it once; the chamber takes whatever shape the moment needs.
>
> — [the vision](/vision/)

## The idea

A **candy** installs one concern. A **box** is a candy that also carries a `base:`, plus a list of
other candies to compose. Composition is transitive and topologically sorted: `require:` expresses
ordering ("this must be installed first"), `candy:` expresses composition ("splice these in here").

The distinction between a candy and a box is deliberately thin — a box *is* a candy, just one that
names a base. That thinness is what makes the second half of the tenet possible. Because a box is
only a candy list plus a starting point, the same list can be applied somewhere that has no image
at all: a host or a VM guest. You are always applying candies; only the substrate changes.

Every substrate consumes the same intermediate representation, so adding one does not add a
vocabulary. Reversal is part of that IR rather than bolted on per substrate: a step can record the
operation that undoes it. You see this most directly on the host target, where those recorded
operations go into an install ledger and `charly deploy del host` replays it backwards instead of
making a best-effort guess at cleanup.

## In practice

The whole model in one worked example. First a **layer** — one concern, and the probes that prove
it: [`ripgrep`](/reference/candy/github-com-opencharly-layer-ripgrep/ripgrep/) is a
single `package:` plus a `plan:` of deterministic checks, one of which asserts the `rg` binary
lands at `/usr/bin/rg`.

Then a **box** — the same `candy:` keyword, plus `base:` and a composition list.
[`tutorial-shell`](/reference/box/fedora/tutorial-shell/) is the box the rest of this site uses:
on the bare Fedora base it composes a **tool** layer (`ripgrep` — packages and probes, no
service), a **service** layer (`sshd`), and the `supervisord` init.

The box's single check is worth reading closely, because it shows where a check *belongs*. It does
not assert that `rg` and `sshd` are both present — each candy's own plan already proves that, and
both plans run against this same image. It asserts the one thing composition itself produced: that
`sshd` became a *supervisord program*. Neither candy can claim that alone. Put a check on the
behaviour's provider; put it on the composing box only when the claim is about the composition.

Build it, enter it, run it, prove it:

```bash
charly --repo opencharly/distro-fedora box validate                    # the schema gate — nothing runs until it passes
charly --repo opencharly/distro-fedora box build tutorial-shell        # → multi-stage Containerfile → image
charly --repo opencharly/distro-fedora shell tutorial-shell            # → you are inside the candybox
charly --repo opencharly/distro-fedora check run check-tutorial-shell    # → build, deploy, probe, fresh rebuild, tear down
```

### The payoff: change the chamber, keep the description

The deploy names a substrate. Swap it and the same candies land somewhere else entirely:

```yaml
# charly.yml — a local: deploy nested INSIDE a disposable VM guest, so the
# "machine" it changes is the guest and never yours
check-group:
    vm:
        from: eval-vm
        disposable: true
        lifecycle: dev
    check-group-member:
        local:
            from: check-group-app
```

`check-group-app` is a `kind: local` template composing a candy that drops a marker file. The
member is the nested `local:` deploy; the `vm:` node (`check-group`) is the disposable guest it lands in, and
the bed asserts the marker appears **in the guest**.

The nesting is the point. A `local:` deploy installs packages and systemd units onto whatever
machine it targets, so the honest way to demonstrate it — and the way this repository's own beds do
it — is to point it at a disposable guest. Run it against your workstation only when you actually
mean to change your workstation.

| Substrate | Kind | What it means |
|---|---|---|
| your workstation | `local:` | candies applied to a host, over a shell or SSH |
| a virtual machine | `vm:` | libvirt/QEMU guests, candies applied inside over SSH |
| a cluster | `kubernetes:` | generated Kustomize manifests |
| a container | `pod:` | the managed-pod case |

No second vocabulary. That is the whole tenet.

### The third role: a candy can extend charly itself

A candy carrying a `plugin:` block does not install software into a box — it teaches `charly` a
new verb, kind, or command. [`plugin-example`](/reference/candy/github-com-opencharly-plugin-example/plugin-example/) is the canonical
one: a `plugin:` block whose `source:` points at its own repo
(`github.com/opencharly/plugin-example/candy/plugin-example`) and whose `providers:` list declares
`verb:exampleprobe`.

Same file format, same validation, same acceptance plan as any other candy. See
[authoring a plugin](/build/authoring-a-plugin/) for the full model.

:::tip[Yes, it comes fully equipped]
The catalog does not stop at the three-layer box. At the other end of the spectrum sits the
**fully equipped workstation** — [`charly-cachyos`](/recipes/local/charly-cachyos/) — around thirty
candies: the AI coding CLIs, the Go/Rust/Node/Python runtimes, the DevOps and container tooling,
VS Code and Chrome, applied to a CachyOS host. Same recipe format as the small box.
:::

## Where this stops

The same description runs only where what it needs exists: packages for that operating system, a graphics card, a program
that starts services. One description saves you from writing it twice, and not from trying it in each place.

<details>
<summary>Where are the details?</summary>

- **[The words](/build/the-words/)** — candy, box, candybox, plus polymorphism and nesting.
- **[Candy reference](/recipes/coder/sshd/)** — every defined candy, with its checks.
- **[Box reference](/reference/box/fedora/tutorial-shell/)** — every defined box and what it composes.

</details>

## Next

[The spec is the test](/ideas/the-spec-is-the-test/): how a candy says what it should do.
