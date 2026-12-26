---
title: "23/5 Trading: The Overnight Session Has No Depth"
date: 2026-12-05 10:11:39
updated: 2026-12-05 10:11:39
tags:
  - investing
categories:
  - Investing
keywords: "market-structure, liquidity, orders, 23 5 trading the overnight session has no depth"
description: "Extending the trading day to 23 hours does not extend the liquidity, and the spread you pay at 3 a.m. is the price of the convenience"
cover: /img/covers/42ccadc8.webp
abbrlink: 42ccadc8
---
*

Extending the trading day to 23 hours does not extend the liquidity. The overnight session runs on a thin book with limit-only orders, and the spread you pay at 3 a.m. is the price of the convenience, not a rounding error.

MarketWatch reported this week that Nasdaq and NYSE Arca will add an overnight session, pushing US equity trading to 23 hours a day, five days a week. The framing is access. The engineering problem is that market hours and market depth are two different variables, and only one of them is being extended.

## What 23/5 actually adds

The regular session stays where it is. What changes is the size of the bookend.

| Session | Hours, ET | Venue | Order types | Typical depth |
|---|---|---|---|---|
| Pre-market | 4:00 to 9:30 | exchange and ATS | limit only | thin, widens at 4:00 |
| Regular | 9:30 to 16:00 | all | all | full |
| After-hours | 16:00 to 20:00 | exchange and ATS | limit only | thin, thins further after 18:00 |
| Overnight | 20:00 to 4:00 | new session | limit only | thinnest of the four |

Sixteen of those twenty-three hours are already outside the regular session in some form. The new part is the 20:00 to 04:00 window, and the structural fact about it is that almost nobody who sets a price during the day is awake to defend it.

## Who is on the other side at 3 a.m.

Liquidity is not a property of a venue, it is a property of who shows up. During regular hours the book is populated by market makers with obligations, index funds with flow, and arbitrageurs tying the ETF to the basket. Overnight, most of that goes home.

| Participant | Regular session | Overnight |
|---|---|---|
| Designated market makers | quoting continuously | mostly absent, no obligation |
| Retail flow | routed, often internalized | sparse |
| Institutional algos | active | only scheduled and passive |
| ETF arbitrage | ties price to NAV | nearly shut |
| Futures | open nearly 24h | the actual price discovery venue |

That last row is the one that matters for anyone trading single names overnight. The futures market is where overnight price discovery already happens, and it is deep. Equity overnight sessions inherit their direction from futures and then apply a wide spread on top, which means you are paying a retail spread for a price you could have observed in a much more liquid instrument.

## The spread is the whole cost

A stock with a one cent spread at midday might quote forty cents wide at 2 a.m. On a 200 dollar name that is 20 basis points per round trip, and it is charged twice if you enter and exit overnight.

| Notional | Spread at midday | Spread at 2 a.m. | Round-trip cost, midday | Round-trip cost, overnight |
|---|---|---|---|---|
| $1,000 | 0.01 | 0.40 | $0.20 | $4.00 |
| $10,000 | 0.01 | 0.40 | $2.00 | $40.00 |
| $100,000 | 0.02 | 0.55 | $40.00 | $1,100.00 |

The numbers are illustrative, built from the ratio between a liquid midday quote and a thin overnight quote on a mid-cap. The ratio is the point: overnight cost is not ten percent higher, it is an order of magnitude higher, and it scales with size in a way that a [fixed commission](/posts/ab35df90/) does not.

## Measure it yourself before you use it

Do not take a blog's word for the spread. Pull your own fills and compare the effective spread by hour.

```python
import pandas as pd

df = pd.read_csv("fills.csv", parse_dates=["ts"])
df["hour"] = df.ts.dt.tz_convert("America/New_York").dt.hour
df["eff_spread_bps"] = (df.price - df.mid_at_fill).abs() / df.mid_at_fill * 1e4

print(df.groupby("hour").eff_spread_bps.agg(["count", "median", "mean"]).round(1))
```

Effective spread against the mid at the moment of the fill is the only number that includes your own market impact. Quoted spread tells you what was displayed; effective spread tells you what you paid. Run it for a month and you will have a table that is specific to your names and your sizes, which is worth more than any published average.

If your broker does not give you a mid at fill, use the midpoint of the NBBO timestamped within the same second, and drop the rows where the timestamp gap exceeds 500 ms.

## The order types that survive the night

Overnight sessions are limit-only by design, and that is a feature rather than a restriction. A market order into a book with three levels is a donation.

| Order type | Overnight | Why |
|---|---|---|
| Market | rejected | no continuous quote to fill against |
| Limit | accepted | the only sane instrument |
| Stop | usually rejected | triggers need a trade to fire |
| Stop-limit | venue-dependent | can trigger and never fill |
| Pegged | no | no reference price to peg to |

```text
Rule of thumb for an overnight limit:
  buy  at last close minus 2 x average true range
  sell at last close plus 2 x average true range
  size at 20% of your regular size
```

That is not a strategy, it is a guardrail. The point is that a limit order placed at a price you would be happy to own at is the only kind of order that makes sense in a book that cannot absorb a mistake.

## What does not extend with the session

Settlement, corporate actions and halts all keep their old clocks, and each one can strand an overnight position in a way a regular-session trader never experiences.

| Event | Clock | Overnight consequence |
|---|---|---|
| Settlement | T+1 from trade date | an overnight Friday fill settles Monday |
| Ex-dividend date | set at the open | a buy at 2 a.m. may miss or catch it |
| Split effective date | pre-open | positions adjust while you sleep |
| Trading halt | LULD bands, any session | no auction until the primary opens |
| Margin call | broker's own cutoff | often before the overnight session ends |

The halt row is the sharp one. If a stock trips a limit-up or limit-down band overnight, the overnight session has no reopening auction of its own, and your position waits for the primary market to open. That is a real [overnight gap risk](/posts/f11b1962/) that a limit order does not protect you from, because a limit order that cannot execute is not a hedge.

## What to do with the new hours

If you have no reason to trade overnight, change nothing. The session adds a way to be filled at a bad price, not a way to be filled at a good one.

If you do have a reason, such as reacting to an earnings release or an overseas macro print, trade the instrument that is actually liquid at that hour: the futures contract or the index ETF, where the book is deeper and the spread is tighter. Then, if you must hold the single name, place a limit order sized at a fraction of your normal clip, and accept that it may not fill until 9:31.

Finally, add one line to your trade log: the session the fill happened in. After a quarter you will know whether the extra hours made you money or just made you busier.

## FAQ

**Is overnight stock trading actually more liquid because the market is open longer?**

No. Extending the trading day to 23 hours does not extend the liquidity. The overnight session from 20:00 to 4:00 ET runs on the thinnest book of the four sessions, with limit-only orders, and most market makers, retail flow and ETF arbitrage are absent.

**How much wider is the spread at 2 a.m. than at midday?**

A stock with a one cent spread at midday might quote forty cents wide at 2 a.m. On a 200 dollar name that is 20 basis points per round trip, charged twice if you enter and exit overnight. The article's illustrative table shows $1,000 costing $4.00 round trip overnight versus $0.20 at midday.

**Why are market orders rejected in the overnight session?**

Overnight sessions are limit-only by design. A market order into a book with three levels is a donation, and there is no continuous quote to fill against. Limit orders are the only sane instrument, and stop orders are usually rejected because triggers need a trade to fire.

**Where does overnight price discovery actually happen?**

In the futures market, which is open nearly 24 hours and is deep. Equity overnight sessions inherit their direction from futures and then apply a wide spread on top, so you pay a retail spread for a price you could have observed in a much more liquid instrument.

**Does a limit order protect me from an overnight halt?**

No. If a stock trips a limit-up or limit-down band overnight, the overnight session has no reopening auction of its own and your position waits for the primary market to open. A limit order that cannot execute is not a hedge against that gap risk.

## Sources

- [The New York Stock Exchange | NYSE](https://www.nyse.com/)
- [NYSE and Nasdaq Move to 23-Hour Trading Day: Overnight Session Is An Evolution,](https://www.jonesday.com/en/insights/2026/09/nyse-and-nasdaq-move-to-23hour-trading-day-overnight-session-is-an-evolution-but-not-yet-a-revolution)
