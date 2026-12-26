---
title: "An 8-Node GB10 Cluster for a 1.1T MoE: The Fabric Is the Bill"
date: 2026-12-05 09:29:39
updated: 2026-12-05 09:29:39
tags:
  - ai
categories:
  - AI
keywords: "moe, inference, networking, an 8 node gb10 cluster for a 1 1t moe the fabric is the bill"
description: "A 1.1T-parameter MoE fits across eight GB10 nodes on paper, but 25 GB/s of interconnect and per-token all-to-all traffic decide whether it serves"
cover: /img/covers/8933ab1b.webp
abbrlink: 8933ab1b
---
*

A 1.1-trillion-parameter mixture-of-experts model does fit across [eight GB10 nodes](/posts/e4c70738/), but the terabyte of pooled memory is the easy part. What decides whether it serves at a usable rate is the 200 Gb/s link between nodes, and that is the number to measure before you buy anything.

ServeTheHome ran Amazon's new open-weight Ergo model, 1.1T parameters in an MoE layout, on an eight-node GB10 cluster this week and got it answering prompts. The interesting part of that write-up is not the parameter count. It is that eight boxes with 128 GB each are being treated as one machine, which only works if the traffic between them stays small. For dense models it does not. For MoE it sometimes does, and the difference is arithmetic you can do on a napkin.

## Where 1.1T actually lands

GB10 nodes carry [128 GB of unified LPDDR5X](/posts/b8f48ac6/) per unit at roughly 273 GB/s. Eight of them pool to 1 TB and 2.2 TB/s of aggregate bandwidth, which sounds like a [small datacenter](/posts/347e0652/). Then you price the weights.

| Item | Per node | Eight nodes |
|---|---|---|
| Unified memory | 128 GB | 1024 GB |
| Memory bandwidth | 273 GB/s | 2184 GB/s (aggregate, not additive in practice) |
| Weights at 4-bit | ~69 GB | ~550 GB |
| Weights at 8-bit | ~138 GB | ~1100 GB (does not fit with KV cache) |
| Link to peers | 200 Gb/s | ~25 GB/s per node |

The 4-bit and 8-bit figures are derived, not measured: 1.1e12 parameters times 0.5 or 1.0 bytes per parameter. The point of the table is the last row. Every node can read its own weights at 273 GB/s and can reach any other node at 25 GB/s. That is a ten-to-one penalty the moment a token needs an expert that lives somewhere else.

## Experts turn memory into routing

A dense 1.1T model would need every node to touch every weight for every token, which is why nobody serves one on this hardware. MoE changes the shape of the problem: a router picks a few experts per token, so the active parameter count per token might be 40 to 60 billion while the resident count is 1.1 trillion. Compute per token drops by more than an order of magnitude. Traffic does not drop by the same factor, because the selected experts are scattered across eight nodes and every layer needs an all-to-all exchange to get activations to the right place.

| Quantity | Illustrative value | Consequence |
|---|---|---|
| Active params per token | 50B (derived from a 1-in-22 activation ratio) | ~25 GB of weights read per token if unshared |
| Experts per node | ~1/8 of total | 7/8 of routing decisions cross the fabric |
| All-to-all per layer | hidden size × top-k × batch | grows linearly with batch, not with model size |
| Link capacity | 25 GB/s | a 100 MB exchange takes 4 ms |

The last line is the whole argument. At batch 1, a decode step that pulls 100 MB across the fabric costs about 4 milliseconds on a 25 GB/s link, which caps you near 250 tokens per second before any compute. At batch 32 the same exchange is 3.2 GB and takes 128 ms, so throughput improves but latency per token collapses. There is a batch size where the fabric bill and the compute bill cross, and it is usually lower than people guess.

## Measure the fabric before the model

The failure mode on a cluster like this is not a crash. It is a model that loads, answers the first prompt in two seconds, and then sits at 4 tokens per second because [the interconnect is running at a quarter of its rated speed](/posts/42ccadc8/) or because [one node negotiated a narrower link](/posts/15ea7f46/).

```bash
# per-node topology as the driver sees it
nvidia-smi topo -m

# point-to-point bandwidth between node 0 and each peer
for h in node{1..7}; do
  ib_write_bw -d mlx5_0 -F --report_gbits $h &
done; wait

# collective performance at the sizes your model actually uses
./all_reduce_perf -b 8 -e 2G -f 2 -g 1
./alltoall_perf -b 8 -e 512M -f 2 -g 1
```

Run `alltoall_perf` at the message sizes your hidden dimension produces, not at the default 8-byte floor. A cluster that hits 190 Gb/s on a 1 MB message and 60 Gb/s on a 64 KB message will look fine in a vendor demo and terrible in production, because MoE exchanges are small messages sent often.

## The batch size that pays for the hop

Serving MoE across nodes is a search for [the batch size where per-token compute time exceeds per-token communication time](/posts/1daf089d/). Below that point you are paying latency for nothing. Above it, you amortize the hop.

| Batch | Cross-node bytes per step (derived) | Fabric time at 25 GB/s | Verdict |
|---|---|---|---|
| 1 | ~0.1 GB | 4 ms | latency-bound, fabric dominates |
| 8 | ~0.8 GB | 32 ms | still fabric-bound |
| 32 | ~3.2 GB | 128 ms | compute starts to matter |
| 128 | ~12.8 GB | 512 ms | throughput good, tail latency bad |

These assume 0.1 GB per step at batch 1, which is the sort of figure you get from a 7k hidden size, top-8 routing and fp8 activations. Substitute your own numbers; the shape of the table does not change.

## Quantization is a bandwidth decision, not a quality one

The reflex when a model does not fit is to [drop precision](/posts/5a7b3c21/). On a cluster like this, that reflex is mostly right, but for a reason people state backwards. Going from 8-bit to 4-bit halves the weight traffic, and weight traffic is what the [273 GB/s per node](/posts/347ebab6/) has to carry. Quality loss is the cost; bandwidth relief is the benefit.

| Precision | Weight bytes per 1B params | 1.1T model footprint | Fits in 8 x 128 GB |
|---|---|---|---|
| fp16 | 2.0 GB | 2200 GB | no |
| fp8 | 1.0 GB | 1100 GB | no, with KV cache |
| int4 | 0.5 GB | 550 GB | yes |
| int4 with 4-bit KV | 0.5 GB | ~600 GB | yes, tighter |

The bottom row is where most deployments land, and it is why the KV cache matters as much as the weights. At 8k context and 32 layers, a 1.1T MoE can spend tens of gigabytes on cache alone, which is the difference between fitting at batch 8 and fitting at batch 2. Compute the cache before you compute the weights, because the cache scales with concurrency and the weights do not.

## What to do before you commit to eight boxes

Run the collective benchmarks on the actual cluster, at your actual message sizes, and write the results next to the model's per-layer all-to-all volume. If fabric time exceeds 30 percent of step time at your target batch, the model is too big for the cluster or the cluster is too slow for the model, and no amount of quantization fixes a link.

Then compare against renting. Eight GB10 nodes plus a switch is a five-figure capital purchase with a three-year depreciation curve; the same model on hosted GPUs bills by the hour and lets you walk away when the next architecture lands. The break-even is not a vibe, it is monthly token volume times the gap between your cost per million tokens and the provider's.

Keep the cluster if you need the weights to stay on your premises. Otherwise, measure the link, then rent the link.

## FAQ

**Does a 1.1T-parameter MoE model fit on eight GB10 nodes?**

Yes, at reduced precision. At 4-bit the weights are about 550 GB, and eight GB10 nodes pool to 1 TB of unified memory. At 8-bit the weights reach roughly 1100 GB, which does not fit alongside the KV cache. Most deployments land on int4 with 4-bit KV cache at around 600 GB.

**Why does the 200 Gb/s link between nodes matter so much?**

Each node reads its own weights at 273 GB/s but reaches any peer at only about 25 GB/s, a ten-to-one penalty. In MoE, experts are scattered across nodes and every layer needs an all-to-all exchange. If fabric time exceeds 30 percent of step time at your target batch, the cluster is too slow for the model.

**What batch size makes cross-node MoE serving worthwhile?**

You want the batch size where per-token compute time exceeds per-token communication time. At batch 1, a roughly 0.1 GB exchange takes about 4 ms on a 25 GB/s link, so latency dominates. At batch 32 the exchange grows to about 3.2 GB and 128 ms, where compute starts to matter.

**How should I benchmark the fabric before buying the cluster?**

Run the collective benchmarks on the actual cluster at your actual message sizes, not the default 8-byte floor. MoE exchanges are small messages sent often, so a cluster that looks fine on 1 MB messages can fall to 60 Gb/s on 64 KB ones. Also check per-node topology with `nvidia-smi topo -m` for links that negotiated narrower than rated.

**Should I buy eight GB10 nodes or rent hosted GPUs?**

Buy only if the weights must stay on your premises. Eight nodes plus a switch is a five-figure capital purchase with a three-year depreciation curve, while hosted GPUs bill by the hour and let you walk away when the next architecture lands. The break-even is monthly token volume times the gap between your cost per million tokens and the provider's.

## Sources

- [Amazon Ergo 1.1T MoE Model Running on the 8x NVIDIA GB10 Cluster - ServeTheHome](https://www.servethehome.com/amazon-ergo-1-1t-moe-model-running-on-the-8x-nvidia-gb10-cluster/)
- [Amazon Ergo 1.1T MoE Model Running on the 8x NVIDIA GB10 Cluster | ServeTheHome](https://forums.servethehome.com/index.php?threads/amazon-ergo-1-1t-moe-model-running-on-the-8x-nvidia-gb10-cluster.56910/)
