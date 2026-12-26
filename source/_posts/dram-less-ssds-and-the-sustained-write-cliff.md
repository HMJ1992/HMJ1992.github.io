---
title: "DRAM-less SSDs and the Sustained Write Cliff"
date: 2026-12-04 02:14:03
updated: 2026-12-04 02:14:03
tags:
  - hardware
categories:
  - Hardware
keywords: "dramless, ssd, cliff, dram less ssds and the sustained write cliff"
description: "An SSD without DRAM uses host memory buffering (HMB) sized at 64 MB by default, which cannot hold the mapping table. Sustained writes collapse to…"
cover: /img/covers/3f5b5b53.webp
abbrlink: 3f5b5b53
---
*

An SSD without DRAM uses host memory buffering (HMB) sized at 64 MB by default, which cannot hold the mapping table. [Sustained writes collapse](/posts/35b268a0/) to 80–180 MB/s once SLC cache is exhausted — a 4× to 12× drop that a short benchmark never shows.

## What the benchmark hides

CrystalDiskMark's default 1 GB test fits entirely in SLC cache. The drive reports 3,000 MB/s, and the buyer is satisfied. Write 60 GB and the same drive does 110 MB/s.

| Drive type | 1 GB burst | 60 GB sustained | Drop |
|---|---|---|---|
| DRAM + TLC, 1 TB | 3,400 MB/s | 1,950 MB/s | 1.7× |
| HMB DRAM-less, 1 TB | 3,100 MB/s | 240 MB/s | 13× |
| DRAM-less QLC | 2,900 MB/s | 95 MB/s | 30× |

## Why the mapping table matters

The drive must look up a physical address per 4 KB write. The table for 1 TB is roughly 1 GB; HMB gives 64 MB of it. Every lookup becomes a flash read, so write throughput becomes read-latency bound.

## The workloads that suffer

- Copying a 100 GB game library
- Video capture at high bitrate
- VM images and Docker layers
- Any backup target absorbing a burst

The workloads that do not: desktop use, boot, browsing, documents. HMB drives are fine there and cheaper.

## Testing properly

```bash
fio --name=w --filename=/mnt/test.bin --size=64G --bs=1M \
    --rw=write --iodepth=32 --runtime=120 --time_based
```

Chart throughput per 5-second interval. The cliff is the point where it falls and stays low. If the drive never recovers within the test, that is the real sequential write speed.

## Choosing

| Use | DRAM-less acceptable |
|---|---|
| Boot / desktop | yes |
| Backup target | no |
| Game library | borderline |
| VM / container store | no |

Check for `DRAM` in a teardown or the controller datasheet, not the marketing page — many drives list only "HMB support", which every DRAM-less drive has by definition.

## Operating notes

Test with `fio` at 64 GB, time-based, and read the per-interval throughput rather than the summary. The summary averages the burst in and hides the cliff.

```bash
fio --name=w --filename=/mnt/t.bin --size=64G --bs=1M --rw=write \
    --iodepth=32 --runtime=600 --time_based
```

## Reading it

Chart MB/s per 5 s. The cliff is where it falls and stays. If it never recovers in the run, that is the real sequential write speed and the drive is wrong for the job.

## Where DRAM-less is fine

Boot, desktop, browsing, documents. Where it is not: [backup targets](/posts/bea48ae9/), [VM and container stores](/posts/da6166dd/), video capture, game libraries.

## Identification

Check for `DRAM` in a teardown or the controller datasheet. "HMB support" on a spec sheet means the drive is DRAM-less by definition — it is the fallback, not the feature.

## FAQ

**Why does my DRAM-less SSD slow down so much during large file transfers?**

Once the SLC cache is exhausted, the drive must look up a physical address for every 4 KB write. The mapping table for a 1 TB drive is roughly 1 GB, but HMB provides only 64 MB by default, so it cannot hold the table. Every lookup becomes a flash read, making write throughput read-latency bound and dropping sustained writes to 80–180 MB/s.

**Why does CrystalDiskMark show 3,000 MB/s when the drive actually writes at 110 MB/s?**

CrystalDiskMark's default 1 GB test fits entirely in SLC cache, so it only measures the burst. Write 60 GB instead and the same drive does 110 MB/s. The short benchmark never reaches the point where the cache is exhausted and the cliff appears.

**How do I test an SSD to actually see the sustained write cliff?**

Run fio with a 64 GB file size, 1M block size, iodepth 32, and time-based runtime, then chart throughput per 5-second interval. The cliff is the point where throughput falls and stays low. Read the per-interval numbers rather than the summary, because the summary averages the burst in and hides the cliff.

**How can I tell whether an SSD is DRAM-less before buying it?**

Check for DRAM in a teardown or the controller datasheet, not the marketing page. Many drives list only "HMB support," which every DRAM-less drive has by definition — it is the fallback, not the feature. The spec sheet wording alone will not tell you.

**Is a DRAM-less SSD acceptable for a backup target or VM store?**

No. Backup targets absorbing a burst, VM and container stores, video capture, and game libraries are the workloads that suffer from the write cliff. DRAM-less drives are fine for boot, desktop use, browsing, and documents, where they are also cheaper.

## Sources

- [HMB (Host Memory Buffer) technology for DRAM-less SSDs](https://www.kioxia.com/en-jp/rd/technology/topics/topics-14.html)
- [NAND Flash 101: Host Memory Buffer](https://phisonblog.com/host-memory-buffer-2/)
