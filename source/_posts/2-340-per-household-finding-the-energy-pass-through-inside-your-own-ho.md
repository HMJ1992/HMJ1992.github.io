---
title: "$2,340 per Household: Finding the Energy Pass-Through Inside Your Own Holdings"
date: 2026-12-13 10:33:08
updated: 2026-12-13 10:33:08
tags:
  - portfolio
categories:
  - Investing
keywords: "portfolio, energy, inflation, 2 340 per household finding the energy pass through inside your own ho"
description: "The Iran war bill is a cost, not a holding. Whether your portfolio pays it or absorbs it depends on the energy weight in your funds, not the headline"
cover: /img/covers/6de3613a.webp
abbrlink: "6de3613a"
---
*

$2,340 per household is a cost, not a holding. Whether your portfolio pays that bill or absorbs it depends on the energy weight inside your funds, and that number is in the holdings file, not in the headline.

MarketWatch reported on 13 December that the Iran war is costing American families about $2,340 each, with the inflation showing up at the pump, in the grocery aisle and nearly everywhere else. The same piece notes that Federal Reserve rate hikes could make it worse. Two mechanisms in one story, and they hit a portfolio in completely different places.

Most coverage of a number like this stops at the household budget. The portfolio question is separate and answerable: which of your holdings has energy revenue passing through it, and how much of the $2,340 comes back to you as an owner rather than leaving as a cost.

## Where energy enters a household budget

The $2,340 is an aggregate, and the useful thing to do with an aggregate is decompose it.

| Channel | How energy enters | Who captures it |
|---|---|---|
| Fuel at the pump | Direct, price per litre or gallon | Refiners, retailers, producers, tax authorities |
| Groceries | Freight, packaging, fertiliser, cold chain | Distributors and producers, partially |
| Home energy | Electricity and gas tariffs | Utilities and generators |
| Air travel | Jet fuel, often hedged quarters ahead | Airlines, with a lag |
| Everything shipped | Diesel surcharge baked into unit cost | Whoever holds inventory pricing power |

The last row is the one people underestimate. Freight is a small share of most goods and a large share of cheap heavy goods, so an energy shock shows up as a broad, small, persistent increase in input costs rather than as a visible line item. That is also why it lingers after the spot price falls: contracts reset on schedules, not on headlines.

The honest caveat is that the $2,340 figure is an estimate of an aggregate burden, not a measured invoice per household. Treat it as a scale, not a precise bill. The decomposition above is what you can actually act on.

## Measuring the energy weight in your own funds

Index funds are not energy-neutral and they are not energy-heavy either. The weight moves with price, which means it rises exactly when you would rather it did not, and the only way to know your exposure is to read the holdings file.

```python
import json, urllib.request

def holdings(ticker):
    # most issuers publish a daily holdings CSV; substitute your fund's URL
    url = f"https://example-funds.com/api/{ticker}/holdings.csv"
    return urllib.request.urlopen(url, timeout=20).read().decode()

# energy sector tag, however your issuer labels it
ENERGY = {"Energy", "Oil, Gas & Consumable Fuels", "Energy Equipment & Services"}

def energy_weight(ticker, rows, weight_col="Weight", sector_col="Sector"):
    total = sum(float(r[weight_col]) for r in rows if r.get(sector_col) in ENERGY)
    return total / 100.0

for t in ("VTI", "VXUS", "SCHD"):
    rows = list(csv.DictReader(holdings(t).splitlines()))
    print(f"{t}: energy weight {energy_weight(t, rows):.2%}")
```

Run it against the funds you actually own, weight the result by position size, and you have a single number: the fraction of your equity exposure that benefits from the energy pass-through. For a [broad US index](/posts/9d2c5e18/) that number has historically sat in the low single digits, and it moves. Pull the current file rather than trusting a figure quoted in an article, including this one.

Two complications worth knowing before you act on the output. Sector labels are inconsistent across issuers, so an integrated oil major and an oil services company may land in different buckets. And a fund that holds no energy stocks still has energy exposure through freight and input costs in everything else it owns, which is a cost channel rather than a revenue channel.

There is a third complication that decides whether the number means anything. Index weights drift with price, so the energy weight you measure today is the weight after whatever move has already happened. If energy has just run, you are measuring a weight that is unusually high, and treating it as your structural exposure will overstate the hedge. Pull the holdings file twice, a quarter apart, and compare. The difference between the two is the drift, and it tells you how much of the offset is structural and how much is momentum.

## The rate-hike half is a duration problem

The second mechanism in that story is the Fed, and it operates through the bond side of a portfolio rather than the equity side.

| Holding | Exposure to a rate rise | What a 1% move does |
|---|---|---|
| Cash and T-bills | None to price, full to reinvestment | Yield up, price flat |
| Short-duration bond fund | Small | Price down roughly 2% |
| Intermediate aggregate bond fund | Moderate | Price down roughly 6% |
| Long Treasury fund | Large | Price down roughly 17% |
| Floating-rate loan fund | Minimal | Coupon resets |

Those duration figures are the standard rule of thumb, not predictions: price change is approximately minus [duration times the rate change](/posts/f11b1962/). A fund with a duration of 6 loses about 6% for a 1% parallel shift up. That is arithmetic on a published statistic, and it is the number to check against your own bond fund's stated duration rather than the category average.

The combination is what makes this particular story awkward. Energy costs push inflation up, rate hikes push bond prices down, and the equity that benefits from the first is a small slice of the index. A 60/40 portfolio is exposed on both sides of the same event.

There is a third channel that shows up in a portfolio and not in a household budget: discount rates. A sustained energy price raises expected inflation, which raises the rate used to discount every long-duration asset you own, which compresses the multiple on growth equities without touching their earnings at all. That is why an energy shock can hit a technology-heavy portfolio harder than an energy-heavy one, and it is why the household number and the portfolio number can move in opposite directions for months before the economy catches up.

None of this is a forecast. It is a map of where the same event lands in four different places: your fuel bill, your grocery bill, your bond fund and your equity multiple. The only part you control is knowing which of those four you are exposed to and by how much.

## What to compute this week

Three numbers, one hour.

Pull the current holdings file for your two largest equity funds and compute the energy weight with the script above. Look up the stated duration for each bond fund you own and multiply by your total bond allocation to get portfolio-level duration in years. Then multiply the $2,340 by your energy weight and ask whether that is a meaningful offset or a rounding error.

For most people the answer is that the offset is small and the cost is real, which is not a reason to buy energy stocks. It is a reason to know that your portfolio is not hedged against the thing you are paying for, and to stop describing a broad index as diversified against an input-cost shock when its exposure to that shock is a low single digit percentage.

Write the three numbers into the same file where you keep your allocation, with the date. Next time an energy headline lands, you will not need to guess whether it matters to you, and you will be able to see whether the weight has drifted since.

## FAQ

**What is the $2,340 per household figure measuring?**

It is an estimate of the aggregate cost of the Iran war to American families, reported by MarketWatch on 13 December, showing up at the pump, in groceries and elsewhere. It is a scale for the burden, not a measured invoice per household. Federal Reserve rate hikes could make it worse.

**How do I find the energy weight in my index funds?**

Pull the fund issuer's daily holdings file and total the weights of rows tagged with energy sector labels, then divide by 100. Weight the result by position size across your funds to get the fraction of equity exposure benefiting from the energy pass-through. For a broad US index that number has historically sat in the low single digits, and it moves, so pull the current file.

**Why does my bond fund lose value when the Fed hikes rates?**

Price change is approximately minus duration times the rate change. A fund with a duration of 6 loses about 6% for a 1% parallel shift up, while a long Treasury fund with duration near 17 loses roughly 17%. Check your own bond fund's stated duration rather than the category average.

**Why is my energy weight higher than it used to be?**

Index weights drift with price, so the weight you measure today reflects whatever move has already happened. If energy has just run, you are measuring an unusually high weight, and treating it as structural exposure will overstate the hedge. Pull the holdings file twice, a quarter apart, and compare to separate drift from structure.

**Does an energy shock hurt a technology-heavy portfolio more than an energy-heavy one?**

It can. Sustained energy prices raise expected inflation, which raises the discount rate applied to long-duration assets, compressing the multiple on growth equities without touching their earnings. That is why the household number and the portfolio number can move in opposite directions for months before the economy catches up.

## Sources

- [How Are Rising Energy Bills Impacting Household Budgets? | Smart Energy Consumer](https://smartenergycc.org/how-are-rising-energy-bills-impacting-household-budgets/)
- [Iran conflict has cost US households $2,340 on average, Moody's chief economist](https://www.dawn.com/news/2049679)
- [RELEASE: Trump’s War With Iran Has Cost Americans $2,340 per Household as Famili](https://www.americanprogress.org/press/release-trumps-war-with-iran-has-cost-americans-2340-per-household-as-families-head-into-the-holidays/)
