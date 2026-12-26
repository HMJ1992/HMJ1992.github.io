---
title: "A Buyback at the Top of the Cycle Retires Fewer Shares Than the Headline"
date: 2026-12-09 10:05:17
updated: 2026-12-09 10:05:17
tags:
  - investing
categories:
  - Investing
keywords: "buybacks, semiconductors, valuation, a buyback at the top of the cycle retires fewer shares than the headli"
description: "A buyback retires shares at the price paid, and memory makers tend to buy most aggressively when their own earnings and multiples peak"
cover: /img/covers/ee76ae3b.webp
abbrlink: ee76ae3b
---
*

A buyback's value depends on the price paid, and memory makers historically buy most aggressively near peak earnings, when their own shares are most expensive. Model the [share count](/posts/253e5ff8/) at three prices before you treat a buyback announcement as a catalyst — the announcement tells you management's confidence, the multiple tells you whether the confidence is being purchased with your capital.

MarketWatch reported this week that Micron is preparing what one analyst called a historic buyback push, with Melius's Ben Reitzes arguing the shares could rise 80% over two years, and noting that "nobody believes it." That disbelief is the interesting part. Buybacks in cyclical semiconductors have a poor record not because managements are dishonest but because the cash arrives exactly when the cycle is hottest and the multiple is widest.

## What a buyback does to the share count

The arithmetic is trivial and almost always mis-stated in headlines. A buyback of a given dollar amount retires a number of shares that depends entirely on the price.

| Buyback size | At $150 | At $200 | At $250 |
|---|---|---|---|
| $5B | 33.3M shares | 25.0M shares | 20.0M shares |
| $10B | 66.7M shares | 50.0M shares | 40.0M shares |
| $20B | 133.3M shares | 100.0M shares | 80.0M shares |

On a base of roughly 1.1 billion shares, a $10 billion program retires 6.1% at $150 and 3.6% at $250. The difference between those two outcomes is not management skill, it is the price at execution. Any EPS accretion estimate that assumes a fixed share reduction without naming a price is a number without a denominator.

## The earnings yield test

Buying back stock is an investment decision, and the return on it is the earnings yield at the price paid — earnings divided by market cap. Compare that with the [after-tax cost of the debt](/posts/f11b1962/) or the opportunity cost of the cash.

| P/E at purchase | Earnings yield | After-tax debt cost at 4% pre-tax | Verdict |
|---|---|---|---|
| 10× | 10.0% | 3.1% | accretive |
| 15× | 6.7% | 3.1% | accretive |
| 20× | 5.0% | 3.1% | marginal |
| 25× | 4.0% | 3.1% | thin |
| 30× | 3.3% | 3.1% | value-destructive |

The comparison assumes a 22% tax rate on interest, which is where the 3.1% comes from. At 30× earnings, a [debt-funded buyback](/posts/ab35df90/) borrows at 3.1% after tax to buy a 3.3% yield — barely positive, and negative the moment the cycle turns and the E in the denominator collapses.

```python
def accretion(net_income, shares, buyback, price, after_tax_debt=0.031):
    retired = buyback / price
    new_shares = shares - retired
    interest = buyback * after_tax_debt
    new_eps = (net_income - interest) / new_shares
    return new_eps / (net_income / shares) - 1

print(f"{accretion(9e9, 1.1e9, 10e9, 200):.2%}")   # EPS lift at $200
print(f"{accretion(9e9, 1.1e9, 10e9, 300):.2%}")   # same, at $300
```

At $200 the program lifts EPS by a few percent. At $300, with the same dollar amount, it lifts less and the interest bill is unchanged — you borrowed the same money to retire a third fewer shares.

## The cyclical trap is the denominator

Memory earnings are not a stable stream. They swing with contract pricing, inventory and capacity additions, and the market capitalises them at a low multiple precisely because the market does not believe the current number persists. A buyback executed at the top of that swing retires shares at a price based on peak earnings, and the shares bought back are worth less when earnings normalise.

This is the mechanism behind the "nobody believes it" line. If the market did believe peak earnings were permanent, the multiple would be higher and the buyback would look expensive. The buyback looks cheap only if you accept the peak as a base, and accepting the peak as a base is the exact error that cyclical buybacks are famous for.

| Signal | What it suggests | Weight in a buyback decision |
|---|---|---|
| Announced authorization size | intent, not execution | low |
| Actual repurchase pace in 10-Q | what management really does | high |
| Capex guidance | capacity additions that hit pricing later | high |
| Inventory days | oversupply forming | high |
| Contract price trend | the earnings base | high |

Watch the 10-Q's actual repurchase table rather than the authorization. Authorizations are announcements; the quarterly cash flow statement shows the shares actually retired and the average price paid. A company that authorizes $20 billion and buys $2 billion a year has made a statement, not a transaction.

## Dilution eats the first tranche

Most large buybacks are not designed to shrink the share count. They are designed to offset stock-based compensation, which issues new shares every quarter. A company that repurchases $2 billion a year and issues $1.6 billion of stock to employees has a net reduction of $400 million, not $2 billion.

| Line | Annual amount | Shares at $200 |
|---|---|---|
| Gross repurchase | $2.0B | 10.0M retired |
| Stock-based comp issued | $1.6B | 8.0M issued |
| Net | $0.4B | 2.0M net retired |

That is 0.2% of the share count a year. The headline said buyback, the balance sheet says dilution management. Look for the diluted share count trend across four quarters; if it is flat while the company reports billions in repurchases, the buyback is a compensation subsidy with a press release.

## Debt-funded versus cash-funded

The distinction matters more than the size. Cash-funded buybacks at a cyclical peak leave the balance sheet thinner right before the trough, when capex commitments are already locked in. Debt-funded buybacks at the peak add a fixed claim on cash flow that has to be serviced through the downcycle.

```bash
# pull the actual numbers rather than the press release
curl -s "https://data.sec.gov/api/xbrl/companyconcept/CIK0000723125/us-gaap/PaymentsForRepurchaseOfCommonStock.json" \
  | jq '.units.USD[] | {end, val}' | tail -12
```

That endpoint returns the reported repurchase cash flows by period, which is the only version of the buyback that happened. Substitute the company's CIK; the path is the same for any US filer.

## What to model instead of the headline

Build three scenarios for the share count two years out: buyback at the current price, at a 30% lower price, and no buyback with the cash held. Assign each a probability based on how the last two cycles actually played out for this company. The spread between the scenarios is your uncertainty about the buyback, and it is usually wider than the spread between your earnings forecasts.

Then decide what you are actually underwriting. If the thesis is HBM pricing staying tight through 2028, the buyback is a second-order detail and the share count barely matters. If the thesis is that the shares are cheap, the buyback is the thesis, and you should be able to state the earnings yield you are buying at and why that earnings level is durable.

Sell-side targets are not inputs to this. An 80% upside case is a price target, not a cash flow, and the buyback that would justify it has to be executed at prices that make the math work. Write down the price at which you would stop wanting the company to buy back stock. If that number is below today's price, the program is already past the point where it adds value.

## FAQ

**How many shares does a $10 billion buyback actually retire?**

A $10 billion buyback retires 66.7 million shares at $150, 50.0 million at $200, and 40.0 million at $250. On a base of roughly 1.1 billion shares, that is 6.1% at $150 and 3.6% at $250. The share reduction depends entirely on the price paid at execution, not on the size of the authorization.

**At what P/E does a debt-funded buyback stop making sense?**

The after-tax cost of debt in the article's comparison is 3.1%, assuming a 22% tax rate on 4% pre-tax interest. At 30× earnings the earnings yield is 3.3%, barely above that cost, and the article calls it value-destructive. At 25× the 4.0% yield is described as thin, and at 20× it is marginal.

**Why do cyclical buybacks have a poor record?**

Memory earnings swing with contract pricing, inventory and capacity additions, and the market capitalizes them at a low multiple because it does not believe the current number persists. A buyback executed at the top of the cycle retires shares at a price based on peak earnings, and those shares are worth less when earnings normalize. The error is accepting peak earnings as a base.

**How do I check whether a buyback is actually shrinking the share count?**

Look at the actual repurchase pace in the 10-Q rather than the announced authorization size. The quarterly cash flow statement shows shares actually retired and the average price paid, and the article weights authorization size as low and actual repurchase pace as high. Also check the diluted share count trend across four quarters: if it is flat while the company reports billions in repurchases, the buyback is mostly offsetting stock-based compensation.

**How much of a buyback goes to offsetting stock-based compensation?**

Most large buybacks are designed to offset stock-based compensation rather than shrink the share count. In the article's example, a company repurchasing $2.0 billion a year while issuing $1.6 billion of stock to employees has a net reduction of $0.4 billion, or 2.0 million shares at $200. That is 0.2% of the share count a year.

## Sources

- [Micron Revenue Growth Soars, Buyback Authorization ...](https://www.wsj.com/business/earnings/micron-revenue-growth-soars-buyback-authorization-boosted-by-36-bill-a03d785e)
- [Micron's Big Stock Buyback Plan Comes With a Catch](https://www.barrons.com/articles/micron-stock-buybacks-0485b94c)
