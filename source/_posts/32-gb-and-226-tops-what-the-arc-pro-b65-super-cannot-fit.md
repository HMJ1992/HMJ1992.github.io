---
title: "32 GB and 226 TOPS: What the Arc Pro B65 Super Cannot Fit"
date: 2026-12-07 10:00:05
updated: 2026-12-07 10:00:05
tags:
  - gpu
categories:
  - Hardware
keywords: "gpu, vram, inference, 32 gb and 226 tops what the arc pro b65 super cannot fit"
description: "Intel's 32 GB card fits a 4-bit 32B model at 32k context and not a 70B one, and its 226 TOPS describes prefill rather than the token loop"
cover: /img/covers/a1e4f04c.webp
abbrlink: a1e4f04c
---
*

The Arc Pro B65 Super puts 32 GB of GDDR6 and 608 GB/s behind 20 Xe cores at 260 W, which fits a 4-bit 32B model with a 32k context and does not fit a 70B one. The 226 TOPS number describes prefill; the token loop runs at roughly 33 tokens per second on bandwidth alone.

Intel added the card this week without a launch event, and ServeTheHome picked it up: the B65 Super is [the B65 with the B70's clock](/posts/b8f48ac6/). 2.75 GHz instead of 2.4, a 15 percent bump, and a TBP ceiling raised to 260 W to feed it. Memory is unchanged at 32 GB of 19 Gbps GDDR6 on a 256-bit bus, which is where the interesting number lives.

The pitch is for buyers who want B70 clocks without B70 core count. That is a real niche, because in local inference the core count matters less than people assume and the memory capacity matters more than almost anything else.

## The three cards, side by side

| Spec | B70 | B65 Super | B65 |
|---|---|---|---|
| Xe cores | 32 | 20 | 20 |
| Peak clock | 2.8 GHz | 2.75 GHz | 2.4 GHz |
| INT8 TOPS | 367 | 226 | 197 |
| FP16 TFLOPS | 183.5 | 113 | 98.5 |
| Memory | 32 GB GDDR6 | 32 GB GDDR6 | 32 GB GDDR6 |
| Bandwidth | 608 GB/s | 608 GB/s | 608 GB/s |
| TBP | 160 to 290 W | 260 W | 200 W |
| TOPS per watt | 1.27 | 0.87 | 0.99 |

Two rows deserve a second look. The Super is 15 percent faster on paper than the B65 for 30 percent more power, so its efficiency at peak TOPS is worse than the card it replaces. And the memory column is identical across all three, which means the Super's real advantage is not capacity but the rate at which it can chew through a prompt.

## Decode is a bandwidth problem wearing a TOPS costume

Generating one token requires reading the entire model once. Every weight, every layer, for one token. That is why the number that predicts your tokens per second is bandwidth divided by model size, not TOPS.

```python
bw = 608e9          # bytes per second, 19 Gbps x 256-bit
for name, params_b, bits in [("8B q4", 8, 4), ("32B q4", 32, 4),
                             ("32B q8", 32, 8), ("70B q4", 70, 4)]:
    wbytes = params_b * 1e9 * bits / 8
    print(f"{name:8s} weights {wbytes/1e9:5.1f} GB  ceiling {bw/wbytes:5.1f} tok/s")
# 8B q4    weights   4.0 GB  ceiling 152.0 tok/s
# 32B q4   weights  16.0 GB  ceiling  38.0 tok/s
# 32B q8   weights  32.0 GB  ceiling  19.0 tok/s
# 70B q4   weights  35.0 GB  ceiling  17.4 tok/s
```

Those are ceilings with zero overhead, no KV reads, perfect kernels. Real engines land at 60 to 70 percent of them, so a 32B model at 4-bit is a 23 to 27 token per second card. The 70B row is 35 GB of weights on a 32 GB card, which is not a tuning problem.

## What fits, including the cache

Weights are only half the budget. The KV cache is the other half, and it scales with context length and with the model's layer and head geometry.

| Model | Weights, 4-bit | KV at 32k, fp16 | Total | Fits 32 GB |
|---|---|---|---|---|
| 8B (32 layers, 8 KV heads, 128 dim) | 4.0 GB | 4.3 GB | 8.3 GB | yes, 128k too |
| 32B (64 layers, 8 KV heads, 128 dim) | 16.0 GB | 8.6 GB | 24.6 GB | yes, 32k |
| 32B, 128k context | 16.0 GB | 34.4 GB | 50.4 GB | no |
| 70B (80 layers, 8 KV heads, 128 dim) | 35.0 GB | 10.7 GB | 45.7 GB | no |

KV bytes per token = 2 × layers × KV heads × head dim × 2 bytes. For the 32B geometry that is 256 KB per token, which is why long context is a memory purchase and not a settings change. The 32B card fits 32k comfortably, 64k not at all without quantized cache.

```bash
vllm serve Qwen/Qwen2.5-32B-Instruct-AWQ \
  --max-model-len 32768 \
  --gpu-memory-utilization 0.92 \
  --kv-cache-dtype fp8 \
  --tensor-parallel-size 1
```

`--kv-cache-dtype fp8` halves the cache and buys you roughly 64k context on the same card, at a small quality cost that is worth measuring on your own eval set rather than trusting.

## Four cards is not four times the speed

The card is designed to be pooled, up to four per system, and 4 × 32 GB = 128 GB is enough to hold a 70B at 4-bit with room for a long context. What you get for that is capacity, not throughput.

Tensor parallelism splits every layer across cards, so every token requires an all-reduce between them. PCIe Gen5 x16 is fast in bandwidth terms and slow in latency terms compared with NVLink, and decode is latency-bound. Expect prefill to scale close to linearly and decode to scale at maybe 2 to 2.5 times on [four cards for a model](/posts/b36e6437/) that fits on one. The honest use of four cards is the model that does not fit on one.

## The power and the price of the last 15 percent

260 W is a real number in a workstation: two of these plus a CPU is a 700 W system at the wall, and four is [a different PSU and a different case](/posts/3a81017a/). The B65 at 200 W is the efficiency pick. The Super is the latency pick, and the difference shows up in time-to-first-token on long prompts, where prefill is compute-bound and the extra 29 TOPS actually land.

## The software stack is the real constraint

The card's arithmetic is fine. The reason to hesitate is the layer above it. Intel's inference path runs through oneAPI and the SYCL backend of vLLM, which works and is measurably slower to adopt new model architectures than the CUDA path. A model released this month will run on an H100 this week and on an Arc card after someone ports the kernels.

That gap is the honest cost of the value play. You are buying 32 GB per dollar and paying for it in waiting, in kernel coverage for quantized formats, and in the number of people who have already hit your bug. Check that the exact quantization your model ships with is supported before you buy, not after.

| Layer | Status on Arc | Practical effect |
|---|---|---|
| Kernel driver | `xe` in mainline | works on current distros |
| oneAPI runtime | mature | install once, stays put |
| vLLM SYCL backend | maintained, lags upstream | new architectures arrive later |
| Quantized kernels | AWQ and GPTQ covered | exotic formats may not run |
| Multi-card | PCIe peer access | capacity, not speed |

Buy the card for the memory, not the TOPS. Then decide between B65 and Super by measuring time-to-first-token on your own prompts at your own context length, because that is the only place the extra clock shows up. If your workload is 8B models and short chats, none of this matters and the cheapest 32 GB card is the right one. If it is a 32B model with 30k-token documents, the Super's clock is worth the watts, and the KV budget is what you should be computing before you order.

## FAQ

**How many tokens per second can the Arc Pro B65 Super generate?**

The card's 608 GB/s of bandwidth gives a theoretical ceiling of 38 tokens per second for a 32B model at 4-bit, and 17.4 for a 70B at 4-bit. Real engines reach 60 to 70 percent of those ceilings, so a 32B 4-bit model lands at roughly 23 to 27 tokens per second. The 226 TOPS figure describes prefill, not the token loop.

**Can the Arc Pro B65 Super run a 70B model at 4-bit?**

No. A 70B model at 4-bit needs about 35 GB just for weights, which exceeds the card's 32 GB before any KV cache is added. With 32k of context the total is roughly 45.7 GB. Pooling four cards reaches 128 GB and can hold it, but that is a capacity use, not a speed one.

**How much context can a 32B model fit on the Arc Pro B65 Super?**

A 32B model at 4-bit uses 16 GB for weights and 8.6 GB of fp16 KV cache at 32k, totaling 24.6 GB, so 32k fits comfortably. The same model at 128k needs 34.4 GB of cache and totals 50.4 GB, which does not fit. Using `--kv-cache-dtype fp8` halves the cache and buys roughly 64k context on the same card.

**Does the Arc Pro B65 Super scale linearly across four cards?**

No. Tensor parallelism requires an all-reduce between cards for every token, and PCIe latency makes decode the bottleneck. Prefill scales close to linearly, but decode scales at maybe 2 to 2.5 times on four cards for a model that fits on one. The honest use of four cards is a model that does not fit on a single card.

**Is the Arc Pro B65 Super more efficient than the B65?**

No. The Super is 15 percent faster on paper than the B65 for 30 percent more power, giving 0.87 TOPS per watt against the B65's 0.99. The B65 at 200 W is the efficiency pick, while the Super is the latency pick, and the extra 29 TOPS show up in time-to-first-token on long prompts.

## Sources

- [Intel Launches Arc Pro B65 Super: 32GB AI Video Card Gets a Bit Faster - ServeTh](https://www.servethehome.com/intel-arc-pro-b65-super/)
- [SPARKLE - Products - SPARKLE Intel® Arc™ Pro B65 SUPER 32GB Blower](https://www.sparkle.com.tw/en/products/view/1086e6acD997)
- [Access Denied](https://www.intel.com/content/www/us/en/products/details/discrete-gpus/arc/arc-pro/overview.html)
