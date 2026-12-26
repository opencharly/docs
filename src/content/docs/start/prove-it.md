---
title: Prove it
description: Let charly test a box, then test it again after a fresh rebuild.
---

*Afterwards you can tell "it worked once" from "it works".*

You need the box from [Your first run](/start/quickstart/).

## Try it

**1. Test the box you built:**

```bash
charly --repo opencharly/distro-fedora check box tutorial-shell
```

The last line sums it up:

```
25 steps: 20 passed, 0 failed, 5 skipped
```

**2. Test it running, twice.** `check-tutorial-shell` is a second description in the same project. It says how to run
the box for a test. It takes about ten minutes:

```bash
charly --repo opencharly/distro-fedora check run check-tutorial-shell
```

```
… [image-build] PASS after 1m6.495s
…
… [check-live] PASS after 33.943s
…
… [update] PASS after 2m19.472s
… [check-live-rebuild] PASS after 47.8s
…
… [cleanup] PASS after 25.13s
…
charly check run check-tutorial-shell: PASS (steps=16, …)
```

## What happened

- Every box carries its own acceptance test with it, a list of steps called its **plan**.
- The first command ran the plan on the stored box. It skipped five steps, mostly because they need the box to be
  running.
- The second command used a **check bed**: a throwaway room, built to be tested and destroyed. charly built the
  box, started it, ran the plan, destroyed everything, **built it again** and ran the plan again.

The second round is the point. A box that only works because of something you did last Tuesday fails there.

## Where this stops

charly may destroy and rebuild this check bed without asking, because its description says so:

```yaml
check-tutorial-shell:
    pod:                        # run it as a container
        image: tutorial-shell   # this box
        disposable: true        # and feel free to destroy it
```

Never put **`disposable: true`** on something you need. charly takes it literally, and it never guesses it from a
name: without the mark, whoever is responsible for that machine decides.

A plan proves what it tests and no more. If a test is missing, a green result says nothing about that part.

## More detail

<details>
<summary>Why are some tests skipped in step 1?</summary>

| Skipped | Reason |
|---|---|
| Is the login service running, does its port answer, does `supervisord` respond? | Nothing runs in a stored box. Step 2 tests these. |
| The step that gives the user its `sudo` right | It changes something, and `check box` only looks. |
| A step marked `agent-check:` | An AI agent judges it, and none is connected here. |

</details>

<details>
<summary>All steps of the check bed</summary>

`check run` prints one line per step: it builds the box, tests it, sets it up, starts it and tests it
live; then it destroys it, rebuilds it from nothing, tests again and cleans up. Any failed step ends the run
with an error, and each line names the log file of its step.

</details>

<details>
<summary>Can others run the same tests?</summary>

Yes. The plan is stored inside the box, so whoever receives the box can run `charly check box` on it without this
project.

</details>

<details>
<summary>Where should a test live?</summary>

With the thing it tests. The search tool's own building block tests the search tool. The box adds one single
test, for something only the combination produces: that the login service is started by `supervisord`.
[The spec is the test](/ideas/the-spec-is-the-test/) tells the whole story.

</details>

## Next

[Run it somewhere else](/start/somewhere-else/): break and restore a whole virtual machine.
