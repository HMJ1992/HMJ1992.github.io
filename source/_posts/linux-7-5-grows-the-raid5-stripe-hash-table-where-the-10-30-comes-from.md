---
title: "Linux 7.5 Grows the RAID5 Stripe Hash Table: Where the 10-30% Comes From"
date: 2026-12-10 10:32:59
updated: 2026-12-10 10:32:59
tags:
  - linux
  - storage
categories:
  - Self-Hosted
keywords: "raid, linux, storage, linux 7 5 grows the raid5 stripe hash table where the 10 30 comes from"
description: "Linux 7.5 resizes the lock-protected stripe hash table rather than the parity math, so the gains land on random writes and degraded reads"
cover: /img/covers/1465a1ad.webp
abbrlink: 1465a1ad
---
*

The Linux 7.5 patch does not change how [RAID5 and RAID6](/posts/e23df6d3/) compute parity; it changes the size of the lock-protected hash table that every stripe lookup walks, which is why the gains land on random writes and degraded reads rather than on sequential streaming.

Phoronix reported on December 9 that a patch queued for the Linux MD code lets the stripe hash table grow with the [stripe cache](/posts/4c127b02/). It lands in [Linux 7.5](/posts/427794a0/) alongside a separate RAID6 improvement for x86-64. The author is Miroslav Cimerman, and the commit message is unusually clear about the mechanism, which makes this one of the few kernel performance changes you can reason about without a profiler.

The short version: every read or write to a software RAID5 or RAID6 array has to find the stripe it belongs to, and it finds it by hashing into a table and walking a linked chain. That walk happens with interrupts disabled and the hash lock held. The table was one page. One page does not scale with a cache that holds thirty-two thousand stripes.

## The bottleneck, in the numbers the commit gives

The table is 512 buckets with 4 KiB pages. At `stripe_cache_size` set to its current maximum of 32768, a bucket holds 64 stripes on average. Every lookup walks one chain, holding the hash lock, with interrupts off. Under random I/O most lookups miss, which means they walk the entire chain before concluding the stripe is not cached.

| Quantity | Before the patch | After |
|---|---|---|
| Hash table size | 1 page, 512 buckets | Grows with `stripe_cache_size` |
| Stripes per bucket at 32768 | 64 on average | About 2 |
| Table memory at 32768 | 4 KiB | 128 KiB |
| Lookup cost on a miss | Walk the whole chain | Walk roughly 2 entries |

That last row is the entire performance story. A miss that walks 64 entries instead of 2 is 32 times the pointer chasing, and it happens while holding a lock that other CPUs on the same array are trying to acquire. The cost shows up twice: once as CPU time on the requesting thread, and once as lock contention that serializes I/O across the whole array.

This is why the fix helps random I/O more than sequential. Sequential I/O hits the cache and walks a short chain even in the old table, because the stripes you need are the ones you just used. Random I/O misses constantly, and every miss paid the full walk.

## What the patch actually does

When `stripe_cache_size` is written, the kernel now resizes the table to about two stripes per bucket, rounded up to a power of two. Three details in the commit are worth knowing because they determine whether you can use this safely.

| Implementation detail | Why it matters |
|---|---|
| New table allocated before any hash lock is taken | Allocation failure cannot deadlock the I/O path |
| Failure keeps the old table | Resize is optional, never fatal |
| Stripes moved with all hash locks held | Concurrent lookups see either old or new, never both |
| Size stays a power of two and a multiple of the lock count | Every stripe keeps the same lock, so no lock reassignment bug |
| ~24,000 stripes moved in about 2 ms | One-time pause, only when the sysfs file is written |
| Table never shrinks | Lowering the cache leaves the memory allocated |

The new table is allocated before any hash lock is taken, so the allocation cannot fail while holding a lock. If allocation fails, the old table stays and you keep the old behaviour. The stripes are then moved with all hash locks held, which means the migration is atomic from the perspective of any concurrent lookup.

The table size stays a power of two and a multiple of `NR_STRIPE_HASH_LOCKS`, so every stripe keeps the same hash lock it had before. That constraint exists so that a resize cannot silently change which lock protects which bucket, which would be a correctness bug rather than a performance one.

Moving about 24,000 stripes took roughly 2 milliseconds with interrupts off on the test machine. That is a one-time pause on a resize, and resizes only happen when someone writes the sysfs file, not on every I/O.

The table is never shrunk. Lower `stripe_cache_size` and the table keeps its larger allocation. At 32768 the table costs 128 KiB, against stripe pages alone consuming 768 MiB on a RAID-6 4+2 layout. Eight bytes per stripe is not a meaningful memory cost at that scale.

## The measured deltas

Two machines were tested, both with chunk size 512K, `stripe_cache_size=32768`, `group_thread_cnt=8`, and io_uring.

| Configuration | Before | After | Delta |
|---|---|---|---|
| RAID-6 4+2, 4k random write, 16 jobs QD64 | 320k IOPS | 355k IOPS | +11% |
| RAID-6 6+2, 4k random write, 16 jobs QD64 | 345k IOPS | 381k IOPS | +10% |
| RAID-5 5+1, 4k random write, 16 jobs QD64 | 437k IOPS | 514k IOPS | +18% |
| RAID-6 4+2, 1M sequential write, 4 jobs QD16 | 4410 MiB/s | 4971 MiB/s | +13% |
| RAID-6 4+2, 4k random read, degraded | 543k IOPS | 705k IOPS | +30% |
| RAID-6 4+2, 4k random write, EPYC + NVMe | 501k IOPS | 536k IOPS | +7% |
| RAID-6 4+2, 2M sequential write, 1 job QD64 | 10342 MiB/s | 13523 MiB/s | +31% |

Read the last two rows carefully before you generalize. The EPYC machine with six PCIe 5.0 NVMe drives gained only 7% on the same random write test that gained 11% on the Xeon with RAM disks, because the NVMe array is not hash-table bound at that queue depth — it is bound by the devices. And the 31% sequential gain at 2M blocks on the same machine contradicts the simple "random only" story, because at very large I/O sizes each request covers many stripes and the lookup count per byte goes up.

The honest reading is that the delta depends on how much of your workload's time is spent in stripe lookup, and that share is highest for small random I/O on a degraded array. The degraded read result, plus 30%, is the one that matters most in practice, because degraded reads are what you do while a rebuild is running and everything is already slow.

## Checking your own array

Before you plan a kernel upgrade around this, find out whether you are anywhere near the regime where it applies.

```bash
# Current stripe cache size and hash table state for md0.
cat /sys/block/md0/md/stripe_cache_size
cat /sys/block/md0/md/stripe_cache_active 2>/dev/null
cat /sys/block/md0/md/chunk_size

# Raise the stripe cache (only meaningful if you have the RAM to back it).
# 32768 is the maximum; each cached stripe holds chunk-sized pages.
echo 32768 > /sys/block/md0/md/stripe_cache_size
```

Two things to check before you raise that number. The default is typically 256, and on a large chunk size each cached stripe pins chunk-sized pages of memory, so 32768 stripes on a 512K chunk is a lot of RAM. The commit's own note says stripe pages alone take 768 MiB on a RAID-6 4+2 layout at that setting. Second, if your array is built on NVMe rather than spinning disks, the hash table may not be your bottleneck at all, which is exactly what the EPYC result suggests.

The useful experiment is to benchmark your own workload at two `stripe_cache_size` values on the kernel you run today, then again after upgrading. If the delta is small on your hardware, the patch is not the reason to upgrade. If you run small random writes on a degraded array, it is.

## FAQ

**Does the Linux 7.5 RAID5 patch change how parity is computed?**

No. The patch does not change how RAID5 and RAID6 compute parity. It changes the size of the lock-protected hash table that every stripe lookup walks. The gains therefore land on random writes and degraded reads rather than on sequential streaming.

**Why does the stripe hash table patch help random I/O more than sequential I/O?**

Sequential I/O hits the cache and walks a short chain even in the old table, because the stripes you need are the ones you just used. Random I/O misses constantly, and every miss paid the full walk of 64 entries instead of roughly 2. That walk happens with interrupts disabled and the hash lock held.

**How much memory does the larger stripe hash table use?**

At a `stripe_cache_size` of 32768, the table grows from 4 KiB to 128 KiB. That works out to eight bytes per stripe, against stripe pages alone consuming 768 MiB on a RAID-6 4+2 layout. The table is never shrunk, so lowering the cache leaves the larger allocation in place.

**What happens if the hash table resize fails or the cache size is lowered?**

The new table is allocated before any hash lock is taken, so allocation failure cannot deadlock the I/O path. If allocation fails, the old table stays and you keep the old behaviour. The resize is optional and never fatal, and the table never shrinks after a resize.

**How long does the resize pause last when writing stripe_cache_size?**

Moving about 24,000 stripes took roughly 2 milliseconds with interrupts off on the test machine. That is a one-time pause, and resizes only happen when someone writes the sysfs file, not on every I/O. Stripes are moved with all hash locks held, so concurrent lookups see either the old or new table.

## Sources

- [md/raid5: grow stripe hash table with the size of stripe cache](https://patchew.org/linux/20261116133954.5111-1-mc@raidlab.org/)
- [[PATCH] md/raid5: grow stripe hash table with ... - Linux-Kernel Archive](https://lkml.iu.edu/hypermail/linux/kernel/2611.2/01644.html)
- [linux-kernel - Re: [PATCH] md/raid5: grow stripe hash table ...](https://lists.openwall.net/linux-kernel/2026/11/29/86)
