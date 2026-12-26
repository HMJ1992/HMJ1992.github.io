---
title: "What a 0.6% Expense Ratio Costs Over 20 Years"
date: 2026-12-04 00:57:03
updated: 2026-12-04 00:57:03
tags:
  - cost
categories:
  - Investing
keywords: "expense, ratio, compounding, what a 0 6 expense ratio costs over 20 years"
description: "Fees compound against you exactly as returns compound for you. 0.6% annually on $100,000 turns $320,714 of gross growth into $283,943 over 20 years…"
cover: /img/covers/9ad66aa5.webp
abbrlink: 9ad66aa5
---
*

Fees compound against you exactly as returns compound for you. 0.6% annually on $100,000 turns $320,714 of gross growth into $283,943 over 20 years at 7% — a $36,771 gap that no amount of rebalancing recovers.

## The arithmetic

`net = gross − fee`, compounding annually:

| Fee | 10 yr | 20 yr | 30 yr |
|---|---|---|---|
| 0.03% | $196,715 | $386,968 | $761,225 |
| 0.20% | $193,453 | $374,209 | $723,456 |
| 0.60% | $179,085 | $320,714 | $574,349 |
| 1.00% | $167,355 | $280,032 | $469,924 |

At $100k, 7% gross. The 1.00% row versus 0.03% is a 39% smaller terminal balance.

## Why the percentage is deceptive

The fee is charged on a growing base, so its absolute cost rises every year. Year 20 of a 0.6% fee on the row above costs about $1,900; year 1 costs $600. Total fees over the period exceed $60,000.

## Fee drag ratio

`drag = (1 - ((1-f)/(1+g))^n) / (1 - ((1+g)/...))` — simpler: compare terminal values. Each 0.5% of fee is worth roughly 10–14% of terminal wealth at 20 years. A fund 0.5% cheaper needs no better return to beat its peer.

## Where the money hides

| Line | Typical |
|---|---|
| Expense ratio | published |
| Front/back load | 5.75% / 0.25% |
| 12b-1 | 0.25–1.00% |
| Transaction costs inside the fund | 0.05–0.40% unreported |
| Advisory fee | 0.50–1.50% |

Advisory plus fund fees at 1.5% combined erodes half of a 7% return.

## What to do

Compare funds on the total cost including every above line, prefer index over active where the tracking difference is under 0.15%, and check the brokerage's own cash-sweep yield — parking cash at 0.01% while [paying 6% margin](/posts/4ba2e20f/) is a common and expensive mismatch.

## The honest limit

Fees are not all that matter. A 0.9% fund that tracks its benchmark well beats a 0.05% fund with a 3% tracking error. But between two funds tracking the same index, the fee gap is the entire decision.

## Operating notes

Compare on the total cost line, never the [expense ratio alone](/posts/5a8eb1d8/). Loads, 12b-1 fees and [unreported internal transaction costs](/posts/38ee7644/) all compound the same way, and a fund with a low headline ratio and a 1% adviser fee is a 1%+ fund.

```python
def terminal(p, gross, fee, years, contrib=0):
    r, f = 1+gross, 1-fee
    v = p
    for _ in range(years):
        v = v * r * f + contrib * r * f
    return v
```

Run two funds against identical inputs and compare the difference in dollars, not the ratio difference.

## What the ratio hides

Tracking difference is the realised cost, and it is published in the fund's annual report — a 0.05% fund with 3% tracking error is worse than a 0.9% fund that tracks. Read the tracking difference before the expense ratio.

## Cash drag

Check the brokerage's cash sweep yield. Parking a portfolio's cash at 0.01% while [paying 6% margin](/posts/ab35df90/) is a spread of six points, larger than most of the funds being compared.

## Reviewing

Recompute total cost annually and after any fee change. A 0.15% increase on a $300k portfolio is $450 a year — worth a switch, and worth noticing before the statement arrives.

## FAQ

**How much does a 0.6% expense ratio cost over 20 years?**

On $100,000 growing at 7% gross, a 0.6% fee produces a terminal balance of $320,714 versus $386,968 at 0.03% — a $36,771 gap. Total fees over the period exceed $60,000. The fee is charged on a growing base, so its absolute cost rises every year.

**Why does a small expense ratio cost so much more than it looks?**

The fee is charged on a growing base, so its dollar cost rises every year. Year 1 of a 0.6% fee on $100,000 costs $600; year 20 costs about $1,900. Each 0.5% of fee is worth roughly 10–14% of terminal wealth at 20 years.

**What costs are hidden beyond the published expense ratio?**

Front and back loads of 5.75% and 0.25%, 12b-1 fees of 0.25–1.00%, unreported internal transaction costs of 0.05–0.40%, and advisory fees of 0.50–1.50%. Advisory plus fund fees at 1.5% combined erodes half of a 7% return. Compare funds on total cost, never the expense ratio alone.

**Is a higher-fee fund ever the better choice?**

Yes. A 0.9% fund that tracks its benchmark well beats a 0.05% fund with a 3% tracking error. Tracking difference is the realised cost and is published in the fund's annual report. Between two funds tracking the same index, though, the fee gap is the entire decision.

**How often should I recompute my total costs?**

Recompute total cost annually and after any fee change. A 0.15% increase on a $300k portfolio is $450 a year — worth a switch, and worth noticing before the statement arrives. Also check the brokerage's cash-sweep yield, since parking cash at 0.01% while paying 6% margin is a six-point spread.

## Sources

- [www.sec.gov](https://www.sec.gov/investor/alerts/ib_mutualfundfees.pdf)
- [What is an expense ratio? Costs of investing explained](https://investor.vanguard.com/investor-resources-education/education/expense-ratio)
