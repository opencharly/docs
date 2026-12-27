---
title: The objective
description: What "better" means for the work on charly — how much of what was asked for is done, and in how many different places — and how it is read from the record.
---

*Afterwards you know what "better" means for the work on charly, and why busy is not the same.*

## Try it

Count what was asked for in one week, and what of it is done. This needs `curl` and `jq`, and no account:

```bash
count() { curl -s "https://api.github.com/search/issues?q=org:opencharly+is:issue+created:2026-12-14..2026-12-20$1&per_page=1" | jq .total_count; }
echo "asked for: $(count '')"
echo "done:      $(count '+is:closed+reason:completed')"
echo "asked for in the area charly: $(count '+label:hive:charly')"
```

```
asked for: 547
done:      336
asked for in the area charly: 294
```

This was the output on 27 December 2026. The second number can still change.

## What happened

The first two numbers say how much of the demand is served. Many finished issues look like success.

The third one says why that is not enough: more than half of the requests of that week belong to one of the
[eight areas](/work/the-hive/). A hive that only counts what it finishes would stay there, where the next issue is easy to
find. The others would wait, and nothing in the first two numbers would show it.

So the objective has two sides: **serve much of what is asked for, and serve it everywhere**. The part that is served
least comes first, and not the oldest issue.

## Where this stops

An agent may use the objective to improve how the hive works, and that includes its rules. It may not decide what the product
should be. Where a result can be repeated by anyone, the test is the proof. Where it is a question of what is wanted, only
the keeper's signature decides ([who decides](/work/who-decides/)).

The numbers above are a first look and not the measure itself. Closing an issue is easy; the measure counts it only when a
change that landed solves it, and nothing opens it again.

## More detail

<details>
<summary>What exactly is measured?</summary>

Four things, multiplied: how much of the demand is served, in how many kinds of work, how often it was right the first
time, and how many requests one fix serves. Multiplying means that none of them can make up for another that is near zero.
[The objective page](/dgm/) defines each one, and how a hive sees whether changing itself made it better.

</details>

<details>
<summary>Is there a benchmark to compare with?</summary>

No. Charly measures charly, and no list of tasks from outside exists for this work. So a comparison is made inside one
hive and over the same length of time, never between two hives.

</details>

<details>
<summary>What happens to a try that failed?</summary>

It stays in the record: as an issue with its analysis and the fixes that were tried and refuted, and in the pull request
that landed instead. It does not stay as a branch, a switch or a second way in the code. So it cannot be switched back on,
only built again from what was written down. That is why every try is posted.

</details>

## Next

[Why](/ideas/): the reasons behind all this. Nothing there is needed to use charly.
