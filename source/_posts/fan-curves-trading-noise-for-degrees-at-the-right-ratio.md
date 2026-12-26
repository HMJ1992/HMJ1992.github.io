---
title: "Fan Curves: Trading Noise for Degrees at the Right Ratio"
date: 2026-12-04 02:28:03
updated: 2026-12-04 02:28:03
tags:
  - noise
categories:
  - Hardware
keywords: "fan, curve, noise, fan curves trading noise for degrees at the right ratio"
description: "Airflow scales with the cube of fan speed while noise scales with roughly the fifth power. Halving fan speed keeps about 12% of the airflow but drops…"
cover: /img/covers/4f7c2dfb.webp
abbrlink: 4f7c2dfb
---
*

Airflow scales with the cube of fan speed while noise scales with roughly the fifth power. Halving fan speed keeps about 12% of the airflow but drops noise 15 dB. The useful band on almost every case fan is 30–55% PWM; below 30% the gain is inaudible, above 70% the noise is not.

## The scaling

| PWM | Relative airflow | Relative noise |
|---|---|---|
| 100% | 1.00 | 1.00 |
| 70% | 0.34 | 0.17 |
| 50% | 0.12 | 0.03 |
| 30% | 0.03 | 0.002 |

Halving speed costs 88% of the airflow and buys 15 dB. That is why [the noise cliff is so steep](/posts/1e4f7a63/) and why "just add more fans at low speed" beats one fan at full.

## A curve that works

Flat 35% to 55 °C, ramp to 70% by 75 °C, 100% above 85 °C, with a 3 °C hysteresis on each point so the fan does not hunt.

```
35% @ 30-50 °C
55% @ 60 °C
70% @ 75 °C
100% @ 85 °C
hysteresis 3 °C
```

Hysteresis matters more than the shape: without it, a fan oscillates on and off across a boundary and the pulsing is more annoying than a steady higher speed.

## RPM floor

Most 120 mm fans will not start below ~25% PWM. Test the start voltage and set the floor 5% above it, or accept that the fan stops and the point is moot.

## Static pressure vs airflow

Radiators and dense filters need static-pressure fans; open front intakes want airflow fans. A pressure fan on an open intake is noisy and delivers less. Match the fan to what it pushes through.

## The measurement that settles it

[A phone sound meter at 50 cm](/posts/9924248d/), with the case closed, at each PWM step, plus a temperature under the same load. Plot both. The knee is where a step in PWM buys less than 2 °C — usually around 55%. Set the curve below the knee and stop.

## Operating notes

Set hysteresis (3 °C per point) before anything else. Without it the fan oscillates across a boundary and the pulsing is worse than a steady higher speed.

```text
35% @ 30–50 °C · 55% @ 60 °C · 70% @ 75 °C · 100% @ 85 °C
```

## Find the knee

Phone sound meter at 50 cm, case closed, one PWM step at a time with temperature under load. The knee is where a step buys under 2 °C; set the curve below it. Usually around 55%.

## RPM floor

Most 120 mm fans will not start below about 25% PWM. Set the floor 5% above the measured start point.

## Fan type

Pressure fans on radiators and dense filters, airflow fans on open intakes. A pressure fan on an open intake is noisy and moves less air.

## FAQ

**Why does halving fan speed reduce noise so much more than airflow?**

Airflow scales with the cube of fan speed while noise scales with roughly the fifth power. Halving fan speed keeps about 12% of the airflow but drops noise by 15 dB. That steep ratio is why the noise cliff is so sharp.

**What PWM range should I keep my case fans in?**

The useful band on almost every case fan is 30–55% PWM. Below 30% the gain is inaudible, and above 70% the noise is not. Setting the curve below the knee, usually around 55%, keeps things quiet.

**Why does my fan keep pulsing on and off across a temperature boundary?**

Without hysteresis, a fan oscillates across a boundary and the pulsing is more annoying than a steady higher speed. Set 3 °C of hysteresis on each curve point before anything else. Hysteresis matters more than the shape of the curve.

**What is the lowest PWM my fan will start at?**

Most 120 mm fans will not start below about 25% PWM. Test the start voltage and set the floor 5% above it. Otherwise accept that the fan stops and the point is moot.

**How do I find the right point to stop raising fan speed?**

Use a phone sound meter at 50 cm with the case closed, stepping PWM one at a time with temperature under the same load, and plot both. The knee is where a step in PWM buys less than 2 °C, usually around 55%. Set the curve below the knee and stop.

## Sources

- [www.noctua.at](https://www.noctua.at/en/support/faq)
- [Fan Laws Explained: Speed, Diameter, Density & Noise](https://www.cloudair.tech/blog/fan-laws-explained)
