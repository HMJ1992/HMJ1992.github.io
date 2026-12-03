---
title: "M.2 Thermal Throttling Under Sustained Write"
date: 2026-12-04 03:10:03
updated: 2026-12-04 03:10:03
tags:
  - thermal
  - throttle
categories:
  - Hardware
keywords: "thermal, throttle, m 2 thermal throttling under sustained write"
description: "An NVMe drive under a heatsink-less M.2 slot hits its controller throttle around 80–85 °C and falls to 400–900 MB/s within two to four minutes of…"
cover: /img/covers/cb7f4a4c.webp
abbrlink: cb7f4a4c
---
**Bottom line:** An NVMe drive under a heatsink-less M.2 slot hits its controller throttle around 80–85 °C and falls to 400–900 MB/s within two to four minutes of sustained write. A 1 mm thermal pad and a low-profile heatsink recover most of it; nothing else does.

## The thermal path

The controller, not the NAND, is the hot component and it is the throttle trigger. Gen4 controllers dissipate 6–9 W in a package smaller than a fingernail, and M.2 boards have almost no copper to spread into.

| Config | Time to throttle | Sustained after |
|---|---|---|
| Bare, no airflow | 110 s | 380 MB/s |
| Bare, case fan nearby | 240 s | 620 MB/s |
| 1 mm pad + low heatsink | 900 s+ | 1,700 MB/s |
| Pad + heatsink + airflow | none in 20 min | 2,900 MB/s |

## Fitting a heatsink

Only if the clearance allows — the motherboard's own heatsink plate is often better than an aftermarket one because it clamps flat. Remove the factory thermal tape, use a 1.0–1.5 mm pad sized to the controller and NAND, and torque evenly. A pad that is too thick lifts contact on the edges.

## The bounded cases

Laptops with a metal bottom panel: use the panel as the heatsink via a full-width pad. SFF builds: a low-profile heatsink is the only option, and airflow across it matters more than its size.

## Testing properly

```bash
fio --name=t --filename=/mnt/t.bin --size=100G --bs=1M \
    --rw=write --iodepth=32 --runtime=600 --time_based
```

Watch `nvme smart-log` temperature alongside; the throttle point is visible as a throughput cliff at a fixed temperature. Anything above 80 °C under sustained write is a mounting problem.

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
