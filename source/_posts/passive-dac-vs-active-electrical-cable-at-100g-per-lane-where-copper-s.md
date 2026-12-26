---
title: "Passive DAC vs Active Electrical Cable at 100G per Lane: Where Copper Stops"
date: 2026-12-10 10:04:59
updated: 2026-12-10 10:04:59
tags:
  - hardware
categories:
  - Hardware
keywords: "networking, copper, cables, passive dac vs active electrical cable at 100g per lane where copper s"
description: "Passive copper runs out of signal around 100G per lane, and an active electrical cable buys reach back with a DSP at each end of the run"
cover: /img/covers/1af5b19e.webp
abbrlink: 1af5b19e
---
*

Passive copper still works well past three metres at 56 gigabits per lane and runs out of signal around 100 gigabits per lane in-rack; an active electrical cable buys reach back by putting a DSP at each end, and Marvell's new 2 W linear equalizer extends that further — but only where the port can drive it.

ServeTheHome reported on December 9 that Marvell is now selling its own branded active electrical cables rather than only the DSPs that go inside other vendors' cables. The company already sold the PAM4 DSP silicon and reference designs, with partners building the assemblies. The new line is the same silicon plus Marvell's own hardware and firmware design, manufactured by those partners. It also ships a version with a linear equalizer rated at 2 W, which Marvell calls Active Link Extension, aimed at pushing copper further than the DSP alone manages.

The interesting part is not the cable. It is that a chip company decided the bring-up problem was worth owning.

## Where each copper option actually stops

Signal integrity in a passive cable degrades with length, with lane rate, and with connector quality. The thresholds below are industry-typical figures, not measurements of any specific Marvell part — treat them as the shape of the curve, then verify against the vendor's own reach specification for the exact SKU.

| Lane rate | Passive DAC practical reach | What people use beyond it |
|---|---|---|
| 25 Gb/s per lane | 5 m and often further, in-rack and adjacent rack | Passive DAC, no contest |
| 56 Gb/s per lane | Comfortably past 3 m, common at 3 m in production | Passive DAC up to ~3 m, AEC beyond |
| 100 Gb/s per lane | Marginal in-rack, signal loss dominates | AEC, or DR optics for anything longer |
| 200 Gb/s per lane | Not viable passive | AEC with retimed DSP, or optics |

The 56 Gb/s row is why passive direct-attach cables survived as long as they did. A 400G QSFP56-DD port is eight lanes at 56, and three-metre passive cables at that rate are commodity parts with [commodity pricing](/posts/be4663ac/). The moment you go to 100 Gb/s per lane — 800G ports, 400G in fewer lanes — the channel loss per unit length roughly doubles and passive copper stops being a design option for anything but the shortest hops.

That is the gap active electrical cables fill. A DSP at each end equalizes the received signal, so the same copper pair carries usable data over a longer run. You are not changing the medium. You are changing what is allowed to arrive at the receiver.

## The power arithmetic nobody puts on the datasheet

Every active cable is a powered device, and [power in a dense rack](/posts/9924248d/) is not free. Run the numbers before you assume AEC is the cheap option.

```python
# Derived. Assumptions are explicit so you can swap in datasheet values.
links = 32                    # AEC links in one rack
aec_watts = 2.0               # Marvell linear equalizer figure, per cable end pair
passive_watts = 0.0
optic_watts = 3.5             # typical 400G DR4 module, per end

for name, per_link in (("passive DAC", passive_watts),
                       ("AEC", aec_watts),
                       ("optics", optic_watts * 2)):
    rack_watts = links * per_link
    print(f"{name:12s} {rack_watts:6.1f} W per {links} links  "
          f"{rack_watts/1000:.2f} kW  ${rack_watts*0.17*8760/1000:8.0f}/yr at $0.17/kWh")
# passive DAC     0.0 W per 32 links  0.00 kW  $     0/yr
# AEC            64.0 W per 32 links  0.06 kW  $    95/yr
# optics        224.0 W per 32 links  0.22 kW  $   334/yr
```

The absolute numbers are small, which is the point. The decision between an active electrical cable and an optical module is not a power decision at 32 links. It is a power decision at 3,000 links, and at that scale the AEC's 2 W per end versus an optic's 3.5 W per end is a real delta on the facility budget.

The number that actually bites at homelab scale is thermal, not electrical. A 2 W cable end sits inside a switch port cage with [no airflow of its own](/posts/4f7c2dfb/), and a rack full of them raises the port-side ambient temperature. That is why Marvell runs oven tests — the company says it stress-tests the assemblies across temperatures because the firmware has to hold timing margins when the cable is hot, not just at room temperature.

## Why a chip vendor selling cables is a bring-up story

Marvell's stated rationale is interoperability. When you build a link, you are coordinating between the DSP vendor, the cable assembler, the switch vendor, and the NIC vendor, and any of those four can be the reason a link does not train. Owning both the silicon and the assembly means one throat to choke.

The company says it validates its cables against combinations of merchant switches and NICs in its own lab, runs overnight stress tests with iperf3 and RDMA over Converged Ethernet, and pre-tunes each cable for the customer's production environment. Pre-tuning is the part that matters operationally. AEC firmware carries equalizer settings, and a cable tuned for one host-switch pair is not automatically correct for another. If the vendor tunes it before shipping, you skip a bring-up loop that otherwise costs you a maintenance window.

| Bring-up step | Passive DAC | AEC, untuned | AEC, pre-tuned |
|---|---|---|---|
| Signal training | None, no active elements | Firmware negotiates per host | Settings already matched |
| Failure mode | Link down, obvious | Link trains at reduced rate, quiet | Link trains at rated rate |
| Debug tooling needed | Cable swap | Vendor firmware console | Vendor support ticket |
| Time to production | Minutes | Hours to days | Minutes |

The middle column is the one that costs teams weeks, because a link that trains at a lower rate than specified does not throw an error. It just performs worse than the port is rated for, and you find out when a benchmark disappoints.

## What to check before you specify one

Confirm the reach at your actual lane rate, not at the rate the marketing page quotes, because a reach figure at 56 Gb/s tells you nothing about 100 Gb/s.

| Check | Where to get the number | What goes wrong if you skip it |
|---|---|---|
| Reach at your lane rate | Vendor datasheet, per SKU | Link trains below rated speed, silently |
| Power per end | Datasheet plus switch port budget | Port cannot supply it, link never trains |
| Firmware version shipped | Vendor pre-tune record | Retuning needed after a switch update |
| Cable diameter at your bend radius | Mechanical drawing | Airflow blocked or cable kinked in-rack |
| Interop with your exact switch and NIC | Vendor lab result or your own test | Days of bring-up debugging |

Confirm the power per end against your switch's per-port power budget, since a port that cannot supply the module budget will not train an active cable. Confirm that the firmware version the vendor pre-tunes is the one that ships, and ask what happens when you update switch firmware — retuning may be required.

Then ask the question that decides most deployments: is the run actually longer than passive copper allows. A three-metre in-rack link at 56 Gb/s does not need a DSP, and buying one adds a failure domain, a firmware dependency, and a support relationship to solve a problem you did not have. The AEC earns its place when the run is longer than the channel allows, or when the cable diameter has to shrink to keep airflow — which is the constraint Marvell is really selling against, because a thinner cable at the same reach is a rack-design decision, not a cable decision.

## FAQ

**At what lane rate does passive copper stop working?**

Passive DAC runs out of signal around 100 Gb/s per lane, where it becomes marginal in-rack and signal loss dominates. At 56 Gb/s per lane it works comfortably past three metres and is common at three metres in production. At 25 Gb/s per lane it reaches 5 m and often further.

**How much power does an active electrical cable draw compared with an optical module?**

Marvell's linear equalizer version is rated at 2 W per cable end pair. A typical 400G DR4 optical module draws about 3.5 W per end. At 32 links the difference is small, but at 3,000 links the gap becomes a real delta on the facility budget.

**Why does an active cable need pre-tuning, and what happens without it?**

AEC firmware carries equalizer settings, and a cable tuned for one host-switch pair is not automatically correct for another. An untuned link may train at a reduced rate without throwing an error, so it silently performs below the port's rating. Pre-tuning matches the settings before shipping and skips a bring-up loop.

**What should I check before specifying an active electrical cable?**

Confirm reach at your actual lane rate, since a figure quoted at 56 Gb/s tells you nothing about 100 Gb/s. Check power per end against the switch's per-port power budget, the firmware version shipped, cable diameter at your bend radius, and interop with your exact switch and NIC.

**When is a passive DAC still the right choice over an AEC?**

A three-metre in-rack link at 56 Gb/s does not need a DSP. Buying one adds a failure domain, a firmware dependency, and a support relationship to solve a problem you did not have. The AEC earns its place when the run exceeds what the channel allows or the cable must be thinner for airflow.

## Sources

- [www.marvell.com](https://www.marvell.com/products/electro-optics.html)
- [www.servethehome.com](https://www.servethehome.com/)
