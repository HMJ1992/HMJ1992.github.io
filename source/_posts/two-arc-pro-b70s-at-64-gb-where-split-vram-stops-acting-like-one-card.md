---
title: "Two Arc Pro B70s at 64 GB: Where Split VRAM Stops Acting Like One Card"
date: 2026-12-12 10:16:40
updated: 2026-12-12 10:16:40
tags:
  - gpu
categories:
  - Hardware
keywords: "gpu, vram, inference, two arc pro b70s at 64 gb where split vram stops acting like one card"
description: "Two Arc Pro B70s give 64 GB of VRAM that shards per card rather than pooling, so a 70B model fits and a 235B MoE does not, whatever the total suggests"
cover: /img/covers/b36e6437.webp
abbrlink: "b36e6437"
---
*

Two Arc Pro B70s give you 64 GB of VRAM and no way to use it as one pool. What fits is decided per card, not in total, so the machine runs the models that shard evenly and refuses the ones that do not. The build ServeTheHome put together is a reasonable $1,000 cheaper path to 64 GB, as long as you plan around the split instead of the sum.

ServeTheHome built the machine at a Micro Center opening in Austin with Jeff Geerling: two [32 GB Arc Pro B70 cards](/posts/a1e4f04c/), a Ryzen 9 9950X on an ASUS ProArt X870E-Creator, a 1200 W Platinum supply, and a 4U rackmount case. The reference point was Geerling's dual Radeon Pro AI R9700 build, and the Intel version came out around $1,000 cheaper.

## The cards and what they ask of the platform

| Spec | Intel Arc Pro B70 | ASUS UGen Arc Pro B70 |
|---|---|---|
| VRAM | 32 GB | 32 GB |
| Power connector | 1× 8-pin | 12V-2×6 |
| Board power | 230 W configured | 310 W specified, 312 W cap |
| Management tool | xpu-smi | xpu-smi |

The two cards together draw 542 W at their configured limits before the CPU, which is why the 1200 W supply in that build is not oversized. The platform detail that matters more is the x8/x8 CPU PCIe split on the ProArt board: two cards means eight lanes each, and eight lanes of Gen 5 is roughly 32 GB/s per direction.

That number sounds like a bottleneck and mostly is not, at least at batch size one. In tensor parallelism every layer ends with an all-reduce of the activations, which for an 8,192-wide hidden state in 16-bit is about 32 KB per token per layer, so about 2.6 MB per token across 80 layers. At 32 GB/s that is well under a tenth of a millisecond, against tens of milliseconds of compute. PCIe becomes the constraint when you batch, not when you chat.

## What actually fits in 64 GB of split memory

| Model | Weights at 4-bit | Per card | Verdict |
|---|---|---|---|
| 70B dense | ~35 GB | ~18 GB | Fits with room for KV cache |
| 120B dense | ~60 GB | ~30 GB | Marginal; KV cache pushes it over |
| 235B MoE, active 22B | ~118 GB | ~59 GB | Does not fit |
| 405B dense | ~203 GB | — | Does not fit at any quantisation worth running |

The per-card column is the one to read. Weight quantisation figures are approximations — about half a byte per parameter at 4-bit plus overhead — and KV cache grows with context length, so the 120B row is where a build like this starts swapping layers to system RAM and the tokens per second fall off a cliff.

A [70B at 4-bit](/posts/b8f48ac6/) is the sweet spot, and it is a genuinely useful sweet spot: it leaves about 14 GB per card for KV cache and activations, which is several tens of thousands of tokens of context depending on the model's head configuration.

## Launching it without fooling yourself

```bash
# Two XPU cards, tensor parallel across both. Example flags, check your vLLM build.
export ZE_AFFINITY_MASK=0,1
vllm serve meta-llama/Llama-3.3-70B-Instruct-AWQ \
  --tensor-parallel-size 2 \
  --gpu-memory-utilization 0.92 \
  --max-model-len 16384 \
  --dtype float16

# Power and clocks per card, the Intel equivalent of nvidia-smi
xpu-smi dump -d 0,1 -m 0,1,2
```

Two flags do most of the work. Tensor parallel size two splits each layer across both cards, which is the only mode that uses both GPUs for one model on this hardware. Memory utilisation at 0.92 leaves headroom for the driver; push it to 0.98 and the first long prompt is the one that crashes.

Set the context length explicitly. The default will try to reserve KV cache for the model's maximum, which on a 64 GB split is the fastest way to an out-of-memory error at load time that looks like a driver problem.

## Where the money actually went

The savings against the dual R9700 build come from the cards and from not buying a big local NVMe array. ServeTheHome noted that dropping to a 1 TB SSD and loading large models from a NAS over the board's 10GbE saves another $100 or so, which is the right trade for a machine whose model files are read once per launch.

That choice has a cost that does not show up in the parts list: model loads over 10GbE run at roughly 1.1 GB/s, so a 40 GB model takes about 36 seconds to fetch, and a cold start after a reboot is a minute rather than fifteen seconds. Acceptable for a workstation, annoying for anything that restarts often.

## Thermals, power and the 4U case

Two blower cards in a 4U chassis is the configuration that works, and it works for a specific reason: blowers exhaust out the back of the case rather than into it, so a pair of 300 W cards does not turn the interior into an oven the way open-air coolers do in a tower.

The power budget adds up in a way worth writing down before buying. The Intel card is configured at 230 W and the ASUS card at 312 W, so 542 W of GPU against a 170 W class CPU plus drives and fans puts the system around 800 W at full load. A 1200 W Platinum unit runs near 67% of rating there, which is the efficient band, and leaves headroom for [transient spikes that a power meter averages away](/posts/3a81017a/).

Noise is the trade. Blowers are louder per watt than large axial fans, and a 4U case with two of them is audible from the next room under sustained inference. If the machine lives in a office rather than a rack, budget for the acoustic difference or pick a case that takes 120 mm fans and accept higher GPU temperatures.

Dust is the second cost of a rack case in a room. Positive pressure with filtered intakes keeps the blowers clean, and blowers are the part you cannot easily clean once the fins pack solid. A pair of 140 mm filtered intakes costs less than replacing a card whose fan bearing has been running at 4,000 rpm for a year.

## The honest limits

Sixty-four gigabytes across two cards is not the same product as 64 GB on one card. Anything that needs a single address space — a model that will not shard cleanly, a workload with heavy cross-card communication per layer, a training run with gradient sync — behaves worse here than the number suggests.

The resale picture matters too, and it is the part a build guide cannot tell you. Workstation cards hold value differently from consumer cards: fewer buyers, longer cycles, and a market that prices them against whatever the next generation costs new. Two cards also means two resale events, and a buyer who wants one card is not a buyer for your pair.

The machine is at its best doing inference on one sharded model at a time, with a power budget you can measure and a price that undercuts the alternatives. Buy it for that. If the plan is to run two different models concurrently, remember that each one has to fit inside 32 GB, and the second card is no help at all.

## FAQ

**Why doesn't 64 GB of VRAM from two Arc Pro B70s work like one 64 GB card?**

VRAM is decided per card, not in total. Each model must fit inside 32 GB, so the machine runs models that shard evenly and refuses ones that do not. Anything needing a single address space behaves worse here than the combined number suggests.

**What size model fits in two 32 GB Arc Pro B70 cards?**

A 70B dense model at 4-bit is about 35 GB, roughly 18 GB per card, leaving about 14 GB per card for KV cache and activations. A 120B dense model at about 60 GB is marginal, and its KV cache pushes it over.

**Does the x8/x8 PCIe split bottleneck tensor parallelism?**

Mostly not at batch size one. The all-reduce for an 8,192-wide hidden state in 16-bit is about 2.6 MB per token across 80 layers, well under a tenth of a millisecond at 32 GB/s against tens of milliseconds of compute. PCIe becomes the constraint when you batch, not when you chat.

**Why is a 1200 W power supply needed for two Arc Pro B70s?**

The two cards draw 542 W at their configured limits before the CPU, drives and fans, putting the system around 800 W at full load. A 1200 W Platinum unit runs near 67% of rating there, which is the efficient band and leaves headroom for transient spikes.

**How long does a model take to load over 10GbE on this build?**

Model loads over 10GbE run at roughly 1.1 GB/s, so a 40 GB model takes about 36 seconds to fetch. A cold start after a reboot is a minute rather than fifteen seconds.

## Sources

- [Intel Arc Pro B70 Graphics — Product Specifications](https://www.intel.com/content/www/us/en/products/sku/245797/intel-arc-pro-b70-graphics/specifications.html)
- [Intel Arc Pro B70 datasheet (PDF)](https://www.intel.com/content/dam/www/central-libraries/us/en/documents/2026-03/datasheet-b70-gpu.pdf)
- [Intel Arc Pro B70 Specs — GPU Database](https://www.techpowerup.com/gpu-specs/arc-pro-b70.c4388)
