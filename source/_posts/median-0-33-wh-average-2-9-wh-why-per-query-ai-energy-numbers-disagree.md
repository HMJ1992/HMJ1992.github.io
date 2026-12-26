---
title: "Median 0.33 Wh, Average 2.9 Wh: Why Per-Query AI Energy Numbers Disagree"
date: 2026-12-10 09:29:59
updated: 2026-12-10 09:29:59
tags:
  - ai
categories:
  - AI
keywords: "energy, inference, datacenter, median 0 33 wh average 2 9 wh why per query ai energy numbers disagree"
description: "Per-query energy figures differ by three orders of magnitude because each study draws a different boundary and quotes a different statistic"
cover: /img/covers/dad30d21.webp
abbrlink: dad30d21
---
*

Per-query energy figures disagree by three orders of magnitude because each study draws a different boundary — data-center draw alone, generation-side fuel included, training amortized or not — so a number without a stated boundary and a stated percentile is not a measurement, it is a mood.

On December 9 [OI] published an estimate built from real July 2026 production records taken from the data centers that actually served ChatGPT and Codex. The spread inside that single study is wider than most public arguments about AI power. The median query used 0.33 watt-hours, roughly what a television draws in fifteen seconds. The average used 2.9. The ninetieth percentile used 2.7 — lower than the average, which reads like an error until you see why. A small number of very long agentic jobs, the kind that ask a model to screen lab data for a drug candidate, pull the mean above the ninetieth percentile of the same distribution. The company says the report is the first industry study to count both the water consumed at the data center and the water consumed generating the electricity that ran the query.

That last sentence is the argument. Two studies can both be honest and still land a factor of ten apart, because one of them is counting the power plant and the other is not. Neither is lying. They are answering different questions with the same words.

## What the July 2026 figures actually say

Four metrics, three statistics each, all reported per query where a query means one request plus every step it took to answer it — tool calls, web searches, image generation, audio — plus the cooling and spare equipment needed to serve it.

| Metric | Median | Average | 90th percentile |
|---|---|---|---|
| Electricity at the data center | 0.33 Wh | 2.9 Wh | 2.7 Wh |
| Water evaporated at the data center | 0.002 mL | 0.97 mL | 1.0 mL |
| Water evaporated generating the electricity (U.S. sites) | 0.91 mL | 11 mL | 11 mL |
| CO₂ equivalent (U.S. sites) | 0.15 g | 1.5 g | 1.5 g |

Read the units before you read the values. [Watt-hours per query](/posts/347ebab6/), millilitres per query, grams per query. Not [per token](/posts/5a2dad84/), not per conversation, not per user per month. Every bad comparison you have seen in the last two years comes from someone converting one of these into another without saying so.

The report also warns that the three statistics for each metric are separate medians of separate distributions and must not be added together. Data-center water and generation water are listed separately because only U.S. sites are in the second row — the grid mix that sets generation water does not exist as a single number globally.

## Why the same prompt gets four different numbers

The gap between 0.33 and 2.9 is not measurement error. It is the shape of a workload with a long right tail, and every published estimate picks a different point on that tail while calling it "typical".

| Boundary choice | What it adds to the count | Direction of effect |
|---|---|---|
| Meter at the accelerator only | GPU or TPU draw during the request | Smallest defensible figure |
| Facility overhead included | Cooling, power conversion, networking, spare capacity | Raises the figure by the site's PUE |
| Evaporation at the data center | Cooling tower losses | Adds a water term nobody had in 2023 |
| Generation-side water and fuel | What the power plant consumed | Can exceed data-center water by an order of magnitude |
| Training amortized per query | Pretraining divided by request volume | Depends entirely on the assumed lifetime volume |
| Idle capacity allocated | Stranded GPUs waiting for traffic | Depends on utilization assumption |

The last two rows are where most disputes live. Amortizing training is defensible for a lifetime carbon budget and indefensible for a marginal-cost question, because the training run is sunk. Allocating idle capacity is defensible for a capacity-planning question and wrong for a billing question, because you were paying for the rack whether the query arrived or not.

None of those rows are in the table as measured values. They are accounting choices. Two analysts can agree on every instrument reading and still publish numbers that differ by 10×, and both will be right about the thing they set out to measure.

## Converting a per-query figure into a bill you can check

The only version of this arithmetic that survives contact with your own invoice is the one you run on your own numbers. The snippet below takes a query count and a per-query figure and produces a monthly energy estimate. Every input is explicit so you can see which one you are guessing at.

```python
# Derived estimate, not a measurement. Fill in your own inputs.
queries_per_day = 4200          # from your gateway logs
wh_per_query_median = 0.33      # [OI] July 2026 median
wh_per_query_average = 2.9      # [OI] July 2026 average
price_per_kwh = 0.17            # your commercial rate, USD

for label, wh in (("median", wh_per_query_median), ("average", wh_per_query_average)):
    kwh_month = queries_per_day * wh * 30 / 1000
    print(f"{label:8s} {kwh_month:8.2f} kWh/month  ${kwh_month * price_per_kwh:7.2f}")
# median     41.58 kWh/month  $   7.07
# average   365.40 kWh/month  $  62.12
```

Run that and the interesting number is not the dollar figure. It is the ratio. An 8.8× spread between two statistics from the same study, applied to the same traffic, is the entire uncertainty band you are arguing about when you quote a single number in a slide.

If your own metered draw and query count imply something far outside that band, you are not looking at a model efficiency question. You are looking at retries, at [context that gets resent on every turn](/posts/129dd8e7/), or at a queue that holds requests open while a GPU idles. Those show up as [watt-hours per query](/posts/b51b740e/) and they are fixable in your code, not in the vendor's data center.

## Where the per-query figure stops being useful

It stops being useful the moment the question changes from "what does a request cost" to "what do I need to buy".

| Decision | Number you actually need | Why per-query fails here |
|---|---|---|
| Size a rack or a colocation contract | Sustained kW per accelerator, plus PUE | A per-query figure says nothing about concurrent load |
| Set a per-seat price | Cost per active user per month | Requires request mix, not a single average |
| Choose between hosted and self-hosted | Fully loaded cost per 1,000 tokens | Depends on utilization you control |
| Report emissions | Annual kWh and grid intensity by site | Per-query figures are location-blind |

The per-query number is a communication device. It is good for telling a general audience that a chat message is closer to a light bulb for a few minutes than to a kettle, and it is bad for every engineering decision, because engineering decisions need the distribution and the boundary, not the point estimate.

So ask three questions of any per-query figure before you repeat it. Which boundary — meter, facility, or generation. Which statistic — median, mean, or tail. And what date, because a number measured on July 2026 hardware is a historical document the moment a new serving stack ships. If the source will not answer all three, the figure is not wrong. It is unfalsifiable, which is worse.

## FAQ

**What is the difference between the median and average energy per AI query?**

The median query used 0.33 watt-hours while the average used 2.9 watt-hours. The gap comes from a long right tail: a small number of very long agentic jobs pull the mean far above the typical request. The ninetieth percentile, at 2.7 watt-hours, sits below the average for the same reason.

**Why is the 90th percentile lower than the average?**

A small number of very long agentic jobs, such as screening lab data for a drug candidate, pull the mean above the ninetieth percentile of the same distribution. The three statistics are separate medians of separate distributions and must not be added together. The spread reflects the shape of a workload with a long right tail.

**Why do published per-query AI energy estimates disagree so much?**

Each study draws a different boundary: data-center draw alone, generation-side fuel included, training amortized or not. Two studies can both be honest and still land a factor of ten apart because one counts the power plant and the other does not. A number without a stated boundary and percentile is not a measurement.

**Does the per-query figure include water used to generate the electricity?**

The report lists data-center water and generation water separately, and only U.S. sites appear in the generation row. Generation-side water can exceed data-center water by an order of magnitude. The grid mix that sets generation water does not exist as a single number globally.

**When does a per-query energy figure stop being useful?**

It stops being useful when the question changes from what a request costs to what you need to buy. Sizing a rack needs sustained kW per accelerator plus PUE, and per-seat pricing needs cost per active user per month. Per-query figures are location-blind and say nothing about concurrent load.

## Sources

- [How much water and electricity does AI use?](https://openai.com/index/how-much-water-and-electricity-does-ai-use/)
- [OpenAI: Average ChatGPT query consumes 2.9 watt-hours ...](https://www.datacenterdynamics.com/en/news/openai-average-chatgpt-query-consumes-29-watt-hours-of-electricity-and-091-milliliters-of-water/)
