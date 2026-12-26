---
title: "Four Dollars in Ten: Calculating How Much of Your S&P 500 Is One Trade"
date: 2026-12-04 10:23:57
updated: 2026-12-04 10:23:57
tags:
  - investing
categories:
  - Investing
keywords: "index funds, concentration, risk, four dollars in ten calculating how much of your s p 500 is one trade"
description: "One estimate puts AI exposure at 40 percent of the S&P 500; the look-through sum from a holdings file takes an afternoon"
cover: /img/covers/fed94786.webp
abbrlink: fed94786
---
*

If roughly four dollars of every ten in the S&P 500 now depend on the AI buildout, then your index fund is not diversified, it is a leveraged bet with a bond sleeve attached. Compute your own look-through number before you decide the position is acceptable.

MarketWatch reported on December 4 that Jensen Huang is under pressure over his stewardship of the AI ecosystem, and that by one estimate about $4 out of every $10 in the S&P 500 is riding directly on [the AI buildout](/posts/2f81b025/). That single sentence is the most useful thing in the piece, and it is also the one a reader is least equipped to check.

You can check it. Not to the decimal, because the estimate depends on which companies you count as AI, but to the point where you know whether your number is 25% or 45%. The difference between those two decides whether a 30% drawdown in the theme costs you 7% or 14% of your portfolio, and that is a decision you can make in an afternoon.

## What "riding on AI" means in an index

An index fund holds weights, not narratives. The S&P 500 is cap-weighted, so the largest companies are the index, and any theme concentrated in the largest companies is concentrated in the index by construction. The question is where you draw the boundary.

There are at least three defensible boundaries, and they produce very different answers:

| Boundary | What is included | Illustrative share of a cap-weighted index |
|---|---|---|
| Chip and hardware only | GPU, networking, HBM, servers | 12–15% |
| Plus hyperscaler capex | the four or five companies spending the money | 25–30% |
| Plus second order | power, cooling, electrical equipment, data-center REITs | 35–45% |

The published estimate of four in ten sits at the third boundary, and that is the right one for a risk question. A company that sells switchgear to data centers is an AI trade whether or not its SIC code says semiconductors.

The numbers in that table are ranges I am asserting as a framework, not measured index weights. Do not use them as facts. Use them to decide which boundary you care about, then compute the real number from your fund's published holdings, which update daily and are free.

## The look-through calculation

Every large issuer publishes a holdings file: a CSV with ticker, name and weight. Download it, then sum the weights of the names you consider AI-exposed. That is the whole method.

```python
import pandas as pd

# illustrative tickers only; substitute the names you actually count
AI = {"NVDA","AVGO","AMD","MU","TSM","VRT","SMCI","ANET","DELL","ORCL",
      "MSFT","GOOGL","AMZN","META","CEG","ETN","PWR","GEV"}

h = pd.read_csv("holdings.csv")          # columns: ticker, weight
h["ticker"] = h["ticker"].str.upper().str.strip()
h["weight"] = h["weight"].astype(str).str.rstrip("%").astype(float) / 100

basket = h[h["ticker"].isin(AI)]
print(f"AI weight: {basket['weight'].sum():.2%}")
print(basket.nlargest(8, "weight")[["ticker", "weight"]])
print(f"names counted: {len(basket)} of {len(h)}")
```

Two things to check in the output. The number of names matters as much as the weight: forty names at 1% each behave differently from four names at 10% each, because the second is a bet on four managements and the first is a bet on a sector. And the top eight will usually be more than half the basket, which means your diversification inside the theme is mostly fictional.

Then do the shock arithmetic on the number you got:

| AI weight | 20% theme drawdown | 35% theme drawdown | 50% theme drawdown |
|---|---|---|---|
| 25% | −5.0% | −8.8% | −12.5% |
| 35% | −7.0% | −12.3% | −17.5% |
| 45% | −9.0% | −15.8% | −22.5% |

Those are simple products, not forecasts. They assume everything outside the basket is flat, which is generous: in a real de-rating the non-AI names usually fall too, just less.

## Why the second order is the part people miss

The chip names are obvious and already priced for perfection. The second-order names are where the estimate gets interesting, because their revenue is tied to a capex cycle that is decided by four or five buyers.

A cooling company selling to hyperscalers has one customer type. An electrical equipment maker with a data-center order book has a backlog that looks like revenue for two years and then stops if orders stop. A regulated utility building generation for a single large customer has a multi-decade asset whose return depends on that customer's load forecast being right.

There is a rates channel here too, and it is the one that turns a sector bet into a macro bet. A buildout of this size is financed with debt, by the hyperscalers and by the utilities and landlords building behind them. Higher long rates [raise the discount rate](/posts/f11b1962/) on every one of those projects and raise the cost of the debt that funds them. So the same portfolio that is long AI capex is also long the assumption that financing stays cheap, which is a second bet most holders never wrote down.

None of that makes them bad businesses. It makes them levered to the same variable, which is the thing a [diversification check](/posts/9d2c5e18/) is supposed to catch. A portfolio that holds the index plus a semiconductor ETF plus a data-center REIT plus a power utility is not four positions. It is one position, four times.

## Where the estimate can be wrong

Three honest objections, each of which changes the number.

The boundary is arbitrary. Counting a utility as an AI trade because it signed one data-center contract overstates the theme; its other customers are still households. Counting it as a utility understates the risk. Reasonable people land 10 percentage points apart on the same holdings file.

Revenue exposure is not earnings exposure. A company that gets 15% of revenue from AI capex may get 40% of its incremental growth from it, and the market prices growth. On the way down, the same leverage works in reverse, which is why these names fall faster than the revenue line suggests.

Cap weighting does the concentrating for you. Even if you decide the AI weight is 30% and you are comfortable with it, the index will keep raising it as long as those stocks outperform. Your position size is a function of price, which means it grows exactly when you should be trimming.

## The rule to write down

Pick a number now, while you are calm, and write it with a date. Something like: if the look-through AI weight in my equity allocation exceeds 40%, I reduce the theme to 30% at the next rebalance, regardless of how good the story sounds.

Then automate the check. Download the holdings file monthly, run the sum, and log it next to the date. It is five minutes of work and it produces a time series, which is the only thing that will tell you whether the concentration is drifting up or has stabilized.

If the number comes back at 45% and your honest reaction is that you are fine with it, that is a valid answer. Write it down too, with the drawdown you are accepting in the same sentence. The failure mode this exercise prevents is not owning the AI trade. It is owning it by accident, at a size you never chose, and discovering the size during the drawdown rather than before it.

## FAQ

**How much of the S&P 500 is tied to the AI buildout?**

By one estimate cited in the article, about four dollars out of every ten in the S&P 500 is riding directly on the AI buildout. That published estimate reflects the widest boundary, which counts chip and hardware names, hyperscaler capex, and second-order exposure like power, cooling, electrical equipment, and data-center REITs.

**How do I calculate the AI weight in my index fund?**

Download your fund's published holdings file, which lists ticker, name and weight, then sum the weights of the names you consider AI-exposed. That is the whole method. Also check how many names make up that sum, since forty names at 1% each behave differently from four names at 10% each.

**What does a 35% theme drawdown cost me if my AI weight is 35%?**

Using the article's simple product arithmetic, a 35% AI weight times a 35% theme drawdown is a loss of about 12.3% of the portfolio. At 25% AI weight the same drawdown costs about 8.8%, and at 45% it costs about 15.8%. These assume everything outside the AI basket stays flat, which the article calls generous.

**Why do second-order AI names like cooling and electrical equipment carry extra risk?**

Their revenue is tied to a capex cycle decided by four or five buyers. A cooling company selling to hyperscalers has one customer type, and a data-center backlog looks like revenue for two years and then stops if orders stop. These names are levered to the same variable, which is what a diversification check is meant to catch.

**Does the AI share of my index stay fixed once I measure it?**

No. Because the S&P 500 is cap-weighted, the index keeps raising the AI weight as long as those stocks outperform. Your position size becomes a function of price, so it grows exactly when you should be trimming. That is why the article recommends logging the look-through number monthly to see whether concentration is drifting up.

## Sources

- [www.spglobal.com](https://www.spglobal.com/spdji/en/indices/equity/sp-500/)
- [Retail investors' exposure to AI stocks](https://www.jpmorganchase.com/content/dam/jpmorganchase/institute/documents/retail-investors-exposure-to-ai-stocks-performance.pdf)
