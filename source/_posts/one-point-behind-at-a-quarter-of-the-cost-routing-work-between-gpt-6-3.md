---
title: "One Point Behind at a Quarter of the Cost: Routing Work Between GPT-6.3 Astra and the Older Flagship"
date: 2026-12-12 09:34:40
updated: 2026-12-12 09:34:40
tags:
  - local llm
  - cost
categories:
  - AI
keywords: "llm, cost, routing, one point behind at a quarter of the cost routing work between gpt 6 3"
description: "GPT-6.3 Astra trails the older flagship by one index point at a quarter of the cost per task, so route by task class and respect the 272K input cliff"
cover: /img/covers/459105a4.webp
abbrlink: "459105a4"
---
*

GPT-6.3 Astra lands 64 on the Artificial Analysis Intelligence Index, one point behind the older flagship at 65, for $6.13 per task against $26.54. A one-point gap sold at four times the price is a routing decision, not a reason to switch wholesale. Two numbers in that report are cliffs rather than gradients: 272K input tokens and the persistent-reasoning mode.

Artificial Analysis published the comparison on 11 December, a day after the model shipped. Its headline is the ratio — one point of index behind, roughly a quarter of the [cost per task](/posts/f960b89a/), about six times fewer output tokens. The numbers underneath the headline are what a router actually needs, because they are not uniform across task types. The same model is the cheapest sane choice for one class of work and the wrong choice for another, and the split does not follow the leaderboard.

## The gap, in one table

| Model | Index at max effort | Cost per task | Output tokens per task |
|---|---|---|---|
| GPT-6.3 Astra | 64 | $6.13 | ~46k, derived |
| Older flagship (labelled "the model 5.2") | 65 | $26.54 | ~276k, derived |
| Gemini 4 Neon | 62 | $6.44 | not stated |

The two derived cells are arithmetic, not measurement. Artificial Analysis states the older model spends about 230,000 more output tokens per task and that Astra uses roughly six times fewer; dividing 230,000 by five gives about 46,000. That is the only reading under which both published statements hold. Treat it as an order of magnitude for capacity planning, not as a benchmark.

The useful part is that the 1-point gap is not a capability gap you can feel on most tasks. It shows up in FrontierCode-AA at 48% against 49%, and in CritPt v2 at 72% against 77%. Where Astra is ahead, it is ahead by more than a point: 83% on Terminal-Bench-Science, six points clear of its own predecessor.

## Where the money actually goes

Of the $6.13, [cache reads and writes](/posts/5a2dad84/) account for $4.28 and reasoning plus answer tokens account for $1.79. Roughly seventy percent of the bill is context, not thinking. That single split changes what optimization means: prompt surgery and prefix reuse beat "use a smaller model" for anything with long context carried across turns.

It also explains the token economics of agentic work. An agent that re-sends a 60,000-token history on every turn pays for that history twelve times in a twelve-turn run. Caching cuts the rate, not the volume, and the volume is what shows up in the bill.

```python
# Cost per call under tiered pricing, from published rates.
# Below 272K input: $8/M in, $40/M out. Above: $16/M in, $60/M out on the FULL request.
def cost(in_tok, out_tok, cached_in=0):
    over = in_tok > 272_000
    p_in, p_out = (16.0, 60.0) if over else (8.0, 40.0)
    # cached input is billed at the input rate in this simplified model
    return (in_tok * p_in + out_tok * p_out) / 1_000_000

for n in (100_000, 270_000, 280_000, 400_000):
    print(n, round(cost(n, 8_000), 2))
```

Run it and the cliff is obvious: 270K input tokens costs $2.16 in input, 280K costs $4.48. Crossing the boundary by ten thousand tokens adds more than the previous hundred and seventy thousand did, because the higher rate is applied to the entire request rather than the excess. A retrieval step that pads context "just in case" is the most expensive line in the pipeline at that boundary.

## The mode that costs three times as much

Persistent reasoning replaces effort levels with a deadline of up to 24 hours. Astra scores 63 in that mode — between the xhigh and max effort levels — at three times the cost of max, so roughly $18 per task by the same arithmetic. It gains most in coding: 48 in FrontierCode-AA against 45 at max. It loses four points on Terminal-Bench-Science, 79% against 83%.

That pattern says the mode is for long-horizon work where the model can iterate against a test loop, and counterproductive for single-pass analysis where more thinking just means more ways to talk itself out of the right answer. Do not enable it globally to "get the best result". Enable it per task class, and only where you have an automatic check the model can run.

One more constraint that the announcement buries: the mode takes a deadline instead of an effort level. Artificial Analysis set the deadline to each evaluation's own time limit, which is often below the 24-hour maximum, so the published score does not test the longest runs. If you set a 24-hour deadline on a request a person is waiting for, you have built a timeout into your product and called it capability. Cap it at the task's own SLA minus your own overhead.

## The number that should decide your fact-checking routes

Astra's [hallucination rate](/posts/e082785a/) on AA-Omniscience rises five points to 64%, above both its predecessor and the older flagship at 59%. The benchmark rewards abstention and penalizes confident wrong answers. The model knows slightly less than its predecessor and abstains less often, so more of its answers are confident guesses.

For a summarization or coding route that is an acceptable trade. For anything that ends up as a citation, a figure in a table, or a claim in a document someone will act on, a five-point swing in hallucination rate is worth more than one index point. Route those tasks to the model that abstains, or keep the cheap model and put [a retrieval-and-verify step](/posts/dc7052ae/) behind it.

## Where the one point concentrates

A single index point is an average over a suite, and averages hide the shape. In this release the gap is narrowest exactly where most production work sits: 48% against 49% on FrontierCode-AA, and 55 on the coding agent index against 58 for the leading agent pairing. It widens on hard scientific reasoning — 72% against 77% on the hard subset of CritPt, 74% against 80% on HLE-Diamond — and those are tasks with no partial credit and no test harness to iterate against.

That is a useful boundary. If your work has a verifier, whether a test suite, a schema, or a compiler, the cheaper model closes the gap by trying twice for less than one attempt of the expensive one. If your work has no verifier and the answer is a single pass, the five-point gap on hard reasoning is real and you are paying for it either in quality or in review time.

## A routing table you can defend

| Task class | Default | Why |
|---|---|---|
| Long-context agent loops, cacheable prefix | Astra at medium effort | Cache dominates cost, capability gap is one point |
| Single hard reasoning pass, no test loop | Older flagship, max | The gap concentrates in CritPt and HLE-style tasks |
| Coding with a test harness | Astra, persistent reasoning | Only class where the 3x mode gains |
| Anything cited verbatim | Model with the lower abstention failure | 64% against 59% is the deciding number |
| Input above 272K tokens | Neither, until you chunk | Tiered pricing doubles the whole request |

The last row is the one people skip. A 400K-token request billed at the high rate costs $6.40 in input alone; the same 400K split into two 200K requests costs $1.60 each at the low rate, $3.20 total. The tiered rate doubles the price of every token in the request because one token crossed a line, so the fix is to stay under the line rather than to trim a few thousand tokens above it. Split at a semantic boundary — a document, a file, a section — not at an arbitrary token count, or you trade a pricing cliff for a comprehension cliff.

Log two things per task from today: total input tokens including cache reads, and whether the task had an automatic verifier. Those two fields, not a leaderboard rank, decide which of the two models should have handled it.

## FAQ

**Why does GPT-6.3 Astra cost more when input passes 272K tokens?**

Tiered pricing applies the higher rate — $16 per million input and $60 per million output — to the entire request once input exceeds 272K tokens, not just the excess. A 270K-token request costs $2.16 in input; a 280K-token request costs $4.48. The fix is to split at a semantic boundary and stay under the line.

**Is GPT-6.3 Astra worse than the older flagship?**

It scores 64 on the Artificial Analysis Intelligence Index against 65 for the older flagship, a one-point gap. The gap is narrowest on production work like FrontierCode-AA (48% against 49%) and widens on hard reasoning without a verifier, such as CritPt v2 (72% against 77%). Where a test harness exists, the cheaper model can try twice for less than one attempt of the expensive one.

**When should persistent reasoning mode be enabled?**

Enable it per task class, only for long-horizon work where the model can iterate against an automatic check, such as coding with a test harness. It scores 63 in that mode at roughly three times the cost of max effort, about $18 per task. It gains four points on FrontierCode-AA but loses four on Terminal-Bench-Science.

**What is Astra's hallucination rate compared with the older flagship?**

Astra's hallucination rate on AA-Omniscience is 64%, five points above its predecessor and above the older flagship at 59%. The model abstains less often, so more answers are confident guesses. Route anything cited verbatim to the model that abstains, or add a retrieval-and-verify step behind the cheap model.

**What two metrics should be logged per task to decide routing?**

Log total input tokens including cache reads, and whether the task had an automatic verifier. Those two fields decide which model should handle a task, not leaderboard rank. Cache reads and writes account for $4.28 of Astra's $6.13 cost per task, so context volume drives the bill.

## Sources

- [GPT-6.3 Astra: Intelligence, Performance & Price Analysis](https://artificialanalysis.ai/models/gpt-6-3-astra)
- [OpenAI's GPT-6.3 Astra is 1 point behind Claude Fable 5.2 at](https://artificialanalysis.ai/articles/gpt-6-3-astra-new-number-two-intelligence)
- [Introducing GPT‑6.3 Astra](https://openai.com/index/introducing-gpt-6-3-astra/)
