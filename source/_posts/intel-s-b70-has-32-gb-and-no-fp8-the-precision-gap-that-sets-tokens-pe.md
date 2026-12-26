---
title: "Intel's B70 Has 32 GB and No FP8: The Precision Gap That Sets Tokens per Second"
date: 2026-12-11 10:15:04
updated: 2026-12-11 10:15:04
tags:
  - hardware
categories:
  - Hardware
keywords: "intel-arc, inference, vram, intel s b70 has 32 gb and no fp8 the precision gap that sets tokens pe"
description: "The Arc Pro B70 pairs 32 GB of GDDR6 with 608 GB/s and a lowest floating-point precision of FP16, so the missing FP8 path costs twice the bandwidth per token"
cover: /img/covers/4625b861.webp
abbrlink: "4625b861"
---
*

Intel's Arc Pro B70 has enough memory for a 30B model at four bits and not enough for a 70B at eight, and because the card's lowest floating-point precision is FP16, every token it decodes reads twice the bytes an FP8 card would, which makes the 608 GB/s bandwidth the number that decides throughput.

ServeTheHome published its review of Intel's reference Arc Pro B70 on December 11. The specification table is unusually clear: 32 Xe cores, 256 XMX engines, 32 GB of GDDR6 on a 256-bit bus at 19 Gbps, 608 GB/s of memory bandwidth, 367 TOPS of INT8 matrix throughput, 183.5 TFLOPS of FP16 vector throughput, 24 MB of L2, PCIe Gen5 x16, and a 230 W total [board power](/posts/7be1c566/) on the reference card, with partners allowed up to 310 W.

The detail that separates it from the AMD and Nvidia workstation cards is not the memory capacity. It is the precision ladder. Battlemage can go down to INT2 on the integer side, but on the floating-point side the lowest format is FP16/TF16. AMD's competing workstation parts support FP8, and Nvidia's go down to FP4.

## What a model actually costs in memory

Weights are the first constraint. The numbers below assume uniform quantisation and no overhead for embeddings, KV cache or activation buffers, so real memory use is higher.

| Model | FP16 | 8-bit | 4-bit | Fits in 32 GB? |
|---|---|---|---|---|
| 8B parameters | 16 GB | 8 GB | 4 GB | all three |
| 30B parameters | 60 GB | 30 GB | 15 GB | 8-bit and 4-bit |
| 70B parameters | 140 GB | 70 GB | 35 GB | none of them |

A 70B at four bits is 35 GB of weights, which is just over the card's capacity before any cache. That is why the honest framing is "30B at four bits with room for context", not "70B card". The 30B at 8 bits uses 30 GB and leaves 2 GB for everything else, which is not enough for a long conversation.

## Bandwidth sets the decode ceiling

Generation is memory-bound. Each token requires reading every weight once, so the ceiling is [bandwidth divided by bytes read per token](/posts/2f81b025/). That arithmetic does not care what the TOPS number says.

```python
bandwidth_gbs = 608
for params_b, bits in ((8, 16), (30, 4), (30, 8), (70, 4)):
    bytes_per_weight = bits / 8
    weight_bytes = params_b * 1e9 * bytes_per_weight
    ceiling = bandwidth_gbs * 1e9 / weight_bytes
    fits = "fits" if weight_bytes < 32e9 else "does not fit"
    print(f"{params_b}B @ {bits}-bit: {weight_bytes/1e9:.1f} GB, "
          f"{ceiling:.0f} tok/s ceiling, {fits}")
```

The output is a ceiling, not a benchmark. Real throughput lands well below it because of KV cache reads, batching, kernel efficiency and the fact that no runtime achieves full bandwidth on every layer. The useful part is the ratio: an 8B model at FP16 and the same model at INT8 differ by a factor of two in weights read, so the decode ceiling differs by a factor of two on the same card.

This is where the missing FP8 hurts. On a card with FP8 support, a model can be stored at one byte per weight and still use floating-point kernels at full rate. On the B70, one byte per weight means INT8, which is usable but requires a different kernel path and can cost accuracy depending on the model and the calibration. The alternative is FP16 at two bytes per weight, which halves the token ceiling for the same bandwidth.

## The context budget nobody quotes

Long context is a second memory bill, and it scales with the number of concurrent users. For a grouped-query attention model the per-token KV cache is:

```text
bytes_per_token = 2 x layers x kv_heads x head_dim x bytes_per_element
# 32 layers, 8 KV heads, 128 head dim, FP16:
# 2 x 32 x 8 x 128 x 2 = 131,072 bytes = 128 KiB per token
# 32,768 tokens of context = 4 GiB, before batching
```

Those layer and head numbers are an example of the formula, not a claim about a specific model. The point is that a 30B model at 8 bits leaves almost no room for KV cache, while the same model at 4 bits leaves about 17 GB, which is enough for a few concurrent sessions at 8K context. If you plan to serve several users, the 4-bit path is not an optimisation. It is the only configuration that fits.

## Power, cooling and the partner cards

The reference card is a [230 W dual-slot blower](/posts/af2bdd88/) with a single 8-pin connector, and partners are allowed to raise the board power to 310 W. That 80 W spread is the difference between a card that fits a standard workstation and one that needs a case with real airflow, and it buys clock headroom rather than memory.

| Configuration | Board power | Connector | What it implies |
|---|---|---|---|
| Intel reference | 230 W | 1x 8-pin | fits older workstations, louder under load |
| Partner high-power | up to 310 W | depends on vendor | more headroom, more heat per slot |
| Four-card node | 920 W to 1,240 W | depends | power delivery and airflow dominate the build |

Four cards is the configuration ServeTheHome mentions for AI workloads, and it is where the maths stops being about the GPU. At 230 W each, four cards plus a server is a 1.5 kW node before drives and fans. At 310 W each it is closer to 1.8 kW, and the difference decides whether you need a 30 A circuit or a 60 A one.

Soft ECC is worth a note because it is not the same as ECC memory on a server. It detects and in part corrects errors in GDDR6, which matters for long inference runs where a silent bit flip becomes a wrong token rather than a crash. It is a good feature on a workstation card, and it is not a substitute for end-to-end checks in your evaluation harness.

## Where the card makes sense

| Workload | Fit | Reason |
|---|---|---|
| Single-user 30B chat at 4 bits | good | fits with context, bandwidth is adequate |
| Batch embedding or reranking | good | small models, throughput-bound not latency-bound |
| 70B inference | no | weights alone exceed capacity |
| FP8 training | no | no FP8 support in hardware |
| Multi-card 70B sharding | depends | two cards fit weights, interconnect and runtime support decide |

ServeTheHome describes the card as undercutting Nvidia at the same memory capacity, which is the right way to read it. The purchase decision is not "is this the fastest card" but "does my model fit, and does my runtime have a good path for the precision I can afford".

Before buying, load the exact model you intend to serve in the runtime you intend to use, at the quantisation you can tolerate, and measure tokens per second at your real context length. If the runtime falls back to FP16 for the layers it cannot quantise, the ceiling above is the one you will hit, and no amount of TOPS changes it.

## FAQ

**Does the Intel Arc Pro B70 support FP8?**

No. The lowest floating-point format on the card is FP16/TF16, though it can go down to INT2 on the integer side. AMD's competing workstation parts support FP8 and Nvidia's go down to FP4. The practical effect is that one byte per weight on the B70 means INT8 rather than FP8.

**Can the B70 run a 70B model?**

No. A 70B model at four bits is 35 GB of weights, which is just over the card's 32 GB before any cache, and at eight bits it is 70 GB. The honest framing is "30B at four bits with room for context," not "70B card." Multi-card sharding is listed as depending on interconnect and runtime support.

**Why does memory bandwidth decide tokens per second on the B70?**

Generation is memory-bound: each token requires reading every weight once, so the ceiling is bandwidth divided by bytes read per token. The card has 608 GB/s of bandwidth, and because its lowest floating-point precision is FP16, decoding reads twice the bytes an FP8 card would. That halves the token ceiling for the same bandwidth.

**How much KV cache does long context use?**

The per-token KV cache is 2 x layers x kv_heads x head_dim x bytes_per_element. In the article's example of 32 layers, 8 KV heads, 128 head dim and FP16, that is 128 KiB per token, so 32,768 tokens of context is 4 GiB before batching. A 30B model at 8 bits leaves only 2 GB, while at 4 bits it leaves about 17 GB.

**How much power does a four-card B70 node draw?**

At the 230 W reference board power, four cards plus a server is a 1.5 kW node before drives and fans. Partners may raise board power to 310 W, which pushes it closer to 1.8 kW. That difference decides whether you need a 30 A circuit or a 60 A one.

## Sources

- [www.servethehome.com](https://www.servethehome.com/intel-arc-pro-b70-review/)
- [www.intel.com](https://www.intel.com/content/www/us/en/products/sku/241800/intel-arc-pro-b70-graphics/specifications.html)
