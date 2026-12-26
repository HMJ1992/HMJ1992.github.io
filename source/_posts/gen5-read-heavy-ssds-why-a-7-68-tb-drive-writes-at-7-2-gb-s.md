---
title: "Gen5 Read-Heavy SSDs: Why a 7.68 TB Drive Writes at 7.2 GB/s"
date: 2026-12-05 09:57:39
updated: 2026-12-05 09:57:39
tags:
  - storage
categories:
  - Hardware
keywords: "ssd, pcie5, storage, gen5 read heavy ssds why a 7 68 tb drive writes at 7 2 gb s"
description: "A Gen5 drive that reads at full link speed and writes at half of it is not broken, it is read-optimized, and the DWPD rating sets its write budget"
cover: /img/covers/a5e25fde.webp
abbrlink: a5e25fde
---
*

A Gen5 data-center SSD that writes at 7.2 GB/s on a 15.75 GB/s link is not underperforming, it is priced for reads. Buy it for a workload that reads, and check the endurance rating before you put a write-heavy job on it.

Tom's Hardware reviewed Kioxia's CD9P-R this week, a 7.68 TB E3.S Gen5 drive aimed at read-heavy servers. It beat its rated read speeds and held a steady write rate, with sequential writes capping near 7.2 GB/s. That cap is the interesting number, because it is roughly 46 percent of what a PCIe 5.0 x4 link can carry, and the gap is a design decision rather than a defect.

## The link is not the limit

PCIe 5.0 runs at 32 gigatransfers per second per lane with 128b/130b encoding, so four lanes carry 128 GT/s, which after encoding is 15.75 GB/s in each direction. A drive reading at 14 GB/s is using almost all of it. A drive writing at 7.2 GB/s is using less than half.

| Path | Theoretical | Typical real | Share of link |
|---|---|---|---|
| Gen5 x4 raw | 15.75 GB/s | n/a | 100% |
| Sequential read | 15.75 GB/s | 13 to 14.5 GB/s | 83 to 92% |
| Sequential write, read-intensive | 15.75 GB/s | 6.5 to 7.5 GB/s | 41 to 48% |
| Random 4K read, QD256 | bandwidth-bound | 2.5 to 3.5 M IOPS | n/a |
| Random 4K write | n/a | 200k to 400k IOPS | n/a |

Reads get the whole link because reads are the easy direction. Writes have to program NAND, and programming is limited by how many dies you can drive in parallel, how much [SLC cache](/posts/35b268a0/) you can afford to reserve, and the [thermal budget in an E3.S shell](/posts/cb7f4a4c/) that has to dissipate 20 to 25 watts in a 7 mm slot.

## Why read-heavy drives exist

Enterprise drives are binned into product lines with the same controller family and different NAND provisioning. Read-intensive parts reserve less overprovisioning and fewer spare blocks, which buys capacity per dollar and costs write endurance.

| Class | Rated endurance | 7.68 TB drive over 5 years | Sustained write behavior |
|---|---|---|---|
| Read-intensive | 1 DWPD | ~14 PB written | fast until SLC cache drains, then steady near 7 GB/s |
| Mixed-use | 3 DWPD | ~42 PB written | higher steady state, more overprovisioning |
| Write-intensive | 10 DWPD | ~140 PB written | needs 30%+ OP, much less capacity per dollar |

Those TBW figures are derived from the DWPD convention, which is capacity times 365 days times 5 years times the DWPD number. They are arithmetic, not measurements, and you should confirm against the datasheet because vendors sometimes rate over three years instead.

The practical consequence: a [1 DWPD 7.68 TB drive](/posts/2f81b025/) tolerates about 4.2 TB of host writes per day for five years. If your workload is a [backup target](/posts/da6166dd/) that ingests 2 TB nightly, you are at half the rating before deduplication, and the drive will be the thing that fails first.

## Test the write path, not the marketing number

Sequential write on an empty drive measures the SLC cache. Sustained write measures the product.

```bash
# sustained write: 200 GB into a pre-filled namespace
fio --name=w --filename=/dev/nvme3n1 --direct=1 --rw=write \
    --bs=1M --iodepth=32 --numjobs=4 --size=50G --runtime=300 \
    --time_based --group_reporting --output-format=json > /tmp/w.json

# temperature and throttle counters while it runs
smartctl -A /dev/nvme3n1 | grep -Ei "temperature|warning|percentage"
nvme smart-log /dev/nvme3n1 | grep -Ei "thermal|throttl|data_units_written"
```

Run it for at least five minutes. The first thirty seconds will show cache-speed numbers that never appear again, and the throttle counters are the only honest signal about whether the E3.S shell can hold that rate in a 1U chassis with eleven neighbors.

## Where this drive belongs

| Workload | Fits | Why |
|---|---|---|
| Model weight loading | yes | pure sequential read, enormous volume |
| Vector index serving | yes | read-mostly, random 4K |
| Log ingestion at 5 TB/day | no | exceeds 1 DWPD after overhead |
| Backup target with nightly fulls | marginal | depends entirely on dedup ratio |
| VM datastore, mixed | no | random write amplification |
| Video scratch | no | sustained sequential write is the whole job |

The pattern is that read-heavy drives are excellent for anything written once and read many times, and wrong for anything that ingests continuously. Most homelab and inference workloads are the former, which is why the 7.2 GB/s write cap rarely hurts in practice and why the cheap capacity is worth taking.

One more wrinkle catches people moving from consumer drives. Consumer TLC parts quote big write numbers because they use a large dynamic SLC cache, and that cache shrinks as the drive fills. An enterprise read-intensive drive with a smaller cache has a worse first-minute number and a better five-hour number, and the second one is what a nightly job experiences.

## A 14 GB/s read is also a CPU problem

Saturating a Gen5 drive takes more than a slot. At 14 GB/s, a 128 KB block arrives every 9 microseconds, and the kernel has to keep up with completions, page cache insertion and the copy into userspace unless you are using O_DIRECT with pre-registered buffers.

| Read path | CPU cost per GB | What it means at 14 GB/s |
|---|---|---|
| Buffered read, single thread | 3 to 6 core-seconds | 40 to 80 cores of copy |
| O_DIRECT, 128 KB blocks | 0.8 to 1.5 core-seconds | 11 to 21 cores |
| io_uring, registered buffers | 0.3 to 0.6 core-seconds | 4 to 8 cores |
| RDMA or peer-to-peer DMA | near zero | memory bandwidth bound |

Those figures are derived from the usual per-byte copy cost of a few tenths of a nanosecond, and they explain why a drive that hits its rated speed in a benchmark tool does not hit it inside an application. The benchmark uses large queues and direct IO. Your service reads 4 KB rows through the page cache and wonders where the throughput went.

```bash
# how deep the queue actually gets, and where the time goes
iostat -x 1 5 | grep -E "Device|nvme3n1"
cat /sys/block/nvme3n1/queue/nr_requests
cat /sys/block/nvme3n1/queue/scheduler

# per-drive interrupt spread: one core at 100% softirq is the usual culprit
grep nvme3 /proc/interrupts | awk '{s=0; for(i=2;i<=NF;i++) s+=$i; print $1, s}'
```

If one core is pinned in softirq while the drive reports 6 GB/s, the fix is queue-to-core affinity or more queues, not a faster drive. `nvme set-feature` can raise the queue count on some controllers, and irqbalance usually does the wrong thing with NVMe queues on a machine that also runs a NIC.

## What to check before you buy

Pull the datasheet, find the endurance line, and multiply: capacity in TB times 365 times 5 times DWPD gives TBW. Divide your expected daily host writes by that number and see what fraction of the drive's life you consume per year.

Then look at the slot. E3.S needs a backplane most consumer boards do not have, and a 25 W drive in a passive 7 mm slot will throttle in a way that makes the write cap look generous. If you are going into an M.2 slot instead, the same silicon in a different shell has a different thermal story, and the heatsink is part of the specification, not an accessory.

## FAQ

**Why does a Gen5 SSD write at only 7.2 GB/s when the link is 15.75 GB/s?**

Because reads and writes are not equally easy. Reads can use almost the whole PCIe 5.0 x4 link, reaching 13 to 14.5 GB/s. Writes must program NAND, which is limited by how many dies run in parallel, how much SLC cache is reserved, and the thermal budget of an E3.S shell dissipating 20 to 25 watts. The 7.2 GB/s cap is a design decision, not a defect.

**What does 1 DWPD mean for a 7.68 TB drive?**

DWPD is drive writes per day, and TBW is calculated as capacity times 365 days times 5 years times the DWPD number. A 1 DWPD 7.68 TB drive works out to about 14 PB written over five years, or roughly 4.2 TB of host writes per day. Confirm against the datasheet, since vendors sometimes rate over three years instead.

**How do I test sustained write speed instead of the SLC cache?**

Write 200 GB into a pre-filled namespace with fio using direct IO, and run it for at least five minutes. The first thirty seconds show cache-speed numbers that never appear again. Watch temperature and throttle counters with smartctl and nvme smart-log while it runs; those counters are the only honest signal about whether the drive holds its rate in a 1U chassis.

**Why doesn't my application reach the drive's rated read speed?**

At 14 GB/s a 128 KB block arrives every 9 microseconds, and the kernel must keep up with completions, page cache insertion and copying into userspace. Buffered single-threaded reads cost 3 to 6 core-seconds per GB, which means 40 to 80 cores of copy at that rate. O_DIRECT, io_uring with registered buffers, or RDMA cut that cost sharply.

**What workloads should not use a read-intensive drive?**

Log ingestion at 5 TB/day exceeds 1 DWPD after overhead, VM datastores suffer random write amplification, and video scratch is sustained sequential write, which is the whole job. A backup target with nightly fulls is marginal and depends entirely on the dedup ratio. Read-heavy drives suit anything written once and read many times, such as model weight loading.

## Sources

- [www.kioxia.com](https://www.kioxia.com/en-jp/business/ssd/data-center-ssd/cd9p-r.html)
- [www.tomshardware.com](https://www.tomshardware.com/pc-components/ssds)
