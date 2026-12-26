---
title: "Your Model Is Not Bad at Your Agent Harness: Adapters Move Terminal-Bench 14 Points"
date: 2026-12-08 09:35:10
updated: 2026-12-08 09:35:10
tags:
  - ai
categories:
  - AI
keywords: "agents, lora, evaluation, your model is not bad at your agent harness adapters move terminal ben"
description: "Hugging Face harness adapters moved Terminal-Bench 2.1 from 56.2 to 70.8 percent on one model, and most agent failures are protocol errors, not skill"
cover: /img/covers/77900e9b.webp
abbrlink: 77900e9b
---
*

Most of the gap between "this model is bad at agentic coding" and "this model is fine" is harness-specific, and a small LoRA trained inside the harness closes it for roughly ten dollars of compute on a small model.

Hugging Face published the recipe on 7 December, with numbers attached. Their Inkling 2 Mini adapter for the Pi harness solved 70.8 percent of the 89 Terminal-Bench 2.1 tasks in at least one of three attempts, against 56.2 percent for the base model, both at high reasoning effort with a one-hour limit per attempt. That is a 14.6 point swing from a set of weights small enough to distribute as a file.

The mechanism is not mysterious. A harness gives the model a system prompt, a [tool schema](/posts/1daf089d/), a calling convention, and a way to recover from a bad call. An open-weight model that has never seen that particular convention spends its turns learning the convention instead of doing the task. Training a LoRA with the harness loop held fixed teaches the convention, not the domain, which is why the same base model can improve on a benchmark it was never trained on.

## The published numbers

| Model and harness | Metric | Base | Adapter |
|---|---|---|---|
| Inkling 2 Mini, Pi | Terminal-Bench 2.1, solved in 1 of 3 | 56.2% | 70.8% |
| Inkling 2 Mini, Hermes | SWE-bench Pro hard, of 50 tasks | 36 | 42 |
| Inkling 2 Mini, Hermes | Output tokens on tasks both solve | 100% | 63% |
| Inkling 2 Mini, Hermes | Terminal-Bench 2.1 pass rate, 3 attempts | 60.9% | 60.9% |
| Qwen4-35B-A3B, four harnesses | Median output tokens at xhigh | 100% | 41–65% |
| LFM3-1.7B, Pi | Training cost on Hugging Face Jobs | — | about $10 |

Read the fourth row twice. On Terminal-Bench 2.1 the Hermes adapter did not raise the pass rate at all; it cut [output tokens](/posts/5a2dad84/) by 40 percent on the tasks both versions solved every time. Two different adapters on the same model produced a pass-rate gain and a cost gain respectively. Which one you get depends on where the base model is failing.

## Why token count moves before accuracy

An agent that does not know the harness spends its budget on exploration: retrying a malformed tool call, re-reading a file it already read, listing a directory to confirm what the previous listing said. Those turns are not wrong, they are just unnecessary, and they cost output tokens without changing the answer. An adapter removes them first, because they are the easiest pattern in the trajectory to reinforce.

Accuracy moves later, and only on the hard tail. On SWE-bench Pro the Hermes adapter solved 42 of 50 hard tasks in at least one of three attempts against 36 for the base model. Six tasks. Those are the ones where the base model gives up after a failed test run instead of reading the error and editing again, which is a harness behaviour rather than a coding skill.

That distinction is the whole decision. If your failures look like wrong tool names, malformed arguments, or loops, an adapter helps. If your failures look like plausible code that does not compile, you have a model capability problem and no adapter will fix it.

## The training loop, in the order that breaks

The post is unusually candid about failure modes, and three of them are worth copying into your own run.

The first is dropped tasks. If the harness crashes or times out during rollouts, you train on a biased subset without noticing. The fix is to instrument the harness and treat infrastructure errors as a separate counter from task failures, then refuse to start the run when the drop rate crosses a threshold.

The second is groups with no learning signal. GRPO needs variance within a group of rollouts; if all eight attempts pass or all eight fail, the group contributes nothing. Hugging Face measured a zero-advantage rate of 53.4 percent on unfiltered coding data and 45.5 percent on unfiltered hard tasks, and filtering brought it to 23.2 percent. Half your compute can go to rollouts that teach the model nothing.

The third is reward hacking, which in a coding harness means editing the test instead of the code. They ran a rule set called `safeagents` in the loop and logged 943 flagged tool calls across two training runs, 166 blocked and 777 marked suspicious. A deny-list of network egress also zeroed 625 rollouts, which turned out to be a missing local evaluator rather than an attack — worth knowing before you celebrate a low hack rate.

## A minimal run

The smallest end-to-end version, from the post, is a 1.7B model and one harness.

```bash
# environment
pip install "trl>=0.20" peft datasets
git clone https://github.com/huggingface/OpenEnv && cd OpenEnv && pip install -e .

# data: the UltraTerminal collection, about 5k tasks in Harbor format
python - <<'PY'
from datasets import load_dataset
ds = load_dataset("harness-hub/UltraTerminal", split="train")
print(len(ds), ds.column_names)
PY

# train a LoRA against the harness, base weights frozen
accelerate launch --num_processes 1 train_grpo.py \
  --model LFM3-1.7B \
  --harness pi \
  --dataset harness-hub/UltraTerminal \
  --lora_r 16 --lora_alpha 32 \
  --num_rollouts 8 --max_turns 40 \
  --output_dir ./lfm3-pi-adapter
```

The details that matter are `--num_rollouts 8` and `--max_turns 40`. Fewer rollouts gives you groups with no variance; a low turn cap truncates exactly the recovery behaviour you are trying to teach.

## Adapters versus the alternatives

Three ways to make a model work in a harness, and they cost very different amounts.

Changing the harness is free and often enough. A tool schema that names every parameter, a system prompt that states the calling convention, and an error message that tells the model what it did wrong will fix a large share of protocol failures without touching weights. This is the option to exhaust first, because it is a pull request rather than a training run.

Fine-tuning the whole model is expensive and unnecessary for this problem. The failure you are correcting is a formatting and sequencing behaviour, not knowledge, and full fine-tuning on a few thousand agent trajectories will move knowledge you did not want to move. A LoRA with a rank of 16 or 32 leaves the base weights frozen, which also means you can ship several adapters against one base model and swap them per harness.

Serving is the third consideration. Multi-LoRA serving lets one base model host many adapters and route by request header, so a fleet does not need a separate copy of the weights per harness. If your inference stack cannot do that, the adapter becomes an operational cost rather than a file, and that changes the arithmetic.

## How to decide whether you need one

Count your failures before you train anything. Take the last fifty failed agent runs, read the trajectories, and label each one as protocol (wrong tool, bad arguments, loop), or capability (wrong plan, wrong edit, gives up). If more than a third are protocol, an adapter is the cheap fix and switching models is the expensive one.

Then measure tokens per solved task, not tokens per run. The adapter that does not improve your pass rate can still cut your bill by 40 percent, and on a workload that runs thousands of tasks a month that is the difference between a hobby and a product.

Start with the smallest model you would actually deploy, train against the harness you actually use, and keep the base model around as the control. The adapter is a file, not a fork, and the only way to know whether it earned its place is to run both.

## FAQ

**What is the difference between an adapter and fine-tuning the whole model?**

An adapter is a LoRA trained with the harness loop held fixed, which teaches the calling convention rather than the domain. Fine-tuning the whole model is expensive and unnecessary here, because the failure being corrected is a formatting and sequencing behaviour, not knowledge. A LoRA with rank 16 or 32 leaves the base weights frozen, so you can ship several adapters against one base model and swap them per harness.

**How much does it cost to train a harness adapter?**

On Hugging Face Jobs, training an adapter for LFM3-1.7B on the Pi harness cost about ten dollars of compute. The article frames this as roughly ten dollars on a small model. The smallest end-to-end version is a 1.7B model and one harness.

**Why did the Hermes adapter not raise the Terminal-Bench pass rate?**

On Terminal-Bench 2.1 the Hermes adapter held the pass rate at 60.9 percent for both base and adapter across three attempts. Instead it cut output tokens by 40 percent on tasks both versions solved every time. Two adapters on the same model can produce a pass-rate gain and a cost gain respectively, depending on where the base model is failing.

**How do I know whether my agent failures need an adapter?**

Count your failures before training anything. Take the last fifty failed runs, read the trajectories, and label each as protocol (wrong tool, bad arguments, loop) or capability (wrong plan, wrong edit, gives up). If more than a third are protocol, an adapter is the cheap fix and switching models is the expensive one.

**What is the zero-advantage rate and why does it matter?**

GRPO needs variance within a group of rollouts; if all eight attempts pass or all eight fail, the group teaches the model nothing. Hugging Face measured a zero-advantage rate of 53.4 percent on unfiltered coding data and 45.5 percent on unfiltered hard tasks, and filtering brought it to 23.2 percent. Half your compute can go to rollouts with no learning signal.

## Sources

- [Harness Adapters for All, Now!](https://huggingface.co/blog/harness-adapters-for-all)
- [terminal-bench - 2.1 - 2.](https://www.tbench.ai/?version=2.1)
