---
title: "M.2 Thermal Throttling Under Sustained Write"
date: 2026-12-04 03:10:03
updated: 2026-12-04 03:10:03
tags:
  - thermal
categories:
  - Hardware
keywords: "thermal, throttle, m 2 thermal throttling under sustained write"
description: "An NVMe drive under a heatsink-less M.2 slot hits its controller throttle around 80–85 °C and falls to 400–900 MB/s within two to four minutes of…"
cover: /img/covers/cb7f4a4c.webp
abbrlink: cb7f4a4c
---
*

An NVMe drive under a heatsink-less M.2 slot hits its controller throttle around 80–85 °C and falls to 400–900 MB/s within two to four minutes of sustained write. A 1 mm thermal pad and a low-profile heatsink recover most of it; nothing else does.

## The thermal path

The controller, not the NAND, is the hot component and it is the throttle trigger. Gen4 controllers dissipate 6–9 W in a package smaller than a fingernail, and M.2 boards have almost no copper to spread into.

| Config | Time to throttle | Sustained after |
|---|---|---|
| Bare, no airflow | 110 s | 380 MB/s |
| Bare, case fan nearby | 240 s | 620 MB/s |
| 1 mm pad + low heatsink | 900 s+ | 1,700 MB/s |
| Pad + heatsink + airflow | none in 20 min | 2,900 MB/s |

## Fitting a heatsink

Only if the clearance allows — the motherboard's own heatsink plate is often better than an aftermarket one because it clamps flat. Remove the [factory thermal tape](/posts/ac7156fa/), use a 1.0–1.5 mm pad sized to the controller and NAND, and torque evenly. A pad that is too thick lifts contact on the edges.

## The bounded cases

Laptops with a metal bottom panel: use the panel as the heatsink via a full-width pad. SFF builds: a low-profile heatsink is the only option, and [airflow across it](/posts/4f7c2dfb/) matters more than its size.

## Testing properly

```bash
fio --name=t --filename=/mnt/t.bin --size=100G --bs=1M \
    --rw=write --iodepth=32 --runtime=600 --time_based
```

Watch `nvme smart-log` temperature alongside; the throttle point is visible as a throughput cliff at a fixed temperature. Anything above 80 °C under [sustained write](/posts/3f5b5b53/) is a mounting problem.

## Reporting

Track `Temperature_Sensor_1` and `Warning_Temp_Time` from smart-log monthly. A rising warning-time counter means the drive is spending hours throttled — a heatsink is overdue, and on a write-heavy volume the endurance is being spent slower than the clock reports.

## Operating notes

Check clearance before buying a heatsink; the board's own plate is often better than aftermarket because it clamps flat.

```text
factory tape off · 1.0–1.5 mm pad on controller and NAND · even torque
```

## Sustained test

`fio` 100 GB write, 600 s, timed, with `nvme smart-log` sampled alongside. The throttle point shows as a throughput cliff at a fixed temperature — normally 80–85 °C on the controller.

## Time to throttle

Bare with no airflow: 110 s. One millimetre pad plus a low heatsink: past 900 s. With airflow, not in 20 minutes.

## Monthly signal

`Warning_Temp_Time` from smart-log. A rising counter means hours spent throttled and a heatsink that is overdue.

## FAQ

**How long does it take an M.2 NVMe drive to throttle under sustained write?**

A bare drive with no airflow throttles in about 110 seconds. With a case fan nearby it takes about 240 seconds. A 1 mm pad plus a low heatsink pushes it past 900 seconds, and adding airflow prevents throttling within 20 minutes of testing.

**What write speed does an NVMe drive drop to when it throttles?**

Bare with no airflow, sustained write falls to 380 MB/s. With a case fan nearby it holds 620 MB/s. A pad plus low heatsink sustains 1,700 MB/s, and with airflow it holds 2,900 MB/s.

**Which component on an M.2 drive causes thermal throttling?**

The controller, not the NAND, is the hot component and the throttle trigger. Gen4 controllers dissipate 6–9 W in a package smaller than a fingernail, and M.2 boards have almost no copper to spread that heat into.

**What thermal pad thickness should I use when fitting an M.2 heatsink?**

Use a 1.0–1.5 mm pad sized to the controller and NAND, and remove the factory thermal tape first. Torque the heatsink evenly. A pad that is too thick lifts contact on the edges and hurts cooling.

**How do I know if my M.2 drive is spending time throttled?**

Track `Temperature_Sensor_1` and `Warning_Temp_Time` from `nvme smart-log` monthly. A rising warning-time counter means the drive is spending hours throttled and a heatsink is overdue. Anything above 80 °C under sustained write is a mounting problem.

## Sources

- [How to overcome Thermal Throttling for NVMe SSDs](https://www.atpinc.com/about/stories/overcoming-nvme-thermal-throttling-temperature)
- [How NVMe SSD thermal throttling works](https://www.hagisol.com/techblog/?p=635)
