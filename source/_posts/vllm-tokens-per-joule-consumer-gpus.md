---
title: Tokens per Joule on Consumer GPUs for Local vLLM Serving
date: 2026-12-21 05:40:48
updated: 2026-12-21 05:40:48
tags:
  - ai
  - gpu
  - hardware
categories:
  - AI
  - AI Hardware
keywords: ai, gpu, hardware, vllm tokens per joule consumer gpus
description: The card that wins on tokens per joule is usually not the one with the highest peak throughput or the most VRAM — it is the one whose idle and steady-state…
cover: /img/covers/deb6a0a7.webp
abbrlink: "deb6a0a7"
---

The card that wins on tokens per joule is usually not the one with the highest peak throughput or the most VRAM — it is the one whose idle and steady-state [wall-plug draw](/posts/347ebab6/) stays lowest once the request queue drains and the GPU stops bursting.

That distinction matters for anyone running vLLM at home or in a small rack. Peak benchmark numbers are measured over short, saturated runs where the GPU is pinned at its boost clock. A local serving box spends most of its life in a different regime: a handful of requests, gaps between them, KV cache pressure from long contexts, and a power supply that keeps converting wall AC into heat whether or not tokens are coming out. Tokens per joule is the metric that captures this, and it is the one that decides your electricity bill per million tokens far more reliably than a tokens/sec headline.

## What tokens per joule actually measures

Tokens per joule is throughput divided by sustained wall-plug power: `tok/s ÷ W`. Two things make it harder to measure than it looks.

First, "power" has to mean wall-plug draw, not `nvidia-smi` board power. Board power excludes PSU conversion losses (typically 4–10% at the loads a single GPU sees), CPU and host RAM draw, and fan power. On a single-GPU box those overheads are a meaningful fraction of the total, so a card that looks efficient on board power can lose on wall power.

Second, "sustained" has to mean sustained. A 30-second `vllm bench` run measures boost-clock behaviour. A 30-minute run with realistic inter-request gaps measures the regime you actually pay for. The gap between the two is where most of the disagreement between [published benchmarks](/posts/dad30d21/) and home reality lives.

The practical formula for a serving box:

```
tokens_per_joule = (output_tokens_per_second) / (wall_watts_at_that_load)
```

Measure the numerator from vLLM's own metrics endpoint and the denominator from a wall meter. Do not mix sources.

## The three cards and what they cost you at the wall

The RTX 4090 carries 24 GB of GDDR6X on the Ada Lovelace architecture. The RTX 3090 carries 24 GB of GDDR6X on Ampere. The RTX A6000 carries 48 GB of GDDR6 on Ampere. Those memory figures are the ones that decide which models fit; the power figures decide what the fit costs to run.

| Card | VRAM | Architecture | Board power (TDP) | Typical idle wall draw, single-GPU box | Fits 7B FP16 | Fits 14B FP16 | Fits 14B AWQ/INT4 |
|---|---|---|---|---|---|---|---|
| RTX 4090 | 24 GB | Ada | 450 W | ~55–75 W | Yes, with room for KV | Tight, short context only | Yes |
| RTX 3090 | 24 GB | Ampere | 350 W | ~50–70 W | Yes, with room for KV | Tight, short context only | Yes |
| RTX A6000 | 48 GB | Ampere | 300 W | ~45–65 W | Yes, ample KV | Yes, ample KV | Yes, very large KV |

The 4090 has the highest TDP and the highest peak throughput. The A6000 has the lowest TDP and the most VRAM. The 3090 sits between them on power and matches the 4090 on capacity. On paper the 4090 wins throughput and the A6000 wins capacity-per-watt. In practice the ordering depends entirely on batch size and duty cycle.

A 7B model in FP16 needs roughly 14 GB of weights, leaving about 10 GB on a 24 GB card for KV cache and activations. A 14B model in FP16 needs roughly 28 GB of weights, which does not fit on 24 GB at all — so on the 4090 and 3090 a 14B model must be quantized (AWQ or GPTQ at 4-bit lands near 8–9 GB of weights) or run with tensor parallelism across two cards. The A6000 runs 14B FP16 natively. That is the first real decision point: if the workload is 14B and you refuse to quantize, only one of these three cards is in the conversation.

## Serving the same model on each card with vLLM

vLLM's OpenAI-compatible server is the constant across all three cards. The only thing that changes is the model path and the memory fraction. A minimal invocation for a 7B model:

```bash
vllm serve mistralai/Mistral-7B-Instruct-v0.3 \
  --dtype float16 \
  --max-model-len 8192 \
  --gpu-memory-utilization 0.90 \
  --port 8000
```

For a 14B model on the A6000, the same command with the larger model and a longer context:

```bash
vllm serve Qwen/Qwen2.5-14B-Instruct \
  --dtype float16 \
  --max-model-len 16384 \
  --gpu-memory-utilization 0.92 \
  --port 8000
```

On the 24 GB cards, the 14B model has to be quantized. vLLM accepts AWQ checkpoints directly:

```bash
vllm serve Qwen/Qwen2.5-14B-Instruct-AWQ \
  --quantization awq \
  --dtype float16 \
  --max-model-len 8192 \
  --gpu-memory-utilization 0.90 \
  --port 8000
```

`--gpu-memory-utilization` is the knob that controls how much of the card vLLM is allowed to claim for weights plus KV cache. Setting it to 0.90 on a 24 GB card leaves headroom for the CUDA context and fragmentation; pushing it to 0.95 often works but occasionally OOMs at startup when the context grows. On the A6000 with 48 GB there is enough slack that 0.92 is comfortable even at 16k context.

## Measuring throughput and power together

vLLM exposes Prometheus metrics on the server, including generation throughput and running/waiting request counts. The benchmark CLI drives load; the metrics endpoint tells you what the server actually did.

```bash
# Drive a sustained, realistic load: 8 concurrent clients, 512 output tokens each
vllm bench serve \
  --backend openai-chat \
  --model mistralai/Mistral-7B-Instruct-v0.3 \
  --endpoint /v1/chat/completions \
  --dataset-name sharegpt \
  --num-prompts 200 \
  --max-concurrency 8 \
  --request-rate 2
```

While that runs, sample the metrics endpoint and a wall meter in parallel:

```bash
# vLLM Prometheus metrics (throughput, queue depth, KV cache usage)
watch -n 1 'curl -s http://localhost:8000/metrics | grep -E "vllm:(generation_tokens_total|num_requests_running|gpu_cache_usage_perc)"'

# Wall-plug power, if the meter exposes a local API (e.g. a smart plug)
# Replace with your meter's endpoint; this is the number that matters
curl -s http://<meter-host>/status | jq '.power_w'
```

The `--request-rate 2` flag is the important one. Without it, `vllm bench serve` fires everything as fast as it can and measures the saturated regime. With a rate limit it measures the regime a home server actually lives in, where the GPU has idle gaps and the power draw oscillates between idle and boost. Compute tokens per joule over the whole run, not over the peak.

## Where the ordering flips

Three regimes produce three different winners.

**Saturated batch (concurrency 32+, no gaps).** The 4090 wins on raw tokens/sec and, because it finishes the work faster, often wins on total joules per request despite the higher TDP. Ada's efficiency per token at high utilization is genuinely better than Ampere's. This is the regime most published benchmarks measure.

**Low concurrency with gaps (concurrency 1–4, request rate under 5/s).** The picture inverts. The A6000's 300 W TDP and lower idle floor mean it spends less energy per token when the GPU is mostly waiting. The 4090's boost behaviour costs it here: it ramps up for a single request, burns power, then idles. Over a long run with sparse traffic, the A6000's tokens per joule can be 20–40% better than the 4090's for the same 7B model.

**14B FP16, no quantization.** Only the A6000 qualifies. The 4090 and 3090 are out of the comparison entirely unless you add a second card, which doubles idle draw and destroys the per-joule economics.

The 3090 is the awkward middle child. It has the 4090's capacity, Ampere's lower peak throughput, and a 350 W TDP. It is rarely the best choice on tokens per joule in any regime, but it is frequently the cheapest way to get 24 GB, and price per token/sec is a separate axis from tokens per joule. If electricity is cheap and capital is scarce, the 3090 still makes sense. If the box runs 24/7 for years, the power difference compounds.

## Pitfalls and how to diagnose them

**Measuring board power instead of wall power.** `nvidia-smi --query-gpu=power.draw` reports the GPU die, not the outlet. On a single-GPU box the PSU, CPU, and fans add 30–80 W at idle and more under load. Diagnose by comparing `nvidia-smi` against a wall meter during a fixed workload; the gap is your overhead, and it is constant, so it disproportionately penalizes efficient cards.

**Benchmarking only the saturated case.** A `vllm bench serve` run without `--request-rate` measures peak, not steady state. Diagnose by running the same benchmark twice, once unthrottled and once at your real request rate, and comparing tokens per joule. If they differ by more than 30%, the unthrottled number is not your number.

**Ignoring KV cache pressure.** Long contexts inflate KV cache, which forces vLLM to preempt requests, which tanks throughput while power stays high. Diagnose with `vllm:gpu_cache_usage_perc` from the metrics endpoint; sustained values above ~0.95 mean you are preempting, and tokens per joule collapses. Lower `--max-model-len` or raise `--gpu-memory-utilization` (carefully) to fix it.

**Quantization changing the power profile.** An AWQ 14B model uses less memory bandwidth than FP16, so it draws less power per token — but it also produces tokens faster, so the tokens-per-joule improvement is larger than the power drop alone suggests. Diagnose by benchmarking the quantized and unquantized checkpoints of the same model on the same card and comparing both throughput and wall draw.

**Thermal throttling on sustained runs.** A 4090 in a small case will hit its power or thermal limit within minutes and settle below boost. Diagnose by logging `nvidia-smi --query-gpu=clocks.sm,power.draw,temperature.gpu --format=csv -l 1` during a 30-minute run; a falling SM clock with rising temperature means the sustained number is the real one, and the short-run benchmark overstated throughput.

**Mixing measurement windows.** Throughput sampled over 10 seconds divided by power sampled over 10 minutes produces a meaningless ratio. Diagnose by aligning both series to the same wall-clock window and integrating energy (watt-seconds) rather than averaging instantaneous power.

## FAQ

**Does the RTX 4090 really beat the A6000 on tokens per joule?**

Only under sustained high concurrency. At low request rates with idle gaps, the A6000's lower TDP and idle floor usually win. The 4090's advantage is peak throughput, which only translates to energy efficiency when the GPU stays busy.

**Can a 14B model run on a 24 GB card without quantization?**

Not in FP16. The weights alone need roughly 28 GB. It runs on a 24 GB card only after 4-bit quantization (AWQ or GPTQ), which brings weights to roughly 8–9 GB and leaves room for KV cache.

**Why measure at the wall instead of with nvidia-smi?**

Because the electricity bill is measured at the wall. `nvidia-smi` reports die power and excludes PSU losses, CPU, RAM, and fans. On a single-GPU box those overheads are a large enough fraction of total draw to change which card wins.

**What request rate should a benchmark use?**

Whatever the server actually sees. A home assistant box might average 0.1–1 request/sec; a small team server might see 5–10. Run `vllm bench serve` with `--request-rate` set to that figure, not unthrottled, or the result describes a workload that does not exist.

**Does quantization improve tokens per joule?**

Usually yes, for two reasons: lower memory bandwidth per token reduces power draw, and higher throughput finishes the work sooner. The combined effect is larger than the power reduction alone.

**Is the RTX 3090 still worth buying for local serving?**

It depends on the price of electricity and the duty cycle. It offers 24 GB at a lower capital cost than the 4090 or A6000, but its 350 W TDP and Ampere efficiency make it rarely the best on tokens per joule. For intermittent use on cheap power, it remains a reasonable buy.

## Sources

- [Benchmark Suites - vLLM](https://docs.vllm.ai/en/latest/benchmarking/)
- [vLLM Metrics](https://docs.vllm.ai/en/latest/serving/metrics.html)
- [GeForce RTX 4090 Graphics Cards - NVIDIA](https://www.nvidia.com/en-us/geforce/graphics-cards/40-series/rtx-4090/)