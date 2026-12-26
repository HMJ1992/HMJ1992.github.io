---
title: "Metaplanet's $320M Bitcoin Sale: The mNAV Math Behind Treasury Premiums"
date: 2026-12-06 10:23:37
updated: 2026-12-06 10:23:37
tags:
  - bitcoin
categories:
  - Investing
keywords: "bitcoin, treasury, valuation, metaplanet s 320m bitcoin sale the mnav math behind treasury premiums"
description: "A $320 million bitcoin sale reads as doubt, but below 1 times NAV the same sale is accretive; the ratio, not the headline, decides what the board should do"
cover: /img/covers/8f5c0c4f.webp
abbrlink: 8f5c0c4f
---
*

The Block reports Standard Chartered cut its bitcoin targets through 2030 and that Metaplanet could sell more than $320 million of its BTC. For anyone holding a bitcoin treasury company rather than bitcoin, the number that matters is the premium to net asset value: above 1 the company accretes by issuing shares, below 1 it accretes by selling coins and buying them back.

Treasury companies are a leverage structure dressed as an equity. They hold coins, they have shares, and the ratio between the two is the whole investment case. When the market pays more for a share than the coins inside it are worth, the company can issue new shares, buy more coins, and raise the coins-per-share figure without anyone mining anything. When the market pays less, the machine runs backwards: the cheapest way to add [coins per share](/posts/9d2c5e18/) is to sell coins and retire shares.

A $320 million sale is large enough to be a signal about which way the machine is running.

## The ratio, and why it moves

Net asset value is coins times price. Market capitalisation is shares times price. The ratio between them is the mNAV, and it is the only number that explains a treasury company's behaviour.

| mNAV | What the company should do | What shareholders get |
|---|---|---|
| Above 2.0 | Issue shares aggressively | Accretion per share, dilution of the premium |
| 1.2 to 2.0 | Issue shares when convenient | Modest accretion |
| 0.95 to 1.2 | Nothing | The coin, with corporate overhead |
| 0.7 to 0.95 | Sell coins, buy back shares | Accretion per share, shrinking NAV |
| Below 0.7 | Buy back, or get acquired | Optionality on the discount closing |

The ratio also explains the convertible structures these companies favour. A convertible issued when the premium is high converts into shares at a price above the current one, which means the company sells future equity at a better price than today's. That works while the premium exists and stops working the moment it does not, which is why a target cut from a bank is more dangerous to the equity than to the coin: it compresses the multiple that made the funding cheap.

The middle band is boring and the edges are where the drama is. A company trading at 0.8 that raises money by issuing shares is destroying value per share; a company trading at 0.8 that sells coins to buy shares is creating it. Which one happens depends on the board, the debt covenants, and whether anyone is paying attention.

## Why a sale can be good news

A bitcoin sale by a treasury company is usually read as a loss of faith. It can equally be the correct response to a discount. If the company trades at 0.8 times NAV, selling $320 million of coins and [buying back stock](/posts/ee76ae3b/) with the proceeds retires more NAV than it sells, because each dollar of stock bought back removes $1.25 of market value for $1.00 of coin.

```python
def sale_buyback(nav_usd, mcap_usd, sale_usd):
    shares_value = mcap_usd
    new_nav = nav_usd - sale_usd
    retired = sale_usd / mcap_usd          # fraction of shares retired at current price
    new_mcap = mcap_usd * (1 - retired)
    return {
        "nav_before": nav_usd, "nav_after": new_nav,
        "mcap_before": mcap_usd, "mcap_after": round(new_mcap),
        "coin_per_share_index_before": round(nav_usd / mcap_usd, 3),
        "coin_per_share_index_after": round(new_nav / new_mcap, 3),
    }

print(sale_buyback(nav_usd=3.2e9, mcap_usd=2.56e9, sale_usd=0.32e9))
```

The two index values printed are coins per unit of market cap, which is the thing that compounds for a holder. Before: 1.25. After: 1.286. Slightly more coin per share of market value, from a sale that looked bearish in a headline.

The numbers above are illustrative inputs chosen so the ratio is exactly 0.8; substitute the company's disclosed holdings and share count and the same function gives the real answer.

## The debt side, which decides whether it is a choice

A sale is optional when the balance sheet is equity. It is compulsory when there are [convertibles maturing](/posts/ab35df90/) and no premium to refinance them with. That is the mechanism that turned several treasury companies from accumulators into sellers in the last cycle, and it is visible in the filings long before it is visible in the price.

| Signal | Where to look | What it means |
|---|---|---|
| Convertible maturity within 12 months | Notes to accounts | Refinancing risk |
| mNAV below 1 for a month | Price and NAV | Equity issuance is expensive |
| Interest coverage below 2x | Income statement | Coupon eats the cash |
| Coins pledged as collateral | Risk disclosures | Margin call risk |
| ATM programme suspended | 8-K or equivalent | No demand at current price |

The fourth row is the one that converts a paper discount into a forced sale. Coins pledged against a loan have a liquidation price, and a liquidation price is a fact rather than a narrative.

## What Standard Chartered's cut actually changes

An analyst target is a forecast of the coin, not of the company. Cutting the 2030 target lowers the NAV in the model used to value the equity, which compresses the premium, which in turn removes the accretion that justified the premium in the first place. That loop is why treasury stocks fall faster than bitcoin when targets come down and rise faster when they go up: the mNAV is a confidence multiplier, and confidence is the thing being repriced.

| Event | Bitcoin | Treasury equity |
|---|---|---|
| Spot falls 10% | −10% | −10%, plus multiple compression |
| Target cut | −2% to −5% | −8% to −15% |
| Premium expands to 2x | unchanged | +25% or more |
| Premium collapses to 1x | unchanged | −30% or more |

The rows are the reason the equity is not a substitute for the coin. It is the coin plus a call on the premium, and the premium is worth nothing when funding is tight.

## How to run the check yourself

Three inputs, all public: [coins held](/posts/d7da0a7b/), shares outstanding, and price. Pull them quarterly from the disclosure, not from a tweet, and recompute the ratio. If it has been under 1 for two quarters and the company is still issuing shares, you are being diluted into someone else's fee stream.

```bash
# one line per disclosure: date, coins, market cap in USD, NAV in USD
printf "2026-12-05,%s,%s,%s\n" 30000 2560000000 2550000000 >> ~/nav.csv
awk -F, 'NR>0 {printf "%s coins=%s mnav=%.2f\n", $1, $2, $3/$4}' ~/nav.csv
```

Keep the file append-only and add one line after each quarterly disclosure. The trend across four lines answers a question a single reading cannot: whether the premium is a stable feature of the structure or a phase that has ended. A company that has printed mNAV below 1 for two consecutive quarters and still issues shares is transferring value from holders to the treasury, and the ledger makes that visible in one line per quarter.

A sale of $320 million against a multi-billion-dollar treasury is a 10% shift, not a liquidation. Read it as a statement about the premium, not about bitcoin, and then check whether the premium is still above 1. If it is, expect more share issuance. If it is not, expect more sales, and check the maturity wall before you assume the board has a choice.

## FAQ

**Why would a bitcoin treasury company sell its bitcoin?**

A sale can be the correct response to trading at a discount to net asset value. If a company trades at 0.8 times NAV, selling coins and buying back stock retires more NAV than it sells, because each dollar of stock bought back removes $1.25 of market value for $1.00 of coin. A $320 million sale against a multi-billion-dollar treasury is a 10% shift, not a liquidation.

**What is mNAV and why does it matter?**

mNAV is the ratio of market capitalisation to net asset value, where NAV is coins times price and market cap is shares times price. It is the number that explains a treasury company's behaviour: above 1 the company accretes by issuing shares, below 1 it accretes by selling coins and buying them back. The ratio is the only number that explains a treasury company's behaviour.

**What should a treasury company do at different mNAV levels?**

Above 2.0, issue shares aggressively. Between 1.2 and 2.0, issue shares when convenient. Between 0.95 and 1.2, do nothing and shareholders get the coin with corporate overhead. Between 0.7 and 0.95, sell coins and buy back shares. Below 0.7, buy back or get acquired, giving shareholders optionality on the discount closing.

**Why do treasury stocks fall faster than bitcoin when analyst targets are cut?**

A target is a forecast of the coin, not of the company. Cutting the 2030 target lowers the NAV in the model used to value the equity, which compresses the premium, which removes the accretion that justified the premium. That loop is why the mNAV acts as a confidence multiplier, and confidence is what gets repriced.

**How can I check a treasury company's mNAV myself?**

Three inputs, all public: coins held, shares outstanding, and price. Pull them quarterly from the disclosure, not from a tweet, and recompute the ratio. Keep an append-only file with one line per quarterly disclosure; the trend across four lines shows whether the premium is a stable feature of the structure or a phase that has ended.

## Sources

- [The Block: Bitcoin, Ethereum & Crypto News | Live Prices, Data & Indices](https://www.theblock.co)
- [Metaplanet - Bitcoin Treasury Company](https://metaplanet.jp/en/)
