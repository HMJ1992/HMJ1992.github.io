---
title: "A 19% Drop in Retail SSD Shipments: Where the NAND Went"
date: 2026-12-10 09:57:59
updated: 2026-12-10 09:57:59
tags:
  - hardware
categories:
  - Hardware
keywords: "ssd, nand, pricing, a 19 drop in retail ssd shipments where the nand went"
description: "Retail SSD shipments fell 19% while NAND stayed expensive, which only fits if the bits moved to enterprise and set your shelf price"
cover: /img/covers/0ba5afbd.webp
abbrlink: 0ba5afbd
---
*

TrendForce says retail SSD shipments fell 19% in 2025 while NAND stays expensive, and those two facts only fit together if the bits moved to enterprise — which means the retail price you pay is now set by hyperscaler contracts, not by how many gamers are building PCs.

Tom's [Hardware reported](/posts/f443d01e/) the TrendForce retrospective on December 9. The 19% figure is year on year, worldwide, retail channel only. The same report notes that seven of the top ten retail SSD brands are now Chinese, as smaller firms get pushed out of a market where the input cost has stopped cooperating. TrendForce's stated reasons are not subtle: NAND pricing stayed high, memory became such a large share of a PC's bill that demand fell, and fewer PCs sold means fewer drives sold. The context is a consumer PC market that already took a 20% year-on-year shipment drop in the third quarter of 2026.

Two numbers moving in opposite directions is the whole story. Unit shipments down 19%. NAND pricing up enough to hold revenue. That combination is what a supply-constrained market looks like from the retail end.

## What the shipment number does and does not tell you

| What the 19% covers | What it excludes |
|---|---|
| Retail channel SSD units, worldwide, 2025 vs 2024 | Enterprise and hyperscaler SSD shipments |
| Branded consumer drives sold through retail | OEM drives bundled into prebuilt PCs |
| Unit count, not revenue or bytes | NAND wafer output |

That right-hand column is where the explanation lives. A fab does not care whether a wafer becomes a client drive or an [enterprise drive](/posts/a5e25fde/). It cares about dollars per wafer, and enterprise drives have carried a better margin for several quarters. When a fab reallocates capacity toward a customer who signs a [twelve-month contract](/posts/79ed6440/), the retail channel does not get a smaller allocation because demand fell. It gets a smaller allocation because it lost the bidding.

Which reframes the causality. The 19% is not primarily a demand number. It is the visible end of an allocation decision, and the demand weakness TrendForce cites is partly a consequence of the price that allocation produced.

## Reading the price you are quoted

The practical consequence is that consumer SSD pricing now tracks a market you do not participate in. Watch the enterprise [contract price](/posts/f65fdc25/), not the retail listing, because the retail listing is downstream of it with a lag of roughly a quarter.

| Signal | Where it shows up | Lag to retail shelf |
|---|---|---|
| Enterprise SSD contract price | TrendForce quarterly contract reports | One to two quarters |
| NAND wafer spot price | Spot market trackers | Weeks, on spot-bought drives |
| Retail brand promotions | Retailer listings, clearance SKUs | Immediate, but only on old stock |
| Fab capacity announcements | Supplier earnings calls | Two to four quarters to supply |

None of those are forecasts. They are the inputs that decide whether the drive you want is in stock at the price you saw last month. If you are planning a build for next spring, the [enterprise contract trend](/posts/be4663ac/) is the only leading indicator you can check for free, and it is published quarterly by the same firm that produced the 19% figure.

## The build decision, priced per usable terabyte

The number that should drive a purchase is not dollars per drive. It is [dollars per usable terabyte](/posts/da6166dd/) after redundancy, because the capacity you actually get to store data on depends on your layout.

```python
# Derived cost comparison. Prices are placeholders you replace with live quotes.
candidates = [
    # name,            capacity_tb, price_usd, redundancy_factor
    ("2 TB consumer",   2.0, 210, 1.0),   # single drive, no redundancy
    ("4 TB consumer",   4.0, 380, 1.0),
    ("2 TB x2 mirror",  2.0, 210, 2.0),   # two drives, usable = one
    ("4 TB x2 mirror",  4.0, 380, 2.0),
    ("8 TB RAIDZ2 x4",  8.0, 900, 2.0),   # 4 drives, usable = 2 drives
]
for name, cap, price, factor in candidates:
    drives = int(factor) if factor >= 2 else 1
    total = price * drives
    usable = cap if drives == 1 else cap * (drives // 2)
    print(f"{name:16s} ${total:5d} for {usable:4.1f} TB usable -> ${total/usable:6.2f}/TB")
```

Run it with real prices and one thing usually jumps out. The redundancy tax is larger than the generation-to-generation price difference you were agonizing over. A mirror layout doubles your cost per usable terabyte, which means the difference between buying this quarter and next quarter is often smaller than the difference between one layout and another.

That matters more than usual in a rising-price market, because the instinct when prices climb is to buy now and buy small. Buying small in a mirror is the most expensive per usable terabyte you can get.

## Why seven of the top ten brands being Chinese is a pricing story

Consolidation in the retail brand list is not a geopolitical footnote. It is a statement about who can absorb a NAND cost increase without raising shelf prices.

Small brands buy NAND on the spot market and have no long-term agreement to fall back on. When spot prices spike, their bill of materials moves within weeks and they either raise prices or exit. Large brands with contracted supply can hold a shelf price through a quarter and take the smaller competitor's shelf space. That is exactly the pattern TrendForce describes: seven of the top ten are now Chinese, and smaller firms are being pushed out.

For a buyer, the practical read is that brand diversity in the retail channel is shrinking, which means fewer independent sources of a given [controller and firmware combination](/posts/3f5b5b53/).

| Buyer type | How they source NAND | Behaviour when spot prices spike |
|---|---|---|
| Hyperscaler | Multi-quarter contracts | Absorbs, reallocates capacity toward itself |
| Tier-one retail brand | Contract plus spot top-up | Holds shelf price one quarter, then raises |
| Small retail brand | Spot only | Raises immediately or exits the SKU |
| You, buying one drive | Whatever is listed | Price taker, no signal until the shelf moves |

If you standardize a fleet on one model, check whether that model's brand has contracted NAND supply or is spot-buying, because a spot buyer's SKU can disappear mid-build with no replacement of the same firmware.

## What would actually reverse it

Only one thing reverses a price cycle: capacity that is not yet online coming online. Fab construction and tool move-in take quarters, so any announcement today lands on shelves next year at the earliest. Tom's Hardware notes a reprieve may be coming, and that is consistent with the cycle, but the timing of a reprieve is the single hardest thing in this market to call.

So do not plan around it. Plan around what you can observe.

| Signal to watch | Frequency | What a change means for your next build |
|---|---|---|
| Enterprise SSD contract price | Quarterly | Falling contract price leads retail by one to two quarters |
| NAND wafer spot price | Weekly | Fastest signal, only affects spot-bought SKUs |
| Fab capacity announcements | Earnings calls | Two to four quarters before it reaches a shelf |
| Retail clearance SKUs | Continuous | Old stock clearing, not a price regime change |

Check the enterprise [contract price](/posts/074cc73b/) each quarter, because that is the number that decides your retail price next quarter. Price your build per usable terabyte rather than per drive, because the layout decision dominates the timing decision. And if you are buying for a homelab rather than a workstation, buy the redundancy you actually need before you buy the capacity you want — a 19% shipment drop is a price event, and price events punish the layout that spends the most drives on parity.

## FAQ

**What does the 19% drop in retail SSD shipments actually measure?**

It measures retail channel SSD units worldwide in 2025 versus 2024, year on year. It excludes enterprise and hyperscaler SSD shipments, OEM drives bundled into prebuilt PCs, and NAND wafer output. It is a unit count, not revenue or bytes.

**If retail SSD shipments fell 19%, why is NAND still expensive?**

Because the bits moved to enterprise. A fab cares about dollars per wafer, and enterprise drives have carried a better margin for several quarters. When capacity is reallocated toward a customer with a twelve-month contract, the retail channel gets a smaller allocation because it lost the bidding, not because demand fell.

**Which price should I watch to predict retail SSD prices?**

Watch the enterprise SSD contract price, published quarterly by TrendForce. It leads retail by one to two quarters, and the retail listing is downstream of it. NAND wafer spot price is the fastest signal, but it only affects spot-bought SKUs.

**Why are seven of the top ten retail SSD brands now Chinese?**

Because large brands with contracted NAND supply can hold a shelf price through a quarter while spot buyers cannot. Small brands buy on the spot market, so when spot prices spike they either raise prices immediately or exit the SKU. That lets contracted brands take their shelf space.

**Should I buy a smaller SSD now or wait for prices to fall?**

Price your build per usable terabyte rather than per drive, because the layout decision dominates the timing decision. A mirror layout doubles your cost per usable terabyte, which is often larger than the difference between buying this quarter and next. Buying small in a mirror is the most expensive per usable terabyte you can get.

## Sources

- [TrendForce SSD Shipments Data: Retail Fell 19%](https://www.remio.ai/post/trendforce-ssd-shipments-data-retail-fell-19)
- [Global retail SSD shipments fell 19% in 2025 amid sky-high NAND prices — seven o](https://www.tomshardware.com/pc-components/ssds/global-retail-ssd-shipments-fell-19-percent-in-2025-amid-sky-high-nand-prices-seven-of-the-top-10-brands-are-now-chinese-as-smaller-firms-get-pushed-out)
- [Global retail SSD shipments fell 19% worldwide in 2025 | NeoTeo](https://www.neoteo.com/en/global-retail-ssd-shipments-fell-19-in-2025-trendforce-reports)
