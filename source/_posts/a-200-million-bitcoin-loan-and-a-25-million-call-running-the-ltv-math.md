---
title: "A $200 Million Bitcoin Loan and a $25 Million Call: Running the LTV Math"
date: 2026-12-05 09:43:39
updated: 2026-12-05 09:43:39
tags:
  - bitcoin
categories:
  - Crypto & Web3
keywords: "collateral, margin, bitcoin, a 200 million bitcoin loan and a 25 million call running the ltv math"
description: "A $25 million call on a $200 million bitcoin-backed loan implies a thin buffer, and the liquidation price is a number you can bound yourself from it"
cover: /img/covers/e51ce614.webp
abbrlink: e51ce614
---
*

A $25 million call against a $200 million loan is a 12.5 percent buffer, which tells you more about the loan's structure than any headline will. The disclosure does not state the liquidation price, but the call size and the price at origination are enough to bound it.

CoinDesk reported Friday that Trump Media, which borrowed $200 million from Blockchain.com earlier in the week, was hit with a $25 million margin call as bitcoin slid under $46,000. Reuters had the number first. What follows is not a prediction about that company. It is the arithmetic any bitcoin-collateralized borrower should be able to run on their own position in five minutes.

## The three numbers that define the call

Every collateralized loan has the same skeleton: principal, collateral, and a maintenance threshold. The call arrives when collateral value falls below principal divided by the maximum loan-to-value the lender allows.

| Quantity | Value | Source |
|---|---|---|
| Principal | $200,000,000 | reported |
| Margin call amount | $25,000,000 | reported |
| Bitcoin price at the call | under $46,000 | reported |
| Initial LTV | not disclosed | — |
| Maintenance LTV | not disclosed | — |

Two of the five are missing, which is normal. The useful move is to invert the equation and see which combinations of the missing two are consistent with a $25 million call.

## Bounding the liquidation price

If the call is sized to restore the position to its initial LTV, then the call amount is the gap between the collateral value at the maintenance threshold and the collateral value now. That gives a range rather than a point.

```python
P0 = 200_000_000          # principal
call = 25_000_000
btc_now = 46_000          # price when the call landed

for ltv_max in (0.50, 0.60, 0.65, 0.70, 0.75):
    # collateral value at which the position breaches ltv_max
    collateral_at_breach = P0 / ltv_max
    # if the call tops the position back up to that threshold
    collateral_now = collateral_at_breach - call
    btc_at_origination = collateral_now / (P0 / ltv_max) * btc_now
    print(f"max LTV {ltv_max:.0%}  breach at ${collateral_at_breach/1e6:,.0f}M "
          f" liquidation price ~${collateral_at_breach/ (collateral_now/btc_now)/1:,.0f}")
```

The output is the interesting part. At a 65 percent maximum LTV, the breach point sits near $308 million of collateral, the implied collateral now is $283 million, which at $46,000 per coin is about 6,150 BTC, and the price at which collateral value hits $308 million on that same coin count is roughly $50,000. In other words the call is consistent with a position that was only slightly underwater at the moment it was issued, and a further single-digit percentage move in either direction changes the picture completely.

Those figures are derived, not disclosed. The point is not that 6,150 is the real number. The point is that the call size alone constrains the coin count to a narrow band, and you can check whether a company's public treasury disclosure is consistent with it.

## Why the collateral number is the missing input

A [bitcoin treasury company](/posts/555eed1b/) publishes its holdings monthly, sometimes weekly. It does not publish the lien on those holdings. The gap between "we hold 11,000 BTC" and "6,000 of those are pledged" is where the risk lives, and it is legal to leave it out of a press release.

The check that works is the filing, not the tweet. Look for the credit agreement exhibit, the collateral schedule, and the maintenance LTV covenant. If the lender has discretion to sell collateral or demand additional bitcoin, that sentence is the one that matters, and CoinDesk's earlier piece noted exactly that discretion in this loan.

| Disclosure | Tells you | Usually found in |
|---|---|---|
| Holdings | coin count | monthly update |
| Pledged coins | how much is encumbered | credit agreement exhibit |
| Maintenance LTV | distance to a call | covenant section |
| Lender remedies | whether selling is discretionary | default clauses |
| Rehypothecation | whether coins can be lent out | custody agreement |

Rehypothecation is the one people skip. If the custodian can lend your pledged coins to a market maker, your collateral is simultaneously someone else's short inventory, and a [liquidation cascade becomes self-reinforcing](/posts/49c8c939/).

## The same math on a retail position

[Retail margin on crypto](/posts/c2cc401f/) is the same equation with worse terms. Exchanges typically quote maintenance margin in tiers, and the tier boundary moves as position size grows.

| Position size | Typical maintenance margin | Effective max LTV |
|---|---|---|
| Under $50k | 0.5% | 99.5% |
| $50k to $250k | 1.0% | 99% |
| $250k to $1M | 2.5% | 97.5% |
| Over $1M | 5% to 20% | 80% to 95% |

A 0.5 percent maintenance margin sounds generous until you notice it means a half-percent move liquidates you, and the [liquidation engine sells into the same order book](/posts/88f5687c/) everyone else is selling into. The distance from entry to liquidation is not a risk parameter you get to choose; it is set by the venue.

## What the call actually forces

A margin call is not a liquidation. It is a menu, and the menu has four items with very different consequences for anyone holding the equity.

| Option | Cash cost | Effect on the borrower |
|---|---|---|
| Post more bitcoin | buys coins at spot | dilutes treasury, raises average cost |
| Post cash | uses liquidity | cheapest if cash exists |
| Sell collateral | realizes loss | triggers disclosure, hits NAV |
| Renegotiate | legal fees, time | lender usually wants a bigger buffer |

For a company whose entire equity story is "we hold bitcoin", selling collateral is the option that damages the story most, which is why treasury companies tend to post more coins and announce it loudly. The market reads the choice as a signal about how much dry powder is left, and that signal moves the stock more than the $25 million does.

There is a second-order effect worth pricing. If the collateral is posted to a lender who can rehypothecate, those coins may be lent into the market, and a liquidation by the lender becomes a sale that the borrower never sees on its own books until settlement. CoinDesk noted the lender's discretion to sell collateral or take additional bitcoin. Discretion plus rehypothecation is how a 12.5 percent buffer turns into a cascade.

There is a second cost that never appears in the liquidation math: the borrow rate. At an annualized 8 percent, a position held for three months pays about 2 percent of principal, which is the same order of magnitude as the buffer the venue gives you. Negative carry and thin maintenance margin compound, and the combination is why leveraged crypto positions tend to fail on time rather than on price.

## What to do with this

Pull your own collateralized position, write down principal, coin count, and the venue's maintenance threshold, and compute the price at which the first call fires. If that price is within 20 percent of spot, you are not running a strategy, you are running a countdown.

For a company you hold equity in, read the credit agreement before the treasury update. The coins are the asset. The lien is the risk.

## FAQ

**Why did Trump Media get a $25 million margin call on its $200 million Bitcoin loan?**

The call came as bitcoin slid under $46,000, dropping the value of the loan's collateral below the lender's maintenance threshold. The $25 million call against a $200 million loan is a 12.5 percent buffer. The article notes the disclosure does not state the liquidation price, but the call size and the price at origination are enough to bound it.

**What is the liquidation price implied by the $25 million call?**

The article derives a range rather than a single figure. At a 65 percent maximum LTV, the breach point sits near $308 million of collateral, implying roughly 6,150 BTC at $46,000 per coin and a liquidation price near $50,000. Those figures are derived, not disclosed, and the article stresses that the call size alone constrains the coin count to a narrow band.

**What is the difference between a margin call and a liquidation?**

A margin call is not a liquidation; it is a menu with four options. The borrower can post more bitcoin, post cash, sell collateral, or renegotiate. For a company whose equity story is holding bitcoin, selling collateral damages the story most, which is why treasury companies tend to post more coins and announce it loudly.

**Why is the pledged collateral number the missing input for assessing risk?**

A bitcoin treasury company publishes its holdings but not the lien on those holdings. The gap between holdings and pledged coins is where the risk lives, and it is legal to leave it out of a press release. The article says to check the credit agreement exhibit, the collateral schedule, and the maintenance LTV covenant rather than the tweet.

**How does retail crypto margin compare to a corporate bitcoin-backed loan?**

Retail margin uses the same equation with worse terms. Exchanges quote maintenance margin in tiers, from 0.5 percent under $50k up to 5 to 20 percent over $1M. A 0.5 percent maintenance margin means a half-percent move liquidates you, and the distance from entry to liquidation is set by the venue, not chosen by the trader.

## Sources

- [Trump Media transfers $25 million to cover Blockchain.com ...](https://www.reuters.com/world/trump-media-transfers-25-million-cover-blockchaincom-margin-call-source-says-2026-12-04/)
- [Trump Media reportedly hit by margin call on bitcoin- ...](https://www.coindesk.com/markets/2026/12/04/trump-media-hit-reportedly-hit-by-margin-call-on-bitcoin-backed-usd200-million-loan)
