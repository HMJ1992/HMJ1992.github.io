---
title: "Currency Hedging Cost for a Non-USD Investor"
date: 2026-12-04 01:04:03
updated: 2026-12-04 01:04:03
tags:
  - cost
categories:
  - Investing
keywords: "currency, hedge, cost, currency hedging cost for a non usd investor"
description: "Hedging a USD position back to your home currency typically costs 2–4% a year in an environment where your home rate is below the dollar rate,…"
cover: /img/covers/8e57885b.webp
abbrlink: 8e57885b
---
*

Hedging a USD position back to your home currency typically costs 2–4% a year in an environment where your home rate is below the dollar rate, because the forward points embed the rate differential. Hedged share classes disclose this as a small-looking ongoing charge that compounds like any other fee.

## What the cost is

Covered interest parity: the forward rate differs from spot by approximately the interest-rate gap. Borrowing your currency to hold dollars costs that gap. If your currency yields 1% and the dollar yields 5%, hedging costs about 4% a year.

| Home rate | USD rate | Hedge cost/yr |
|---|---|---|
| 0.5% | 5.0% | ~4.5% |
| 3.0% | 5.0% | ~2.0% |
| 5.5% | 5.0% | ~−0.5% (yield pickup) |

When your home rate exceeds the dollar's, hedging pays you. It is a rate-differential trade, not a fixed service fee.

## Where it appears

Hedged ETF share classes show it in the ongoing charge (typically 0.2–0.5% for the roll) plus the [forward points](/posts/5d34ba5e/) booked inside the NAV. Combined, a 4%+ drag is normal in a wide-gap environment — and it is invisible in the headline expense ratio.

## When hedging is right

- Your spending is in the home currency and the horizon is short
- The position is leveraged, so unhedged FX adds to the drawdown
- The rate gap is small or in your favour

## When to stay unhedged

Long horizons (20+ years), where FX tends to mean-revert and the hedge cost compounds unproductively. Equity exposure already has volatility to absorb; adding a 4% guaranteed drag to avoid a maybe-10% currency swing is often the wrong trade.

## Measure before choosing

Compute two terminal values: hedged at a 2% lower return, unhedged with the historical FX volatility. If the hedged figure loses by more than the worst realistic FX drawdown, stay unhedged.

## The trap

Judging a hedged fund by its trailing return in a period when your currency weakened. Both the currency move and the hedge cost are in that number and the attribution is not obvious from the fact sheet. Compare hedged and unhedged share classes of the same fund, same period — the gap is the cost, cleanly.

## Operating notes

Get the current forward points for your pair before deciding, not the policy rate gap. Forward points are the market's actual price for the hedge and they move with expectations, not just with today's rates.

```python
cost_bps = (spot - forward) / spot * 10_000   # annualised by tenor
```

Positive means the hedge costs you; negative means it pays.

## Where it hides

Hedged share classes bury the roll in a 0.2–0.5% ongoing charge and the forward points inside the NAV. Neither appears in the [headline expense ratio](/posts/9ad66aa5/). Compare the hedged and unhedged share classes of the same fund over the same period — the gap is the true cost, cleanly measured.

## When the gap flips

In a period where your home rate exceeds the dollar's, hedging yields a small pickup and the decision reverses. Because that is regime-dependent, a hedged position is a bet on the rate gap persisting, not a neutral default.

## Record keeping

Store spot, forward, tenor and computed cost per decision. Three months later the only way to know whether hedging helped is that record — the fund's return blends currency move and hedge cost together and attributing it after the fact is guesswork.

## FAQ

**How much does currency hedging cost per year?**

Hedging a USD position back to a home currency typically costs 2–4% a year when the home rate is below the dollar rate, because forward points embed the rate differential. If your currency yields 1% and the dollar yields 5%, hedging costs about 4% a year. When your home rate exceeds the dollar's, hedging pays you instead.

**Why is the hedge cost invisible in a hedged ETF's expense ratio?**

Hedged share classes bury the roll in a 0.2–0.5% ongoing charge and the forward points inside the NAV. Neither appears in the headline expense ratio, so a 4%+ drag is normal in a wide-gap environment yet invisible in the headline figure. Comparing hedged and unhedged share classes of the same fund over the same period reveals the true cost.

**When should I stay unhedged instead of hedging?**

Long horizons of 20+ years favor staying unhedged, where FX tends to mean-revert and the hedge cost compounds unproductively. Equity exposure already has volatility to absorb, and adding a 4% guaranteed drag to avoid a maybe-10% currency swing is often the wrong trade. Hedging suits short horizons with home-currency spending, leveraged positions, or a small rate gap.

**Should I use the policy rate gap to estimate hedging cost?**

No — get the current forward points for your pair before deciding, not the policy rate gap. Forward points are the market's actual price for the hedge and they move with expectations, not just with today's rates. The cost is a rate-differential trade, not a fixed service fee.

**Why did my hedged fund underperform when my currency weakened?**

Judging a hedged fund by its trailing return in a period when your currency weakened is a trap: both the currency move and the hedge cost are in that number, and the attribution is not obvious from the fact sheet. Compare hedged and unhedged share classes of the same fund over the same period — the gap is the cost, cleanly measured.

## Sources

- [www.bis.org](https://www.bis.org/publ/qtrpdf/r_qt0703e.htm)
- [What is the difference between Cost of Currency Hedging ...](https://quant.stackexchange.com/questions/49129/what-is-the-difference-between-cost-of-currency-hedging-and-the-price-of-a-curre)
