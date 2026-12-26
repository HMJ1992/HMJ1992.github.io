---
title: "10x Leverage on a Binary Market Liquidates Before the Outcome Is Known"
date: 2026-12-09 09:51:17
updated: 2026-12-09 09:51:17
tags:
  - cost
categories:
  - Crypto & Web3
keywords: "prediction-markets, leverage, liquidation, 10x leverage on a binary market liquidates before the outcome is known"
description: "At ten times leverage a binary contract is liquidated by a ten percent adverse move, long before the event you were right about resolves"
cover: /img/covers/58ae996c.webp
abbrlink: 58ae996c
---
*

Ten-times leverage on a contract that settles at 0 or 1 does not multiply your edge, it converts a probability bet into a path bet. At 10× you are liquidated by a 10% adverse price move, and in a [thin book](/posts/5b0f7f6a/) on a scheduled data release that move happens in minutes, long before the event you were right about resolves.

The Block reported this week that Proto, a Solana-based prediction market platform, raised $5 million and offers up to 10× leverage, with initial markets on company metrics such as Nvidia's data centre revenue and SpaceX's Starlink revenue. Those are quarterly-number markets, which is the worst possible place to be levered: the resolution is scheduled, the information arrives all at once, and the order book around the event is thin.

## Why 10× on a binary is not 10× on a stock

A stock can fall 10% and recover. A binary contract cannot recover in the same way, because its price is a probability bounded at 0 and 1, and its terminal value is one of two points. Leverage changes which variable kills you: with equity you worry about the final price, with a levered binary you worry about the maximum adverse excursion before settlement.

| Leverage | Adverse move that wipes margin | Price 0.60 falls to | Price 0.20 falls to |
|---|---|---|---|
| 2× | 50.0% | 0.30 | 0.10 |
| 3× | 33.3% | 0.40 | 0.13 |
| 5× | 20.0% | 0.48 | 0.16 |
| 10× | 10.0% | 0.54 | 0.18 |

That table assumes margin is posted as a fraction of notional and maintenance margin is zero, which is the friendliest case. Real venues add a maintenance requirement and a liquidation penalty, so each distance shrinks. The arithmetic is 1/leverage, and it is worth internalising: 10× means a 54-cent contract is gone at 54 cents.

## The arithmetic, before the platform's UI rounds it

```python
def liq_price(entry, leverage, maintenance=0.0, fee=0.0):
    # margin = notional / leverage; liquidation when equity <= maintenance
    return entry * (1 - (1 / leverage) + maintenance + fee)

def pnl(entry, exit_price, stake, leverage):
    contracts = stake * leverage / entry
    return contracts * (exit_price - entry)

for lev in (2, 3, 5, 10):
    print(f"{lev}x  liq {liq_price(0.60, lev, 0.02, 0.005):.3f}")

print(pnl(0.60, 0.90, 1000, 10))   # right, and survived
print(pnl(0.60, 0.54, 1000, 10))   # liquidated before resolution
```

At 10× on a 0.60 entry with a 2% maintenance buffer and half a percent in fees, liquidation sits at 0.537. A contract that ends at 0.90 pays roughly $5,000 on a $1,000 stake — and one that dips to 0.53 on the way pays nothing, regardless of the outcome.

## The path can kill a correct view

Suppose you believe a company will beat its revenue consensus, the market prices that at 0.60, and you think the true probability is 0.70. Unlevered, the expected return on a $1,000 position is 0.70 × $667 − 0.30 × $1,000 ≈ $167, or 16.7%. At 10×, the same view has an expected return near 167% if you survive, and a total loss if the price touches your liquidation level first.

Whether the price touches it is not about the outcome. It is about how the book behaves when a preview article, a supplier's earnings call or [a single large seller moves the quote](/posts/49c8c939/). On a market whose entire volume might be a few hundred thousand dollars, one market maker widening a spread can move the mid several cents.

| Event | Typical price move | 10× position outcome |
|---|---|---|
| quiet week, no news | 1–3 cents | survives |
| analyst preview note | 4–8 cents | survives, margin thin |
| supplier reports early | 10–20 cents | liquidated |
| resolution | 40+ cents | settles |

The rows are shape, not measurement. The point is that the third row is not rare: Starlink revenue is visible in part through launch cadence and partner disclosures before the quarter closes, and Nvidia's data centre revenue is telegraphed by its own guidance and by memory suppliers' results.

## Spread and funding are the second and third tax

A binary at 0.60 might quote 0.58 bid and 0.62 ask. Round-tripping costs four cents, which is 6.7% of notional. At 1× that is a real but survivable cost. At 10× you pay it on ten times the notional, and the position has to move 6.7 cents just to break even on the spread.

Borrow cost compounds on top. A leveraged position that pays 20% annualised on borrowed notional costs about 1.7% a month. For a market resolving in six weeks, that is roughly 2.3% of notional, or 23% of your posted margin at 10×. Your 10-point probability edge on a 60-cent contract is worth 16.7% of notional, and the carry alone eats a seventh of it before any adverse path.

```python
def breakeven_edge(entry, leverage, spread, borrow_apr, days):
    round_trip = spread / entry
    carry = borrow_apr * days / 365 / leverage
    return round_trip + carry

print(breakeven_edge(0.60, 10, 0.04, 0.20, 45))  # cents of edge needed
```

## Sizing when the stop is the exchange's, not yours

A leverage cap is not a risk limit. The useful calculation runs backwards from the liquidation price you are willing to accept.

```python
def max_leverage(entry, worst_case_price, buffer=0.02):
    # largest leverage whose liquidation price sits at or below worst_case_price
    return 1 / ((entry - worst_case_price) / entry + buffer)

print(max_leverage(0.60, 0.48))  # 3.5x
print(max_leverage(0.60, 0.42))  # 2.5x
```

If the contract has traded between 0.48 and 0.72 over the past month, a liquidation level at 0.48 sits exactly on the range low, which is where wicks happen. Put it below the range and the maximum leverage falls to 2.5× or less. That number, not the platform's 10×, is your actual limit, and it comes from the price history rather than from an appetite for risk.

## What to verify before you post margin

Read how the market resolves, not how it trades. The resolution source is the entire contract: a market on "Nvidia data centre revenue" is only well-defined if it names the filing, the segment and the treatment of one-off items. Two reasonable readers can disagree about a segment boundary, and in a disputed market the price can sit at 0.5 for weeks while your borrow cost accrues.

Check whether liquidation is automatic and at what buffer, whether the venue socialises losses beyond the posted margin, and whether the oracle is a single reporter. A single-reporter oracle with leverage is a bet on the reporter as much as on the metric.

Then size the position so that the liquidation price is outside the range the book has traded in the last month. If the contract has moved 12 cents in a week and you are liquidated at 6 cents of adverse movement, you are not expressing a view, you are donating to whoever can push the quote.

If you still want the exposure, take it at 2× or 3×, where the liquidation level sits below the recent range, and put the rest of the capital in the unlevered contract. The upside is smaller and the position survives the news that arrives before the news you are waiting for.

## FAQ

**Why does 10× leverage on a binary contract liquidate at a 10% adverse move?**

Liquidation distance is 1/leverage, so 10× wipes margin at a 10% adverse price move. On a 0.60 contract that means liquidation near 0.54. Real venues add maintenance requirements and liquidation penalties, which shrink that distance further.

**How can a correct probability view still lose money at 10× leverage?**

Leverage turns a probability bet into a path bet. If you think a 0.60 contract is really worth 0.70, the outcome being right does not matter if the price touches your liquidation level first. A preview note, an early supplier report, or one large seller can move the quote before resolution.

**What do spread and borrow cost add to a leveraged binary position?**

A binary quoted 0.58 bid and 0.62 ask costs four cents to round-trip, which is 6.7% of notional, paid on ten times the notional at 10×. Borrow cost at 20% annualised adds about 1.7% a month, roughly 2.3% of notional over six weeks. Together they eat a meaningful share of a 10-point edge.

**How do I calculate the maximum leverage I should actually use?**

Work backwards from the liquidation price you are willing to accept. If the contract has traded between 0.48 and 0.72 over the past month, a liquidation level at 0.48 sits on the range low where wicks happen. Putting it below the range drops maximum leverage to 2.5× or less.

**What should I check about a prediction market before posting margin?**

Read how the market resolves, not how it trades: the resolution source must name the filing, segment, and treatment of one-off items. Check whether liquidation is automatic and at what buffer, whether the venue socialises losses beyond posted margin, and whether the oracle is a single reporter.

## Sources

- [Proto Joins Prediction Market Race with $5M Seed Round led by Multicoin Capital](https://solanafloor.com/news/proto-joins-prediction-market-race-5m-seed-multicoin-capital)
- [Proto Prediction Markets: $5M Multicoin Seed for 10x Leveraged Scalar Markets on](https://solanacompass.com/news/proto-raises-5m-led-by-multicoin-for-leveraged-scalar-prediction-markets-on-solana)
- [Proto Raises $5M to Launch Leveraged Scalar Prediction Markets on Solana | KuCoi](https://www.kucoin.com/news/flash/proto-raises-5m-to-launch-leveraged-scalar-prediction-markets-on-solana)
