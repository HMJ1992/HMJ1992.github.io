---
title: "Crypto in a 401(k) Is a Fee Problem Before It Is a Volatility Problem"
date: 2026-12-09 09:58:17
updated: 2026-12-09 09:58:17
tags:
  - cost
categories:
  - Investing
keywords: "401k, fees, allocation, crypto in a 401 k is a fee problem before it is a volatility problem"
description: "A crypto sleeve in a retirement plan is decided by wrapper fees, recordkeeping charges and volatility drag, not by a price forecast"
cover: /img/covers/5a8eb1d8.webp
abbrlink: 5a8eb1d8
---
*

A crypto sleeve inside a 401(k) will be decided by three numbers that have nothing to do with price forecasts — the wrapper's expense ratio, the plan's per-participant recordkeeping fee, and the volatility drag on a [rebalanced allocation](/posts/9d2c5e18/). If those three do not leave room for a return, the allocation is a fee product with a chart attached.

The Block reported this week that the Department of Labor cleared a regulatory path for crypto in 401(k) plans, publishing a rule that outlines the steps plan managers should take when considering alternative assets, while acknowledging volatility concerns. The rule is a process document. It tells fiduciaries to document prudence, not that the asset is prudent. Anyone whose plan adds a sleeve will be paying for that process whether or not the sleeve earns anything.

## What the rule actually changes

Three things move. Plan menus can include crypto-linked vehicles without the procedural presumption against them that existed before. Fiduciaries get a checklist to follow. And recordkeepers get a new product line to price.

Two things do not move. The participant still cannot buy spot crypto in a 401(k) directly; access will be through a fund, trust or window. And the plan's obligation to monitor cost and suitability is unchanged, which means the committee that adds the sleeve also owns the decision to keep it.

| Wrapper | Typical expense ratio | Daily NAV | Who holds keys |
|---|---|---|---|
| Spot crypto ETF | 0.19–0.25% | yes | custodian |
| Crypto trust (older structures) | 1.5–2.5% | yes | sponsor |
| Managed crypto SMA in a window | 0.50–1.50% + trading | yes | manager |
| Brokerage window, self-directed | platform fee + spread | yes | participant |

The table is a range across structures, not a quote for any product. The point is the gap: the cheapest wrapper and the most expensive differ by more than a full percentage point a year, and on a 401(k) that gap compounds for decades.

## The fee stack compounds before the asset does

Run the arithmetic on a $100,000 balance growing at 7% gross for thirty years, with the fee subtracted annually.

| Annual fee | Ending balance | Cost vs 0.05% |
|---|---|---|
| 0.05% | $750,626 | — |
| 0.25% | $709,637 | $40,989 |
| 0.75% | $616,408 | $134,218 |
| 1.00% | $574,349 | $176,277 |

```python
def balance(principal, gross, fee, years):
    return principal * (1 + gross - fee) ** years

for fee in (0.0005, 0.0025, 0.0075, 0.01):
    print(f"{fee:.4%}", f"{balance(100_000, 0.07, fee, 30):,.0f}")
```

A [one percent fee](/posts/9ad66aa5/) does not cost one percent. It costs about 23% of the terminal balance over thirty years, because it is charged on a number that grows. A crypto sleeve with a 2% wrapper inside a plan that already charges 0.4% in recordkeeping has a 2.4% hurdle before the asset does anything, and the historical gross return of the asset class is the only thing that can clear it.

## Volatility drag is a real line item

A rebalanced allocation loses return to variance, and the loss is proportional to the square of volatility. For an asset with annualised volatility σ, the geometric return is roughly the arithmetic mean minus σ²/2.

| Annual volatility | Drag (σ²/2) | 5% sleeve contribution |
|---|---|---|
| 15% | 1.1% | 0.06% |
| 40% | 8.0% | 0.40% |
| 60% | 18.0% | 0.90% |
| 80% | 32.0% | 1.60% |

At 60% volatility, the drag on the sleeve itself is 18 percentage points of arithmetic return, and the drag on the total portfolio from a 5% allocation is about 0.9% a year. That is on top of fees. A 5% sleeve at 60% volatility contributes roughly as much portfolio risk as a 20% equity sleeve, and it does so in a way that shows up as underperformance rather than as a visible decision.

## Daily valuation meets a 24/7 market

401(k) plans value daily and trade at a 4pm cutoff. Crypto trades continuously, including on weekends when the plan is closed. The wrapper solves the plumbing — the fund prices at a fixed time and the participant transacts at that price — but the mismatch moves into the wrapper, where it appears as tracking difference.

```python
# weekend gap between the fund's 4pm Friday price and Monday's open
gap = (monday_nav / friday_nav) - 1
print(f"weekend tracking gap: {gap:+.2%}")
```

If you are rebalancing into or out of the sleeve on a Monday, you transact at a price that already includes two days of movement you could not act on. That is not a scandal; it is the cost of fitting a continuous market into a daily-valued account. It matters most for [rebalancing bands](/posts/d62a45fa/), which by design trigger after large moves — exactly the moves that happen over a weekend.

## Stress the sleeve against the rest of the menu

Diversification is a claim about joint behaviour in a drawdown, so test it there. A 5% sleeve that falls 70% while equities fall 35% adds nothing; it simply loses more.

```python
def scenario(weights, returns):
    return sum(w * r for w, r in zip(weights, returns))

base = {"equity": 0.60, "bonds": 0.35, "crypto": 0.05}
for name, r in {"2022-style": {"equity": -0.18, "bonds": -0.13, "crypto": -0.65},
                "liquidity crunch": {"equity": -0.35, "bonds": 0.02, "crypto": -0.70},
                "risk-on": {"equity": 0.22, "bonds": 0.03, "crypto": 0.80}}.items():
    print(name, f"{scenario(list(base.values()), list(r.values())):+.2%}")
```

The third scenario is the one that sells the product: a strong year for crypto lifts the whole plan by four points on a 5% sleeve. The first two show what that option costs, and the second is the one that matters, because liquidity crunches are when participants rebalance and when the weekend gap is widest.

## The fiduciary checklist that actually protects the committee

Document why the sleeve exists, in writing, with a benchmark and a review date. "Diversification" is not a reason when the asset correlates with nothing else in the menu and has no cash flow; "participant demand with a capped allocation" is a reason.

Cap the allocation at a level the plan can defend if the asset falls 70%. A 5% cap loses 3.5% of the portfolio in that scenario, which is survivable and explainable. A 20% cap loses 14%, which invites litigation.

Compare the total cost against the cheapest alternative in the menu, including the recordkeeping increment. If the plan charges $40 per participant per year more to administer the sleeve, that is a fee paid by every participant, including the 90% who never use it.

Set a review trigger before you launch: if the sleeve's tracking difference exceeds a stated threshold for two consecutive quarters, or if assets stay below a stated floor after a year, the sleeve comes out. Deciding the exit criteria in advance is the difference between a monitored product and an accumulating one.

Start with the fee stack, not the price chart. Ask the recordkeeper for the all-in cost per participant, ask the wrapper for its tracking difference over the last year, and put both numbers next to the menu's cheapest index fund. If the sleeve cannot clear that comparison on a five-year horizon you are willing to underwrite, do not add it.

## FAQ

**What fees does a crypto sleeve add to a 401(k)?**

A crypto sleeve adds the wrapper's expense ratio plus any per-participant recordkeeping fee the plan charges to administer it. Wrapper expense ratios range from 0.19–0.25% for a spot crypto ETF to 1.5–2.5% for older crypto trust structures. A 2% wrapper inside a plan already charging 0.4% in recordkeeping creates a 2.4% hurdle before the asset does anything.

**How much does a 1% fee cost over 30 years?**

On a $100,000 balance growing at 7% gross for thirty years, a 1.00% annual fee ends at $574,349 versus $750,626 at 0.05% — a cost of $176,277. That is about 23% of the terminal balance, because the fee is charged on a number that grows. The cheapest and most expensive wrappers differ by more than a full percentage point a year, and that gap compounds for decades.

**What is volatility drag and how much does it cost a 5% crypto allocation?**

Volatility drag is the return lost to variance in a rebalanced allocation, roughly the arithmetic mean minus σ²/2. At 60% annual volatility, the drag on the sleeve itself is 18 percentage points of arithmetic return. For a 5% allocation, the drag on the total portfolio is about 0.9% a year, on top of fees.

**Why does daily valuation matter for crypto in a 401(k)?**

401(k) plans value daily and trade at a 4pm cutoff, while crypto trades continuously, including weekends when the plan is closed. The wrapper prices at a fixed time, but the mismatch appears as tracking difference. Rebalancing on a Monday means transacting at a price that already includes two days of movement you could not act on.

**How should a plan cap a crypto allocation?**

Cap the allocation at a level the plan can defend if the asset falls 70%. A 5% cap loses 3.5% of the portfolio in that scenario, which is survivable and explainable; a 20% cap loses 14%, which invites litigation. Set a review trigger before launch, such as a tracking difference threshold for two consecutive quarters or an asset floor after a year.

## Sources

- [Access Denied](https://www.dol.gov/agencies/ebsa)
- [Federal Register :: Agencies - Employee Benefits Security Administration](https://www.federalregister.gov/agencies/employee-benefits-security-administration)
