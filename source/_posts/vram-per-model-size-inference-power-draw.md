---
title: VRAM per Model Size and the Watts Behind Each Token
date: 2026-12-26 05:41:18
updated: 2026-12-26 05:41:18
tags:
  - ai
  - gpu
  - hardware
categories:
  - AI
  - AI Hardware
keywords: ai, gpu, hardware, vram per model size inference power draw
description: "The arithmetic is simple enough to do before purchase. Hugging Face's quantization documentation gives the baseline: models load in bf16 at 2 bytes per…"
cover: /img/covers/b51b740e.webp
abbrlink: "b51b740e"
---

Weights are not the memory budget. For a decoder-only transformer served by vLLM, the VRAM you need is the quantized weight footprint plus the KV cache for every concurrent token plus a fixed overhead for CUDA graphs and the runtime, and [the watts you burn per generated token](/posts/347ebab6/) scale with batch size, not with model size alone. Buyers who compare cards on weight size alone end up with a GPU that fits the checkpoint and OOMs on the first long prompt.

The arithmetic is simple enough to do before purchase. Hugging Face's quantization documentation gives the baseline: models load in bf16 at 2 bytes per parameter, so an 8B model needs about 16 GB for weights in bf16, about 8 GB at 8 bits, and about 4–5 GB at 4 bits. Everything above that is serving headroom, and the headroom is where the interesting decisions live.

## Weight footprint at 4-bit and 8-bit

The weight term is the easy one. Multiply parameter count by bytes per parameter, add a small margin for embeddings, norms, and quantization scales, and round up to the next sensible card size.

| Model size | bf16 weights | 8-bit weights | 4-bit weights | Practical 4-bit serving floor (8K ctx, batch 8) |
|---|---|---|---|---|
| 7B | ~14 GB | ~7 GB | ~3.5–4.5 GB | 12–16 GB |
| 8B | ~16 GB | ~8 GB | ~4–5 GB | 16–24 GB |
| 13B | ~26 GB | ~13 GB | ~7–8 GB | 24 GB |
| 34B | ~68 GB | ~34 GB | ~17–19 GB | 48 GB |
| 70B | ~140 GB | ~70 GB | ~35–40 GB | 80 GB (single) or 2×48 GB |

The last column is the one that matters for procurement. A 70B model at 4 bits fits in roughly 40 GB of weights, which sounds like a single 48 GB card until the KV cache and graph capture are accounted for. In practice 70B at 4-bit wants an 80 GB card or a tensor-parallel pair, and the pair is usually the better buy because it also gives you cache room for real concurrency.

Quantization method matters less for the weight term than people expect. AWQ, GPTQ, bitsandbytes NF4, and GGUF Q4_K_M all land within a gigabyte or so of each other at the same nominal bit width; the differences show up in throughput and accuracy, not in the memory line item. The Hugging Face overview notes that each method makes a different tradeoff between memory, speed, and accuracy, and that some methods (AWQ, AutoRound, AQLM, compressed-tensors, GGUF) can only be loaded from a pre-quantized checkpoint rather than quantized on the fly. For a serving deployment, prefer a pre-quantized checkpoint with a known kernel backend over dynamic quantization at load time.

## The KV cache is the line item that kills builds

vLLM's memory conservation guide is explicit that context length and batch size are the two levers that reduce memory after weights. Both act on the KV cache. The cache size is roughly:

```
kv_bytes = 2 (K and V) * layers * kv_heads * head_dim * bytes_per_element * tokens_in_flight
```

For a typical 8B model with grouped-query attention, that works out to a few hundred kilobytes per token across the whole batch. At 8K context and 8 concurrent sequences, that is tens of gigabytes on some architectures and single-digit gigabytes on others — which is exactly why the serving floor in the table above is a range rather than a number. Two models with the same parameter count can differ by a factor of two in KV footprint depending on layer count and KV head count.

The controls vLLM exposes are direct:

```bash
vllm serve meta-llama/Llama-3.1-8B-Instruct \
  --quantization awq \
  --max-model-len 8192 \
  --max-num-seqs 8 \
  --gpu-memory-utilization 0.90
```

`--max-model-len` caps the context the scheduler will admit, `--max-num-seqs` caps concurrent sequences, and `--gpu-memory-utilization` sets the fraction of card memory vLLM is allowed to claim for weights plus cache plus runtime. Setting the utilization too high is the most common cause of a startup OOM that looks like a weight problem but is actually graph capture.

## CUDA graphs and the fixed overhead

vLLM captures CUDA graphs by default to cut launch overhead, and those graphs consume GPU memory on top of weights and cache. The documentation offers two ways to trade that memory back for latency. The first is to shrink the capture set:

```python
from vllm import LLM
from vllm.config import CompilationConfig, CompilationMode

llm = LLM(
    model="meta-llama/Llama-3.1-8B-Instruct",
    compilation_config=CompilationConfig(
        mode=CompilationMode.VLLM_COMPILE,
        cudagraph_capture_sizes=[1, 2, 4, 8, 16],
    ),
)
```

By default the capture sizes go up to `max_num_seqs`, so a server configured for 256 concurrent sequences captures graphs for a lot of batch sizes. Trimming the list to the sizes actually seen in production frees memory that the KV cache can then use. The second option is `enforce_eager=True`, which disables graph capture entirely at the cost of per-token launch overhead. For a single-user homelab box that is often the right call; for a shared endpoint it usually is not.

## Watts per token per second

Power draw during decode is dominated by memory bandwidth and batch size, not by parameter count in a linear way. A 7B model at batch 1 keeps the SMs mostly idle waiting on weight reads; the same model at batch 32 saturates them and the watts per token drop sharply because each weight read serves 32 tokens instead of one. That is the entire economic argument for batching, and it is why price per token/sec should be computed at the concurrency you actually expect, not at batch 1.

A workable model for a buyer's spreadsheet, using typical board power for the class of card rather than a specific SKU:

| Configuration | Board power (W) | Aggregate decode throughput (tok/s) | Joules per token |
|---|---|---|---|
| 8B, 4-bit, batch 1 | 250 | 60–90 | 2.8–4.2 |
| 8B, 4-bit, batch 16 | 300 | 600–900 | 0.33–0.50 |
| 70B, 4-bit, batch 1, TP=2 | 700 | 15–25 | 28–47 |
| 70B, 4-bit, batch 16, TP=2 | 800 | 150–250 | 3.2–5.3 |

The ranges are wide because throughput depends on prompt length, output length, kernel backend, and whether speculative decoding is enabled. The ratios are the stable part: batching cuts [joules per token](/posts/deb6a0a7/) by roughly an order of magnitude, and a 70B model costs roughly ten times the energy per token of an 8B model at the same batch size. If the workload is interactive single-user chat, the 70B number is the one that shows up on the electricity bill. If the workload is batch summarization, the batched numbers apply and the gap narrows.

Price per token/sec follows directly. Take the card's purchase price, divide by the aggregate throughput at the target batch size, and you have capital cost per token/sec. Do the same with joules per token and your electricity rate for operating cost. The two rarely point at the same card: the cheapest capital cost per token/sec is usually a mid-range card running an 8B model at high batch, while the cheapest energy per token is the same configuration with a more efficient power supply and a lower-wattage board.

## Tensor parallelism and multi-GPU math

Tensor parallelism splits the model across cards, and vLLM's guide is blunt about the cost: with TP enabled, each process reads the whole model and splits it into chunks, so disk read time scales with the tensor parallel size. Converting the checkpoint to a sharded format once removes that penalty and makes load time constant regardless of TP size.

```bash
python examples/features/sharded_state/load_sharded_state_offline.py \
  --model meta-llama/Llama-3.1-70B-Instruct \
  --output-dir /models/llama-70b-sharded \
  --tensor-parallel-size 2
```

Two operational notes from the same page. First, avoid calling CUDA device functions such as `torch.accelerator.set_device_index` before vLLM initializes, or you get `RuntimeError: Cannot re-initialize CUDA in forked subprocess`; use `CUDA_VISIBLE_DEVICES` to control device selection instead. Second, TP does not reduce total VRAM need — it distributes it — so the aggregate cache capacity across cards is what determines your concurrency ceiling, and interconnect bandwidth determines whether the split hurts throughput.

## Pitfalls and how to diagnose them

**Startup OOM that is not a weight problem.** The checkpoint fits, the server still dies during initialization. Cause is almost always CUDA graph capture or an over-aggressive `--gpu-memory-utilization`. Diagnose by setting `enforce_eager=True` and restarting; if it comes up, trim `cudagraph_capture_sizes` rather than leaving eager mode on permanently.

**Requests queued despite free VRAM.** The scheduler is refusing to admit sequences because the KV cache block pool is exhausted, not because weights are large. Lower `--max-model-len` or `--max-num-seqs`, or raise `--gpu-memory-utilization` if there is genuinely headroom. Watch the preemption and cache-usage metrics rather than `nvidia-smi`.

**Throughput far below the table above.** Check batch size first. A server running at effective batch 1 will show the batch-1 joules-per-token figure no matter how good the card is. If batching is high and throughput is still low, the quantization kernel may be falling back to a slow path — verify the checkpoint's quantization method is supported by the installed kernel backend rather than being dequantized at runtime.

**Load time growing with TP size.** The unsharded checkpoint is being read by every process. Convert to a sharded checkpoint once, as above.

**Accuracy complaints after quantization.** The Hugging Face overview is clear that fewer bits cost some accuracy and that methods differ in the tradeoff. If 4-bit quality is unacceptable for a task, 8-bit at double the weight footprint is the honest fix; do not try to recover it with sampling parameters.

**SM100 sparse indexer memory spikes.** On SM100 hardware the sparse indexer computes decode logits in chunks sized by `VLLM_SPARSE_INDEXER_MAX_DECODE_LOGITS_MB` (default 2048, 0 disables chunking). Logits are BF16 for DeepSeek models and FP32 for others; `--attention-config.indexer_logits_dtype bfloat16` halves the FP32 case. A smaller budget reserves less memory but launches more chunks.

## FAQ

**How much VRAM does a 70B model need at 4-bit?**

Roughly 35–40 GB for weights alone, per the 2-bytes-per-parameter bf16 baseline halved twice with a margin. Add KV cache for the target context and concurrency plus CUDA graph overhead, and the practical floor is an 80 GB card or a tensor-parallel pair of 48 GB cards.

**Is 8-bit worth double the memory over 4-bit?**

Only if the task is sensitive to quantization error. The weight term doubles, which usually pushes an 8B model from a 16 GB card to a 24 GB card and a 70B model from one 80 GB card to two. Measure task accuracy at 4-bit before paying for the extra card.

**Why does batch size change watts per token so much?**

Because decode is memory-bandwidth bound at low batch. Each weight read serves one token at batch 1 and many tokens at batch 16, so the energy cost of the same memory traffic is amortized across more output. The table above shows roughly an order-of-magnitude reduction.

**Does tensor parallelism reduce total VRAM requirements?**

No. It distributes weights and cache across cards. Total aggregate VRAM need is unchanged, and interconnect traffic adds latency. TP is for fitting a model that will not fit on one card, not for saving memory overall.

**What is the cheapest way to cut VRAM without changing the model?**

Lower `--max-model-len` and `--max-num-seqs`, then trim `cudagraph_capture_sizes`. All three reduce cache or graph overhead without touching weights or accuracy. `enforce_eager=True` is the last resort because it costs throughput.

**How should price per token/sec be calculated for a purchase decision?**

Divide card price by aggregate decode throughput at the concurrency you expect, then add operating cost from joules per token times your electricity rate. Compute both at batch 1 and at production batch; the ranking of cards frequently flips between the two.

## Sources

- [Conserving Memory - vLLM](https://docs.vllm.ai/en/latest/configuration/conserving_memory.html)
- [Quantization Overview - Hugging Face Transformers](https://huggingface.co/docs/transformers/main/en/quantization/overview)