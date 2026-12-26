---
title: "Bogleheads in Practice: Building a Two-Fund Portfolio That Needs No Attention"
date: 2026-12-03 11:00:00
updated: 2026-12-03 11:00:00
tags:
  - investing
  - portfolio
categories:
  - Investing
  - Index Funds
keywords: "bogleheads two fund portfolio, index fund investing, etf expense ratio, rebalancing bands, asset allocation, total market index"
description: "The mechanics of a simple index portfolio — allocation, fund choice by country, rebalancing with bands, and the specific ways people break it."
cover: /img/covers/9d2c5e18.webp
abbrlink: 9d2c5e18
---



> **Not investment advice.** This describes how a well-documented strategy works and
> what the operational pitfalls are. It does not tell you what to buy. See the
> [editorial policy](/disclaimer/).

A two-fund portfolio — one global equity index fund, one bond fund —
beats most active management over long horizons, mainly because it costs almost nothing
and requires [no decisions](/posts/f50c35eb/). The hard part is not picking the funds. It is not touching
them. [Every study of retail underperformance](/posts/77900e9b/) lands on the same cause: investors buy after
gains and sell after losses, and the round trips cost more than the fees ever did.

This post is about the mechanics: how to pick the two funds in your jurisdiction, how
to rebalance without triggering taxes, and where the strategy breaks.

## Why two funds, not ten

The Boglehead argument is arithmetic, not opinion. A fund's return to its investors is
the market return minus costs. Costs include [the expense ratio](/posts/9ad66aa5/), trading spreads, and
taxes on turnover. An index fund minimising all three captures close to the market
return; an active fund must beat the market by more than its extra costs to do as well.

The [empirical version](/posts/0bbdb278/): SPIVA reports have shown for years that the majority of actively
managed large-cap funds underperform their benchmark over 15-year windows, and the
survivors are not identifiable in advance.

Two funds cover the two things that actually differ between portfolios: how much equity
risk you take, and how much of that equity is outside your home country.

## Picking the funds by where you live

The US case is unusually easy because of low-cost total-market funds. Outside the US,
the choice is driven by tax treaties and what is actually purchasable.

| Region | Typical equity choice | Notes |
|---|---|---|
| United States | Total US market + total international | Expense ratios under 0.10% are available |
| Eurozone | Accumulating UCITS global index ETF | Accumulating avoids dividend withholding drag |
| United Kingdom | Global index fund in an ISA | ISA shelter removes the tax drag entirely |
| Canada | Asset-allocation ETF (single fund) | The one-fund variants are genuinely good here |
| Australia | Global + Australian index, Vanguard/A200 style | Franking credits make local equity tax-efficient |

Two rules that apply everywhere:

**Accumulating vs distributing.** In most of Europe, an accumulating fund reinvests
dividends inside [the fund](/posts/1af5b19e/), which defers the tax event. In the UK, accumulating funds
inside an ISA are fine but outside it you owe tax on the notional distribution. The
wrapper decides this, not the fund.

**Domicile matters more than the index.** An S&P 500 ETF domiciled in Ireland and one
domiciled in the US hold the same stocks but produce different [withholding tax outcomes](/posts/38ee7644/)
for a non-US investor. The difference is roughly 15% of the dividend yield per year,
compounding. Before buying, check the [fund's domicile](/posts/26d784d7/), not just its ticker.

## Allocation: the only real decision

The [equity/bond split](/posts/f11b1962/) sets the size of the worst drawdown you will experience. That is
its main job — not maximising return.

| Equity % | Worst 1-year drawdown (historical) | Recovery time |
|---|---|---|
| 100% | −50% to −55% | 4–7 years |
| 80% | −40% to −45% | 3–5 years |
| 60% | −30% to −35% | 2–4 years |
| 40% | −20% to −25% | 1–3 years |

The honest test is not "what return do I want" but "what would I do at −45%". If the
answer is "sell", the allocation is too aggressive, and no amount of backtesting fixes
that. Pick the allocation you can hold through a bad year, then stop thinking about it.

A common rule of thumb — bond percentage roughly equal to your age — is crude but not
unreasonable, and its main virtue is that it produces a decision so you can move on.

## Rebalancing: bands, not calendars

Two approaches:

- **Calendar**: rebalance every January. Simple, predictable, occasionally trades more
  than necessary.
- **Bands**: rebalance when an allocation drifts more than 5 percentage points (absolute)
  from target. Trades less, and the trades are larger when they happen.

[Bands are better in taxable accounts](/posts/d62a45fa/) because they generate fewer taxable events. In a
tax-sheltered account, either is fine and [calendar is easier to automate](/posts/6c590ab1/).

The mechanics in a [taxable account](/posts/fc0e0a54/) matter:

1. **Rebalance with new contributions first.** If equities are underweight, direct the
   next contributions there. No sale, no tax.
2. **Rebalance inside the tax-sheltered account** if you hold the same funds there.
3. **Sell the [lots with the highest cost basis](/posts/c6e21e48/)** when a sale is unavoidable.
4. **[Never rebalance into a wash sale](/posts/82ccb9f7/)** — check the 30-day window on both sides.

## The automation that makes it work

The strategy only works if contributions are automatic and the decision to invest is not
repeated monthly. A concrete setup:

```text
Monthly, day 1:   fixed transfer from checking to brokerage
Monthly, day 2:   automatic purchase into the underweight fund
Quarterly:        check drift; if any allocation is >5pp off, rebalance
Annually:         check expense ratios, check fund domicile, update records
```

The reason to automate the purchase rather than the rebalance is behavioural: the
purchase is the part people skip during a downturn, which is exactly when it matters.

## Records you will need later

Keep a running record of every purchase lot: date, amount, price, and the fund. Not
because you will optimise around it, but because [capital gains tax](/posts/afea3f03/) on a 20-year-old
position requires the cost basis, and brokers' records do not survive that long.

A plain CSV is enough, backed up like anything else:

```csv
date,fund,units,price,amount,fees,account
2026-12-01,VWCE,12.4,118.20,1465.68,1.50,broker-a
```

## Where the strategy actually breaks

Four failure modes, in order of how often they occur:

**1. Selling during a drawdown.** The largest single source of underperformance. A
portfolio held for 30 years at market return beats a better portfolio abandoned at the
bottom.

**2. Chasing a hot sector.** Adding a 10% "innovation" sleeve after it has run up
converts a two-fund portfolio into a performance chase. If you want a satellite
allocation, cap it and accept it may underperform.

**3. Home-country bias.** Holding 60% of equity in a single country's market is a
concentration bet that most investors make without deciding to. For most non-US
investors, the home market is a few percent of global market cap.

**4. Currency confusion.** A global fund held by a euro investor has currency exposure
inside it. That is not a reason to hedge — over long horizons hedging costs money and
removes a diversification benefit — but it is a reason to understand that a 20% drop in
your fund may be a 10% drop in the underlying assets plus a 10% currency move.

## Costs, in one table

| Cost | Typical | Effect over 30 years on a €100k portfolio |
|---|---|---|
| Expense ratio 0.05% vs 1.00% | 0.95pp/year | ~€180k difference at 6% nominal |
| Trading / spreads | 0.05–0.20% per trade | Small if you trade rarely |
| Withholding tax drag | 0–15% of dividends | Compounding, and easy to avoid by domicile |
| Advisory fee 1% | 1pp/year | Same order as the expense ratio difference |

The advisory fee line is the one people skip. A 1% annual fee on top of fund costs is
the single most expensive line item in a typical retail portfolio, and it is the easiest
to remove.

## FAQ

**Is one global fund better than two?**

For many people outside the US, yes — a single global equity fund plus a bond fund is
simpler and avoids the temptation to tinker with the regional split. The two-fund version
is better when you need to control home-country weighting for tax reasons.

**Should I hold bonds at all if I am 25?**

The argument for a small bond allocation at 25 is behavioural, not mathematical: it gives
you something to rebalance from during a crash, which makes the crash feel like an
opportunity rather than a loss. If you are certain you will not sell, 100% equity is
defensible. Most people are not certain.

**What about gold, REITs, or crypto as a hedge?**

Each adds a decision and a rebalancing burden. If you add one, cap it at a level where
its failure does not change your outcome — and write down the rule for exiting before
you buy, because the exit rule is what people abandon.

**How often should I check my portfolio?**

Quarterly is enough to catch drift. Checking daily increases the chance of a
behavioural mistake without improving the outcome; the portfolio's value on a Tuesday
afternoon has no bearing on a 20-year plan.

**Do I need an advisor?**

For a two-fund portfolio, an advisor's main value is behavioural — stopping you from
selling. That is real value. It is also available for free from a written plan you
actually follow. If your situation involves a business sale, inheritance, or cross-border
tax, professional advice is worth paying for.

**What if my country taxes capital gains heavily?**

Then favour accumulating funds, rebalance with new contributions rather than sales, and
hold bonds in the tax-sheltered account where possible. The strategy survives high taxes;
it just needs to trade less.

## Sources

- [www.bogleheads.org](https://www.bogleheads.org/wiki/Two-fund_portfolio)
- [Two Fund Portfolio](https://www.bogleheads.org/blog/tag/two-fund-portfolio/)
