---
title: "The Rial at 3.03 Million: When the Exchange Becomes the Risk"
date: 2026-12-07 10:21:05
updated: 2026-12-07 10:21:05
tags:
  - investing
categories:
  - Investing
keywords: "currency, capital-controls, risk, the rial at 3 03 million when the exchange becomes the risk"
description: "Iran froze crypto exchange withdrawals for three days while the rial traded at 3.03 million per dollar and inflation ran at 74.5 percent"
cover: /img/covers/afea3f03.webp
abbrlink: afea3f03
---
*

Iran's central bank suspended online bank withdrawals at eight crypto exchanges for three days while the rial traded at 3.032 million per dollar and inflation ran at 74.5 percent. For anyone holding emerging-market currency exposure, the lesson is that convertibility, not the exchange rate, is the risk you cannot hedge.

The order took effect Saturday and runs until noon on Tuesday, December 8, according to CoinDesk. The central bank cited regulatory violations without naming the offenses. The affected platforms, as reported by Iran International, include AbanTether, Exonix, BitBarg, ArzPlus, Ramzinex, Nipoto, Affex and Iran Exchange. It follows a November 28 decision that limited six exchanges' access to their bank accounts, and a November 23 US Treasury action against more than two dozen Iranian exchanges, front companies and individuals.

The sequence is the interesting part. Currency weakness, then sanctions, then a squeeze on the [crypto-to-bank rail](/posts/78ce13fc/), then a [withdrawal freeze](/posts/3d176a37/). Each step is a response to the previous one, and each one makes the next more likely.

## The numbers on the board

| Item | Value | Date |
|---|---|---|
| USD/IRR, market rate | 3,032,000 | Friday, Dec 4 |
| Annual inflation, latest month | 74.5% | November |
| Annual inflation, prior month | 88.7% | October |
| Withdrawal restriction | 3 days, 8 exchanges | Dec 6 to 8 |
| Prior bank-access limits | 6 exchanges | Nov 28 |
| US sanctions package | 2+ dozen entities | Nov 23 |
| Iran crypto market, 2025 | $7.78B | Chainalysis |

Two of those rows are doing quiet work. Inflation fell from 88.7 to 74.5 percent, which sounds like improvement until you notice that a 74.5 percent annual rate still halves purchasing power in about fourteen months. And the rial passed three million per dollar, a round number that matters mostly because round numbers become the reference everyone quotes.

## What a 74.5 percent inflation rate does to a balance

[Real returns are unforgiving arithmetic](/posts/f11b1962/), and they are the reason people in these economies reach for dollar assets in the first place.

| Inflation, annual | Value of 1 unit after 12 months | Loss |
|---|---|---|
| 20% | 0.833 | 16.7% |
| 40% | 0.714 | 28.6% |
| 74.5% | 0.573 | 42.7% |
| 88.7% | 0.530 | 47.0% |

```python
for pi in (0.20, 0.40, 0.745, 0.887):
    print(f"{pi*100:5.1f}% -> {1/(1+pi):.3f} of nominal value, loss {1-1/(1+pi):.1%}")
```

A deposit earning 30 percent in a 74.5 percent inflation environment is a 25 percent annual loss in real terms. That is the entire case for stablecoins in these markets, and it is also the reason a government treats the on-ramp as a monetary policy problem rather than a payments problem.

## The two prices

When a currency has an official rate and a [market rate](/posts/5d34ba5e/), the gap is the honest measure of [convertibility risk](/posts/6c90509c/). Iran's official rate has been kept far below the market rate for years, which means the market rate is the number that matters for anyone actually trying to move money.

Stablecoin pricing gives a third reading. USDT on a domestic exchange trades at a premium when demand for dollars exceeds supply, and that premium is a real-time convertibility indicator. This week the premium became hard to observe: AbanTether's site tells visitors that displaying the Tether price chart is not possible until further notice, by order of the regulator.

| Signal | What it measures | This week |
|---|---|---|
| Official USD/IRR | policy rate | well below market |
| Bonbast market rate | street price | 3,032,000 |
| USDT premium on local exchange | demand for exit | quote suppressed |
| Bank withdrawal limits | convertibility | 3-day freeze at 8 venues |
| Inflation | erosion rate | 74.5% annual |

A suppressed quote is itself information. When the price display is the first thing removed, [the constraint is the price](/posts/ab6c555f/), not the liquidity.

## What this means outside Iran

Most readers of this site are not holding rials. The transferable lesson is about how [convertibility risk](/posts/da51b839/) shows up in a portfolio, and it shows up in the instruments people use to [hedge it](/posts/8e57885b/).

A forward contract, an NDF, a local-currency bond fund, a [foreign custodian account](/posts/f8bd5b55/): each one assumes you can settle, and settlement requires a counterparty who can move money across a border. In a capital-control event, that assumption fails at the same moment the hedge is supposed to pay. The hedge marks up in value and cannot be monetized.

| Hedge | Works in a devaluation | Works in a freeze |
|---|---|---|
| Local currency forward | yes | no, settlement blocked |
| NDF settled offshore | yes | depends on fixing source |
| USD assets held abroad | yes | yes |
| Local bank deposit | no | no |
| Stablecoin held in self-custody | yes | yes, if you can exit |

The last row is why the demand exists, and the freeze this week is a reminder that the exit is the part governments control.

## Checking your own exposure

Three questions, answered from your broker's documents rather than its marketing page.

Which currency does the account actually settle in, and where is the custodian domiciled? What is the [withdrawal limit per day](/posts/ab35df90/), in the local currency and in hard currency, and does it change under stress? If you hold a local-currency fund, what is the redemption gate and who can invoke it?

```python
# implied one-year forward from an inflation differential, rough PPP view
spot = 3_032_000
pi_ir, pi_us = 0.745, 0.028
print(f"PPP-implied 12-month rate: {spot*(1+pi_ir)/(1+pi_us):,.0f}")
# about 5,146,000 IRR per USD
```

That number is not a forecast. It is the rate that keeps relative prices constant if nothing else changes, and it tells you the direction and rough size of the drift you are being paid to accept. In a market where the official rate is a fraction of the market rate, the forward you can actually trade will not be anywhere near it, and that gap is the price of convertibility.

## Why three days

A three-day freeze is not a policy, it is a test. It is short enough to avoid a formal capital-control regime, long enough to break a run, and it produces information: how much is queued at the window, which venues are leaking, and whether the street rate holds.

The mechanics are the same everywhere. When a currency is falling, depositors move balances from local currency into dollars or dollar tokens, and the exchange becomes the pressure valve. Close the valve for seventy-two hours and two things happen: the queue grows, and the price discovery moves somewhere the regulator cannot see, usually a Telegram channel and a cash dealer.

| Day | Typical state | What to watch |
|---|---|---|
| 0 | order published | premium on USDT, if visible |
| 1 | queues build | bank note supply, dealer spreads |
| 2 | street rate diverges | gap between venues |
| 3 | expiry at noon | whether it is extended |
| 4+ | either normalized or extended | the extension is the signal |

A freeze that ends on schedule is a liquidity measure. A freeze that is extended is a policy change wearing a liquidity measure's clothes, and the market prices it accordingly within hours.

The other thing a short freeze does is give the central bank a clean read on flows, because every withdrawal request is now a data point about who wants out and how much. That is useful for the next decision, which is rarely looser.

Do the three-question check on any account that holds a currency you do not spend. If the answer to the withdrawal-limit question is "we can change it", the position is not hedged, it is lent.

## FAQ

**What happened to crypto exchanges in Iran in December?**

Iran's central bank suspended online bank withdrawals at eight crypto exchanges for three days, from Saturday until noon on Tuesday, December 8. The central bank cited regulatory violations without naming the offenses. The affected platforms include AbanTether, Exonix, BitBarg, ArzPlus, Ramzinex, Nipoto, Affex and Iran Exchange.

**What was the rial exchange rate at the time?**

The rial traded at 3,032,000 per dollar on Friday, December 4. That market rate sits far above Iran's official rate, which has been kept well below the market rate for years. The market rate is the number that matters for anyone actually trying to move money.

**Why does a three-day withdrawal freeze matter?**

A three-day freeze is short enough to avoid a formal capital-control regime but long enough to break a run, and it produces information on queued withdrawals and leaking venues. A freeze that ends on schedule is a liquidity measure; one that is extended is a policy change. The extension is the signal to watch.

**Why do people in Iran buy stablecoins instead of holding local currency deposits?**

At 74.5 percent annual inflation, a deposit earning 30 percent is a 25 percent annual loss in real terms. A 74.5 percent inflation rate reduces one unit to 0.573 of its nominal value after twelve months, a 42.7 percent loss. That erosion is the case for dollar tokens, and it is why the government treats the on-ramp as a monetary policy problem.

**Which hedges still work when a currency freezes?**

A local currency forward works in a devaluation but not in a freeze, because settlement is blocked. USD assets held abroad and stablecoins held in self-custody work in both, provided you can exit. The freeze is a reminder that the exit is the part governments control.

## Sources

- [www.coindesk.com](https://www.coindesk.com/)
- [www.iranintl.com](https://www.iranintl.com/en)
