---
title: "430 TB in 1U: The Endurance Math Behind All-Flash Backup"
date: 2026-12-09 10:22:40
updated: 2026-12-09 10:22:40
tags:
  - hardware
categories:
  - Hardware
keywords: "ssd, qlc, backup, 430 tb in 1u the endurance math behind all flash backup"
description: "An all flash backup node is sold on restore time, and its endurance budget only works if the array never takes a full rewrite"
cover: /img/covers/bea48ae9.webp
abbrlink: bea48ae9
---
*

A 430 TB all-flash backup node is not sold on capacity, it is sold on restore time. The endurance budget only works if the array never takes a full rewrite — so the deciding question is whether your backup software does incremental-forever with synthetic fulls, not whether QLC is good enough.

Tom's Hardware reported this week that Cohesity's new CX10K puts about 430 TB of QLC flash into 1U, using fourteen QLC drives — primarily Micron's 6600 ION — plus two TLC drives, and claims VM restores five times faster than the previous generation. That is a data-centre appliance with a data-centre price, but the arithmetic behind it applies to anyone considering flash as a backup target.

## What the box actually is

| Component | Count | Role |
|---|---|---|
| QLC SSDs, ~30.72 TB each | 14 | bulk capacity |
| TLC SSDs | 2 | metadata, write buffer, journal |
| Raw QLC capacity | ~430 TB | before parity and reserve |
| Usable after parity | ~70–80% of raw | depends on scheme |
| Interface | PCIe 5.0 NVMe | per-drive bandwidth |

The TLC pair is the tell. [QLC has slow random writes](/posts/a5e25fde/) and a limited program/erase budget, so the appliance absorbs bursts into a faster tier and drains them to QLC in large sequential chunks. That is the standard design, and it means the QLC drives see a friendlier write pattern than the raw workload suggests.

## The endurance budget

QLC endurance is quoted in [drive writes per day](/posts/2f81b025/). A 30.72 TB drive at 0.6 DWPD absorbs about 18.4 TB per day, or 33.6 PB over five years.

| Drive | Capacity | DWPD | Five-year write budget |
|---|---|---|---|
| QLC, read-intensive | 30.72 TB | 0.6 | 33.6 PB |
| QLC, mixed-use | 30.72 TB | 1.0 | 56.1 PB |
| TLC, mixed-use | 30.72 TB | 3.0 | 168.3 PB |

```python
def endurance_pb(capacity_tb, dwpd, years=5):
    return capacity_tb * dwpd * 365 * years / 1000

def annual_write_pb(array_tb, fulls_per_year, change_rate, workdays=250):
    full = array_tb * fulls_per_year / 1000
    incremental = array_tb * change_rate * workdays / 1000
    return full, incremental

print(endurance_pb(30.72, 0.6))          # per drive
print(annual_write_pb(430, 0, 0.02))     # incremental forever, 2% daily change
print(annual_write_pb(430, 52, 0.02))    # weekly fulls
```

With a weekly full of 430 TB, the array writes 22.4 PB a year before any incremental traffic — two thirds of a single drive's five-year budget, consumed in twelve months by fourteen drives sharing the load. Per drive that is 1.6 PB a year against a 6.7 PB annual budget, so it survives, but the margin is thin and dedupe ratios below 1 make it worse.

With incremental-forever at a 2% daily change rate, annual writes are about 2.2 PB across the array, or 0.15 PB per drive. That is the workload QLC is designed for, and it is the reason every vendor's reference architecture says "synthetic fulls" in bold.

## Restore time is the product

The reason to pay flash prices for a backup target is recovery time objective, not capacity. Restoring 10 TB from a hard-drive array at 500 MB/s takes about 5.6 hours; from a flash array at 5 GB/s it takes 33 minutes.

| Restore job | At 500 MB/s | At 2 GB/s | At 5 GB/s |
|---|---|---|---|
| 1 TB VM | 33 min | 8.3 min | 3.3 min |
| 10 TB dataset | 5.6 h | 1.4 h | 33 min |
| 100 TB site | 55.6 h | 13.9 h | 5.6 h |

```python
def restore_hours(size_tb, throughput_gbps):
    return size_tb * 1e12 / (throughput_gbps * 1e9) / 3600

for size in (1, 10, 100):
    print(size, f"{restore_hours(size, 5):.1f} h at 5 GB/s")
```

Those are arithmetic ceilings with no contention, no metadata overhead and no network limit. A 10 GbE link caps any restore at 1.25 GB/s, which puts the 100 TB row at 22 hours regardless of how fast the flash is. Before buying flash for restore speed, confirm the network path can carry it.

[Flash rebuilds are faster than spinning disk rebuilds](/posts/da6166dd/) because there is no seek penalty, but the numbers are still large. A 30.72 TB drive rebuilt at 500 MB/s takes 17 hours; at 2 GB/s, 4.3 hours.

```python
print(30.72e12 / (500e6) / 3600)   # hours at 500 MB/s
print(30.72e12 / (2e9) / 3600)     # hours at 2 GB/s
```

During those hours the array runs degraded, and the surviving drives absorb extra writes. That is the moment endurance matters most, because a rebuild writes a full drive's worth of data across the remaining members. An array sized at 80% utilization has room; one at 95% does not.

Failure domain design matters more than drive endurance here. Fourteen drives in one 1U chassis share a power supply, a backplane and a firmware bug surface. Two appliances in separate racks with independent copies beat one appliance with parity, and the second copy is cheaper than the flash upgrade.

## The write cliff is where the appliance design earns its price

[A QLC drive accepts bursts at SLC-cache speed](/posts/3f5b5b53/) and then drops to native QLC program speed once the cache fills. On a consumer drive that cliff is a user-visible stall; on an appliance it is a design constraint that the TLC tier exists to absorb.

| Phase | Typical behaviour | Consequence |
|---|---|---|
| Burst into SLC cache | multi-GB/s | backup window looks fine |
| Cache exhausted | native QLC write speed | ingestion stalls |
| Background drain | cache refills slowly | next burst inherits a full cache |

This is why the vendor puts a faster tier in front and why [sequential large-block writes](/posts/35b268a0/) matter. A backup stream that writes 1 MB blocks sequentially drains a QLC cache far more gracefully than a workload of small random writes, which is another argument for keeping databases on primary storage and only shipping their backups here.

When you benchmark such an array yourself, write at least three times the cache size before recording a number. A one-terabyte test that finishes inside the cache measures the cache.

## Where flash genuinely beats disk for backups

Three cases justify the price. Restore time matters more than storage cost when an outage costs more per hour than the hardware — a retail POS system or a factory line. Rack density matters when floor space and power are the constraint, and 430 TB in 1U replaces a shelf of 3.5-inch drives. Random-read-heavy workloads — instant VM recovery, mount-and-browse, malware scanning of backup contents — are painful on disk and trivial on flash.

The case that does not justify it is cold archive. Data you restore twice a year should sit on the cheapest media that survives, with a checksum and a copy elsewhere. Flash does not improve a restore you do not perform.

## A test you can run this week

Measure your own write amplification before you size anything. Take one week of backup logs, sum the bytes written to the target, and divide by the bytes of source data changed.

```bash
# bytes written to the target per night, from the backup tool's own log
grep -h "bytes written" /var/log/backup/*.log | awk '{s+=$4} END {print s/1e12, "TB"}'
```

If that number is close to your full dataset size every night, your software is doing fulls and no flash array will save the endurance budget. Fix the backup schedule first, then buy the hardware that fits the schedule you actually run.

## FAQ

**Does QLC flash have enough endurance for backup storage?**

A 30.72 TB QLC drive rated at 0.6 DWPD absorbs about 18.4 TB per day, or 33.6 PB over five years. Whether that is enough depends on write pattern: incremental-forever at a 2% daily change rate writes about 0.15 PB per drive per year, well inside budget. Weekly fulls of the whole array consume the margin much faster.

**How many drive writes per day does the CX10K's QLC handle?**

The article's endurance table lists read-intensive QLC at 0.6 DWPD and mixed-use QLC at 1.0 DWPD, both on 30.72 TB drives. At 0.6 DWPD the five-year write budget is 33.6 PB per drive; at 1.0 DWPD it is 56.1 PB. The TLC drives are rated far higher, at 3.0 DWPD.

**Why does the appliance include two TLC drives alongside the QLC drives?**

QLC has slow random writes and a limited program/erase budget, so the TLC pair acts as metadata store, write buffer and journal. The appliance absorbs bursts into the faster tier and drains them to QLC in large sequential chunks. That means the QLC drives see a friendlier write pattern than the raw workload suggests.

**How long does it take to restore 10 TB from a flash backup array?**

At 5 GB/s, restoring 10 TB takes about 33 minutes; at 2 GB/s it takes 1.4 hours; at 500 MB/s it takes 5.6 hours. These are arithmetic ceilings with no contention, metadata overhead or network limit. A 10 GbE link caps any restore at 1.25 GB/s regardless of flash speed.

**How long does rebuilding a 30.72 TB drive take?**

At 500 MB/s a 30.72 TB rebuild takes 17 hours; at 2 GB/s it takes 4.3 hours. During that window the array runs degraded and surviving drives absorb extra writes, because a rebuild writes a full drive's worth of data across the remaining members. An array at 80% utilization has room for this; one at 95% does not.

## Sources

- [Cohesity's new 430TB QLC flash appliance wants to ...](https://www.tomshardware.com/pc-components/ssds/cohesitys-new-430tb-qlc-flash-appliance-wants-to-supplant-hdds-in-the-data-center-with-a-rapid-all-flash-array-company-claims-new-cx10k-unit-can-restore-vms-five-times-faster-than-previous-generation-device)
- [Cohesity CX10K Series | Datasheet](https://www.cohesity.com/resources/datasheet/cohesity-cx10k-series/)
- [6600-ion-nvme-ssd-product-brief. ...](https://www.micron.com/content/dam/micron/global/public/products/storage/ssds/data-center/6600/6600-ion-nvme-ssd-product-brief.pdf)
