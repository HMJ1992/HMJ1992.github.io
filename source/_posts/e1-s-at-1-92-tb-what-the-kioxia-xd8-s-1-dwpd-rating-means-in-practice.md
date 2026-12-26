---
title: "E1.S at 1.92 TB: What the Kioxia XD8's 1 DWPD Rating Means in Practice"
date: 2026-12-04 09:55:57
updated: 2026-12-04 09:55:57
tags:
  - hardware
categories:
  - Hardware
keywords: "ssd, e1s, endurance, e1 s at 1 92 tb what the kioxia xd8 s 1 dwpd rating means in practice"
description: "A 1 DWPD rating at 1.92 TB is a 22 MB/s sustained write budget over five years, and the 3.1 GB/s burst number hides that limit"
cover: /img/covers/2f81b025.webp
abbrlink: 2f81b025
---
*

The Kioxia XD8's 1.92 TB model is rated at 1 DWPD, which works out to a sustained write budget of about 22 MB/s averaged over five years. Buy it for read-heavy nodes, and do not let the 3.1 GB/s burst number talk you into putting it in a [write-heavy](/posts/e4c70738/) one.

ServeTheHome published a review of the Kioxia XD8 in E1.S on December 3. It is a PCIe Gen5 x4, NVMe 2.0 data-center drive on BiCS5 112-layer TLC, offered at 1.92, 3.84 and 7.68 TB in both 9.5 mm and 15 mm E1.S heights. The 1.92 TB sample is rated for 12.5 GB/s sequential read, 3.1 GB/s sequential write, 1.7 million random 4K read IOPS, 100,000 random write IOPS, 17 W active and 5 W idle, at 1 drive write per day.

Those numbers are a coherent design statement: this is a read-optimized drive in the smallest server form factor, aimed at hyperscalers who need more room for compute per rack unit. What the spec sheet does not do is tell you whether your workload fits, because 1 DWPD is a five-year average, not an instantaneous limit.

## The number that matters is the write budget

[Endurance](/posts/bea48ae9/) ratings are quoted as drive writes per day over a warranty period, and the conversion to a steady-state throughput is trivial but rarely done:

```
bytes/day = capacity × DWPD
MB/s      = bytes/day / 86400 / 1e6
```

For the three capacities:

| Capacity | DWPD | TB written per day | Sustained MB/s budget | Burst write rating |
|---|---|---|---|---|
| 1.92 TB | 1 | 1.92 | 22.2 | 3.1 GB/s |
| 3.84 TB | 1 | 3.84 | 44.4 | not listed |
| 7.68 TB | 1 | 7.68 | 88.9 | 5.8 GB/s |

A 22 MB/s continuous write budget sounds absurd next to a 3.1 GB/s peak, and that gap is the entire point. Drives are built to absorb bursts into [SLC cache](/posts/35b268a0/) and to sit idle most of the time. A node that writes 200 MB/s around the clock will consume the 1.92 TB model's five-year endurance in roughly seven months of runtime, and the drive will not warn you until the spare blocks are gone.

One more conversion is worth keeping on a sticky note: 1.92 TB per day is 22.2 MB/s, and 22.2 MB/s is roughly one 1080p video stream's worth of writes, sustained, forever.

Work the arithmetic once for your own box before ordering: total bytes written per day divided by capacity gives your real DWPD. A Proxmox host logging to local disk, a container registry, a metrics store and a video ingest box are four completely different answers to that question, and only the first one is comfortable at 1 DWPD.

## Why the 3.1 GB/s rating is not the interesting one

Sequential write on a TLC drive is a cache measurement. The controller writes incoming data to a portion of the NAND configured as SLC, which is fast, and folds it into TLC later. The 3.1 GB/s figure describes the [SLC window](/posts/3f5b5b53/) and the fold rate combined, and both shrink as the drive fills.

The 1.92 TB model's random write rating, 100,000 IOPS at 4K, is the more honest number for a database or a log store: at 4 KB per operation that is 400 MB/s of random writes, which is respectable, and it is also three times the sequential rating's implied endurance cost per second if sustained. Mixed workloads land between the two.

Read is where the drive is genuinely strong and where the money went. 12.5 GB/s sequential and 1.7 million random read IOPS at 1.92 TB is the same read spec as the 7.68 TB model, which is unusual: normally small capacities lose read parallelism along with the extra NAND packages. Kioxia kept the read path intact and let the write endurance scale with capacity.

## Form factor is the actual product

E1.S exists because M.2 2280 does not belong in a 1U server. The comparison that matters:

| Format | Width | Hot swap | Cooling | Typical drive power |
|---|---|---|---|---|
| M.2 2280 | 22 mm | no | none, throttles | 8–12 W |
| E1.S 9.5 mm | 31.5 mm | yes, with carrier | minimal | up to ~20 W |
| E1.S 15 mm | 31.5 mm | yes, with carrier | heatsink room | 17–25 W |
| U.2 15 mm | 69.85 mm | yes | heatsink room | 20–25 W |

The 15 mm variant is the one in this review, and the extra 5.5 mm is there for a heatsink rather than for NAND. A Gen5 drive at 17 W in a 31.5 mm wide slot needs somewhere to put the heat, and 9.5 mm does not have it. If your chassis only takes 9.5 mm, budget for airflow across the drive cage or expect the controller to throttle during long writes, which will show up as a write rate that starts at 3 GB/s and settles near 1 GB/s after a minute.

Twelve drives at 17 W active is 204 W of storage power in a 1U. That is the number that decides your PSU and your fan curve, not the sequential throughput. The 5 W idle figure is the one that shows up on the electricity bill: twelve of them at idle is 60 W, which is 525 kWh a year at continuous operation, before any fans move air across them.

## Measuring your own workload against the budget

Do this before you commit a node to these drives:

```bash
# sustained write, 128k, direct IO, ten minutes
fio --name=w --filename=/dev/nvme1n1 --rw=write --bs=128k \
    --iodepth=32 --ioengine=libaio --direct=1 --runtime=600 --time_based

# what the drive thinks it has written, in 512,000-byte units
smartctl -a /dev/nvme1n1 | grep -E 'Data Units Written|Percentage Used'
```

Multiply data units written by 512,000 to get bytes. Snapshot that value weekly; the delta over seven days is your actual DWPD, and it is the only endurance figure that reflects your workload. `Percentage Used` is the drive's own estimate against its rated endurance, and on a used drive it is the first thing to check before buying second-hand.

```bash
# estimate fill-level write collapse
fio --name=f --filename=/dev/nvme1n1 --rw=write --bs=1M \
    --size=95% --iodepth=16 --direct=1 --runtime=300
```

The second run, into a 95% full drive, tells you what happens when the SLC window is exhausted. On a read-optimized TLC drive the drop is steep, and it is the number your nightly backup job will actually experience.

## What to buy it for

Read-mostly nodes: [container image caches](/posts/e1594942/), model weight stores, media serving, a Prometheus or Loki box whose writes are small and steady. In those roles the 1.92 TB model's 22 MB/s budget is comfortable, the read specs are the same as the big capacity, and the E1.S footprint buys back drive bay space you can spend on GPUs.

Do not buy it as a backup target that ingests a nightly full, as a database primary with a write-ahead log on the same device, or as the landing zone for a video pipeline. Those workloads want capacity-scaled endurance, and the 7.68 TB model at 88.9 MB/s of budget is the version to price instead. The per-terabyte cost looks worse until you divide by the endurance you are actually consuming, at which point the small drive is the expensive one.

## FAQ

**How many MB/s of sustained writes does the 1.92 TB Kioxia XD8's 1 DWPD rating allow?**

About 22 MB/s averaged over five years. The conversion is capacity times DWPD, divided by 86,400 seconds and 1e6 to get MB/s, so 1.92 TB per day works out to 22.2 MB/s. That is the sustained write budget the endurance rating implies, not an instantaneous limit.

**What happens if I write 200 MB/s continuously to the 1.92 TB model?**

You consume its five-year endurance in roughly seven months of runtime. The 22 MB/s budget is a five-year average, so a node writing well above it burns through rated endurance proportionally faster. The drive gives no warning until the spare blocks are gone.

**Why is the sequential write rating 3.1 GB/s when the endurance budget is only 22 MB/s?**

Because sequential write on a TLC drive is a cache measurement. The controller writes to NAND configured as SLC first, then folds it into TLC later, and the 3.1 GB/s figure describes the SLC window and fold rate combined. Both shrink as the drive fills, so the gap between peak and sustained budget is expected.

**Is the 1.92 TB model's read performance worse than the larger capacities?**

No. It carries the same read spec as the 7.68 TB model: 12.5 GB/s sequential read and 1.7 million random 4K read IOPS. Normally small capacities lose read parallelism along with the extra NAND packages, but Kioxia kept the read path intact and let write endurance scale with capacity instead.

**How do I measure my own workload's real DWPD on these drives?**

Snapshot the Data Units Written value from `smartctl -a` weekly; multiply by 512,000 to get bytes, and the delta over seven days is your actual DWPD. `Percentage Used` is the drive's own estimate against rated endurance. That measured figure is the only endurance number that reflects your workload, so check it before committing a node.

## Sources

- [Kioxia XD8 E1.S 1.92TB SSD Review](https://www.servethehome.com/kioxia-xd8-e1-s-1-92tb-ssd-review/)
- [Kioxia XD8 PCIe 5.0 EDSFF E1.S Solid-State Drives (SSDs)](https://www.mouser.com/new/kioxia/kioxia-xd8-e1-s-ssds/)
