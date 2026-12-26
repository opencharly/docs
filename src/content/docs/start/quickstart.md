---
title: Your first run
description: Build a box, step inside, break it, and get it back.
---

*Afterwards you know why a mistake costs so little here.*

## Try it

You need charly from [Install](/start/install/), and `podman`, the program that runs containers. `charly doctor` tells
you if it is missing.

**1. Build a box.** A box is a ready-made system, stored on your disk. This one is a small Fedora Linux with a search
tool and a login service. Its description is in the public project
`opencharly/distro-fedora`, which the command names.

```bash
charly --repo opencharly/distro-fedora box build tutorial-shell
```

The first build downloads a lot and takes a while (about six minutes on the machine this was written on). Later builds reuse the work.

**2. Step inside.**

```bash
charly --repo opencharly/distro-fedora shell tutorial-shell
```

Your prompt changes to something like `[user@3fc2f7f4956d ~]$`. Everything you type now happens inside. Try the
search tool:

```bash
rg --version
```

```
ripgrep 15.2.0
…
```

**3. Break it.** First make sure that you are inside:

```bash
whoami
```

```
user
```

If it prints another name, or your prompt has not changed, you are not: go back to step 2. Now delete the tool and ask for it again. `sudo` does not
ask for a password in here:

```bash
sudo rm /usr/bin/rg
rg --version
```

```
bash: /usr/bin/rg: No such file or directory
```

It is gone. Now leave:

```bash
exit
```

**4. Get it back.** Step inside again, with the command from step 2, and ask for the tool:

```bash
rg --version
```

```
ripgrep 15.2.0
…
```

Leave with `exit`.

## What happened

You used two things that are easy to mix up:

- The **box** is what you built in step 1. It does not change while you use it.
- A **candybox** is a box that is running, here as a container. You were inside one in step 2, and in a new one in
  step 4.

You broke the candybox, never the box. So the next one starts clean.

## Where this stops

This was safe because the candybox was a throwaway copy, and your own files were not in it. On your
own computer `rm` deletes for good. On a machine that others rely on, ask whoever is responsible for it first.

## More detail

<details>
<summary>Do I have to download the project first?</summary>

No. It is a repository on GitHub; charly fetches it and keeps a copy.

</details>

<details>
<summary>What is in this box, exactly?</summary>

Three building blocks on a plain Fedora: `ripgrep` (the search tool `rg`), `sshd` (the login service) and
`supervisord` (starts services inside a container). The whole description is one short file, shown on
[the page of this box](/reference/box/fedora/tutorial-shell/). [The next stage](/build/) shows how to write your own.

</details>

<details>
<summary>What may I do inside?</summary>

Anything. No command is blocked: install packages with `sudo dnf install`, start programs, delete files. You
are an ordinary user (number 1000) and the container has no special rights on your machine. The wall is
around the box, not around you: [The box is the boundary](/ideas/the-box-is-the-boundary/).

</details>

<details>
<summary>Can charly test the box itself?</summary>

Yes. Every box carries its own acceptance test, a list of steps called its **plan**:

```bash
charly --repo opencharly/distro-fedora check box tutorial-shell     # run the baked plan against the image
```

```
25 steps: 20 passed, 0 failed, 5 skipped
```

The *image* in that command is your stored box. Most of the skipped steps test what happens while it runs, so they need
a candybox. The plan is stored inside the box, so whoever receives the box can
test it too. It proves what it tests and no more: [The spec is the test](/ideas/the-spec-is-the-test/).

</details>

<details>
<summary>The build fails</summary>

Run `charly doctor` first: it names what is missing on your machine. Then see
[Troubleshooting](/work/troubleshooting/).

</details>

## Next

[Build](/build/): write a box of your own.
