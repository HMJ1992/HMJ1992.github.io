---
title: "Arc Pro B65 Super: 32 GB of VRAM and the 70B Model That Still Misses"
date: 2026-12-06 10:02:37
updated: 2026-12-06 10:02:37
tags:
  - gpu
categories:
  - Hardware
keywords: "gpu, local-llm, vram, arc pro b65 super 32 gb of vram and the 70b model that still misses"
description: "Intel's 32 GB Arc Pro B65 Super fits a 32B model at 32k context and misses a 70B at Q4, because KV cache and not parameters sets the real ceiling"
cover: /img/covers/b8f48ac6.webp
abbrlink: b8f48ac6
---
*

Intel's Arc Pro B65 Super puts 32 GB of VRAM in a workstation card with higher clocks than the B65 it replaces, per ServeTheHome. Thirty-two gigabytes changes which models fit and does almost nothing about which models run fast: at 32 GB the ceiling is memory bandwidth and context length, not capacity.

The launch is a quiet one. Intel added the B65 Super to the Arc Pro line, kept the same 32 GB capacity, and raised the clocks. For anyone running local inference on a desktop, [the capacity number is the one that matters](/posts/a1e4f04c/), because it decides whether a model loads at all before any benchmark decides whether it is usable.

Model weights are the easy arithmetic. Everything else in the budget is where people get surprised.

## What 32 GB actually holds

Weight memory is parameter count times bytes per parameter, and the bytes per parameter are set by the quantisation format rather than by the card. The common GGUF formats land near 0.6 bytes per parameter at Q4_K_M, 0.85 at Q6_K, and 1.75 at Q8_0.

| Model | Q4_K_M | Q8_0 | Fits at 32 GB with 8k context |
|---|---|---|---|
| 8B | ~4.9 GB | ~8.5 GB | Yes, comfortably |
| 14B | ~8.6 GB | ~15 GB | Yes |
| 32B | ~19.5 GB | ~34 GB | Q4 yes, Q8 no |
| 70B | ~42 GB | ~74 GB | No at Q4 unless partially offloaded |
| 120B MoE, 12B active | ~70 GB | — | No, unless the MoE layers are split |

The 70B row is the one that disappoints people. A 70B model at Q4_K_M is around 42 GB of weights, which is 10 GB past the card, so it runs with a layer split across system RAM and the whole point of the GPU is lost for the offloaded part. The 32B at Q4 is the sweet spot: 19.5 GB of weights leaves roughly 12 GB for everything else.

## The part of the budget nobody calculates

KV cache scales with context length, layer count, and the number of key-value heads, and it is allocated up front for the context you configure. The formula, per token, is two tensors times layers times KV heads times head dimension times the element size.

```python
def kv_bytes(layers, kv_heads, head_dim, ctx, bytes_per=2):
    per_token = 2 * layers * kv_heads * head_dim * bytes_per
    return per_token, per_token * ctx

# 32B-class model: 64 layers, 8 KV heads, head_dim 128
per_tok, total = kv_bytes(64, 8, 128, 32768)
print(f"{per_tok/1024:.0f} KiB/token, {total/2**30:.1f} GiB at 32k")
```

That prints 256 KiB per token and 8.0 GiB at 32,768 tokens. Add 19.5 GB of weights, a compute buffer of a few hundred megabytes, and a driver reservation, and a 32 GB card is full at 32k context with a 32B model. At 128k context the same model needs 32 GiB of cache alone, which does not fit at any quantisation. Context is the expensive axis, not parameters.

| Context | KV cache, 32B (GQA 8/64) | Weights Q4 | Total | Headroom |
|---|---|---|---|---|
| 4k | 1.0 GiB | 19.5 GB | ~21 GB | 11 GB |
| 16k | 4.0 GiB | 19.5 GB | ~24 GB | 8 GB |
| 32k | 8.0 GiB | 19.5 GB | ~28 GB | 4 GB |
| 64k | 16.0 GiB | 19.5 GB | ~36 GB | none |

Numbers are derived from the formula above with 2-byte cache elements; frameworks that quantise the cache to 8 bits halve the middle column, which is the single largest free win available on a card this size.

## Why higher clocks barely move token throughput

Decode is bandwidth-bound. Each generated token requires reading the whole set of active weights once, so tokens per second is roughly bandwidth divided by bytes read per token. Raising the clock helps prefill, where the work is compute-heavy and batches are large, and helps very little at batch size one, where the kernel is waiting on memory.

There is a second reason the clock bump is easy to overrate: power. A card that is faster per clock and clocked higher draws more at the wall, and a workstation chassis with two of them at full tilt is a different thermal problem from one. If the plan is [two cards for a 70B model](/posts/b36e6437/), budget the [slot power and the airflow](/posts/3a81017a/) before the second card, because the failure mode is not a crash, it is a card that quietly clocks down after twenty minutes of sustained prefill and delivers half the throughput the first benchmark showed.

That is not a reason to ignore the clock bump. Prefill is what you feel when you paste a long document, and prompt processing on a 30k-token input is a compute problem. If your workload is long inputs and short outputs, the Super's extra clocks are worth something. If it is a chat session streaming tokens, they are worth almost nothing and the capacity is the entire product.

## Running it on Linux

Intel's stack on Linux is three layers: the kernel driver, the compute runtime, and the framework backend. The card shows up under the `xe` driver on recent kernels, and user space reaches it through oneAPI or through Vulkan for llama.cpp.

```bash
# what the kernel sees
lspci -nn | grep -i "display\|vga"
dmesg | grep -i "xe " | tail -5

# memory in use, if intel_gpu_top is installed
sudo intel_gpu_top -l

# llama.cpp with the SYCL backend, 32B at Q4, 16k context
cmake -B build -DGGML_SYCL=ON -DCMAKE_C_COMPILER=icx -DCMAKE_CXX_COMPILER=icpx
cmake --build build -j
./build/bin/llama-server -m model-32b-q4_k_m.gguf \
  -ngl 99 -c 16384 -fa --host 127.0.0.1 --port 8080
```

`-ngl 99` puts every layer on the device; `-fa` enables flash attention, which reduces the memory traffic of the attention step and is close to mandatory on a bandwidth-limited card. If the process dies at load with an allocation error, the context is too large for the remaining VRAM, and dropping `-c` by half is the first move.

Check the backend actually engaged rather than silently falling back to CPU. The server log prints the device list at startup and the per-layer offload count; if it says zero layers on SYCL, the build did not find the runtime and every token is running on six cores.

## The buying decision

If your workload is a 32B model at 16k to 32k context, one card does it and the second card buys you context rather than speed. If your workload is a 70B at any quantisation, 32 GB is one card short and the honest options are two cards with tensor parallelism or a 48 GB part. If your workload is prefill-heavy batch work on 8B to 14B models, this card is faster than its predecessor and the capacity is idle.

Measure your own split before buying. Run your real prompts through your current setup, log prompt tokens, generated tokens, and wall time per request, and compute the ratio. A ratio above ten to one means you are prefill-bound and clocks matter; below two to one means you are decode-bound and bandwidth and capacity matter. The measurement takes an afternoon and it decides between cards that differ by a few hundred dollars and a lot of disappointment.

## FAQ

**Does a 70B model at Q4_K_M fit on 32 GB of VRAM?**

No. A 70B model at Q4_K_M is around 42 GB of weights, which is 10 GB past the card. It can only run with a layer split across system RAM, and the offloaded portion loses the benefit of the GPU.

**How much KV cache does a 32B model use at 32k context?**

With 64 layers, 8 KV heads, and head dimension 128, the cache is 256 KiB per token, which works out to 8.0 GiB at 32,768 tokens. Added to 19.5 GB of Q4 weights and overhead, a 32 GB card is full at that context length.

**Why don't higher clocks make token generation much faster?**

Decode is bandwidth-bound: each generated token requires reading the whole set of active weights once, so tokens per second is roughly bandwidth divided by bytes read per token. Clocks help prefill, where work is compute-heavy, and help very little at batch size one.

**What context length and quantisation should I use for a 32B model on this card?**

Q4_K_M at 16k to 32k context is the practical target. The 19.5 GB of weights leaves roughly 12 GB for everything else, and the table shows about 4 GB of headroom at 32k, down to none at 64k.

**How do I check that llama.cpp is actually using the Intel GPU instead of the CPU?**

The server log prints the device list at startup and the per-layer offload count. If it reports zero layers on SYCL, the build did not find the runtime and every token is running on CPU; `-ngl 99` puts every layer on the device when the backend engages.

## Sources

- [Intel Arc Pro B65 Super vs RTX 3090, 5090 & R9700 (32GB)](https://www.alekseialeinikov.com/en/blog/topics/lab/intel-arc-pro-b65-super-vs-rtx-3090-vs-rtx-5090-local-ai)
- [Intel Arc Pro B65 32GB Specs and Power for Workstations](https://gpuvendor.com/blog/intel-arc-pro-b65-32gb-workstation-gpu-specs-power)
- [Access Denied](https://www.intel.com/content/www/us/en/products/docs/discrete-gpus/arc-pro/overview.html)
