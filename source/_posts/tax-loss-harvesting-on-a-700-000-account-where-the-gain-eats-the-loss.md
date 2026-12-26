---
title: "Tax-Loss Harvesting on a $700,000 Account: Where the Gain Eats the Loss"
date: 2026-12-06 10:16:37
updated: 2026-12-06 10:16:37
tags:
  - portfolio
categories:
  - Investing
keywords: "taxes, portfolio, wash-sale, tax loss harvesting on a 700 000 account where the gain eats the loss"
description: "Selling mutual funds with large embedded gains to harvest small losses hands back most of the saving, and the wash-sale window is sixty-one days, not thirty"
cover: /img/covers/82ccb9f7.webp
abbrlink: 82ccb9f7
---
*

In a $700,000 taxable account, tax-loss harvesting is worth doing only on lots that are already at or below cost, or on money you add from now on. Harvesting by first selling mutual funds with large embedded gains hands back in capital gains tax roughly what the loss saves, and lowers your basis for every future year.

A MarketWatch reader with a $700,000 account asked this week whether the adviser's plan to sell his mutual funds and start harvesting losses is wise, and said the strategy "is not always as successful as it sounds." That instinct is correct, and the reason is arithmetic rather than cynicism.

## The trade the adviser is proposing

To harvest a loss, you have to own something that has fallen. If the account is a set of mutual funds bought over twenty years, most lots are up. Selling them to build a harvestable book realizes the gains, and realized gains are taxed now at long-term rates. The loss you then harvest offsets those gains, and you are roughly where you started, minus the spread and minus a [lower cost basis](/posts/9ad66aa5/).

| Item | Sell-and-reharvest | Do nothing |
|---|---|---|
| Realized gain on old funds | +$60,000 | $0 |
| Harvested loss in year one | −$20,000 | $0 |
| Net taxable gain | $40,000 | $0 |
| Tax at 15% | $6,000 | $0 |
| Basis carried forward | $20,000 lower | unchanged |
| Future tax on that basis | +$3,000 | $0 |

The example is derived from round numbers, not from the reader's account, but the shape is general: harvesting a loss inside a book you had to liquidate to create is a deferral, not a saving, and the deferral only pays if the deferral period is long enough for the money to compound.

Where the harvest is unambiguously good: new contributions, positions already near cost, and any lot that is genuinely down. Those losses offset ordinary income up to $3,000 a year, which is taxed at a much higher rate than [long-term gains](/posts/38ee7644/), and the excess carries forward indefinitely.

## The wash-sale rule, precisely

The rule is 30 days before and 30 days after the sale, so the window you have to avoid is 61 days long. It applies to "substantially identical" securities, which in practice means the same fund, the same share class, and often a different share class of the same fund. It applies across all your accounts, including an IRA, which is where people get caught: you sell at a loss in the taxable account and your automatic IRA contribution buys the same fund nine days later.

```python
from datetime import date, timedelta

def wash_window(sale: date) -> tuple[date, date]:
    return sale - timedelta(days=30), sale + timedelta(days=30)

def conflicts(sales, purchases, symbol):
    out = []
    for s in sales:
        lo, hi = wash_window(s["date"])
        for p in purchases:
            if p["symbol"] == symbol and lo <= p["date"] <= hi:
                out.append((s["date"], p["date"], s["loss"]))
    return out
```

Substitutes that are safe: an S&P 500 fund for a total market fund, or a large-cap growth fund for a dividend fund. Substitutes that are not safe: [two share classes](/posts/9d2c5e18/) of the same index fund, or an ETF and the mutual fund version of the same portfolio, which the IRS has treated as identical in practice.

| Pair | Substantially identical | Why |
|---|---|---|
| VFIAX → VOO | Yes | Same portfolio, different wrapper |
| VTSAX → VFIAX | No | Different index, different holdings |
| SPY → IVV | Probably yes | Same index, same weighting |
| AAPL → MSFT | No | Different companies |
| Bond fund → its ETF class | Yes | Same underlying |

## The $3,000 that does the work

The ordinary-income offset is the part of the strategy with real value, because the rate gap is large. A dollar of loss offsetting ordinary income at 37% is worth $0.37 now; the same dollar offsetting a long-term gain at 15% is worth $0.15. If the loss has to offset gains, the benefit shrinks by more than half.

| Loss used against | Tax rate | Value per $1 of loss |
|---|---|---|
| Ordinary income, first $3,000 | up to 37% | up to $0.37 |
| Short-term gains | up to 37% | up to $0.37 |
| Long-term gains | 15% or 20% | $0.15 or $0.20 |
| Carryforward to next year | same as above | discounted by one year |

That table explains the standard advice to harvest small losses every year rather than waiting for a big one. A steady $3,000 a year against ordinary income beats a $30,000 loss that has to be absorbed by gains.

## Why the sell-then-harvest plan usually underperforms

Three costs eat the harvest. The first is the gain you realize to get there. The second is the [tracking error](/posts/d62a45fa/) from being out of the market or in a substitute for 31 days, which is small in expectation and occasionally large in fact. The third is the basis you give up: every dollar of loss harvested today is a dollar of gain that comes back when you eventually sell, unless the asset gets a step-up at death or you donate it.

The step-up is the dominant variable for a $700,000 account held by someone in their sixties. If the plan is to hold until death, harvested losses are pure gain, because the lower basis is erased. If the plan is to spend the money in ten years, the deferral is worth the time value of the tax, and the calculation is the same as any other deferral: the discount rate times the years.

```python
def harvest_value(loss, rate_now, rate_later, years, discount=0.04):
    saved_now = loss * rate_now
    paid_later = loss * rate_later
    pv_later = paid_later / (1 + discount) ** years
    return saved_now - pv_later

print(harvest_value(20_000, 0.37, 0.15, 10))   # against ordinary income
print(harvest_value(20_000, 0.15, 0.15, 10))   # against long-term gains
```

The first line returns about $5,370. The second returns about $1,610. Same loss, same ten years, a factor of three apart, and the difference is entirely which rate the loss offsets.

## What to actually do with this account

Start with the lots, not the strategy. Export the [cost basis](/posts/ab35df90/) for every position, sort by unrealized gain, and count how many lots are underwater. If the answer is a handful in recently bought funds and the rest are twenty-year positions with a low basis, the harvest is a small annual exercise on new money and nothing else. If the answer is a broad set of lots near cost, a systematic annual harvest is worth an hour a year.

Then check whether the adviser's fee is on assets or on the harvest. A 1% fee on $700,000 is $7,000 a year; the annual value of harvesting $3,000 of losses against ordinary income is at most about $1,100. The strategy cannot pay for the advice that recommends it, which is not an argument against the advice, only against treating it as the reason for the relationship.

Ask one question before signing anything: what is the realized gain for the year if we do this, and what is it if we do not. If the first number is larger than the second, the plan is a reallocation with a tax story attached, and the tax story is not the part that should decide it.

## FAQ

**Is tax-loss harvesting worth it in a $700,000 taxable account?**

Only on lots already at or below cost, or on money added from now on. Selling mutual funds with large embedded gains to create harvestable losses realizes gains taxed now, and the loss then offsets those gains, leaving you roughly where you started minus the spread and a lower cost basis.

**How long is the wash-sale window?**

The rule covers 30 days before and 30 days after the sale, so the window to avoid is 61 days long. It applies to "substantially identical" securities across all your accounts, including an IRA — selling at a loss in the taxable account while an automatic IRA contribution buys the same fund nine days later triggers it.

**What counts as substantially identical for the wash-sale rule?**

The same fund, the same share class, and often a different share class of the same fund. Two share classes of one index fund, or an ETF and the mutual fund version of the same portfolio, are not safe substitutes. An S&P 500 fund for a total market fund is a safe substitute.

**How much is a harvested loss worth against ordinary income versus long-term gains?**

A dollar of loss offsetting ordinary income at 37% is worth $0.37 now; the same dollar offsetting a long-term gain at 15% is worth $0.15. Losses offset ordinary income up to $3,000 a year, and the excess carries forward indefinitely.

**Can tax-loss harvesting pay for a 1% adviser fee on a $700,000 account?**

No. A 1% fee on $700,000 is $7,000 a year, while the annual value of harvesting $3,000 of losses against ordinary income is at most about $1,100. The strategy cannot pay for the advice that recommends it — an argument against treating it as the reason for the relationship, not against the advice.

## Sources

- [Topic no. 409, Capital gains and losses | Internal Revenue Service](https://www.irs.gov/taxtopics/tc409)
- [26 U.S. Code § 1091 - Loss from wash sales of stock or securities | U.S. Code |](https://www.law.cornell.edu/uscode/text/26/1091)
