---
title: "Why Your 100 W USB-C Charger Delivers 45 W"
date: 2026-12-04 03:03:03
updated: 2026-12-04 03:03:03
tags:
  - hardware
categories:
  - Hardware
keywords: "usbc, negotiation, why your 100 w usb c charger delivers 45 w"
description: "A charger only supplies what the sink and the cable jointly negotiate, and the negotiation is capped by the lowest-rated element. A 100 W charger…"
cover: /img/covers/af2bdd88.webp
abbrlink: af2bdd88
---
*

A charger only supplies what the sink and the cable jointly negotiate, and the negotiation is capped by the lowest-rated element. A 100 W charger with a 60 W cable and a 45 W laptop charges at 45 W. Nothing is broken; the chain is.

## The handshake

USB-PD negotiates voltage and current over the CC line. The sink advertises its needs, the source offers from its PDO list, and the cable's e-marker caps the current the source will permit. 100 W requires 20 V at 5 A, which requires an e-marked 5 A cable.

| Element | Limit |
|---|---|
| 100 W charger | 20 V / 5 A available |
| Cable without e-marker | 3 A → 60 W ceiling |
| Laptop sink | 20 V / 2.25 A → 45 W |

The negotiated result is the minimum across all three.

## Diagnosing your own chain

- Charger: read the PDO list from the label — 5 A capability shows as 20 V ⎓ 5 A
- Cable: check for an e-marker; a 5 A cable is thicker and marked "100 W" or "5 A"
- Sink: the laptop's rated input, from its original supply

```bash
# Linux: negotiated contract
cat /sys/class/power_supply/ucsi-source-psy-*/voltage_now
cat /sys/class/power_supply/ucsi-source-psy-*/current_max
```

## Common false ceilings

- [Docking station in the chain](/posts/7be1c566/): many pass through only 60–85 W
- Extension cable: unmarked extensions cap at 3 A
- Hub: same, often 15 W to the host while feeding peripherals

## Safety notes

Cheap cables without an e-marker that claim 5 A can overheat at 5 A. Below 3 A nothing bad happens; a mis-rated 5 A cable is the one that melts. Prefer cables with a visible wattage marking and an e-marker chip.

## What 100 W needs

Native 5 A cable, direct connection, a sink that accepts 20 V. Anything in the middle caps the chain. Buy the cable to the charger's rating, not to what the laptop currently asks for — the laptop may accept more in future firmware.

## Operating notes

The contract is the minimum of charger, cable and sink. Find which one is lowest before buying anything.

```text
charger PDO → 20 V 5 A only with an e-marked 5 A cable
cable without e-marker → 3 A → 60 W hard ceiling
sink rating → whatever the laptop accepts
```

## Common false ceilings

Docks pass through 60–85 W at best; extension cables cap at 3 A; hubs deliver 15 W to the host while feeding peripherals. Any of the three in the chain sets the whole chain.

## Reading the contract

`/sys/class/power_supply/ucsi-source-psy-*/voltage_now` and `current_max` on Linux report the negotiated contract directly.

## Cable safety

Unmarked cables claiming 5 A overheat at 5 A. Below 3 A nothing fails; the mis-rated 5 A cable is the one that melts.

## FAQ

**Why does my 100 W charger only deliver 45 W to my laptop?**

USB-PD negotiation is capped by the lowest-rated element in the chain: charger, cable, and sink. A 100 W charger with a 60 W cable and a 45 W laptop charges at 45 W. Nothing is broken; the chain is.

**How do I know if my USB-C cable supports 100 W?**

A 100 W cable must have an e-marker chip, which caps the current the source will permit at 5 A. A 5 A cable is thicker and marked "100 W" or "5 A." Cables without an e-marker cap at 3 A, a 60 W ceiling.

**What causes a false ceiling in my charging chain?**

A docking station in the chain often passes through only 60–85 W. An unmarked extension cable caps at 3 A, and a hub often delivers 15 W to the host while feeding peripherals. Any of these sets the whole chain.

**How can I check the negotiated charging contract on Linux?**

Read `/sys/class/power_supply/ucsi-source-psy-*/voltage_now` and `current_max`, which report the negotiated contract directly. Compare the result against the charger's PDO list, the cable's rating, and the laptop's rated input to find the lowest element.

**Are cheap USB-C cables that claim 5 A safe?**

Unmarked cables claiming 5 A can overheat at 5 A. Below 3 A nothing bad happens; a mis-rated 5 A cable is the one that melts. Prefer cables with a visible wattage marking and an e-marker chip.

## Sources

- [www.usb.org](https://www.usb.org/documents)
- [www.usb.org](https://www.usb.org/usb-charger-pd)
