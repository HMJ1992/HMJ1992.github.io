---
title: "A 4,000 MB/s Portable SSD Meets a 20 Gbps Port: Where the P7 Falls Off"
date: 2026-12-11 10:22:04
updated: 2026-12-11 10:22:04
tags:
  - hardware
categories:
  - Hardware
keywords: "usb4, ssd, sustained-write, a 4 000 mb s portable ssd meets a 20 gbps port where the p7 falls off"
description: "Tom's Hardware measured the Samsung P7 near 4,000 MB/s in bursts, but the USB link and SLC cache decide what you see after the first minute"
cover: /img/covers/711540c3.webp
abbrlink: "711540c3"
---
*

A portable SSD that bursts at 4,000 MB/s is making a statement about the drive, not about your port; on a 20 Gbps link the same drive tops out near 2,000 MB/s, and after the cache drains the sustained write can fall below what a spinning disk did a decade ago.

Tom's Hardware published its review of the Samsung Portable SSD P7 1TB on December 11. The measured burst speeds are near 4,000 MB/s, the drive costs less than its P9 sibling, and the verdict is blunt: good for games and basic storage tasks, with the P9 much better at [sustained writes](/posts/a5e25fde/).

That sentence contains the whole buying decision. Burst speed is a cache measurement. Sustained speed is a workload measurement. The two numbers can differ by a factor of five, and the link between the drive and your computer can cap both.

## The link decides before the drive does

USB naming is a mess, so use the raw rates. Each generation has a line code overhead, and the practical throughput is lower than the raw bit rate.

| Link | Raw bit rate | Raw bytes/s | Practical sequential | What reaches 4,000 MB/s |
|---|---|---|---|---|
| USB 3.2 Gen 1 | 5 Gbps | 625 MB/s | about 450 MB/s | no |
| USB 3.2 Gen 2 | 10 Gbps | 1.25 GB/s | about 1,000 MB/s | no |
| USB 3.2 Gen 2x2 | 20 Gbps | 2.5 GB/s | about 2,000 MB/s | no |
| USB4 20 | 20 Gbps | 2.5 GB/s | about 2,000 MB/s | no |
| USB4 40 / Thunderbolt 3 or 4 | 40 Gbps | 5 GB/s | about 3,500 to 3,800 MB/s | yes, marginally |

The arithmetic is unforgiving. A 20 Gbps link carries 2.5 GB/s before overhead, so a 4,000 MB/s drive on that link is not fast; it is idle half the time. Only a 40 Gbps link has the headroom, and even then the practical ceiling is just below 4,000 MB/s, which is consistent with a review that calls the result bursty.

## Checking what you actually negotiated

Do not trust the port label. Ask the kernel.

```bash
# tree view with negotiated speeds
lsusb -t

# per-device negotiated link speed, in Mbps
for d in /sys/bus/usb/devices/*/speed; do
  printf '%s: %s Mbps
' "$(dirname "$d")" "$(cat "$d")"
done

# what the kernel said when it enumerated
dmesg | grep -i -E "usb .*new .*device|SuperSpeed"
```

A drive that supports USB4 but negotiates 10 Gbps will look exactly like a slow drive. Cables are the usual culprit: a [charge-only cable](/posts/af2bdd88/), a damaged high-speed pair, or a hub that splits one 10 Gbps uplink across four ports.

## The cache cliff, in workload terms

Flash writes faster to empty blocks than to blocks that must be erased first. Portable SSDs handle that with a pseudo-SLC cache: part of the NAND is written in single-bit mode so short bursts look like DRAM-speed writes, then the data is folded into multi-bit cells in the background. When the cache fills, the drive must fold and write at the same time, and throughput drops to the raw TLC rate.

| Workload | What you feel | Which number matters |
|---|---|---|
| Copying a 4 GB game patch | seconds of very fast write | burst |
| Video capture at 500 MB/s for an hour | whether the cache drains mid-record | sustained |
| Backing up a 200 GB photo library | the total time, dominated by the tail | sustained after cache |
| Loading a project file | random reads | latency and queue depth |

The review's own verdict puts the P7 on the burst side of that table and the P9 on the sustained side. If your workload is in the bottom two rows, the cheaper drive is the more expensive choice.

## Test your own drive in ten minutes

The test that matters is a large sequential write with direct I/O, long enough to exhaust the cache. A 64 GB file is enough for most 1 TB portable drives.

```bash
# create a 64 GiB test file, bypassing the page cache
fio --name=seqwrite --filename=/mnt/p7/test.bin --size=64G     --rw=write --bs=1M --direct=1 --iodepth=1 --numjobs=1     --runtime=600 --time_based=0 --group_reporting

# read it back to see the read side
fio --name=seqread --filename=/mnt/p7/test.bin --size=64G     --rw=read --bs=1M --direct=1 --iodepth=8 --numjobs=1     --group_reporting
```

Watch the reported bandwidth over time, not just the average. A drive that averages 1,800 MB/s while spending the last forty seconds at 250 MB/s is a drive that will ruin a long capture. fio's `--write_bw_log` writes a per-second log if you want the curve.

## Capacity, cables and heat

A 1 TB portable drive does not give you 1,000 GiB. Drive vendors sell decimal terabytes; operating systems report binary units. The gap is about 7%, so a 1 TB drive shows as roughly 931 GiB, and over-provisioning for the controller takes a little more.

The cable is the second thing that silently caps a fast drive. [Passive USB4 and Thunderbolt 4 cables](/posts/1af5b19e/) at 40 Gbps are typically limited to about 0.8 metres; longer passive cables fall back to 20 Gbps, and active cables cost more. If the drive is on a two-metre cable from a desk hub, you are probably negotiating 20 Gbps no matter what the box says.

Heat is the third. Portable SSDs have no fan and a metal shell, and a sustained write heats the controller until it throttles. That is one reason the burst and sustained numbers diverge so much in reviews that measure for more than a minute. A drive that is warm to the touch after a large copy is behaving normally; a drive that is hot enough to be uncomfortable is throttling.

| Symptom | Likely cause | Check |
|---|---|---|
| About 2,000 MB/s on a "40 Gbps" drive | cable or port negotiated 20 Gbps | `lsusb -t` |
| Fast first 20 GB, then 300 MB/s | SLC cache exhausted | fio bandwidth log |
| Speed collapses after 10 minutes | thermal throttling | `smartctl -a`, shell temperature |
| Drive disappears under load | power delivery or cable | `dmesg` for resets |

## What to buy instead

If the workload is moving files between machines and running a game library, the P7 at its price is a reasonable buy and the burst number is the one you will experience. If the workload is continuous ingest, a camera offload, or a backup target, buy the drive the reviewer says is better at [sustained writes](/posts/35b268a0/) even if it costs more, because the tail is what you will sit through.

Run the write test on the drive you already own before you buy another one, and run it through the cable and port you will actually use. If the tail is below 400 MB/s and your workload is continuous, the capacity and the burst number are both irrelevant, and the drive you need is the one the reviewer says is better at sustained writes. Keep the fio log next to the invoice so the next purchase is a comparison rather than a guess, and re-run it whenever the cable or the hub changes.

## FAQ

**Does a 4,000 MB/s portable SSD actually hit 4,000 MB/s on a 20 Gbps port?**

No. A 20 Gbps link carries 2.5 GB/s before overhead, with practical sequential throughput of about 2,000 MB/s. That means a 4,000 MB/s drive on a 20 Gbps link tops out near 2,000 MB/s. Only a 40 Gbps link has enough headroom to approach the drive's burst speed.

**How do I check what link speed my SSD actually negotiated?**

Ask the kernel rather than trusting the port label. Run `lsusb -t` for a tree view with negotiated speeds, or read the per-device speed files under `/sys/bus/usb/devices/*/speed` in Mbps. `dmesg` with a SuperSpeed filter shows what the kernel reported at enumeration.

**Why does my portable SSD slow down after copying a few gigabytes?**

Portable SSDs use a pseudo-SLC cache, writing part of the NAND in single-bit mode so short bursts look very fast. When the cache fills, the drive must fold and write simultaneously, and throughput drops to the raw TLC rate. That is why a drive can manage a fast first 20 GB and then fall to 300 MB/s.

**Why does a 1 TB portable SSD show less than 1,000 GiB?**

Drive vendors sell decimal terabytes while operating systems report binary units, a gap of about 7%. A 1 TB drive therefore shows as roughly 931 GiB. Controller over-provisioning takes a little more on top of that.

**What causes a "40 Gbps" drive to run at about 2,000 MB/s?**

Usually the cable or port negotiated 20 Gbps instead of 40. Passive USB4 and Thunderbolt 4 cables at 40 Gbps are typically limited to about 0.8 metres, and longer passive cables fall back to 20 Gbps. A charge-only or damaged cable, or a hub splitting one 10 Gbps uplink, produces the same result; check with `lsusb -t`.

## Sources

- [Samsung Portable SSD P7 1TB review: A bursty, good first impression | Tom's Hard](https://www.tomshardware.com/pc-components/external-ssds/samsung-portable-ssd-p7-1tb-review)
- [Portable SSD P7 1TB External SSD USB4® | Samsung US](https://www.samsung.com/us/memory-storage/portable-ssd/p7-1tb-external-ssd-usb-4-sku-mu-pf1t0g-am/)
