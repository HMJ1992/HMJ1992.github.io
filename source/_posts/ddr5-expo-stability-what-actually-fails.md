---
title: "DDR5 EXPO Stability: What Actually Fails"
date: 2026-12-04 02:07:03
updated: 2026-12-04 02:07:03
tags:
  - hardware
categories:
  - Hardware
keywords: "ddr5, expo, stability, ddr5 expo stability what actually fails"
description: "EXPO failure is almost always the memory controller or the board's training, not the sticks. It shows up as cold-boot retries, WHEA errors under…"
cover: /img/covers/c412fa5c.webp
abbrlink: c412fa5c
---
*

EXPO failure is almost always the memory controller or the board's training, not the sticks. It shows up as cold-boot retries, WHEA errors under load, and silent single-bit corruption — none of which a MemTest86 pass at desktop temperature catches. Validate with a hot soak, not a cold one.

## Why the cold pass lies

EXPO raises VDDQ and VDD to 1.35–1.45 V, and the DIMMs run 12–18 °C hotter under load than [at idle](/posts/9924248d/). A pass at 35 °C says nothing about 55 °C. Run the memory test after [30 minutes of GPU load](/posts/a75160f1/) with the side panel on.

## The failure modes, ranked

| Symptom | Usual cause |
|---|---|
| Cold boot retries, then POST | training marginal at that speed |
| WHEA 19 under load | IMC voltage too low for the speed |
| Occasional app crash, no BSOD | single-bit error, ECC-less |
| Instant failure at any EXPO | board QVL mismatch |

## Stabilising

1. Set SoC/VCCSA to a fixed sane value (roughly 1.25 V) instead of Auto — Auto overvolts at high speeds and is a common instability source
2. Two-DIMM kits only in slots A2/B2; four DIMMs at EXPO speeds is a different, much harder problem
3. Relax tREFI last, not first — it multiplies temperature sensitivity
4. Update the BIOS; [DDR5 training improvements](/posts/26d784d7/) land in AGESA updates continuously

## Testing

`TestMem5` with the `anta777 Extreme` profile, 60+ minutes, hot. Then `y-cruncher` VST 20 minutes. Zero errors across both is the bar. MemTest86 at idle is a smoke test, not validation.

```bash
# hot soak first, then test
stress-ng --gpu 0 --timeout 1800 &
sleep 1800 && TestMem5.exe /profile anta777
```

## What to give up in what order

Hitting 6000 CL30 is worth more than 6400 CL36 on most workloads. If 6400 will not stabilise, drop to the next bin and tighten primaries instead of [adding voltage beyond 1.40 V VDDQ](/posts/9df42e6d/) — heat rises non-linearly and 24/7 at 1.45 V ages the IMC.

## The 24/7 rule

If it passes one hour, it is not validated; it is merely stable so far. Anything that must not corrupt data gets a 24-hour mixed soak. Silent corruption costs more than the frame time from the slower kit.

## Operating notes

Fix VCCSA/VDDQ before touching timings. Auto overvolts at high speed and is the most common cause of a "bad kit" that is actually a bad board setting.

```text
VCCSA ~1.25 V fixed · VDDQ ≤ 1.40 V · two DIMMs in A2/B2
```

## Four-DIMM reality

Four sticks at EXPO speed is a different problem class: higher load per channel, more training variance. Drop one speed bin and accept it, or run two sticks.

## Hot testing

`anta777` 60 min after 30 min of GPU load with the panel closed, then `y-cruncher` VST 20 min. Cold MemTest86 is a smoke test only.

## What to give up first

`tREFI` last, not first — it multiplies temperature sensitivity. Reduce frequency one bin and tighten primaries instead of pushing VDDQ past 1.40 V for 24/7.

## FAQ

**Why does my DDR5 system pass MemTest86 but still crash under load?**

MemTest86 at idle runs at roughly 35 °C, while DIMMs run 12–18 °C hotter under load. A cold pass says nothing about behaviour at 55 °C, so single-bit errors and WHEA faults only appear when the memory is hot. Validate with a hot soak instead.

**What causes cold boot retries with EXPO enabled?**

Cold boot retries followed by a successful POST usually mean memory training is marginal at that speed. Setting SoC/VCCSA to a fixed sane value of roughly 1.25 V instead of Auto, and updating the BIOS for newer AGESA training improvements, addresses the common causes.

**What does a WHEA 19 error under load indicate?**

WHEA 19 under load typically means the IMC voltage is too low for the speed being run. Raising SoC/VCCSA to a fixed value rather than leaving it on Auto is the fix, since Auto overvolts at high speeds and is itself a common instability source.

**How should I test EXPO stability properly?**

Run TestMem5 with the anta777 Extreme profile for 60+ minutes after 30 minutes of GPU load with the side panel on, then y-cruncher VST for 20 minutes. Zero errors across both is the bar. MemTest86 at idle is only a smoke test.

**Should I run four DIMMs at EXPO speed?**

Four sticks at EXPO speed is a different, much harder problem class due to higher load per channel and more training variance. Drop one speed bin and accept it, or run two DIMMs in slots A2/B2 instead.

## Sources

- [AMD Socket AM5 Chipset](https://www.amd.com/en/products/processors/chipsets/am5.html)
- [GitHub - integralfx/MemTestHelper: C# WPF to automate HCI MemTest · GitHub](https://github.com/integralfx/MemTestHelper)
