---
title: "128 GB of Unified Memory at 273 GB/s: What a GB10 Desk Box Cannot Run"
date: 2026-12-08 10:10:10
updated: 2026-12-08 10:10:10
tags:
  - hardware
categories:
  - Hardware
keywords: "gb10, memory-bandwidth, inference, 128 gb of unified memory at 273 gb s what a gb10 desk box cannot run"
description: "A 128 GB GB10 box fits models a 24 GB card cannot, and 273 GB/s of bandwidth means most of them decode at single digit tokens per second"
cover: /img/covers/7f7f1e45.webp
abbrlink: 7f7f1e45
---
*

128 GB of unified memory lets a GB10 box load models that will never fit on a 24 GB card, and 273 GB/s of bandwidth decides that most of them decode at single-digit tokens per second.

ServeTheHome reviewed the MSI EdgeXpert MS-C931 on 7 December: a 1.2 litre desktop with NVIDIA's GB10 superchip, 128 GB of soldered LPDDR5X, a 48-SM Blackwell GPU, two 200 GbE QSFP112 ports on a ConnectX-7 NIC, and a 240 W USB-C power brick. The chassis is 151 by 110 by 52 millimetres and the only thing distinguishing it from the other GB10 boxes on the market is cooling, storage and a Kensington slot.

That sameness is the story. NVIDIA has standardised the platform tightly enough that every vendor ships the same compute and the same memory, which means the buying decision is about ports, power and price rather than about silicon. It also means the performance ceiling is a published number, and you can predict what the box will do before you buy it.

## The spec sheet every GB10 box shares

| Component | Specification | Consequence |
|---|---|---|
| CPU | 10× Cortex-X925 + 10× Cortex-A725 | fast enough for tokenisation and orchestration |
| GPU | Blackwell GB20B, 48 SMs | prefill compute, not decode bandwidth |
| Memory | 128 GB LPDDR5X-8533, soldered | models up to ~120 GB at 4-bit |
| Bandwidth | 273 GB/s (8533 MT/s × 256-bit, derived) | the number that sets decode speed |
| Networking | ConnectX-7, 2× 200 GbE, 1× 10 GbE | scale-out between boxes |
| PCIe | 5.0 root ports, x4 maximum | the NIC appears as four interfaces |
| Power | 240 W external USB-C adapter | whole-system envelope |
| Volume | about 1.2 L | desk, not rack |

The bandwidth figure is arithmetic rather than a benchmark: 8,533 million transfers per second across a 256-bit bus is 273 gigabytes per second, and that is what the memory can deliver to the GPU in the best case.

## Decode is a division problem

Generating one token requires reading every weight the model touches for that token. For a dense model that is the whole model; for a mixture of experts it is the active experts plus the attention weights. Time per token is bytes read divided by bandwidth, and [tokens per second](/posts/4625b861/) is the inverse.

| Model | Weights at 4-bit | Theoretical ceiling at 273 GB/s | Ceiling at 1,008 GB/s (RTX 4090, 24 GB) |
|---|---|---|---|
| 8B dense | ~4 GB | ~68 tok/s | ~252 tok/s, fits |
| 30B dense | ~15 GB | ~18 tok/s | ~67 tok/s, does not fit |
| 70B dense | ~35 GB | ~7.8 tok/s | does not fit |
| 120B MoE, 12B active | ~6 GB active, ~60 GB resident | ~45 tok/s | does not fit |
| 405B dense | ~202 GB | does not fit | does not fit |

These are ceilings derived from the bandwidth and the weight size, not measurements. Real throughput lands somewhere between half and three quarters of them once KV cache reads, attention over long contexts and scheduling overhead are counted, which puts a 70B dense model in the three to five token per second range — usable for batch work, painful for conversation.

The MoE row is the interesting one. A 120B model with 12B active parameters reads roughly a tenth of its weights per token, so it decodes several times faster than a 70B dense model while being much larger. That is the workload a 128 GB box is actually built for: models too big for a consumer card, sparse enough to be fast anyway.

## Prefill is where 48 SMs hurt

Decode is a memory problem. Prefill is a compute problem, and the GPU here is a small slice of a data centre part. NVIDIA quotes the GB10 at about one petaflop of sparse FP4, which sounds large until you divide by the work.

A rough prefill estimate is two operations per parameter per token, so a 30B model processing a 10,000 token prompt needs about 600 billion operations. At an effective 200 teraflops after utilisation losses that is three milliseconds of pure compute, which is fine. At 100,000 tokens it is 30 milliseconds, and the KV cache you are building is now the thing competing with weights for memory bandwidth.

In practice, long-context agent workloads are where a GB10 box feels slow, and it is not the decode that disappoints. It is the first token.

## Two 200G ports that are four interfaces

The networking is the most interesting part of the design and the most likely to surprise a buyer. The ConnectX-7 needs PCIe 5.0 x8 to be fully fed, and the GB10 root ports provide x4 at most. The NIC is wired to two x4 links, which gives the right aggregate bandwidth but presents the device to the system as four network interfaces.

| Check | Command | What you want to see |
|---|---|---|
| Link width | `lspci -vv -s $(lspci \| grep -i connectx \| cut -d' ' -f1)` | LnkSta: 32GT/s, x4 per function |
| Interface count | `ibdev2netdev` or `ip -br link` | four netdevs for two ports |
| Cable | `ethtool <if>` | 200000Mb/s, full duplex |
| Topology | `nvidia-smi topo -m` | NVLink absent, PCIe paths |

```bash
# Confirm the fabric before you buy a switch
lspci -vv | grep -A3 -i "connectx" | grep -E "LnkCap|LnkSta"
for i in $(ls /sys/class/net | grep -E '^(en|ib)'); do
  printf '%s ' "$i"; cat /sys/class/net/$i/speed 2>/dev/null || echo n/a
done
```

The practical consequence is that a two-box cluster over a single 200G cable works, and a larger cluster works with a switch, but you are configuring four interfaces per box rather than two, and any bonding or routing scheme has to account for that.

## Power, noise and the adapter

[240 W over USB-C](/posts/af2bdd88/) is the extended power range limit, and the whole system shares it between the SoC, the memory, the NIC and the SSD. That is why the box is quiet: there is no room in the budget for a 400 W burst. It also means sustained inference runs close to the adapter's limit, and a cheap 240 W brick that cannot hold its rating under load will cause throttling that looks like a thermal problem.

Check the power supply before you blame the cooling. A [watt meter at the wall](/posts/9924248d/) during a long generation is the fastest diagnostic, and it should sit steady rather than sawtoothing.

## The number to compute before buying

Take your model, work out the bytes it reads per token at your quantisation, and divide 273 by it. If the answer is under fifteen, this box is a prefill and batch machine that you will drive from a queue rather than a chat window. If the answer is over thirty, it is a desktop assistant that runs entirely on your desk with no per-token bill.

Do that arithmetic for the three models you actually use, not for the largest one you can imagine, and write the three numbers down. The GB10's memory is generous and its bandwidth is not, and which of those two facts binds depends entirely on what you plan to run.

## FAQ

**What is the theoretical token rate for a 70B dense model on a GB10 box?**

A 70B dense model at 4-bit is roughly 35 GB, which at 273 GB/s gives a ceiling of about 7.8 tokens per second. Real throughput lands between half and three quarters of that, putting it in the three to five token per second range. That is usable for batch work but painful for conversation.

**Why does a 120B mixture-of-experts model decode faster than a 70B dense model?**

A 120B MoE with 12B active parameters reads roughly a tenth of its weights per token, so it decodes several times faster than a 70B dense model despite being much larger. Its theoretical ceiling is about 45 tokens per second. This is the workload a 128 GB box is built for.

**Why does a GB10 system show four network interfaces for two 200G ports?**

The ConnectX-7 needs PCIe 5.0 x8 to be fully fed, but GB10 root ports provide x4 at most. The NIC is wired to two x4 links, giving the right aggregate bandwidth but presenting the device as four network interfaces. Any bonding or routing scheme has to account for that.

**Why does a GB10 box feel slow on long-context agent workloads?**

Decode is a memory problem, but prefill is a compute problem, and the 48-SM GPU is a small slice of a data centre part. At 100,000 tokens the KV cache being built competes with weights for memory bandwidth. The first token, not the decode, is what disappoints.

**What should I check before blaming cooling for throttling on a GB10 box?**

The whole system shares a 240 W USB-C adapter between the SoC, memory, NIC and SSD, so sustained inference runs close to the adapter's limit. A cheap brick that cannot hold its rating under load causes throttling that looks thermal. A watt meter at the wall during a long generation should sit steady rather than sawtooth.

## Sources

- [Hardware Overview — DGX Spark User Guide](https://docs.nvidia.com/dgx/dgx-spark/hardware.html)
- [NVIDIA DGX Spark Review The GB10 Machine is so Freaking Cool - Page 2 of 4 - Ser](https://www.servethehome.com/nvidia-dgx-spark-review-the-gb10-machine-is-so-freaking-cool/2/)
- [NVIDIA GB10 Specs | TechPowerUp GPU Database](https://www.techpowerup.com/gpu-specs/gb10.c4342)
