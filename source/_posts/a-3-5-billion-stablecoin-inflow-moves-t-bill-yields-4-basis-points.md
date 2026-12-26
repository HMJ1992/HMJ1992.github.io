---
title: "A $3.5 Billion Stablecoin Inflow Moves T-Bill Yields 4 Basis Points"
date: 2026-12-07 10:14:05
updated: 2026-12-07 10:14:05
tags:
  - investing
categories:
  - Investing
keywords: "stablecoins, treasuries, yields, a 3 5 billion stablecoin inflow moves t bill yields 4 basis points"
description: "A BIS paper finds a $3.5 billion five-day stablecoin inflow cut three-month bill yields by about 4 basis points before fading within a month"
cover: /img/covers/80df45d8.webp
abbrlink: 80df45d8
---
*

A BIS working paper finds that a $3.5 billion five-day stablecoin inflow cut three-month Treasury bill yields by about 4 basis points within ten days and lifted the dollar 0.3 percent. That is small per event and large in aggregate, and it makes stablecoin supply a real input for anyone holding bills, money market funds, or a dollar-pegged balance.

The paper is by Rashad Ahmed and Iñaki Aldasoro, covers daily data from January 2021 to March 2026, and was reported by CoinDesk this week. The mechanism is mechanical rather than mysterious: issuers hold short-term government debt against their tokens, so new tokens mean new bill purchases, which mean higher prices and lower yields.

The size of the market is what makes it matter. DefiLlama puts stablecoins at roughly $278 billion, and the BIS estimates two-thirds to three-quarters of holdings sit outside the United States, mostly in emerging and developing economies. That is foreign demand for dollar assets arriving through a channel that did not exist fifteen years ago.

## The numbers, and what they scale to

Four basis points [sounds like noise](/posts/a9a9e0d1/). It is not noise if you are the one [buying the bill](/posts/f11b1962/).

| Quantity | Value | Source |
|---|---|---|
| Five-day inflow studied | $3.5B | BIS paper |
| Three-month bill yield move | about −4 bp | BIS paper |
| Time to full effect | about 10 days | BIS paper |
| Peak effect | about 13 days | BIS paper |
| Decay | within a month | BIS paper |
| Dollar move, broad basket | +0.3% | BIS paper |
| Dollar move vs euro | +0.6% | Reuters summary |
| Stablecoin market size | ~$278B | DefiLlama |

Per billion of inflow, that is roughly 1.1 bp of yield. Per billion of notional held, 4 bp of annual yield is $400,000 a year, or about $11,000 over a ten-day holding period. A treasurer rolling $50 million of bills sees $2,000 of annual income disappear per event, which is why the effect is invisible to individuals and visible to [anyone running a ladder](/posts/f65fdc25/).

```python
# what 4 bp of yield is worth, by position size and holding period
for notional in (1e6, 1e8, 1e9):
    annual = notional * 0.0004
    for days in (10, 30, 90):
        print(f"${notional/1e6:8.0f}M  {days:3d}d  ${annual*days/365:10,.0f}")
```

## Why the effect fades in a month

The important finding is not the magnitude, it is the shape. Yields bottom out around thirteen days after an inflow and are back where they started within a month. A flow shock moves the price of a specific maturity, and then the market re-prices around it.

That shape tells you how to use the number and how not to. Do not extrapolate linearly: $278 billion of stablecoins does not imply a 300 bp suppression, because most of that stock was accumulated over years and has already been absorbed. The paper measures the marginal effect of a five-day flow, not the level effect of the stock.

| Horizon | Effect | What it means for a buyer |
|---|---|---|
| 0 to 10 days | yield falls | wait if you are buying bills |
| 10 to 13 days | trough | worst day to buy |
| 13 to 30 days | recovery | normal conditions return |
| beyond 30 days | gone | no persistent subsidy |

For a retail buyer of Treasury bills, the practical version is a timing rule with a very small payoff. If you are rolling a maturing bill and you can see a large stablecoin inflow in the last week, waiting a fortnight costs you nothing and buys you a few basis points. If you cannot see the inflow, the rule does not exist.

## The part that is not small

Two structural claims in the paper are more consequential than the basis points.

The first is monetary policy transmission. If households in a country with 40 percent inflation hold their savings in dollar stablecoins instead of local deposits, the central bank loses a channel it used to rely on. The paper says further growth could complicate policy in emerging markets, which is the polite version of "you are importing another country's interest rates".

The second is reflexivity in the other direction. Large redemptions force issuers to sell bills, which pushes yields up. Restrictions on stablecoin purchases in a major overseas market reduce demand. Both are flows that can be triggered by regulation rather than by markets, and both hit the same maturity bucket.

| Scenario | Direction | Who feels it first |
|---|---|---|
| Steady inflows | yields down, dollar up | bill buyers, EM importers |
| Large redemption | yields up | issuers, money funds |
| Foreign purchase ban | yields up | bill market, stablecoin users |
| EM adoption growth | local currency weaker | EM central banks |

## Watching it yourself

Two public data sources are enough to track the flow that the paper measures. Stablecoin supply from DefiLlama, three-month bill yields from FRED.

```python
import json, urllib.request, csv, io

sup = json.load(urllib.request.urlopen("https://stablecoins.llama.fi/stablecoins"))
total = sum(c.get("circulating", {}).get("peggedUSD", 0) for c in sup["peggedAssets"])
print(f"stablecoin supply: ${total/1e9:,.1f}B")

y = urllib.request.urlopen(
    "https://fred.stlouisfed.org/graph/fredgraph.csv?id=DTB3").read().decode()
rows = list(csv.reader(io.StringIO(y)))[-30:]
print(rows[0], rows[-1])
```

Plot the ten-day change in supply against the ten-day change in DTB3 and you will reproduce the sign of the paper's result on your own screen. You will not reproduce the magnitude, because the paper controls for issuance timing, Treasury supply, and the dollar index, and you are looking at two lines.

## What to do with it

If you hold bills directly, add a rule to your rolling schedule: check the ten-day stablecoin supply change before you buy, and if it is above a few billion, wait for the decay. That is worth single-digit basis points a year and costs one calendar reminder.

## The dollar leg matters more than the yield leg

The paper's second result is that the same inflow lifted the dollar 0.3 percent against a broad basket and 0.6 percent against the euro. That is a bigger economic effect than four basis points, because it hits every holder of non-dollar assets at once.

A stablecoin issuer buying bills is a foreign buyer of dollar assets. The trade is: take local currency, buy a token, the issuer buys a bill, the dollars stay inside the US system. Every step strengthens the dollar and weakens the currency that funded the purchase.

For a non-US investor holding unhedged US assets, that is a tailwind on the currency and a headwind on the hedge. If you hedge the dollar exposure, you are paying the rate differential, and the paper's mechanism pushes that differential the wrong way for you. If you do not hedge, you are long the exact flow the paper measures.

| Position | Effect of a $3.5B inflow | Direction |
|---|---|---|
| 3-month bill holder, buying today | yield 4 bp lower | negative |
| Existing bill holder | mark to market gain | positive |
| Unhedged USD assets, non-US holder | dollar 0.3% stronger | positive |
| Hedged USD assets | hedge cost rises | negative |
| EM local currency saver | currency weaker | negative |

If you hold a money market fund, the effect is already inside the fund's yield and there is nothing to do. If you hold stablecoins as working capital, understand that your yield-bearing balance is now part of the Treasury market's demand curve, and that a regulatory change in one jurisdiction can move both your yield and your redemption terms at once. The paper's quiet warning is that the same flow which lowers government borrowing costs also gives a foreign regulator a lever on them.

## FAQ

**How much does a $3.5 billion stablecoin inflow move Treasury bill yields?**

According to the BIS working paper, a $3.5 billion five-day stablecoin inflow cut three-month Treasury bill yields by about 4 basis points within ten days. That works out to roughly 1.1 basis points of yield per billion of inflow. The effect is small per event but meaningful for anyone running a bill ladder.

**How long does the stablecoin effect on Treasury yields last?**

The effect builds for about ten days, peaks around thirteen days after the inflow, and is gone within a month. Yields then re-price around the flow shock. The paper measures the marginal effect of a five-day flow, not a permanent level effect from the total stock of stablecoins.

**Why don't $278 billion of stablecoins suppress yields by hundreds of basis points?**

Most of that stock was accumulated over years and has already been absorbed by the market. The BIS paper measures the marginal effect of a five-day flow, not the level effect of the total stock. Extrapolating linearly from the 4 basis point result would be wrong.

**How does a stablecoin inflow affect the dollar?**

The same $3.5 billion inflow lifted the dollar 0.3 percent against a broad basket and 0.6 percent against the euro, per the paper and Reuters. A stablecoin issuer buying bills acts as a foreign buyer of dollar assets, so each step strengthens the dollar. For non-US holders of unhedged US assets, that is a currency tailwind.

**What should a Treasury bill buyer do differently?**

Check the ten-day stablecoin supply change before rolling a maturing bill. If a large inflow above a few billion is visible, waiting about a fortnight for the decay costs nothing and captures a few basis points. The rule is worth single-digit basis points a year and requires only a calendar reminder.

## Sources

- [Stablecoins and safe asset prices](https://ideas.repec.org/p/bis/biswps/1270.html)
- [Stablecoins and safe asset prices](https://www.bis.org/publications/working-paper-1270-stablecoins-and-safe-asset-prices)
