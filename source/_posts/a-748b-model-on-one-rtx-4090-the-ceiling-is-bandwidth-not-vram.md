---
title: "A 748B Model on One RTX 4090: The Ceiling Is Bandwidth, Not VRAM"
date: 2026-12-04 09:27:57
updated: 2026-12-04 09:27:57
tags:
  - local llm
categories:
  - AI
keywords: "local llm, memory bandwidth, moe, a 748b model on one rtx 4090 the ceiling is bandwidth not vram"
description: "One 24 GB card now serves a 748B model at 78 tokens per second; the real ceiling is bytes per active parameter, not total VRAM"
cover: /img/covers/99201bc0.webp
abbrlink: 99201bc0
---
*

A 748B model now runs on one 24 GB card, and the thing that decides your tokens per second is bytes moved per active parameter, not total VRAM. Work out that number before you buy anything.

On December 3, Axel Labs published a run of DeepSeek-V4.1-Flash on a single RTX 4090. The model is 748 billion parameters, the official release is 510.3 GB of FP8 plus MXFP4 weights, and the machine held 468.1 GiB resident host memory with zero swap while the GPU sat at 22.7 of 24.0 GiB. One EPYC 9534 socket did the host work. The recorded request produced 6,862 tokens in 91.61 seconds: 78.76 [tokens per second](/posts/9f1ef007/) during decode, 74.91 end to end, 4.50 seconds to the first token.

That result is worth reading closely, because it contradicts two things people repeat about local inference. The first is that a model has to [fit in VRAM](/posts/5a7b3c21/). The second is that once it does not fit, you are stuck at one or two tokens per second. Neither holds when the model is sparse and the host has enough memory channels to feed it.

## The arithmetic that sets the ceiling

Decode is a bandwidth problem. Every token requires reading the parameters that participate in that token's forward pass, so:

```
tokens/s = sustained_bandwidth / bytes_read_per_token
```

Run it in reverse on the published numbers. If the engine had to read all 510.3 GB for every token, 78.76 tokens per second would need 40.2 TB/s. No machine on the planet has that. So the model is not reading everything per token, which is exactly what a mixture-of-experts architecture is for.

Now bound it from the hardware side. An EPYC 9534 has 12 DDR5 channels; at DDR5-4800 that is 460.8 GB/s theoretical, and real streaming reads land somewhere between 60% and 75% of theoretical on a single socket. Take 460 GB/s as a generous ceiling:

| Sustained host bandwidth | Observed tok/s | Implied bytes per token | Share of 510.3 GB |
|---|---|---|---|
| 460.8 GB/s (theoretical, 12ch DDR5-4800) | 78.76 | 5.85 GB | 1.15% |
| 350 GB/s (realistic streaming) | 78.76 | 4.44 GB | 0.87% |
| 300 GB/s | 78.76 | 3.81 GB | 0.75% |

Those are derived figures, not measurements, and they assume the host is the bottleneck. The useful part is the range: a few gigabytes per token, under 1.2% of the checkpoint. That is the active-parameter budget you are paying for, and it is the number to compare across models rather than parameter count.

## Host memory is the spec sheet nobody prints

The gap between 510.3 GB and 468.1 GiB is worth a sentence, because it tells you nothing was re-quantized or copied. 510.3 GB decimal is 475.2 GiB. Resident memory at 468.1 GiB is 98.5% of that, with 0 B of swap. The weights were mapped, not converted.

That matters operationally. A converted copy would need disk space for a second checkpoint and would make startup minutes long. A mapped checkpoint starts in seconds and lets the page cache do the work of keeping hot experts resident. It also means your RAM requirement is the checkpoint size in GiB plus headroom, not checkpoint size times some compression factor you guessed.

Which produces the first real constraint: 512 GB of RAM is not "plenty" for this model, it is 30 GB of slack. Page cache is what makes repeated expert access cheap, and 30 GB of page cache across a 475 GiB working set is thin. Push the context length up and the KV cache competes with the cache that was hiding your expert reads.

## Where the first token goes

4.50 seconds to first token against 91.61 seconds total is a ratio worth understanding. Prefill processes the whole prompt in parallel, which is compute-bound and therefore fast on the GPU, but it also has to pull the experts the prompt activates. A short prompt that activates many experts can spend more time in memory than in arithmetic.

The published run also includes a second number that people skip: 18 shorter prose and coding requests, each capped at 256 output tokens, averaged 42.81 decode tokens per second in aggregate. Same machine, same model, roughly half the speed of the single long SVG generation. Short requests pay the cold-expert penalty repeatedly; a long generation amortizes it after the first few hundred tokens. If you benchmark with 128-token completions and then ship a chat product, you are measuring the wrong workload.

## Configurations and what they can promise

| Setup | Weights resident | Effective bandwidth | Ceiling at 4 GB/token |
|---|---|---|---|
| 1× 4090 + 512 GB DDR5-4800, 12ch | host | ~350 GB/s | ~87 tok/s |
| 4× RTX 6000 Ada (192 GB) + 512 GB host | split | ~350 GB/s host, 64 GB/s PCIe | ~87 tok/s, worse TTFT |
| 8× H100 80 GB, NVLink | GPU | 3.35 TB/s HBM3 | ~838 tok/s |
| 512 GB unified memory SoC | unified | ~819 GB/s | ~205 tok/s |

All ceilings derived from the same formula with stated bandwidth. The point of the table is not that one row wins. It is that the 4090 row is not 10× slower than the H100 row for a sparse model, because the 4090 row is not the one moving the weights. The host is.

That also explains why [adding GPUs to a host-bound setup](/posts/8933ab1b/) buys so little. Four cards give you 192 GB of VRAM, but the experts still live in host RAM, and now every token crosses PCIe. PCIe 4.0 x16 is 32 GB/s in each direction. At 4 GB per token and 350 GB/s of host bandwidth, you were already at 87 tokens per second; inserting a 32 GB/s link in the path makes the link the bottleneck, not the host.

## What to measure on your own box

```
# what the engine actually holds
grep -E 'VmRSS|VmSwap' /proc/$(pgrep -f llama-server | head -1)/status

# bandwidth reality check, not the marketing number
numactl -H | grep -E 'node [0-9] free'
mbw -n 5 2048

# GPU side: memory used and utilization over time
nvidia-smi dmon -s mu -d 5 -c 20
```

Then divide. `mbw` gives you a streaming copy rate in MiB/s; multiply by 1.048576 for MB/s, take 70% of it as your realistic read rate, and divide by the bytes per token you inferred from observed tokens per second. If the two numbers disagree by more than 2×, something other than bandwidth is limiting you: usually swap, usually a NUMA placement mistake, occasionally a scheduler pinning the engine to the socket without the memory.

```bash
# keep the engine off swap and on one NUMA node
sudo systemctl set-property --runtime llama.service MemorySwapMax=0
numactl --cpunodebind=0 --membind=0 ./llama-server -m model.gguf -ngl 99 --no-mmap
```

`MemorySwapMax=0` is the one that saves you. A host-bound model that starts swapping does not degrade gracefully; it drops from 78 tokens per second to single digits while `top` still shows the process alive, and the first symptom is usually a client timeout that looks like a network problem.

The run to copy is not the 748B number. It is the method: state the checkpoint size in GB, state resident host memory, state tokens per second on a named workload, then divide bandwidth by throughput and see whether the answer is plausible. If it is not, you have found either a measurement error or a model that is less sparse than the marketing claims.

## FAQ

**How can a 748B model run on a 24 GB RTX 4090?**

The weights stay in host memory, not VRAM. In the published run the machine held 468.1 GiB resident host memory with zero swap while the GPU sat at 22.7 of 24.0 GiB. The model is sparse, so only a small slice of parameters participates in each token.

**What determines tokens per second when the model doesn't fit in VRAM?**

Decode is a bandwidth problem: tokens per second equals sustained bandwidth divided by bytes read per token. VRAM capacity does not set the ceiling; bytes moved per active parameter does. Work out that number before buying hardware.

**How many bytes does the model read per token?**

The published 78.76 tokens per second implies a few gigabytes per token, under 1.2% of the 510.3 GB checkpoint. At 350 GB/s of realistic host streaming bandwidth, the implied figure is 4.44 GB per token, or 0.87% of the checkpoint. These are derived figures, not measurements.

**Why is the first token slow compared to decode?**

Prefill has to pull the experts the prompt activates: a short prompt that activates many experts can spend more time in memory than in arithmetic. The recorded run took 4.50 seconds to the first token out of 91.61 seconds total. Short requests also pay the cold-expert penalty repeatedly.

**Why don't more GPUs make a host-bound setup much faster?**

The experts still live in host RAM, so every token crosses PCIe, and the link becomes the bottleneck instead of the host. Four cards give 192 GB of VRAM, but the host bandwidth ceiling was already about 87 tokens per second at 4 GB per token. First-token latency gets worse.

## Sources

- [DeepSeek V4.1 Flash 1214 Benchmark Results for Data Analysis | Plotly](https://plotly.com/blog/deepseek-v4-1-flash-1214-plotly-data-analytics-bench/)
- [DeepSeek V4.1 Flash 1214 Models - Intelligence, Performance & Price Comparison |](https://artificialanalysis.ai/models/deepseek-v4-1-flash)
- [DeepSeek V4.1 Flash 1214 API & Playground | Fireworks AI](https://fireworks.ai/models/deepseek-ai/deepseek-v4p1-flash-1214)
