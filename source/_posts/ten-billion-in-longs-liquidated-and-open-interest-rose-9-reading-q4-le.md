---
title: "Ten Billion in Longs Liquidated and Open Interest Rose 9%: Reading Q4 Leverage"
date: 2026-12-11 09:47:04
updated: 2026-12-11 09:47:04
tags:
  - bitcoin
categories:
  - Crypto & Web3
keywords: "bitcoin, leverage, liquidations, ten billion in longs liquidated and open interest rose 9 reading q4 le"
description: "Q4 saw $9.97 billion of bitcoin long liquidations, yet open interest rose 9% after the crash, so the leverage was renewed rather than cleared"
cover: /img/covers/88f5687c.webp
abbrlink: "88f5687c"
---
*

The $9.97 billion of bitcoin long liquidations in Q4 is a flow number, and the fact that open interest rose 9% after the crash says the leverage was renewed rather than cleared, so the next drop starts from a larger base than the one that just broke.

The Block's liquidation dashboard, sourced from Coinalyze across Binance, Bybit, OKX and Hyperliquid, put Q4 long liquidations at $9.97 billion as of December 10. That is second only to the $12.66 billion in Q4 2025, the quarter that contained the October 10 liquidation event. For scale, Q3 2026 recorded $3.09 billion, so the quarter more than tripled with three weeks still on the clock.

December alone produced $3.46 billion in long liquidations in its first ten days, more than the whole of Q3. October was $2.12 billion and November $4.39 billion. Short liquidations, by contrast, sit at $3.8 billion for the quarter, down from $5.46 billion in Q3, and combined liquidations reached $13.77 billion with longs accounting for about 72%.

## Flow and stock are different numbers

A liquidation print tells you what was closed, not what remains open. That distinction is the whole game, and it is why a record quarter of liquidations can coexist with more leverage than before.

| Quarter | Long liquidations | Note |
|---|---|---|
| Q3 2026 | $3.09 billion | baseline |
| Q4 2026 (to Dec 10) | $9.97 billion | second-highest since 2020 |
| Q4 2025 | $12.66 billion | record, includes Oct 10 2025 event |

The monthly breakdown shows how uneven the damage was. October was quiet by this quarter's standards, November did the heavy lifting, and December repeated most of November in ten days.

| Month | Long liquidations |
|---|---|
| October 2026 | $2.12 billion |
| November 2026 | $4.39 billion |
| December 2026, first 10 days | $3.46 billion |

Liquidations are forced closes. When a position is liquidated, the notional leaves open interest, but nothing prevents the same trader or a different one from opening a new position at the lower price. The question is whether the new position is smaller, equal or larger. The 72% long share of liquidations suggests the crowd was positioned the wrong way and paid for it; it does not suggest the crowd left.

## What the Q4 2025 comparison hides

The record quarter is a useful benchmark and a misleading one. Q4 2025's $12.66 billion was dominated by the October 10 liquidation event, a single cascade in a single day. Q4 2026 is three months of steady forced selling, with new positions opened between the waves.

| Quarter | Pattern | What the liquidation total measures |
|---|---|---|
| Q4 2025 | one event, most of the total in a day | a single liquidity shock |
| Q4 2026 | $2.12B, then $4.39B, then $3.46B in ten days | repeated shocks into a falling market |

Repeated shocks are worse for market structure than one big one. Each wave consumes the resting bids that market makers had posted, and makers respond by widening spreads and reducing size. By the third wave the same dollar of selling moves the price further, which liquidates the next tranche of positions at a lower price. That feedback loop is why the quarterly total kept growing even as the price kept falling.

The short side confirms the asymmetry. Short liquidations of $3.8 billion are the smallest quarterly figure in the dataset's recent history and far below the $5.46 billion in Q3. There was no short squeeze to rescue the market. Every rally had to come from new buying, and new buying at $47,500 with funding still positive is not the same as a squeeze.

## The open interest signal after the crash

Bitcoin fell nearly 30% over three days last week and touched $40,800 on Saturday, its lowest price since January 2024, before recovering to around $47,500. Glassnode said earlier this week that bitcoin futures open interest had increased 9% following the crash, unlike during previous market bottoms. That single sentence is worth more than the liquidation total.

If open interest in dollar terms rises 9% while the price falls about 30%, then open interest in coin terms rises far more. The arithmetic is straightforward and the assumption is that both series are dollar notional:

```python
price_drop = 0.30
oi_usd_change = 0.09

oi_coin_change = (1 + oi_usd_change) / (1 - price_drop) - 1
print(f"coin-denominated open interest: {oi_coin_change:+.1%}")
# +55.7% for these inputs
```

A 55.7% increase in coin-denominated open interest is a derived figure, not a published one, and it depends on the 9% being measured against the pre-crash price. Even with that caveat, the direction is unambiguous: traders did not deleverage, they re-leveraged at lower prices.

## What a 5% move costs now

The useful estimate is not the total liquidation figure but the liquidation density per percentage point of price movement. You can back it out of the quarter's data if you know the average move, which you do not, so treat the following as a sensitivity rather than a measurement.

```python
oi_notional = 30e9          # placeholder: read the real number from your venue
long_share = 0.72

for move in (0.02, 0.05, 0.10):
    liquidated = oi_notional * long_share * move * 8  # 8x average leverage
    print(f"{move:.0%} down -> about ${liquidated/1e9:.2f}B of longs closed")
```

With $30 billion of open interest and an assumed [8x average leverage](/posts/e51ce614/), a 5% move implies roughly $8.6 billion of long liquidations. The 8x is an assumption, not a fact, and the point of writing it down is to show which input you should replace with your own venue data before you trust the output.

## The macro input that arrived mid-quarter

The Fed raised rates by 25 basis points on Wednesday to a range of 4% to 4.25%, and bitcoin came under renewed pressure after having recovered some of the crash. CryptoQuant said the same day that bitcoin's price outlook depends largely on progress toward [quantum-resistant cryptography](/posts/b85576da/), with new signatures potentially taking all of 2027 or longer.

That is a strange sentence to read in a leverage note, and it is the honest description of this market. The Q4 drawdown was triggered by cryptography warnings, extended by a rate decision, and measured by liquidation dashboards. A trader watching only funding rates would have missed two of the three inputs.

| Daily field | Where it comes from | Why it matters |
|---|---|---|
| Price at 00:00 UTC | any spot index | denominator for everything else |
| Open interest, USD and coin | exchange API or aggregator | stock, not flow |
| Funding, 8-hour | venue funding history | who pays to hold the crowd |
| Long liquidations, 24h | venue or aggregator | flow, and the ratio to OI |
| Short liquidations, 24h | same | tells you if the move was a squeeze |
| Basis, 3-month annualised | futures vs spot | whether leverage is expensive |

Before the next rate decision, record those six fields once a day for two weeks. The value is not in any single day. It is in the first day when open interest rises while price falls, which is the pattern that preceded both the Q4 2025 record and this quarter, and which you will only recognise if you have your own series instead of a headline.

## FAQ

**How much bitcoin long liquidation happened in Q4 2026?**

The Block's liquidation dashboard, sourced from Coinalyze across Binance, Bybit, OKX and Hyperliquid, put Q4 2026 long liquidations at $9.97 billion as of December 10. That ranks second only to the $12.66 billion recorded in Q4 2025, the quarter containing the October 10 liquidation event. For comparison, Q3 2026 recorded $3.09 billion.

**Why did open interest rise after the crash?**

Glassnode said bitcoin futures open interest increased 9% following the crash, unlike during previous market bottoms. Because price fell nearly 30% while dollar open interest rose, coin-denominated open interest rose far more, which is a derived figure rather than a published one. The direction is unambiguous: traders re-leveraged at lower prices instead of deleveraging.

**How do Q4 2026 liquidations differ from the Q4 2025 record?**

Q4 2025's $12.66 billion was dominated by the October 10 liquidation event, a single cascade in a single day. Q4 2026 is three months of steady forced selling: $2.12 billion in October, $4.39 billion in November, and $3.46 billion in the first ten days of December. Repeated shocks are worse for market structure than one big one.

**Were short liquidations large enough to trigger a squeeze?**

No. Short liquidations sit at $3.8 billion for the quarter, down from $5.46 billion in Q3 and the smallest quarterly figure in the dataset's recent history. There was no short squeeze to rescue the market, so every rally had to come from new buying. Longs accounted for about 72% of the $13.77 billion in combined liquidations.

**What moves bitcoin after the Q4 crash?**

The Fed raised rates by 25 basis points on Wednesday to a range of 4% to 4.25%, and bitcoin came under renewed pressure after recovering some of the crash. CryptoQuant said the same day that bitcoin's outlook depends largely on progress toward quantum-resistant cryptography, with new signatures potentially taking all of 2027 or longer.

## Sources

- [Bitcoin (BTC) Liquidations](https://coinalyze.net/bitcoin/liquidations/)
- [Bitcoin long liquidations reach $9.97 billion in Q4, second- ...](https://primexbt.com/news/bitcoin-long-liquidations-reach-9-97-billion-in-q4-second-highest-on-record/)
