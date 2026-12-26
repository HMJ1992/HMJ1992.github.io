---
title: "758 BTC for $34.6 Million: Reverse-Engineering What a Treasury Paid"
date: 2026-12-08 09:56:10
updated: 2026-12-08 09:56:10
tags:
  - bitcoin
categories:
  - Investing
keywords: "bitcoin, treasury, dilution, 758 btc for 34 6 million reverse engineering what a treasury paid"
description: "Strive's 8-K puts its latest purchase near $45,650 per coin, below the mark, and coins per share is what decides whether the purchase helped"
cover: /img/covers/d7da0a7b.webp
abbrlink: d7da0a7b
---
*

Strive's 8-K puts its latest purchase at about $45,650 per coin, below the mark at the time of filing, and that gap — not the headline size of the purchase — is the number shareholders are actually paying for.

The Block reported on 7 December that Strive bought 758 BTC for approximately $34.6 million between 28 November and 6 December, according to an 8-K filed with the SEC that morning. The purchase takes its [treasury](/posts/6ccaf592/) to 44,210 BTC once settled, which the article values at $2.1 billion. That places Strive second among public holders behind Strategy's 853,000 BTC, ahead of Twenty One at 44,035 and Metaplanet at 44,000.

Four numbers, and only one of them is a fact about the company rather than about the market. The coins are a fact. The dollars are a fact. The average price is a division. The $2.1 billion is a mark that moves every time the price does, which means the "discount" implied by the first three is the only part of the story that survives the week.

## The three numbers that matter

| Item | Value | Where it comes from |
|---|---|---|
| Coins acquired | 758 BTC | 8-K, per The Block |
| Cash spent | ~$34.6 million | 8-K, per The Block |
| Average price | ~$45,650 | stated in the filing's summary |
| Total holdings | 44,210 BTC | 8-K plus prior holdings |
| Implied mark | ~$47,500 | $2.1B divided by 44,210 |
| Gap to mark | ~3.9% below | derived |

The 3.9 percent is not alpha. It is what happens when you buy over nine days during a drawdown: the average of your fills sits below the price on the day the filing lands. If the price had rallied instead, the same purchase would show as a premium and nobody would write about it.

## Why a discount on the coins is not a discount for you

The purchase was funded by selling something, and for a treasury company that something is usually equity. Every share issued to buy bitcoin moves the [coins per share](/posts/8f5c0c4f/) down, and the [coins per share](/posts/64bf2b64/) is the only metric that compounds for a holder who is not selling.

So the arithmetic that matters is not dollars per coin. It is coins per share, measured quarter over quarter.

| Scenario | Shares outstanding | BTC held | BTC per share |
|---|---|---|---|
| Before this purchase | 100,000,000 | 43,452 | 0.000435 |
| Funded from cash | 100,000,000 | 44,210 | 0.000442 |
| Funded by 758,000 new shares at $45.65 | 100,758,000 | 44,210 | 0.000439 |
| Funded by 1,000,000 new shares at $34.60 | 101,000,000 | 44,210 | 0.000438 |

Those share counts are illustrative, not Strive's. The pattern is not. Issuing at a price above the coins-per-share value is accretive; issuing below it is a transfer from new holders to old ones, dressed up as growth. The 8-K tells you the coins and the dollars. It does not tell you the [share count](/posts/edc3d0ef/), the issuance price, or whether the cash came from an at-the-market programme, a convertible, or the balance sheet — and those three facts decide whether the purchase helped or hurt the people who already owned the stock.

## What the filing does not say

An 8-K of this type is a disclosure of a completed transaction, not an analysis of it. Four things are usually missing and all four change the conclusion.

Debt. A treasury funded with converts has a maturity date, and the coins are collateral in everything but name. If the price falls through the conversion strike, the equity dilution arrives at the worst possible moment.

Remaining issuance capacity. An at-the-market programme with a billion dollars left on it is a promise to sell more shares, which caps how much the coins per share can rise.

Custody. Who holds the keys, under what arrangement, and whether the coins are pledged. A treasury that cannot prove control of its coins is a claim, not a holding.

Operating business. Strive is not a pure treasury vehicle, which makes the sum-of-parts harder and the comparison to a spot ETF less flattering. If the operating business loses money, the bitcoin is funding it.

## Running the numbers yourself

Ten lines of Python against the last four 8-Ks will tell you more than any analyst note.

```python
import json

filings = [
    {"period": "2026-Q3", "btc": 42400, "shares": 98_500_000, "usd_spent": 0},
    {"period": "2026-Q4a", "btc": 43452, "shares": 99_800_000, "usd_spent": 21_400_000},
    {"period": "2026-Q4b", "btc": 44210, "shares": 100_900_000, "usd_spent": 34_600_000},
]

prev = None
for f in filings:
    per_share = f["btc"] / f["shares"]
    avg_price = (f["usd_spent"] / (f["btc"] - prev["btc"])) if prev and f["btc"] > prev["btc"] else None
    delta = f"{(per_share / prev['btc'] * prev['shares'] - 1) * 100:+.2f}%" if prev else "n/a"
    print(f"{f['period']:9} btc/share={per_share:.6f} change={delta:>7} "
          f"avg_paid={avg_price and round(avg_price)}")
    prev = f
```

Replace the share counts with the real ones from the cover page of each filing and the output becomes a trend line. Two consecutive quarters of falling coins per share is the signal that the treasury is being run for the issuer rather than the holder.

## The premium is an opinion

Market capitalisation divided by the value of the coins gives a multiple, and the multiple is a sentiment reading. When it is above one, holders are paying for management's ability to keep buying and for the story; when it is below one, the market is saying the coins would be worth more outside the company.

That multiple moves on news, liquidity and index inclusion, none of which the company controls. The purchase price does not move at all once the filing is signed, which is why it is the better anchor. If you want to know whether a treasury is creating value, compare the price it pays for coins to [the price the coins are worth](/posts/3bfc77d3/), and compare coins per share to the prior quarter. Everything else is narrative.

There is one more use for the average price: it tells you what management thought the floor was. A company that buys through a drawdown at $45,650 and discloses it the same week is signalling that it expects to be judged on coins accumulated rather than on the mark. That is a bet, and the 8-K is where you can see the entry.

## What to compare it against

The honest benchmark for a treasury company is not another treasury company. It is the thing a holder could buy instead: spot bitcoin, which has no management team, no dilution and no operating losses, and which tracks the coin one for one.

Against that benchmark, a treasury stock has to earn its premium through accretion — issuing equity above coin value, buying below it, or running an operating business that throws off cash. Strive's latest purchase was made below the mark, which is the good half of that equation. The other half is what it issued to pay for it, and that number is on the cover page of the filing rather than in the press coverage.

Pull the 8-K, compute coins per share for the last four quarters, and write the trend down. If it is flat while the holdings grow, the growth belongs to the people who sold you the shares.

## FAQ

**How much did Strive pay per bitcoin?**

Strive paid an average of about $45,650 per coin across the 758 BTC acquired between 28 November and 6 December. That figure comes from the summary in the 8-K filed with the SEC, and it sits roughly 3.9% below the implied mark of about $47,500 at the time of filing.

**Why did the purchase show a discount to the market price?**

Because the buying was spread over nine days during a drawdown, the average of the fills landed below the price on the day the filing was published. Had the price rallied instead, the same purchase would have shown as a premium. The gap is arithmetic, not a sign of anything special.

**What is coins per share and why does it matter more than dollars per coin?**

Coins per share is the BTC held divided by shares outstanding, and it is the only metric that compounds for a holder who is not selling. Issuing shares to buy bitcoin pushes coins per share down. A purchase is accretive only if the shares are issued above the coins-per-share value.

**What does the 8-K leave out that would change the conclusion?**

It does not disclose the share count, the issuance price, or whether the cash came from an at-the-market programme, a convertible, or the balance sheet. Those three facts decide whether the purchase helped or hurt existing holders. Custody arrangements and remaining issuance capacity are also typically absent.

**What should a treasury company be compared against?**

Spot bitcoin, which has no management team, no dilution and no operating losses, and tracks the coin one for one. A treasury stock has to earn any premium through accretion — issuing equity above coin value, buying below it, or running an operating business that generates cash. Everything else is narrative.

## Sources

- [Strive Adds 758 Bitcoin for $34.6 Million, Becomes No. 2 Corporate Holder With Z](https://finance.biggo.com/news/870b079f-ec90-4127-9bb4-9001145b2414)
- [Strive (ASST) Buys 758 Bitcoin For $34.6 Million, Claims No. 2 Public Holder Spo](https://bitcoinmagazine.com/news/strive-asst-buys-758-bitcoin)
- [Strive buys 758 Bitcoin, bringing total holdings to 44,210 BTC — TradingView New](https://www.tradingview.com/news/cryptobriefing:2a7d17c60094b:0-strive-buys-758-bitcoin-bringing-total-holdings-to-44-210-btc/)
