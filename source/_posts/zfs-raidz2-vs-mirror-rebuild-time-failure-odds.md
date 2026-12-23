---
title: Rebuild Times and Failure Odds When Choosing raidz2 Over Mirrors
date: 2026-12-22 05:41:36
updated: 2026-12-22 05:41:36
tags:
  - hardware
  - storage
categories:
  - Hardware
  - Storage
keywords: hardware, storage, zfs, zfs raidz2 vs mirror rebuild time failure odds
description: A 6-wide raidz2 pool tolerates two simultaneous drive failures, but the rebuild that follows a single failure is bandwidth-bound and can run 10-40x longer…
cover: /img/covers/e4c70738.webp
abbrlink: "e4c70738"
---

A 6-wide raidz2 pool tolerates two simultaneous drive failures, but the [rebuild that follows a single failure](/posts/da6166dd/) is bandwidth-bound and can run 10-40x longer than a mirror resilver, so the layout decision hinges on the probability of a second failure arriving during that window rather than on the redundancy count alone.

The arithmetic of redundancy is easy: raidz2 survives two losses, a two-way mirror survives one. What that comparison omits is time. A mirror resilver copies the contents of one surviving drive onto a replacement, and the only drives doing work are the two members of that mirror. A raidz2 rebuild must reconstruct every block from parity across the entire vdev, which means all six drives read in parallel and the replacement drive writes at its own sustained rate. The pool is degraded for the whole duration, and the risk of a second failure is a function of how long that duration is.

## What actually happens during a rebuild

When a leaf vdev in a raidz2 pool is replaced, ZFS walks the allocated block tree and reconstructs each block from the surviving data and parity columns. Reads are spread across the remaining drives, so aggregate read throughput can be high, but the bottleneck is almost always the write side: a single replacement disk accepting sequential writes at its [sustained inner-track rate](/posts/35b268a0/). On a conventional 7200 rpm SATA drive that figure sits in the low hundreds of MB/s, and it degrades as the head moves toward the slower inner tracks.

A mirror resilver is a different shape of problem. The surviving mirror member is read sequentially and the replacement is written sequentially. No parity computation is involved, no other drives participate, and the amount of data to move is the size of the mirror's allocated blocks, not the whole vdev's.

`zpool status` reports both operations the same way, with a percentage and an estimated completion time, and the man page is explicit that both figures are approximate because the amount of data and the concurrent workload can change. On a live system, concurrent writes can push reported progress past 100%:

```
$ zpool status -v tank
  pool: tank
 state: DEGRADED
status: One or more devices is currently being resilvered.  The pool will
        continue to function, possibly in a degraded state.
action: Wait for the resilver to complete.
  scan: resilver in progress since Sun Mar  9 02:14:07 2026
        1.42T / 8.71T scanned at 1.10G/s, 412G / 8.71T issued at 318M/s
        8.71T resilvered, 4.73% done, 07:21:44 to go
config:

        NAME        STATE     READ WRITE CKSUM
        tank        DEGRADED     0     0     0
          raidz2-0  DEGRADED     0     0     0
            sda     ONLINE       0     0     0
            sdb     ONLINE       0     0     0
            sdc     ONLINE       0     0     0
            sdd     ONLINE       0     0     0
            sde     ONLINE       0     0     0
            sdf     REPLACING    0     0     0
```

The `scanned` rate and the `issued` rate are different numbers for a reason. Scanning can proceed quickly because reads are parallel across the vdev; issuing is gated by the replacement drive. Watch the issued rate, not the scanned rate, when estimating completion.

## The comparison table that matters

The useful comparison is not "how many drives can fail" but "how long is the pool exposed, and what does that do to the odds." The figures below are typical ranges for 7200 rpm SATA drives in a homelab or small-office chassis; exact numbers depend on drive model, pool occupancy, and concurrent load.

| Layout | Redundancy | Data moved during rebuild | Typical rebuild duration (8 TB class drives, ~70% full) | Drives under load during rebuild |
|---|---|---|---|---|
| 2-way mirror pair | 1 drive | Allocated blocks of one mirror | 4-12 hours | 1 read, 1 write |
| 3-way mirror | 2 drives | Allocated blocks of one mirror | 4-12 hours | 2 reads, 1 write |
| 4-wide raidz2 | 2 drives | All blocks across the vdev | 1-3 days | 3 reads, 1 write |
| 6-wide raidz2 | 2 drives | All blocks across the vdev | 2-5 days | 5 reads, 1 write |
| 8-wide raidz2 | 2 drives | All blocks across the vdev | 3-7 days | 7 reads, 1 write |

Two things follow. First, widening a raidz2 vdev increases rebuild time roughly in proportion to the number of drives, because the replacement drive still has to absorb the same total volume of reconstructed data. Second, the mirror's advantage is not marginal; it is an order of magnitude, and the gap widens as drives get larger.

## Turning rebuild time into failure probability

If a drive has an annualized failure rate of 1.3%, the per-drive probability of failing in a given hour is roughly 1.3% / 8760, or about 1.5 × 10⁻⁶. For a pool of *n* surviving drives over a rebuild lasting *t* hours, the expected number of additional failures is approximately *n* × *t* × 1.5 × 10⁻⁶, and for small probabilities that is also a reasonable estimate of the probability of at least one.

Run that for a 6-wide raidz2 at 72 hours of rebuild: five surviving drives × 72 hours × 1.5 × 10⁻⁶ ≈ 5.4 × 10⁻⁴, or about 1 in 1,850. Run it for a mirror at 8 hours: one surviving drive × 8 × 1.5 × 10⁻⁶ ≈ 1.2 × 10⁻⁵, or about 1 in 83,000. The raidz2 pool has more redundancy but is exposed roughly nine times longer, and the exposure term dominates.

This model is deliberately crude. It assumes independent failures, constant hazard, and no correlation from batch defects or thermal events, all of which are wrong in ways that make real-world outcomes worse. It also ignores that a raidz2 pool has two-failure tolerance, so a single additional failure during rebuild is survivable; the pool is lost only on the second. The correct expression is the probability of two or more failures in the window, which is smaller than the single-failure figure but still scales with *t*². The point stands: rebuild duration enters the risk calculation twice for raidz2, once in the exposure and once in the fact that a second loss during rebuild is what actually kills the pool.

## Checking your own numbers before committing

The pool's current occupancy and the replacement drive's sustained write rate are the two inputs that matter. `zpool list` gives allocated space and `zpool iostat` gives per-vdev throughput, which together bound the rebuild time:

```
$ zpool list -o name,size,alloc,free,cap,frag,health tank
NAME   SIZE  ALLOC   FREE  CAP  FRAG  HEALTH
tank  43.6T  29.1T  14.5T   67%   11%  ONLINE

$ zpool iostat -v tank 5
              capacity     operations     bandwidth
pool        alloc   free   read  write   read  write
----------  -----  -----  -----  -----  -----  -----
tank        29.1T  14.5T      0     14  1.2K  218K
  raidz2    29.1T  14.5T      0     14  1.2K  218K
    sda         -      -      0      3    310  54.6K
    sdb         -      -      0      3    298  54.1K
    sdc         -      -      0      3    302  54.9K
    sdd         -      -      0      3    295  54.4K
    sde         -      -      0      3    301  54.7K
    sdf         -      -      0      3    297  54.2K
```

Divide allocated bytes by the replacement drive's realistic sustained write rate to get a floor on rebuild time. A drive that benchmarks at 200 MB/s sequential on an empty disk will not sustain that across a full surface; the inner tracks are typically 40-50% slower. Use the pessimistic figure.

Before any replacement, confirm the pool's actual state and that the replacement is visible to the system:

```
$ zpool status -x
$ lsblk -o NAME,SIZE,MODEL,SERIAL,TRAN
$ zpool replace tank sdf /dev/disk/by-id/ata-WDC_WD80EFAX-68KNBN0_VGJ12345
```

Using `/dev/disk/by-id/` paths rather than `/dev/sdX` avoids the classic failure mode where a reboot reorders device names and the replacement targets the wrong disk.

## Pitfalls and how to diagnose them

**Rebuild time estimated from the scanned rate.** `zpool status` shows both a scan rate and an issue rate. The scan rate reflects parallel reads across the vdev and is misleadingly fast. Track the issued rate and the "to go" figure, which are gated by the replacement drive.

**Replacing with a drive that is itself marginal.** A replacement disk that has not been burned in can fail during the rebuild, which for raidz2 is the second failure. Run a full surface write and read pass on the new drive before insertion, and check `smartctl -a` for reallocated sectors and pending errors.

**Ignoring `ashift` mismatch.** The OpenZFS workload tuning documentation notes that `ashift` is set at vdev creation and is immutable, calculated as the maximum base-2 logarithm of the physical sector size of any child vdev. Adding a 4Kn drive to a pool created with `ashift=9` produces a vdev that performs partial-sector writes. Verify with `zdb -C tank | grep ashift` before adding hardware.

**Concurrent scrub during resilver.** A scheduled scrub that starts while a resilver is running doubles the read load on the surviving drives and lengthens both operations. Check `zpool status` for an active scan and defer scheduled scrubs with `systemctl stop` on the scrub timer, or use `zpool scrub -p` to pause.

**Slow I/O counters ignored.** `zpool status -s` reports leaf vdevs whose I/O exceeded `zio_slow_io_ms` (30000 ms by default). A drive accumulating slow I/O counts is a candidate for replacement even if it has not failed outright, and discovering it during a rebuild is the wrong time.

**Assuming a hot spare fixes the window.** A spare reduces the time the pool sits at reduced redundancy, but it does not reduce the rebuild duration. The bandwidth-bound portion of the exposure is unchanged.

## FAQ

**Does a 6-wide raidz2 really survive two drive failures?**

Yes. raidz2 stores two parity blocks per stripe, so any two leaf vdevs in the vdev can be lost without data loss. The pool continues to serve reads and writes in a degraded state until the losses are replaced.

**Why is a raidz2 rebuild so much slower than a mirror resilver?**

A mirror resilver copies the allocated blocks of one mirror member to its replacement, reading from a single surviving drive. A raidz2 rebuild reconstructs every block from parity across all surviving drives and writes the result to one replacement disk, so the write side is a single-device bottleneck while the read side is spread across the vdev. The replacement drive's sustained write rate sets the floor.

**Does the rebuild get slower as the vdev gets wider?**

Yes, roughly in proportion to the number of drives. The total volume of reconstructed data grows with vdev width, and the replacement drive still has to absorb all of it. An 8-wide raidz2 takes materially longer to rebuild than a 4-wide one at the same occupancy.

**How do I estimate rebuild time before pulling a drive?**

Divide the pool's allocated bytes, from `zpool list -o alloc`, by the replacement drive's realistic sustained write rate. Use a figure 40-50% below the drive's peak sequential benchmark to account for inner-track slowdown. Compare that estimate against the exposure math for the pool's drive count.

**Should the pool be scrubbed during a resilver?**

No. A scrub adds read load to the surviving drives and lengthens both operations. Defer scheduled scrubs until the resilver completes and the pool returns to ONLINE.

**Is a 3-way mirror a better answer than raidz2 for the same drive count?**

For rebuild time and failure-during-rebuild risk, yes: a 3-way mirror tolerates two losses and resilvers at mirror speed. The cost is usable capacity, since a 6-drive 3-way mirror set yields one third of raw capacity against raidz2's two thirds. The trade is capacity against exposure window, and the right answer depends on which constraint binds.

## Sources

- [Workload Tuning — OpenZFS documentation](https://openzfs.github.io/openzfs-docs/Performance%20and%20Tuning/Workload%20Tuning.html)
- [zpool-status(8) — OpenZFS documentation](https://openzfs.github.io/openzfs-docs/man/master/8/zpool-status.8.html)
- [Hard Drive Reliability & Test Data — Backblaze](https://www.backblaze.com/cloud-storage/resources/hard-drive-test-data)