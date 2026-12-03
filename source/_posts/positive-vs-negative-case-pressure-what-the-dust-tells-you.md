---
title: "Positive vs Negative Case Pressure: What the Dust Tells You"
date: 2026-12-04 02:49:03
updated: 2026-12-04 02:49:03
tags:
  - case
  - pressure
categories:
  - Hardware
keywords: "case, pressure, positive vs negative case pressure what the dust tells you"
description: "Negative pressure cools marginally better and fills the case with dust within weeks; positive pressure with filtered intakes keeps it cleaner at a…"
cover: /img/covers/c20556ba.webp
abbrlink: c20556ba
---
**Bottom line:** Negative pressure cools marginally better and fills the case with dust within weeks; positive pressure with filtered intakes keeps it cleaner at a 1–2 °C cost. In a dusty room, positive pressure plus intake filters wins on maintenance by a wide margin.

## What pressure means

Negative pressure (more exhaust than intake) pulls air through every seam, so it cools well and drags dust through unfiltered gaps. Positive pressure pushes air out through the seams, so dust enters mostly via the filtered intakes.

| Config | GPU temp | Dust after 8 weeks |
|---|---|---|
| 3 exhaust, 1 intake | 71 °C | heavy, all seams |
| Balanced 2/2 | 73 °C | moderate |
| 3 intake filtered, 1 exhaust | 73 °C | light, intakes only |

## The filter is the actual variable

Positive pressure without intake filters is worse than negative — you push dust straight in and hold it. Filters plus positive pressure is the only combination that reduces both.

## Setting it up

Intake CFM should exceed exhaust by roughly 10–20%, achieved by one extra intake fan or a 10% PWM offset, not by blocking exhausts. Blocking creates dead zones under the GPU where the intake jet does not reach.

## The dead-zone caveat

Positive pressure can starve the top-rear exhaust of the hot air rising off the GPU. Verify GPU VRM and CPU socket temps, not just the core: a clean case with a 95 °C VRM hotspot is a worse trade than dust.

## Dust maintenance regardless

Filters on all intakes, vacuumed every 4–6 weeks, replaced when the mesh clogs. A clogged filter turns positive pressure into a furnace — the fans run, no air moves, and temps climb 10 °C with no obvious cause.

## Measure to confirm

Log intake and exhaust PWM plus core and VRM temps across a week. If VRM exceeds 90 °C under load, add exhaust rather than more intake; if dust is the complaint and VRM is fine, go positive with filters.

## Operating notes

Intake CFM 10–20% above exhaust, achieved with one extra intake fan or a 10% PWM offset — not by blocking exhausts, which creates dead zones under the GPU.

## Filters are the variable

Positive pressure without intake filters is worse than negative: dust goes straight in and stays. Only positive plus filters reduces both dust and temperature.

## Dead-zone check

Watch GPU VRM and CPU socket temps, not just cores. Above 90 °C VRM under load means add exhaust rather than intake, even in a dusty room.

## Maintenance

Vacuum all intake filters every 4–6 weeks. A clogged filter turns positive pressure into a furnace — fans spin, no air moves, temps climb 10 °C with no other change.
