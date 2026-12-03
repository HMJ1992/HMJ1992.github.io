---
title: "Thermal Paste Pump-Out: Why Laptop Temps Rise After a Repaste"
date: 2026-12-04 01:53:03
updated: 2026-12-04 01:53:03
tags:
  - thermal
  - paste
  - pumpout
categories:
  - Hardware
keywords: "thermal, paste, pumpout, thermal paste pump out why laptop temps rise after a repaste"
description: "Pump-out is the paste being squeezed out of the die contact area by thermal cycling, and thin low-viscosity pastes do it fastest on bare-die laptop…"
cover: /img/covers/ac7156fa.webp
abbrlink: ac7156fa
---
**Bottom line:** Pump-out is the paste being squeezed out of the die contact area by thermal cycling, and thin low-viscosity pastes do it fastest on bare-die laptop CPUs. Temps returning to pre-repaste levels in 3–9 months is pump-out, not a bad application — use a viscous paste or a phase-change pad.

## The mechanism

Bare dies have no heat spreader, so the die expands and contracts directly against the cold plate. Each cycle squeezes a little paste outward. Low-viscosity paste migrates fastest; the contact area becomes a rim of paste with a dry centre.

| Paste type | Viscosity | Pump-out by 6 months |
|---|---|---|
| Thin, high-conductivity | low | severe |
| Mid-viscosity | medium | moderate |
| Thick, high-fill | high | minimal |
| Phase-change pad | solid→liquid | none |

## The numbers

Same laptop, 45 W sustained, ambient 22 °C:

| State | Package temp | Clock |
|---|---|---|
| Fresh thick paste | 78 °C | 4.2 GHz |
| Same paste + 6 months | 84 °C | 3.9 GHz |
| Fresh thin paste | 76 °C | 4.2 GHz |
| Thin paste + 3 months | 91 °C | 3.3 GHz |

The thin paste starts marginally colder and loses 13 °C in a quarter. The winner over a year is the thick one.

## Application that resists pump-out

- Thin, even spread across the whole die, not a centre blob
- Slightly more than the "pea" method for bare dies — coverage matters more than excess
- Even, cross-pattern screw torque, half a turn per pass in an X pattern
- Phase-change pads need one 15-minute cycle above 60 °C to seat

## When to choose a pad

Laptops used plugged in, mostly at load, and machines that get repasted on a schedule. Pads do not pump out and do not need redoing, at roughly 3 °C of steady-state penalty versus fresh premium paste — which they keep.

## Measuring rather than guessing

Log package temp and sustained clock once a week under the same load. A 5 °C rise with a matching clock drop over weeks is pump-out. A single-step jump is usually dust; a slow ramp over months is the paste.

## Operating notes

Choose the paste by viscosity, not by rated conductivity. Thin high-conductivity paste wins the first hour and loses the quarter.

## Application on bare dies

Even spread across the full die, slightly more than a centre pea, cross-pattern torque at half a turn per pass. Coverage beats excess — an uncovered corner is a hotspot regardless of paste quality.

## Phase-change pads

One 15-minute cycle above 60 °C seats the pad. Expect about 3 °C of steady-state penalty against fresh premium paste, and no pump-out at all — the right trade for a machine that runs plugged in.

## Weekly signal

Log package temperature and sustained clock under the same load once a week. A 5 °C rise with a matching clock drop over weeks is pump-out; a single-step jump is dust; a slow ramp with a rising fan speed is a clogged filter.
