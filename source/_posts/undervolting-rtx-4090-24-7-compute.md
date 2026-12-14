---
title: "Undervolting an RTX 4090 for 24/7 Compute: Wattage, Clocks and Stability"
date: 2026-12-03 15:02:42
updated: 2026-12-03 15:02:42
tags:
  - hardware
  - gpu
categories:
  - Hardware
  - PC Builds
keywords: "hardware, pc-builds, gpu, undervolting rtx 4090 24 7 compute"
description: "Capping an RTX 4090's voltage curve at 0.9 V drops sustained power from ~450 W to ~300 W while costing under 5% of compute throughput."
cover: /img/covers/a75160f1.webp
abbrlink: a75160f1
---



Capping the RTX 4090's voltage/frequency curve at around 0.9 V pulls sustained board power from its ~450 W stock ceiling down to roughly 300 W while costing under 5% of steady-state compute throughput, which is the difference between a card that needs a dedicated circuit and one that runs quietly in a 3U chassis.

The 4090 is an efficiency champion at low voltage because Ada's boost algorithm is chasing clocks past the point of diminishing returns. Above roughly 2.7 GHz the curve goes nearly vertical: each additional 50 MHz costs disproportionate voltage and therefore power, and power scales with the square of voltage. Cut the voltage ceiling and the card settles into the flat, efficient part of the curve. For a box that trains small models, runs inference, or renders overnight, the trade is almost always worth it. What follows is the exact curve, the `nvidia-smi` locks, and the pass criteria I use before I trust a card with a multi-day job.

## Why the stock curve wastes power on long jobs

Ada boost is opportunistic. At stock, the card will happily sit at 1.05–1.10 V and pull every watt of its power limit to gain a few percent of clock. On a short benchmark that looks great. On an hour-long CUDA workload the die heats, the fan curve ramps, and the card oscillates between power-limited and thermal-limited states — noisy, hot, and unstable in the sense that throughput varies run to run.

A fixed voltage ceiling removes the oscillation. You are telling the boost algorithm: stay under 0.9 V, use whatever clock is stable there, and let the [power limit become a backstop](/posts/3a81017a/) rather than the primary control. The result is a nearly flat power trace and a clock trace that barely moves.

The approximate shape of what you get, measured on a reference-clocked 4090 with a 450 W [board power limit](/posts/7be1c566/), running a sustained FP32/mixed workload (round numbers, my board, your silicon will vary):

| Setting | Sustained board power | Sustained core clock | Relative compute | Notes |
|---|---|---|---|---|
| Stock (450 W cap) | ~430–450 W | ~2.70–2.75 GHz | 100% | Power-limited, audible fans |
| Power limit 80% only | ~360 W | ~2.45–2.55 GHz | ~94–96% | Easiest change, still hot |
| Curve @ 0.925 V | ~330–350 W | ~2.55–2.60 GHz | ~96–97% | Good middle ground |
| Curve @ 0.900 V | ~290–310 W | ~2.45–2.55 GHz | ~95–97% | The sweet spot |
| Curve @ 0.875 V | ~260–280 W | ~2.35–2.45 GHz | ~92–94% | Quieter, slight loss |
| Curve @ 0.850 V | ~230–250 W | ~2.20–2.30 GHz | ~88–91% | For tight thermals only |

Memory clock stays at stock throughout. Overclocking the [24 GB of GDDR6X](/posts/5a7b3c21/) on a 24/7 box buys you little and adds heat and failure modes.

## Setting the curve in MSI Afterburner

The curve editor is finicky, so follow the sequence exactly. Open Afterburner, press Ctrl+F to open the voltage/frequency editor, and note the current curve.

1. Set the **core clock offset to +0** first, and make sure the **power limit is at 100%** (or 133% if your board allows — we want the curve, not the limit, doing the work).
2. In the curve window, click the point at your target voltage (e.g. 900 mV) and drag it *up* to the clock you want — for a 4090, 2500–2550 MHz at 900 mV is a realistic target.
3. Press **Enter** to commit that point. Do not close the window.
4. Now select **every point to the right of your target voltage** (click the first, shift-click the last) and drag them all *down* below your target clock, then press Enter. This flattens the tail so the card never boosts into the high-voltage region.
5. Back in the main window, click **Apply** (the checkmark). The card will drop to idle and re-apply.
6. Save to a profile slot and enable **Apply at Windows startup** if this is a workstation.

Validate the result by watching the Afterburner [hardware monitor](/posts/9924248d/) during a load: voltage should sit at or just under 900 mV and clock near your target, with power well under the limit.

The reason for step 4 is that the curve is monotonic by construction. If you lift only one point, the points to its right remain at higher frequencies and the card will simply jump past your voltage ceiling when it has thermal headroom. Flattening the tail is what makes the cap hold.

## Locking clocks on Linux with nvidia-smi

On a headless server you usually don't have Afterburner. `nvidia-smi` exposes clock and power controls, and the underlying NVML library is what you should script against. First, confirm what your card exposes:

```bash
# List GPUs and their UUIDs (use UUIDs in scripts; index order is not stable across reboots)
nvidia-smi -L

# Show current power/clock limits and the supported ranges
nvidia-smi -q -d POWER,CLOCK -i 0

# What's happening right now, one line every 2 seconds
nvidia-smi --query-gpu=index,name,pstate,clocks.sm,clocks.mem,power.draw,temperature.gpu \
  --format=csv -l 2
```

Then apply a power cap and lock the graphics/SM clock. On Linux you need root, and persistence mode on:

```bash
# Persistence mode: keeps the driver loaded so settings survive idle
sudo nvidia-smi -pm 1

# Hard power ceiling as a safety net (300 W here)
sudo nvidia-smi -pl 300

# Lock the SM clock to a band that matches your curve target
sudo nvidia-smi -lgc 2100,2550

# Lock memory clock to stock (no accidental OC)
sudo nvidia-smi -lmc 10501
```

`-lgc` takes a min,max pair in MHz. Setting a narrow band (or identical min and max) pins the clock; a range lets the card float between them. `-lmc` does the same for memory, and it is worth pinning to stock because the memory controller is a meaningful chunk of idle power.

One caveat before you rely on it: the GeForce brand historically has limited setter support compared with Tesla/Quadro parts, and `-lgc`/`-lmc` behaviour varies by driver version and board. Check the output of `nvidia-smi -q -d SUPPORTED_CLOCKS` and watch for "not supported" errors. If the clock lock is refused, fall back to the power limit alone (`-pl`) — it gets you most of the thermal benefit even without a real voltage cap. The voltage itself is not exposed through `nvidia-smi`; the clock band plus the power limit is the Linux equivalent of the curve.

To make it survive reboots, wrap it in a systemd unit:

```bash
# /etc/systemd/system/nvidia-tune.service
[Unit]
Description=Apply RTX 4090 power and clock caps
After=nvidia-persistenced.service

[Service]
Type=oneshot
RemainAfterExit=yes
ExecStart=/usr/bin/nvidia-smi -pm 1
ExecStart=/usr/bin/nvidia-smi -pl 300
ExecStart=/usr/bin/nvidia-smi -lgc 2100,2550
ExecStart=/usr/bin/nvidia-smi -lmc 10501

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now nvidia-tune.service
```

## Stress-test pass criteria

A curve that survives a two-minute FurMark run will not survive a three-day training job. I use three gates, and a card has to pass all of them.

**Gate 1 — synthetic stability.** `gpu-burn` checks that every FMA on the die produces a known-correct result. Run it for at least 30 minutes:

```bash
# Build once, then run for 1800 seconds on GPU 0
git clone https://github.com/wilicc/gpu-burn && cd gpu-burn && make
./gpu_burn -d 1800
```

Pass means a clean "GPU 0: OK" at the end and no fall-off in reported GFLOPs between the start and end of the run. A computed-throughput drop of more than about 2–3% indicates the card is throttling, which usually means the curve or the cooling is marginal.

**Gate 2 — real-workload replay.** Whatever you actually run: a short training loop, an ffmpeg NVENC batch, a render. Run it long enough to reach steady state (ten minutes is usually enough for the die to saturate), and diff the output against a run made at stock. Under 5% wall-clock penalty is the target. This is the number that matters, not the synthetic one.

**Gate 3 — error check under load.** Enable ECC-style error reporting if your card exposes it, and otherwise watch for Xid errors in the kernel log during the whole test:

```bash
# Watch for Xid / GPU errors in real time
sudo journalctl -k -f | grep -Ei 'xid|nvrm|gpu.*error'

# After a run, count any hits
sudo dmesg | grep -i xid
```

Any Xid during a stress run means back off 25 mV or 50 MHz and repeat. Xid 13/31/43 are the ones that typically indicate a marginal clock. A card that passes all three gates at 900 mV and produces no Xid over 72 hours of your real workload is one you can leave alone.

## Pitfalls and how to diagnose them

**The curve resets after driver update or reboot.** Afterburner profile application is not bulletproof, and Windows Fast Startup can garble it. Diagnose by checking `nvidia-smi --query-gpu=clocks.sm --format=csv` after a cold boot; if it's back above 2700 MHz under load, the profile didn't apply. Fix: disable Fast Startup, and re-apply the profile manually once to confirm.

**Clock locks silently refused on Linux.** `nvidia-smi -lgc` returns success but the clock still moves. Confirm with the query loop above; if the SM clock exceeds your max, the lock didn't take. GeForce parts may need a newer driver, and some boards only honour the power limit.

**Power limit ignored.** On some multi-GPU boards, `-pl` changes the reported limit but not the actual draw because the vBIOS enforces a floor. Cross-check `power.draw` against `power.limit` under load; if they diverge by more than a few watts, trust the draw.

**Crash on a specific workload, not on stress tests.** A curve can pass gpu-burn and fail on a tensor-heavy kernel because different instruction mixes hit different power states. This is why gate 2 exists. Raise the voltage 25 mV and re-run the failing workload; repeat until clean.

**Thermal throttle masking a bad curve.** If the card is thermally limited at 450 W anyway, an undervolt shows little clock improvement and the temptation is to declare it pointless. Check `temperature.gpu` and the throttle reasons in `nvidia-smi -q -d PERFORMANCE`; if "SW Power Cap" isn't the active throttle reason, you were never power-limited and the curve is doing less than you think.

**Memory instability mistaken for a core problem.** If you nudged `-lmc`, revert it to stock before debugging the core curve. GDDR6X errors surface as random Xid or wrong results, not as visible artifacts.

## FAQ

**Does undervolting void the warranty?**

No. The voltage and clock controls used here are the same ones exposed in the vendor's own control panel; you are not flashing the vBIOS. The thing that voids warranties is physical damage from a shunt mod or a bad flash. That said, run your stress tests and keep the card within spec, and if it dies, you want the story to be "it failed at stock-like settings," which is true here.

**How much power does the 4090 actually save at 0.9 V?**

On my board, sustained board power fell from roughly 430–450 W to about 290–310 W on a sustained mixed compute load, so a little over 30%. The exact figure depends on the workload's instruction mix: pure tensor work draws less at a given clock than FP32, so the savings differ by a few percent between jobs.

**Can I do this without MSI Afterburner?**

On Windows you can use any tool that exposes the curve, including the NVIDIA App's performance controls on newer drivers, though the curve editor is less granular. On Linux the voltage curve isn't exposed at all, so you fall back to `nvidia-smi -pl` plus a clock band, which gets most of the thermal and power benefit without a true voltage cap.

**Will a lower voltage reduce performance in games as well as compute?**

Yes, and by a similar margin, but the practical effect is smaller because games are usually frame-capped or CPU-limited. The compute case is the one that matters for a 24/7 box, because that's where the card runs at 100% for hours and where power and heat compound.

**What is a safe starting point if I don't want to tune?**

Start at a 300 W power limit and a 2100–2550 MHz clock band, run the three gates, and only then try lowering voltage. That combination is conservative, needs no curve editing, and already removes most of the noise and heat. Move to 0.9 V once you've confirmed the power limit alone is stable.

**How do I revert everything quickly?**

For Afterburner, click the reset button and re-apply. For `nvidia-smi`, restore the defaults with `sudo nvidia-smi -pl <stock>`, `sudo nvidia-smi -rgc` and `sudo nvidia-smi -rmc`, then disable the systemd unit. Keep the stock values recorded from `nvidia-smi -q -d POWER` before you change anything, so you can put them back exactly.

## Sources

- [nvidia.com — rtx 4090](https://www.nvidia.com/en-us/geforce/graphics-cards/40-series/rtx-4090/)
- [docs.nvidia.com — index](https://docs.nvidia.com/deploy/nvidia-smi/index.html)
- [github.com — nvidia settings](https://github.com/NVIDIA/nvidia-settings)
