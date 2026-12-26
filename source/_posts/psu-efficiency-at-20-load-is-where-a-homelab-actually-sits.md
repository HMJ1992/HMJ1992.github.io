---
title: "PSU Efficiency at 20% Load Is Where a Homelab Actually Sits"
date: 2026-12-04 02:21:03
updated: 2026-12-04 02:21:03
tags:
  - hardware
categories:
  - Hardware
keywords: "psu, efficiency, low, psu efficiency at 20 load is where a homelab actually sits"
description: "80 PLUS ratings are taken at 20/50/100% load, and the 20% figure is the only one a low-power server ever sees. A 750 W unit idling a 90 W box runs at…"
cover: /img/covers/7be1c566.webp
abbrlink: 7be1c566
---
*

80 PLUS ratings are taken at 20/50/100% load, and the 20% figure is the only one a low-power server ever sees. A 750 W unit idling a 90 W box runs at 12% load, below the certification floor, where efficiency drops several points and the fan curve is at its worst.

## The efficiency curve

Efficiency peaks near 50% and falls toward both ends. At 12% load a bronze unit can sit at 78–82% instead of its rated 85% at 20%.

| Load | Typical 80+ Bronze |
|---|---|
| 10% | 78% |
| 20% | 85% |
| 50% | 88% |
| 100% | 85% |

A 90 W draw at 78% pulls 115 W from the wall; at 88% it pulls 102 W. Thirteen watts, continuously — about 114 kWh a year.

## Sizing for a homelab

Match the unit to twice the *sustained* load, not the peak. A [90 W server](/posts/122b1095/) wants 200–250 W, where it idles at 36–45% — near the efficient band and with headroom for spin-up spikes.

| Sustained | Peak | Right size |
|---|---|---|
| 60 W | 110 W | 200 W |
| 120 W | 220 W | 300 W |
| 300 W | 500 W | 650 W |

## Fan behaviour

Below 20% load, many units are in semi-passive mode and cycle the fan on and off — [audible in a quiet room](/posts/1e4f7a63/) and worse in a rack. Read the semi-passive threshold; a unit that stays passive to 30% is wrong for a 12% idle.

## Titanium is not the answer at low load

Titanium's advantage is at 50% and above. At 12% the gap to gold is 2–3 points, and the price premium for a 1600 W titanium on a 90 W load never pays back.

## Measuring

[A wall meter, 24 hours](/posts/9924248d/), bare idle and again under a synthetic load. The idle figure is the one that governs the bill. Compare against the PSU's rated efficiency at that exact percentage before deciding the unit is fine.

## Operating notes

Measure wall draw at idle for 24 hours before judging a supply. The idle figure governs the bill and it is the one no review publishes.

```text
sustained load × 2 = correct size
90 W box → 200–250 W unit → 36–45% load → efficient band
```

## The fan problem

Below 20% load many units sit in semi-passive mode and cycle the fan. Read the semi-passive threshold; a unit that stays passive to 30% is wrong for a 12% idle in a quiet room.

## Titanium at low load

Titanium's advantage is at 50% and up. On a 90 W load the gap to gold is 2–3 points and the price premium never repays.

## Monthly check

Wall kWh from the meter, compared with the previous month. A rising figure at unchanged workload is [a drive spinning up](/posts/35b268a0/), a fan stuck on, or a supply degrading — all cheaper to fix than the bill.

## FAQ

**Why is 20% load the only efficiency point that matters for a homelab?**

A low-power server idles at a small fraction of a large PSU's capacity, so it never reaches the 50% or 100% load points where 80 PLUS ratings are also taken. A 750 W unit running a 90 W box sits at 12% load, below the certification floor. That is the load level a homelab actually lives at.

**What efficiency does a bronze PSU actually hit at 12% load?**

At 12% load a bronze unit can sit at 78–82% instead of its rated 85% at 20%. The article's table shows 78% at 10% load and 85% at 20%. Efficiency peaks near 50% and falls toward both ends of the curve.

**What size PSU should I buy for a 90 W homelab server?**

Match the unit to twice the sustained load, not the peak. A 90 W server wants a 200–250 W unit, where it idles at 36–45% — near the efficient band and with headroom for spin-up spikes. The same rule scales: 60 W sustained calls for 200 W, 120 W for 300 W, 300 W for 650 W.

**Why does my PSU fan cycle on and off in a quiet room?**

Below 20% load, many units are in semi-passive mode and cycle the fan on and off, which is audible in a quiet room and worse in a rack. Read the semi-passive threshold before buying. A unit that stays passive to 30% is wrong for a 12% idle.

**Does a titanium PSU save money on a low-power server?**

No. Titanium's advantage is at 50% load and above. At 12% load the gap to gold is only 2–3 points, and the price premium for a 1600 W titanium on a 90 W load never pays back.

## Sources

- [What do the different PSU (power supply units) ratings ...](https://www.clearesult.com/80plus/80plus-psu-ratings-explained)
- [Power Supply Efficiency Guide 2026 | 80 Plus Certification ...](https://www.newegg.com/insider/understanding-power-supply-efficiency-ratings-the-complete-80-plus-certification-guide-for-2026/?srsltid%5Cu003dAfmBOoo5cQTi34wyHaUIEDJpGceqnFzUiWmApTu8G4UIJfYYNQhwoIJK&srsltid=AY6E960K9DGq9UkdjJBLNe8Nou9_t6_5HPinoZeqjhvbcSfgn7ySqtet)
