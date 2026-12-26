---
title: "Measuring Idle Power: Wall Meter vs Software Estimates"
date: 2026-12-04 03:17:03
updated: 2026-12-04 03:17:03
tags:
  - hardware
categories:
  - Hardware
keywords: "wall, meter, idle, measuring idle power wall meter vs software estimates"
description: "Software power reporting on desktop CPUs and boards is uncorrected, misses the VRM losses, the PSU losses, the disks and the chipsets, and…"
cover: /img/covers/9924248d.webp
abbrlink: 9924248d
---
*

Software power reporting on desktop CPUs and boards is uncorrected, misses the VRM losses, the PSU losses, the disks and the chipsets, and understates wall draw by 40–80%. Only a wall meter measures what you pay for.

## What software reports

Package power from the CPU's RAPL counters covers the cores and iGPU only. Not covered: VRM conversion loss (5–12%), [PSU efficiency loss](/posts/7be1c566/) (12–22% at low load), [SATA disks](/posts/122b1095/) (5–8 W each), chipset, NICs, fans, RGB.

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

A delta far above the expected VRM and PSU loss points at something unaccounted for — [a disk that never spins down](/posts/e23df6d3/), [a NIC at full link](/posts/1af5b19e/), an idle dGPU woken by a driver poll. Isolating those is usually worth more than any CPU setting.

## Reduction, ordered by value

1. `hdparm -S` / `smartctl` spindown on archival disks
2. Disable unused NICs and RGB controllers
3. `powertop --auto-tune` after auditing it
4. [Undervolt the CPU and cap PL1](/posts/9df42e6d/)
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

## FAQ

**Why does software report 22 W when the wall meter shows 70–95 W?**

RAPL package power covers only the CPU cores and iGPU. It excludes VRM conversion loss of 5–12%, PSU efficiency loss of 12–22% at low load, SATA disks at 5–8 W each, the chipset, NICs, fans and RGB. On a machine with four disks and a bronze PSU, a 22 W package reading is 70–95 W at the wall.

**What does RAPL package power actually measure?**

RAPL package counters cover the CPU cores and integrated GPU only. They do not include VRM conversion loss, PSU efficiency loss, disks, chipset, NICs, fans or RGB. That is why package power understates wall draw by 40–80%.

**Why should I read a 24-hour average instead of a single meter sample?**

A single sample can be skewed by 30 W from a disk spinning up or a background cron job. A plug-in meter with 0.1 W resolution read over 24 hours gives you the average that reflects actual consumption. Use the average, not a snap reading.

**What should I do if the gap between software and wall readings is larger than expected?**

A delta above the expected VRM and PSU loss points to something unaccounted for: a disk that never spins down, a NIC at full link, or an idle dGPU woken by a driver poll. Isolating those is usually worth more than any CPU setting. Establish your own scaling factor, which stays consistent for a given build.

**In what order should I reduce idle power?**

Start with `hdparm -S` or `smartctl` spindown on archival disks, then disable unused NICs and RGB controllers. Next run `powertop --auto-tune` after auditing it, then undervolt the CPU and cap PL1. Replace a bronze PSU with a gold one last.

## Sources

- [Power Capping Framework — The Linux Kernel documentation](https://www.kernel.org/doc/html/latest/power/powercap/powercap.html)
- [80 PLUS® | PSU Efficiency Certification Program | CLEAResult](https://www.clearesult.com/80plus/)
