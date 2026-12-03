---
title: "Measuring Idle Power: Wall Meter vs Software Estimates"
date: 2026-12-04 03:17:03
updated: 2026-12-04 03:17:03
tags:
  - wall
  - meter
  - idle
categories:
  - Hardware
keywords: "wall, meter, idle, measuring idle power wall meter vs software estimates"
description: "Software power reporting on desktop CPUs and boards is uncorrected, misses the VRM losses, the PSU losses, the disks and the chipsets, and…"
cover: /img/covers/9924248d.webp
abbrlink: 9924248d
---
**Bottom line:** Software power reporting on desktop CPUs and boards is uncorrected, misses the VRM losses, the PSU losses, the disks and the chipsets, and understates wall draw by 40–80%. Only a wall meter measures what you pay for.

## What software reports

Package power from the CPU's RAPL counters covers the cores and iGPU only. Not covered: VRM conversion loss (5–12%), PSU efficiency loss (12–22% at low load), SATA disks (5–8 W each), chipset, NICs, fans, RGB.

A reported 22 W package on a machine with four disks and a bronze PSU is 70–95 W at the wall.

| Source | Covers |
|---|---|
| RAPL package | CPU cores + iGPU |
| `nvidia-smi` | GPU board, uncorrected |
| HWiNEL | sensors, no VRM |
| Wall meter | everything, including losses |

## Measuring

A plug-in meter with 0.1 W resolution, 24-hour average. Read the average, not a snap reading — a spinning-up disk or a background cron skews a single sample by 30 W.

```bash
# correlate software with wall for the delta
while true; do
  printf "%s rapl=%s wall=%s\n" "$(date +%T)" \
    "$(awk '{print $1}' /sys/class/powercap/intel-rapl:0/energy_uj)" \
    "$(cat /tmp/wall.txt)"
  sleep 60
done
```

Establish your own scaling factor; it will be consistent for a given build.

## What the delta tells you

A delta far above the expected VRM and PSU loss points at something unaccounted for — a disk that never spins down, a NIC at full link, an idle dGPU woken by a driver poll. Isolating those is usually worth more than any CPU setting.

## Reduction, ordered by value

1. `hdparm -S` / `smartctl` spindown on archival disks
2. Disable unused NICs and RGB controllers
3. `powertop --auto-tune` after auditing it
4. Undervolt the CPU and cap PL1
5. Replace a bronze PSU with a gold one at twice the idle load

## Reporting

kWh per month from the average, at your tariff. A 25 W reduction is about 18 kWh — small in money, decisive in a rack where the same 25 W times six machines forces a bigger UPS and more cooling.

## Operating notes

Only a wall meter measures what is billed. Software power misses VRM loss, PSU loss, disks and chipsets, and understates by 40–80%.

```text
reported 22 W package → 70–95 W at the wall
```

## Measure averages

24-hour mean with 0.1 W resolution. A single sample is skewed 30 W by a disk spin-up or a cron.

## What the delta tells you

A delta above expected VRM and PSU loss points at something unaccounted: a disk that never spins down, a NIC at full link, an idle dGPU woken by a driver poll. Isolating those beats any CPU setting.

## Reduction order

Disk spindown, unused NICs and RGB controllers, `powertop --auto-tune` after auditing, undervolt and PL1 cap, PSU replacement last.
