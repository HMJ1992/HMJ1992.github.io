---
title: "Nine Members at 4.50-4.75%, Eight at 4.75-5%: Pricing a Bond Ladder Off the Dot Plot"
date: 2026-12-10 10:11:59
updated: 2026-12-10 10:11:59
tags:
  - investing
categories:
  - Investing
keywords: "rates, bonds, duration, nine members at 4 50 4 75 eight at 4 75 5 pricing a bond ladder off th"
description: "A unanimous 25 basis point hike matters less than the split between 4.50-4.75% and 4.75-5%, which decides whether you extend duration"
cover: /img/covers/f65fdc25.webp
abbrlink: f65fdc25
---
*

The unanimous 25 basis point hike to 4.00-4.25% is the least informative part of the December decision; the dispersion in the projections — nine members at 4.50-4.75% next year, eight at 4.75-5%, one penciling cuts — is what decides whether you extend duration or stay short.

The BBC reported the decision on December 9. Inflation ran at 3.8% in the year to October, roughly double the 2% target, and chair Kevin Warsh said the committee voted unanimously to raise because "we needed more action". Most members expect two or three more increases. The projections split almost evenly between a peak of 4.50-4.75% and a peak of 4.75-5%, with a single member forecasting cuts. Oxford Economics called the hike expected and the projections for next year a surprise.

A 25 basis point move is a rounding error on a ten-year bond if you hold to maturity. It is not a rounding error if you are choosing where to sit on the curve for the next eighteen months, and that choice is the only decision the projections actually inform.

## What the committee actually published

| Item | Value | What it constrains |
|---|---|---|
| Policy rate after the hike | 4.00-4.25% | Your floating-rate cost today |
| Vote | Unanimous | Removes the "one dissenter" hedge |
| Inflation, year to October | 3.8% | Real policy rate is roughly 0.4% |
| Members seeing 4.75-5% peak | 8 | Upper half of the distribution |
| Members seeing 4.50-4.75% peak | 9 | Lower half, and the median |
| Members seeing cuts | 1 | The tail nobody should plan around |
| Expected further moves | Two or three | Six to nine months of tightening |

The real policy rate is the number to compute first, because it tells you whether policy is actually restrictive. Take the midpoint of the target range, 4.125%, subtract 3.8% inflation, and you get roughly 0.33% real. That is barely positive. A committee looking at a barely positive real rate and 3.8% inflation has a reason to keep going, which is exactly what the projections say.

Do not read the split as indecision. Nine and eight is a distribution around a median, and the median says two or three more hikes. The one member forecasting cuts is not a signal; it is a person with a different model of the labor market.

There is a second number hidden in the projections that matters more than the split. The distance from the current 4.00-4.25% to the median peak of roughly 4.625% is about 50 basis points, which is two moves. The market prices that path continuously, so by the time the second hike lands the long end has already repriced. What has not repriced is the possibility that the peak is 5%, and that is a further 75 basis points of tightening that the long end is discounting only partially.

## What another 50 basis points does to a ladder

Duration is the only thing that matters here, and it is measurable per rung. The table below uses typical [modified durations](/posts/f11b1962/) for on-the-run Treasuries. They are approximations — pull the actual figure from [the security's own page](/posts/f07c3b4e/) before you size a position.

| Rung | Typical modified duration | Price change, +25 bp | +50 bp | +75 bp |
|---|---|---|---|---|
| 2-year | ~1.9 | −0.48% | −0.95% | −1.43% |
| 5-year | ~4.6 | −1.15% | −2.30% | −3.45% |
| 10-year | ~8.5 | −2.13% | −4.25% | −6.38% |
| 30-year | ~17.0 | −4.25% | −8.50% | −12.75% |

The arithmetic is linear and it understates losses [on the long end](/posts/9cf6f44b/), because convexity works against you when yields rise but the first-order duration term dominates for moves this size. What the table is really showing is the asymmetry of the decision. If you are right about two more hikes, the 30-year rung costs you roughly 8.5% of principal before you collect a coupon. If you are wrong and the committee stops, you give up carry on the short end.

```python
# Derived. Replace duration and yield with the actual security's figures.
def price_change(mod_duration, bp_move, convexity=0.0):
    dy = bp_move / 10000
    return (-mod_duration * dy + 0.5 * convexity * dy**2) * 100

ladder = {"2y": 1.9, "5y": 4.6, "10y": 8.5, "30y": 17.0}
for name, dur in ladder.items():
    print(f"{name:4s} +50bp: {price_change(dur, 50):6.2f}%   +75bp: {price_change(dur, 75):6.2f}%")
```

Run that against your actual holdings rather than the ladder above, because a Treasury ETF's duration drifts as the portfolio rolls and a single bond's duration shortens as it approaches maturity. The number you want is the one on your statement, not the one in a table.

## Where the dispersion actually bites

The gap between the 4.50-4.75% camp and the 4.75-5% camp is 25 basis points at the peak. Over a two-year holding period that is a small difference in total return. The dispersion matters for a different reason: it tells you the committee itself does not know where it stops, which means the market's repricing will be driven by data releases rather than by guidance.

| Your position | Risk if the peak is 4.75-5% | Risk if the peak is 4.50-4.75% |
|---|---|---|
| Long 30-year | Duration loss dominates everything | Modest gain, carry is decent |
| Barbell, short plus long | Long end still hurts | Best of both |
| Short only | Reinvestment risk if hikes stop | Give up term premium |
| Floating-rate margin loan | Cost rises with every hike | Cost stabilizes near 4.5% |

The [margin loan](/posts/ab35df90/) row is the one people forget. A margin loan priced off a benchmark moves with every one of those hikes, and the cost is not a percentage you can ignore at size.

```python
# Derived. 25 bp on a margin balance, annualized.
for balance in (25_000, 100_000, 500_000):
    print(f"${balance:>7,} -> ${balance * 0.0025:>8,.0f}/yr per 25 bp")
```

Two more hikes on a $100,000 margin balance is $500 a year of additional interest, which is more than the coupon difference between adjacent rungs on most ladders. If you are financing a position, the financing cost is [the higher-order term](/posts/d62a45fa/) and it is the one that responds immediately.

## What to do before the January meeting

Match the ladder to the thing you are actually hedging. If the money is needed in two years, buy two-year paper and stop reading the projections — the 30-year rung is a bet on the terminal rate, not a place to park a near-term liability.

If you are holding long duration deliberately, size it against the 75 basis point scenario rather than the 25. The table above says the 30-year loses roughly 12.75% at +75 bp, and two or three more hikes from here is within the committee's own published expectation.

```python
# Derived. Combined sensitivity: asset duration loss plus financing cost rise.
duration = 17.0            # 30-year modified duration
position = 100_000         # market value, USD
margin_balance = 40_000    # benchmark-linked loan, USD
for bp in (25, 50, 75):
    asset = -duration * (bp / 10000) * position
    financing = margin_balance * (bp / 10000)
    print(f"+{bp} bp: asset {asset:>10,.0f}  financing {financing:>8,.0f}  "
          f"net {asset - financing:>10,.0f}")
```

A position that only survives the benign path is not a position, it is a forecast.

Then check the financing side separately from the asset side. Every hike raises the cost of a benchmark-linked loan immediately and lowers the mark-to-market of a long bond immediately, and those two effects compound in the same direction. If you are running both, compute the combined sensitivity before the next meeting rather than after.

## FAQ

**How much does a 30-year Treasury lose if yields rise another 75 basis points?**

A 30-year rung with modified duration of about 17.0 loses roughly 12.75% of principal at +75 basis points, before any coupon is collected. At +50 basis points the loss is about 8.50%, and at +25 basis points about 4.25%. The article notes the arithmetic understates losses on the long end because convexity works against you when yields rise.

**What is the real policy rate after the December hike?**

Take the midpoint of the 4.00-4.25% target range, 4.125%, and subtract the 3.8% inflation rate for the year to October. That gives roughly 0.33% real, which is barely positive. A committee facing a barely positive real rate and 3.8% inflation has reason to keep tightening.

**How many more rate increases do most committee members expect?**

Most members expect two or three more increases, which implies six to nine months of tightening. The distance from the current 4.00-4.25% to the median peak of roughly 4.625% is about 50 basis points, or two moves. The projections split nine members at a 4.50-4.75% peak and eight at 4.75-5%.

**Should the long end of a ladder be sized against the 25 or 75 basis point scenario?**

Size long duration against the 75 basis point scenario, not the 25. The article states the 30-year loses roughly 12.75% at +75 bp, and two or three more hikes from here fall within the committee's own published expectation. A position that only survives the benign path is a forecast, not a position.

## Sources

- [www.federalreserve.gov](https://www.federalreserve.gov/monetarypolicy/fomcprojtabl20241218.htm)
- [Summary of Economic Projections, December 18, 2024](https://www.federalreserve.gov/monetarypolicy/files/fomcprojtabl20241218.pdf)
- [The Fed's dot plot](https://www.reuters.com/graphics/DOTPLOT-AUTOMATED/FED-202412/znpnlqyjbpl/)
