---
title: "Fine-Tuning vs Prompt Engineering on a 10k-Example Set"
date: 2026-12-03 23:12:03
updated: 2026-12-03 23:12:03
tags:
  - prompting
categories:
  - AI
keywords: "finetune, prompt, fine tuning vs prompt engineering on a 10k example set"
description: "Fine-tuning wins when the task is narrow, stable and high-volume, and loses when it needs current world knowledge. On a 10k-example set the realistic…"
cover: /img/covers/86f58416.webp
abbrlink: 86f58416
---
*

Fine-tuning wins when the task is narrow, stable and high-volume, and loses when it needs [current world knowledge](/posts/010d3dd1/). On a 10k-example set the realistic gain is 6–14 points on narrow classification and 0–4 points on open-ended generation. Start with prompts and a labelled eval set either way.

## Decision table

| Condition | Prompt | Fine-tune |
|---|---|---|
| Task needs post-cutoff facts | yes | no |
| Output format is strict | with schemas | yes |
| Labels are consistent | — | yes |
| Volume > 100k/month | no | yes |
| Task definition changes monthly | yes | no |
| Style imitation | partially | yes |

Fine-tuning teaches form and decision boundaries. It cannot teach facts it never saw, and it [overfits](/posts/f1db2aa9/) to whatever inconsistency lives in your labels.

## The label audit comes first

10k examples with 8% inter-annotator disagreement means about 800 noisy targets. Audit 300 by hand, compute agreement, and fix the guideline before spending on training. Training on the noisy set first gives a model that reproduces the noise.

## Baseline properly

Prompt baseline on the held-out 1,000, with a real prompt and the same 3-shot examples. A weak baseline ("just do the task") inflates the fine-tune result and is the most common way teams justify training they did not need.

## Cost comparison

| Item | Prompt-only | Fine-tune |
|---|---|---|
| Setup | 2 days | 6 days |
| Training | $0 | $18–60 |
| Per 1k calls | $24 (long prompt) | $6 (short prompt) |
| Maintenance | none | retrain per label change |

The per-call saving is real (short prompt, no few-shot examples). At 100k calls/month it is roughly $1,800 vs $600 — break-even against ~$5k of engineering in five months.

## Where it disappoints

- Tasks needing live data (prices, releases) — the model confidently returns stale facts
- Style transfer on long text — fine-tuning flattens voice toward the dataset average
- Rare classes with under 100 examples — nothing to learn

## Where it delivers

Classification into 10–50 stable buckets, extraction with a fixed schema, tone tightening on short outputs, and routing decisions. Measured gains concentrate there.

## The sequence that wastes least

1. Build the 1,000-example held-out set
2. Write the prompt until it plateaus
3. Only then train, and compare against the plateau number
4. Ship the fine-tune only if it clears the plateau by 5+ points
5. Keep the prompt path behind a flag for rollback

Skipping step 1 is the reliable way to end up with a fine-tune nobody can prove is better than the prompt that already worked.

## Designing the measurement

Two numbers decide: accuracy on a frozen 1,000-example held-out set, and [cost per 1,000 calls](/posts/5a2dad84/). Take a prompt-only baseline to plateau first, then train, then compare against that plateau rather than against a naive baseline.

```python
base = evaluate(prompt_path, holdout)      # plateau, not day one
ft   = evaluate(fine_tuned, holdout)
print(base, ft, ft - base)
```

Below a 5-point improvement the maintenance burden is not repaid. Below zero it is a regression with extra steps.

## Boundary conditions

Label noise caps the ceiling: 8% disagreement between annotators means roughly 80 wrong targets per 1,000 and the model will learn them. Audit 300 and measure agreement before spending on training.

[Volume decides economics](/posts/5589d21c/). The saving is a shorter prompt, roughly $18 per 1,000 calls at current prices; under 20k calls a month the break-even is beyond a year. Above 100k it pays in weeks.

## Failure triage

1. Great in-sample, poor held-out → overfitting; fewer epochs, more dropout
2. Worse on rare classes → class imbalance, upweight or oversample
3. Confidently wrong on recent facts → expected, fine-tuning cannot teach post-cutoff data; keep retrieval
4. Format drifts after training → the training set format is inconsistent, normalise before retraining

## Rollout

Ship behind a flag with the prompt path as fallback, compare live for two weeks on the real distribution, and only retire the prompt when the flag has held. Retrain on a schedule tied to label changes, not to the calendar — a model retrained against stale guidelines relearns yesterday's mistakes.

## FAQ

**How much accuracy does fine-tuning actually add over a good prompt?**

On a 10k-example set the realistic gain is 6–14 points on narrow classification and 0–4 points on open-ended generation. Gains concentrate in classification into 10–50 stable buckets, fixed-schema extraction, tone tightening on short outputs, and routing decisions. Below a 5-point improvement over the prompt plateau, the maintenance burden is not repaid.

**Why does label noise limit fine-tuning results?**

Fine-tuning teaches form and decision boundaries, so it overfits to whatever inconsistency lives in your labels. At 8% inter-annotator disagreement, roughly 80 targets per 1,000 are wrong and the model will learn them. Audit 300 examples by hand and fix the guideline before spending on training.

**When does fine-tuning beat prompt engineering on cost?**

The saving comes from a shorter prompt with no few-shot examples, roughly $18 per 1,000 calls. At 100k calls a month that is about $1,800 versus $600, breaking even against ~$5k of engineering in five months. Under 20k calls a month, break-even is beyond a year.

**Why does fine-tuning fail on tasks needing current information?**

Fine-tuning cannot teach facts it never saw, so tasks needing live data such as prices or releases produce confidently wrong, stale answers. That limitation is expected rather than a training bug. Keep retrieval in the pipeline for anything post-cutoff.

**What should I do before starting a fine-tune?**

Build a 1,000-example held-out set and write the prompt until it plateaus, then train and compare against that plateau number rather than a naive baseline. A weak baseline inflates the fine-tune result and is the most common way teams justify training they did not need. Ship only if it clears the plateau by 5+ points.

## Sources

- [Model optimization | OpenAI API](https://platform.openai.com/docs/guides/fine-tuning)
- [[2408.08435] Automated Design of Agentic Systems](https://arxiv.org/abs/2408.08435)
