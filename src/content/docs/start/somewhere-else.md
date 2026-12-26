---
title: Run it somewhere else
description: Break a virtual machine and get it back, and see where it differs from a container.
---

*Afterwards you can break and restore a whole virtual machine, and know how it differs from a container.*

So far everything ran in a container. A virtual machine is a complete computer, simulated on yours. This lesson
uses a plain Fedora one. It needs a processor with virtualisation switched on, which most have, and the system
packages that `charly` and `charly-full` bring along. `charly doctor` tells you if something is missing.

## Try it

**1. Build the machine's disk, and start the machine.** The first build downloads Fedora.

```bash
charly --repo opencharly/distro-fedora vm build fedora-vm
charly --repo opencharly/distro-fedora vm create fedora-vm
```

```
…
Created VM charly-fedora-vm (libvirt session)
…
```

**2. Step inside.** The machine starts up like any computer, so give it a minute. If the command says
`Connection timed out`, run it again; on a slow computer it can take a few minutes.

```bash
charly --repo opencharly/distro-fedora vm ssh fedora-vm
```

**3. Break it.** First make sure that you are inside:

```bash
whoami
```

```
fedora
```

**If it prints anything else, stop:** you are still on your own computer. Go back to step 2. Inside, the download
tool `curl` has to go this time:

```bash
sudo rm /usr/bin/curl
curl --version
```

```
bash: curl: command not found
```

Leave with `exit`.

**4. Get it back.** Leaving is not enough this time: a virtual machine keeps its disk. Destroy the machine together with its disk, then repeat step 1:

```bash
charly --repo opencharly/distro-fedora vm destroy fedora-vm --disk
charly --repo opencharly/distro-fedora vm build fedora-vm
charly --repo opencharly/distro-fedora vm create fedora-vm
```

Step inside as in step 2, and `curl --version` answers again. When you are done, `exit` and run the `destroy`
command once more to free the space.

## What happened

The idea is the one you know: there is a description, charly builds from it, and what you break can be built
again. Only the kind of machine changed.

- A **deploy** gives a box a name and a place to run. Once it runs, it is a candybox, whether container or virtual
  machine. The check bed of the last lesson was a deploy.
- Its **substrate** is that place. In a description it is one word, such as `pod` for a container or `vm` for a
  virtual machine.

## Where this stops

**Only a new disk undoes a change.** After `vm destroy` without `--disk`, `vm create` gives you the same machine
back, with `curl` still missing. That is useful for work you want to keep. The container in
[Your first run](/start/quickstart/) forgot everything as soon as you left.

There is also a substrate called `local`. It changes a real machine, and there is no copy to throw away. Do not
use it on the computer in front of you just to see what happens.

## More detail

<details>
<summary>The substrates</summary>

| Word | Runs on | Needs |
|---|---|---|
| `pod:` | a container | podman |
| `vm:` | a virtual machine | virtualisation |
| `kubernetes:` | a cluster | a cluster you can reach |
| `local:` | a real machine, this one or another over SSH | your decision to change it |

Lessons: [virtual machines](/build/vms/), [Kubernetes](/build/kubernetes/).

</details>

<details>
<summary>Can one be inside the other?</summary>

Yes. A deploy can contain another, and its position in the file says where it lands. A `local:` deploy written
inside a `vm:` changes that virtual machine and not yours.
[One description, any room](/ideas/one-description-any-room/) explains it.

</details>

<details>
<summary>Can charly test a virtual machine too?</summary>

Yes, with a check bed as in [Prove it](/start/prove-it/). In its description the word `vm:` stands where `pod:`
stood, and `disposable: true` gives charly the same permission to destroy and rebuild it.

</details>

<details>
<summary>It says that virtualisation is missing</summary>

Switch it on in the firmware settings of your computer (Intel VT-x or AMD-V), then run `charly doctor` again.
You can also skip this lesson: the next stage starts with containers.

</details>

## Next

[Build](/build/): start making your own.
