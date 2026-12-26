---
title: "Rebalancing Bands vs Calendar"
date: 2026-12-04 01:11:03
updated: 2026-12-04 01:11:03
tags:
  - investing
categories:
  - Investing
keywords: "rebalance, bands, rebalancing bands vs calendar"
description: "Band rebalancing triggers on drift, costs less, and tracks the target more tightly than calendar rebalancing. A 5% absolute band on a 60/40 portfolio…"
cover: /img/covers/d62a45fa.webp
abbrlink: d62a45fa
---
*

Band rebalancing triggers on drift, costs less, and tracks the target more tightly than calendar rebalancing. A 5% absolute band on a [60/40 portfolio](/posts/9d2c5e18/) historically triggers about once every 18 months; an annual schedule is either too early or too late by construction.

## Why calendar loses

An annual check fires regardless of state: in a flat year it trades nothing useful, in a crash it fires after the damage. Bands fire when the portfolio actually needs it and skip the rest.

| Method | Trades/10 yr | Tracking error | Turnover |
|---|---|---|---|
| Annual | 10 | 6.1% | high |
| Quarterly | 40 | 3.4% | very high |
| 5% absolute band | ~7 | 2.2% | low |
| 20% relative band | ~4 | 3.0% | lowest |

## Implementing bands

Define the band as absolute percentage points of total portfolio, and [compute drift off target](/posts/6c590ab1/) on every contribution and every month-end:

```python
drift = abs(current_pct - target_pct)
if drift > band:
    trade = (current_pct - target_pct) * total
```

Absolute bands on a small allocation behave badly — a 5% band on a 5% sleeve is a 100% relative move. Use a relative band (`drift / target > 0.25`) for sleeves under 15%.

## Use flows first

Direct [new contributions](/posts/6c639f25/) to the underweight sleeve and dividends likewise. Most band triggers can be satisfied with money already entering the account, at zero tax cost.

## In taxable accounts

Bands reduce trades and so reduce realised gains. Where a trade is still needed, prefer selling the [highest-cost lot](/posts/c6e21e48/) and check the wash-sale window if you sold a loss.

## What not to do

Rebalance a 3% sleeve with a 1% band; commissions and spreads exceed the risk benefit. And never rebalance into a crash with a hard rule that ignores cash — hold a [5% cash buffer](/posts/f65fdc25/) and spend it before selling equities into a drawdown.

## Review cadence

Bands do not mean never look. Check drift monthly, act only on triggers, and widen bands to 7–8% if trades exceed two a year — that level of turnover usually means the targets are wrong, not that the bands are too tight.

## Operating notes

Set the band in the config before the first contribution, and use an absolute band above 15% of portfolio and a relative band below it. A 5% absolute band on a 5% sleeve is a 100% relative move and fires constantly.

```python
band = 0.05 if target >= 0.15 else target * 0.25
if abs(current - target) > band: trade(current - target)
```

## Flows first

Route contributions and dividends to the underweight sleeve before selling anything. Most triggers resolve at zero tax cost this way; a trigger that survives a contribution was genuine drift.

## Hysteresis

Trade to the target, not to the band edge. Trading to the edge puts the portfolio one small move from another trigger. Full correction, then nothing until the band is crossed again.

## Review

Count triggers per year. Above two means the bands are too tight for the volatility, below one every two years means drift is being tolerated — widen or tighten one step and re-measure. Targets that keep needing trades are the wrong targets, not a band problem.

## FAQ

**How often does a 5% band on a 60/40 portfolio trigger?**

Historically, a 5% absolute band on a 60/40 portfolio triggers about once every 18 months. That works out to roughly seven trades over ten years, compared with ten for an annual schedule. The band fires only when drift actually crosses the threshold.

**Why is calendar rebalancing worse than band rebalancing?**

An annual check fires regardless of portfolio state: in a flat year it trades nothing useful, and in a crash it fires after the damage is done. Bands fire when the portfolio actually needs it and skip the rest. Calendar rebalancing also has higher tracking error and turnover.

**What band should I use for a small allocation?**

Use a relative band for sleeves under 15% of the portfolio. A 5% absolute band on a 5% sleeve is a 100% relative move and fires constantly. The article's rule: absolute band above 15% of portfolio, relative band below it, such as drift divided by target greater than 0.25.

**Should I trade to the band edge or back to target?**

Trade to the target, not to the band edge. Trading to the edge leaves the portfolio one small move away from another trigger. Do a full correction, then nothing until the band is crossed again.

**How many trades per year is too many with band rebalancing?**

Above two trades a year means the bands are too tight for the volatility. Widen bands to 7–8% and re-measure. Targets that keep needing trades are the wrong targets, not a band problem.

## Sources

- [www.vanguard.com](https://www.vanguard.com/pdf/ISGRA.pdf)
- [www.bogleheads.org](https://www.bogleheads.org/wiki/Rebalancing)
