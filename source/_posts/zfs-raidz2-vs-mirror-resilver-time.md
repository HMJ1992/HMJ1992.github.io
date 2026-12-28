---
title: RAIDZ2 vs Mirrors When a Drive Fails and Resilvering Takes Days
date: 2026-12-29 05:40:21
updated: 2026-12-29 05:40:21
tags:
  - hardware
  - storage
categories:
  - Hardware
  - Storage
keywords: hardware, storage, zfs, zfs raidz2 vs mirror resilver time
description: Mirrors rebuild faster than RAIDZ2 because a mirror resilver copies only the live data from the surviving disk
cover: /img/covers/b5127c50.webp
abbrlink: "b5127c50"
---

Mirrors rebuild faster than RAIDZ2 because a mirror resilver copies only the live data from the surviving disk, while a RAIDZ2 resilver must reconstruct parity across every disk in the vdev. The layout decision should come down to [how many hours a rebuild takes](/posts/e4c70738/) and how long the pool sits with reduced redundancy, not to raw capacity efficiency.

A two-way mirror and a RAIDZ2 vdev both survive one drive failure without data loss, but they do not degrade the same way afterwards. After a single disk dies, a two-way mirror has no redundancy left: the next read error or drive failure is unrecoverable. A RAIDZ2 vdev still tolerates one more failure, which means its resilver can run for days without the pool being one fault away from loss. That difference in the degraded window is the real trade-off, and it is decided by measured rebuild time, not by the [percentage of usable capacity](/posts/da6166dd/) printed by `zpool list`.

## How ZFS rebuilds a mirror versus a RAIDZ2 vdev

A mirror stores identical copies of every block on both disks. When one side is replaced, ZFS reads the surviving copy and writes it to the new disk. There is no arithmetic involved and no need to touch any other device. The work is bounded by the amount of allocated data on the surviving disk and the write throughput of the replacement.

A RAIDZ2 vdev distributes data and two parity blocks across all member disks. When a disk is replaced, ZFS must reconstruct the missing blocks from the surviving data and parity on the other disks, then write them to the replacement. Every reconstructed block requires reads from multiple disks, so the resilver is limited by the aggregate read throughput of the vdev and the write throughput of the new disk, and it competes with normal pool I/O. The `zpool-resilver(8)` man page notes that concurrent writes on a live system can push a resilver past 100% completion, because blocks written during the rebuild must also be processed.

The practical consequence: a mirror rebuilds a fraction of the data, from a single source, with no parity math. RAIDZ2 reconstructs the full vdev's worth of blocks, from many sources, with parity computation. On the same disks and the same controller, the mirror finishes first, often by a wide margin.

## The numbers that matter

The table below compares the two layouts on a hypothetical eight-disk pool using 8 TB drives. Rebuild times are expressed as ranges because they depend on drive throughput, pool load, and fragmentation; they are not benchmark results from a specific machine.

| Property | 4 x 2-way mirrors (8 disks) | 1 x 8-disk RAIDZ2 (8 disks) |
|---|---|---|
| Raw capacity | 64 TB | 64 TB |
| Usable capacity (approx.) | 32 TB | 48 TB |
| Faults tolerated, normal operation | 1 per mirror | 2 per vdev |
| Faults tolerated after one disk fails | 0 in the affected mirror | 1 |
| Data read to rebuild one disk | Live data on one mirror half | Reconstructed blocks across all 7 survivors |
| Rebuild source | Single surviving disk | All surviving disks, parity reconstruction |
| Typical rebuild time, 8 TB drive | Hours (roughly 6–20 h depending on load) | Days (roughly 24–72 h depending on load) |
| Degraded window after first failure | Until replacement completes, no redundancy | Until replacement completes, one fault of margin |
| Write amplification during rebuild | Low | Higher, parity recomputed per block |

The capacity column is why RAIDZ2 looks attractive on paper: 48 TB usable versus 32 TB. The rebuild column is why that advantage can evaporate in practice. A RAIDZ2 pool that spends three days with only one parity block intact is exposed to any second failure or unrecoverable read error during that window. A mirror pool that loses a disk has already lost redundancy in that mirror, but the rebuild is short enough that the exposure is measured in hours.

## Measuring rebuild time before committing

Do not estimate rebuild time from drive capacity alone. Measure it on the actual hardware with the actual pool load. The tools are `zpool status`, `zpool iostat`, and the resilver progress reported by `zpool status -v`.

Start a scrub to establish a baseline read rate across the vdev:

```bash
# Baseline: scrub the pool and watch throughput
zpool scrub tank
zpool iostat -v tank 5
```

Watch the `zpool iostat` output during the scrub. The bandwidth column shows how fast the vdev can read and verify data under load. That figure is an upper bound on resilver speed for a RAIDZ2 vdev, because a resilver does the same reads plus parity reconstruction plus writes to the replacement.

For a mirror, the relevant figure is the write throughput of a single disk, since the resilver is a straight copy. Check it with a direct write test to a spare device before adding it:

```bash
# Measure sustained write throughput to a candidate replacement disk
# (destroys data on the target device; use a scratch disk)
fio --name=seqwrite --filename=/dev/sdX --rw=write --bs=1M \
    --size=8G --numjobs=1 --iodepth=8 --direct=1
```

Then convert to hours: allocated bytes divided by sustained throughput. For a RAIDZ2 vdev, use the aggregate read rate from the scrub as the ceiling and expect the real resilver to run slower because of parity reconstruction and competing I/O. For a mirror, use the single-disk write rate. If the RAIDZ2 estimate lands in days and the mirror estimate lands in hours, the degraded window is the deciding factor.

## Reading resilver progress correctly

`zpool status` reports resilver progress as a percentage, but the man page warns that a live system can push it past 100%. Do not treat 100% as completion; wait for the state to return to `ONLINE` and the resilver line to disappear.

```bash
# Watch resilver progress and per-vdev state
zpool status -v tank

# Check for read, write, and checksum errors accumulating during the rebuild
zpool status -x tank
```

If the replacement disk is slower than the rest of the vdev, the resilver is throttled by that disk. If the pool is serving heavy write traffic, the resilver competes with it and slows further. Both effects are visible in `zpool iostat -v` as reduced bandwidth on the vdev during the rebuild.

## When the degraded window decides the layout

The choice is not about which layout is "better." It is about how long the pool can tolerate reduced redundancy and what the cost of a second failure is during that window.

Choose mirrors when the rebuild must finish in hours, when the workload is write-heavy and a long parity reconstruction would degrade service, or when the pool cannot afford a multi-day window with only one parity block. Accept the capacity cost.

Choose RAIDZ2 when the capacity efficiency matters, the workload is read-mostly, and the measured rebuild time fits inside an acceptable degraded window. A RAIDZ2 vdev that still tolerates one failure during a three-day resilver is safer than a two-way mirror that has none, provided the operator accepts the longer window and monitors for errors throughout.

A common middle ground is a pool of mirrored vdevs with a hot spare, or a RAIDZ2 vdev sized so that the rebuild fits within a maintenance window. Neither is universally correct; both are defensible when the rebuild hours are measured rather than assumed.

## Pitfalls and how to diagnose them

**Assuming rebuild time scales with drive size.** It scales with allocated data and vdev throughput, not raw capacity. A nearly empty RAIDZ2 vdev resilvers faster than a full one. Diagnose with `zpool list -o name,allocated,capacity` and compare against the scrub rate.

**Ignoring unrecoverable read errors during the degraded window.** A RAIDZ2 vdev with one failed disk and one unrecoverable error on a surviving disk can lose data. Check `zpool status -v` for checksum errors before and during the resilver.

**Running a resilver on a pool already under heavy write load.** The man page explicitly notes that concurrent writes extend the resilver. Diagnose with `zpool iostat -v` and defer non-critical writes until the rebuild completes.

**Miscounting fault tolerance after a failure.** A two-way mirror with one disk down has zero redundancy. A RAIDZ2 vdev with one disk down has one. Verify the current state with `zpool status` before assuming the pool can survive another fault.

**Using `zpool resilver` to restart a running resilver.** The man page states that restarting a resilver begins it from the beginning. Do not issue it casually on a pool that is already rebuilding.

**Misconfigured `ashift` slowing every write.** The OpenZFS workload tuning documentation notes that `ashift` is set at vdev creation and is immutable, and that partial sector writes incur a read-modify-write penalty. A vdev created with the wrong `ashift` for its drives will write slowly for its entire life, which extends every resilver. Check it with `zdb` and plan the layout around correctly aligned vdevs.

## FAQ

**Does a mirror always rebuild faster than RAIDZ2?**

On the same disks and controller, yes, because a mirror copies live data from one surviving disk while RAIDZ2 reconstructs parity across the whole vdev. The gap widens as the vdev grows and as pool load increases.

**Can a RAIDZ2 resilver take days?**

It can, depending on drive size, allocated data, vdev width, and concurrent load. The `zpool-resilver(8)` man page notes that live writes can push progress past 100%, which indicates the rebuild is competing with normal I/O and taking longer than a quiescent estimate would suggest.

**Is RAIDZ2 still worth it if the rebuild is slow?**

It can be, because a RAIDZ2 vdev retains one parity block of redundancy during the rebuild, while a two-way mirror has none. The decision depends on whether the longer degraded window is acceptable for the workload.

**How do I know how long a resilver will take before it happens?**

Measure the vdev's scrub throughput with `zpool iostat -v` and the replacement disk's write throughput with a direct write test, then divide allocated bytes by the slower of the two. Treat the result as a ceiling, not a promise.

**What happens if a second disk fails during a RAIDZ2 resilver?**

A RAIDZ2 vdev tolerates two failures, so a second failure during the resilver leaves the pool with no parity margin. A third failure, or an unrecoverable read error on a surviving disk, risks data loss. Monitor `zpool status -v` throughout.

**Does `ashift` affect rebuild time?**

Yes. The OpenZFS workload tuning documentation states that `ashift` is immutable after vdev creation and that partial sector writes incur a read-modify-write penalty. A vdev with a mismatched `ashift` writes slowly, which lengthens every resilver for the life of the pool.

## Sources

- [Workload Tuning — OpenZFS documentation](https://openzfs.github.io/openzfs-docs/Performance%20and%20Tuning/Workload%20Tuning.html)
- [zpool-resilver(8) — OpenZFS documentation](https://openzfs.github.io/openzfs-docs/man/master/8/zpool-resilver.8.html)