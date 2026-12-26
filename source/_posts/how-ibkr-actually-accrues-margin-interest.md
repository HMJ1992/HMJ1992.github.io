---
title: "How IBKR Actually Accrues Margin Interest"
date: 2026-12-04 00:43:03
updated: 2026-12-04 00:43:03
tags:
  - investing
categories:
  - Investing
keywords: "ibkr, margin, accrual, how ibkr actually accrues margin interest"
description: "Margin interest accrues daily on the settlement-date balance, at a tiered rate set off a benchmark, and compounds into the next day's balance. The…"
cover: /img/covers/4ba2e20f.webp
abbrlink: 4ba2e20f
---
*

Margin interest accrues daily on the settlement-date balance, at a tiered rate set off a benchmark, and compounds into the next day's balance. The published rate applies to the whole borrowed amount in that tier, not marginally — crossing a tier reprices every borrowed dollar.

## The mechanics

Interest is computed on each day's closing debit balance, divided by 360, and posted monthly. Rates are [benchmark + spread](/posts/f11b1962/), [tiered by loan size](/posts/ab35df90/). Crossing a tier boundary applies the new rate to the entire debit, which makes the effective marginal cost of the last dollar much higher than the headline rate.

Illustrative tiering:

| Borrowed | Rate | Interest/day on $50k |
|---|---|---|
| ≤ $10k | 6.8% | $9.44 |
| ≤ $50k | 6.3% | $8.75 |
| ≤ $250k | 5.8% | $8.06 |

Borrowing $10,001 drops the whole balance to 6.3% — cheaper in total than $10,000 at 6.8%.

## Why the marginal view misleads

Most retail margin maths uses "the rate on the next dollar". IBKR does not charge that. The cliff means a $1 increase in borrowing can lower total interest, and a $1 decrease can raise it. Check the boundary before optimising the last dollar.

## Compute it before trading

```python
def daily_interest(debit, tiers):
    rate = next(r for limit, r in tiers if debit <= limit)
    return debit * rate / 360
```

Divide by 360, not 365 — brokers use 360 and the difference is 1.4% of the interest.

## What compounds

Posted interest increases the debit, which raises tomorrow's accrual. At 6.3% the daily compounding drag adds roughly 0.2 percentage points of annual cost over a year of unchanged borrowing.

## The cheaper substitutes

- **Box spread** on SPX options: fixed rate for a fixed term, often below margin rate, but with a round-trip commission and assignment mechanics
- **[Portfolio margin](/posts/9d2c5e18/)** where eligible: risk-based rather than Reg-T, lower requirement on hedged positions
- **Futures** instead of stock: embedded leverage at an implied financing rate usually below retail margin

## The discipline

Set a debit alert at the tier boundary below your usual size. Track `interest accrued YTD` against realised gains — margin that outruns returns is leverage you did not need.

## Operating notes

Read the current tier table from the broker before computing anything — tiers are revised with the benchmark and a stale table misplaces every boundary. Then compute at a full-balance level, never per-dollar.

```python
rate = next(r for limit, r in tiers if debit <= limit)
print(f"{debit * rate / 360:.2f} per day")
```

Divide by 360. The four-point difference is the broker's convention and it is not negotiable.

## Tier edges

Because the rate applies to the whole balance, the day you cross a boundary downward is a saving and crossing upward is a cliff. At a boundary, size the borrowing to sit just below it if the trade allows — a $1 reduction above a cliff can cost hundreds over a month.

## Accrual versus posting

Interest accrues daily and posts monthly. A month-end position taken to avoid an accrual is a month too late: the accrual already happened. Track accrue-to-date weekly so the monthly posting is a confirmation, not a surprise.

## Cheaper substitutes

At any borrowing above a few tens of thousands, compare the margin rate against a box spread or futures financing before defaulting to margin. The spread is fixed and typically below the retail rate; the round-trip commission is the cost of certainty.

## Alerting

Alert on accrue-to-date exceeding your modelled figure by 10%, on any upward tier crossing, and on weeks where interest exceeds realised gain. The last is the one that says the leverage is not paying for itself.

## FAQ

**How is IBKR margin interest actually calculated each day?**

Interest is computed on each day's closing debit balance, divided by 360, and posted monthly. The rate is a benchmark plus a spread, tiered by loan size. Posted interest then increases the debit, which raises tomorrow's accrual.

**Does crossing a rate tier change the rate on my whole balance or just the new borrowing?**

It changes the rate on the entire debit balance, not marginally. The published rate applies to the whole borrowed amount in that tier, so crossing a boundary reprices every borrowed dollar. That means a $1 increase in borrowing can lower total interest, and a $1 decrease can raise it.

**Why does IBKR divide by 360 instead of 365?**

Dividing by 360 is the broker's convention, and the article states it is not negotiable. The difference between 360 and 365 works out to 1.4% of the interest. Compute daily interest as debit times rate divided by 360.

**How much does daily compounding add to the cost of margin interest?**

Posted interest increases the debit, which raises tomorrow's accrual. At 6.3%, the daily compounding drag adds roughly 0.2 percentage points of annual cost over a year of unchanged borrowing. That is on top of the stated rate itself.

**What alternatives to margin does the article suggest for cheaper financing?**

The article lists box spreads on SPX options, which give a fixed rate for a fixed term but carry a round-trip commission and assignment mechanics. Portfolio margin, where eligible, is risk-based rather than Reg-T and lowers requirements on hedged positions. Futures instead of stock embed leverage at an implied financing rate usually below retail margin.

## Sources

- [www.interactivebrokers.com](https://www.interactivebrokers.com/en/trading/margin-rates.php)
- [Margin Reference Benchmark Rates](https://www.interactivebrokers.com/en/trading/margin-benchmarks.php)
- [How is margin interest calculated and charged in ...](https://www.interactivebrokers.com/support/faq/content/margin-interest-calculated-charged-interactive-32647013)
