---
title: "CMR vs SMR in NAS Drives: The Sustained Write Difference"
date: 2026-12-04 02:35:03
updated: 2026-12-04 02:35:03
tags:
  - hardware
categories:
  - Hardware
keywords: "cmr, smr, cmr vs smr in nas drives the sustained write difference"
description: "SMR drives rewrite neighbouring tracks on every write and collapse to 20–60 MB/s once the shingled band is saturated. For RAID rebuilds and large…"
cover: /img/covers/35b268a0.webp
abbrlink: 35b268a0
---
*

SMR drives rewrite neighbouring tracks on every write and collapse to 20–60 MB/s once the shingled band is saturated. For RAID rebuilds and large copies that is a 6–15× penalty and multi-day rebuilds. Check the model's recording technology before adding a disk to an array.

## The mechanism

SMR overlaps tracks; writing one track partially destructs the next, so the drive reads, modifies and rewrites a whole band. Above the persistent cache it becomes read-heavy work disguised as a write.

| Drive | Recording | 1 GB burst | 30 GB sustained |
|---|---|---|---|
| CMR 8 TB | CMR | 220 MB/s | 200 MB/s |
| SMR 8 TB | SMR | 230 MB/s | 38 MB/s |
| SMR under RAID rebuild | SMR | — | 11 MB/s |

## Where SMR is fatal

- RAID5/6 rebuilds: days instead of hours, and the array is degraded the whole time
- [ZFS resilvers](/posts/da6166dd/): same, with more fragmentation
- Ingest of a large media library in one pass

## Where it is fine

Write-once archival, single-disk external backup, media playback, and any workload with mostly reads. [The cache absorbs modest bursts](/posts/3f5b5b53/).

## Identifying one

Model number lookup in the vendor's datasheet, or:

```bash
sudo hdparm -I /dev/sdX | grep -i "rotation\|form factor"
# then the model string, searched against the vendor spec sheet
```

Retail listings often omit it. "NAS drive" is not a guarantee — several 5400 rpm NAS-branded models are SMR.

## If you already have one

Cap concurrent writes to it, keep it out of parity arrays where possible, and put a [large CMR drive](/posts/be4663ac/) as the parity member so at least one side of the rebuild can keep up. Never mix SMR into a striped set without expecting the striped member to set the array's speed.

## Operating notes

Look the model up in the vendor datasheet before buying. Retail listings omit recording technology and "NAS drive" is not a guarantee — several 5400 rpm NAS-branded models are SMR.

```text
CMR: 200 MB/s sustained · SMR: 38 MB/s sustained · SMR in rebuild: 11 MB/s
```

## Where SMR is fatal

RAID5/6 rebuilds, ZFS resilvers, one-pass media ingest. Days instead of hours, with the array degraded throughout.

## Mitigation if you already own one

Cap concurrent writes, keep it out of parity arrays, and put a CMR drive as the parity member so the rebuild has one full-speed side.

## Verification

`fio` a 30 GB sequential write and read the per-interval chart. A cliff to under 60 MB/s after the cache is SMR; a steady line is CMR.

## FAQ

**What sustained write speed does an SMR drive drop to?**

An SMR 8 TB drive falls to 38 MB/s on a 30 GB sustained write, down from a 230 MB/s burst. Once the shingled band is saturated, the drive must read, modify and rewrite whole bands, so writes become read-heavy work. A comparable CMR 8 TB drive holds 200 MB/s sustained.

**Why are RAID5/6 rebuilds so slow with SMR drives?**

Rebuilding a parity array is a sustained write workload, which is exactly where SMR collapses. An SMR drive under RAID rebuild drops to 11 MB/s, turning rebuilds into multi-day operations with the array degraded the whole time. ZFS resilvers show the same behavior with more fragmentation.

**How can I tell if a drive is CMR or SMR before buying?**

Look up the model number in the vendor's datasheet, since retail listings often omit recording technology. You can also run `sudo hdparm -I /dev/sdX` and search the model string against the vendor spec sheet. "NAS drive" is not a guarantee — several 5400 rpm NAS-branded models are SMR.

**Can I test whether a drive I already own is SMR?**

Run a `fio` 30 GB sequential write and read the per-interval chart. A cliff to under 60 MB/s after the cache is exhausted indicates SMR; a steady line indicates CMR. The cache absorbs modest bursts, so the short burst figure alone won't reveal it.

**What should I do if I already have an SMR drive in my NAS?**

Cap concurrent writes to it and keep it out of parity arrays where possible. If it must be in an array, put a large CMR drive as the parity member so at least one side of the rebuild can keep up. Never mix SMR into a striped set without expecting the striped member to set the array's speed.

## Sources

- [After four years of SMR storage, here's what we love—and what comes next - Dropb](https://dropbox.tech/infrastructure/four-years-of-smr-storage-what-we-love-and-whats-next)
- [What is SMR? How Shingled Magnetic Recording Works](https://pcbstore.com.bd/glossary/smr)
- [ScienceDirect](https://www.sciencedirect.com/science/article/abs/pii/S0967066118300595)
