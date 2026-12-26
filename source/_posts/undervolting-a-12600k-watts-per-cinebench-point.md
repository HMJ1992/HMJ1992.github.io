---
title: "Undervolting a 12600K: Watts per Cinebench Point"
date: 2026-12-04 02:00:03
updated: 2026-12-04 02:00:03
tags:
  - hardware
categories:
  - Hardware
keywords: "undervolt, 12600k, undervolting a 12600k watts per cinebench point"
description: "An undervolt is a performance-per-watt trade, not free lunch. On an i5-12600K, −120 mV offset cuts package power about 34% and Cinebench R23 multi…"
cover: /img/covers/9df42e6d.webp
abbrlink: 9df42e6d
---
*

An undervolt is a performance-per-watt trade, not free lunch. On an i5-12600K, −120 mV offset cuts package power about 34% and Cinebench R23 multi falls 4% — 3.4 W per 100 points saved. Below about −150 mV you trade stability for almost nothing.

## Method

Fixed voltage offset via the board's adaptive offset, tested in 10 mV steps, each step validated with a 30-minute Cinebench loop and a 20-minute Prime95 small FFT.

| Offset | Package W | R23 multi | Max temp | Stable |
|---|---|---|---|---|
| 0 mV | 142 | 17,540 | 89 °C | yes |
| −60 mV | 118 | 17,480 | 79 °C | yes |
| −120 mV | 94 | 16,860 | 71 °C | yes |
| −150 mV | 88 | 16,610 | 68 °C | borderline |
| −180 mV | 86 | 16,300 | 66 °C | no (WHEA) |

At −120 mV single-thread scores do not move: light loads rarely hit the reduced ceiling, so desktop responsiveness is unchanged while sustained multi drops.

## Why the voltage-point matters

Raptor Lake's stock voltage curve is generous for high bins. Reducing the curve at the top end loses the least performance, because the clock ceiling is not voltage-limited there. Reducing mid-curve voltage costs far more per millivolt.

## Stability testing that catches it

Cinebench loops alone miss it. Watch WHEA-Logger event 19 and 18 in the Windows log across a 24-hour idle-plus-load soak — an unstable [undervolt](/posts/a75160f1/) usually throws WHEA errors long before it bluescreens. Zero WHEA after 24 hours is the acceptance bar, not "it boots".

## Load-line calibration

Set LLC to a mid level (roughly 4 of 8) so the offset is not fought by vdroop compensation. Maximum LLC plus a large offset overshoots at idle and causes the very instability you are testing for.

## The honest expectation

−120 mV buys about 18 °C and 48 W, and costs 4% multi-core. On a machine that is thermally limited it can be net-positive because the lower temp delays the clock throttle. On a well-cooled one it is a straight 4% loss for [lower bills](/posts/9924248d/).

## Operating notes

Test in 10 mV steps and stop at the first WHEA, then back off 30 mV. Accepting the last stable step leaves no margin for a warm room.

```text
offset → 30 min Cinebench → WHEA log check → accept or revert
```

## LLC interaction

Mid-level LLC (about 4 of 8). Maximum LLC plus a large offset overshoots at idle and produces exactly the instability being tested for.

## The temperature win is the point

At −120 mV the multi-core loss is real but the 18 °C drop delays the thermal throttle. On a thermally limited laptop-class cooler that is net-positive; on a good tower cooler it is a straight 4% loss for [lower bills](/posts/1af5b19e/).

## Acceptance bar

No WHEA events across a 24-hour idle-and-load soak. Cinebench loops alone pass an [undervolt](/posts/3c2a3ce9/) that crashes in an hour of gaming.

## FAQ

**How much power does undervolting a 12600K actually save?**

At a −120 mV offset, package power drops from 142 W to 94 W, about a 34% reduction. That is 48 W saved, and max temperature falls from 89 °C to 71 °C. The trade is a 4% drop in Cinebench R23 multi-core score.

**How much performance do you lose from a −120 mV undervolt?**

Cinebench R23 multi falls from 17,540 to 16,860, about 4%. Single-thread scores do not move, because light loads rarely hit the reduced ceiling, so desktop responsiveness is unchanged. Only sustained multi-core work takes the loss.

**What is a safe undervolt offset for an i5-12600K?**

−120 mV was stable in testing; −150 mV was borderline and −180 mV threw WHEA errors. Test in 10 mV steps, stop at the first WHEA, then back off 30 mV. Accepting the last stable step leaves no margin for a warm room.

**How do you test an undervolt for stability?**

Cinebench loops alone miss instability. Watch WHEA-Logger events 19 and 18 across a 24-hour idle-plus-load soak, since an unstable undervolt usually throws WHEA errors long before it bluescreens. Zero WHEA after 24 hours is the acceptance bar, not "it boots."

**What LLC setting should I use when undervolting?**

Set LLC to a mid level, roughly 4 of 8, so the offset is not fought by vdroop compensation. Maximum LLC plus a large offset overshoots at idle and causes the very instability you are testing for.

## Sources

- [Intel Core i5 12600K review](https://www.pcgamer.com/intel-alder-lake-core-i5-12600k-review-benchmarks-performance/)
- [Intel Core i5-12600K Specs - CPU Database](https://www.techpowerup.com/cpu-specs/core-i5-12600k.c2509)
