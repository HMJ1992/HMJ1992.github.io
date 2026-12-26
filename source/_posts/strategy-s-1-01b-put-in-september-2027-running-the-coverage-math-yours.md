---
title: "Strategy's $1.01B Put in September 2027: Running the Coverage Math Yourself"
date: 2026-12-04 10:30:57
updated: 2026-12-04 10:30:57
tags:
  - investing
categories:
  - Investing
keywords: "convertible debt, mstr, liquidity, strategy s 1 01b put in september 2027 running the coverage math yours"
description: "Strategy holds $4.5B of dollar liquidity against a $1.01B put and $1.34B of annual preferred dividends; the share price decides"
cover: /img/covers/4fae3537.webp
abbrlink: 4fae3537
---
*

Strategy's September 2027 test is a liquidity event, not a solvency one: $1.01 billion of converts become puttable while the company holds $4.5 billion of dollar liquidity. The number that decides the outcome is the share price, not the bitcoin price.

CoinDesk reported on December 3 that Strategy holds about $4.5 billion in dollar liquidity after the latest selloff, enough to keep paying [preferred dividends](/posts/a4d2d0f6/) and to cover a bond repayment next September. The company's 852,500 bitcoin were worth about $44.3 billion at the time, and its shares fell 16% to $70 in premarket trading as bitcoin dropped 13% to $52,000 on [quantum-security headlines](/posts/b85576da/).

Read that again and notice what the story is not about. It is not about whether the bitcoin position is underwater, because it is not: 852,500 coins at $52,000 is $44.3 billion against a much lower average cost. It is about whether the company can pay cash to people who have the right to demand it, and whether the equity can be used to raise more before that date.

## The instrument that sets the date

On September 15, 2027, holders of $1.01 billion in convertible notes can require Strategy to repurchase at face value plus accrued interest. That is a put, not a maturity. The distinction is everything: a put is exercised by the holder when the alternative is worse, and the alternative here is holding a note convertible at $183.19 while the stock trades at $70.96.

To convert voluntarily, a holder needs the stock roughly 160% higher than it is now. To take cash, they need to fill in a form. The choice is not close, which is why the market treats September 2027 as a scheduled $1.01 billion outflow rather than as a possibility.

| Item | Amount | Timing |
|---|---|---|
| Convertible notes puttable at face | $1.01 B | Sept 15, 2027 |
| Conversion price | $183.19 | — |
| Share price at the report | $70.96 | Dec 3, 2026 |
| Move needed to reach conversion | ~+158% | — |
| Dollar cash | $0.811 B | now |
| Dollar reserve | $3.72 B | now |
| Total near-term liquidity | $4.5 B | now |
| Preferred dividends, annualized | $1.34 B | ~$112 M/month |
| Convertible interest, annual | $0.034 B | — |

## The cash math

Add up what a stressed year costs. The put takes $1.01 billion. A year of preferred dividends is $1.34 billion. Convertible interest adds $34 million. That is $2.38 billion, which is just over half of today's liquidity, and it leaves $2.1 billion.

```python
put       = 1.01e9
pref_year = 1.34e9
int_year  = 34e6
liq       = 4.5e9

stress = put + pref_year + int_year
print(f"stress year: ${stress/1e9:.2f}B  ({stress/liq:.0%} of liquidity)")
print(f"residual:    ${(liq-stress)/1e9:.2f}B")

# runway on dividends alone, no bitcoin sales, no new issuance
print(f"dividend-only runway: {liq/pref_year:.1f} years")
```

The last line is the one worth internalizing. With no asset sales and no capital raises, $4.5 billion covers about 3.3 years of the current preferred dividend. That is a real cushion and it is also finite, and it shrinks if the dividend rate on new preferred issuance rises.

Note what the math does not include: taxes, operating costs, and any [further buybacks](/posts/ee76ae3b/). Strategy is not a passive holder; it has raised and deployed capital continuously. A coverage ratio computed on today's dividend is a snapshot, not a projection.

## Why the share price is the actual variable

The bitcoin price determines the value of the collateral. The share price determines whether the company can raise equity, and equity is how this structure has been financed.

The mechanism is the premium to net asset value. When the stock trades above the value of its bitcoin per share, [issuing shares](/posts/ab35df90/) is accretive: each new share brings in more dollars than the bitcoin it represents. When it trades below, [issuing shares destroys value per share](/posts/253e5ff8/), and the machine that funded the purchases runs backwards.

At $70 with bitcoin at $52,000, the premium has compressed hard. That is the pressure the CoinDesk piece describes, and it is why a weak share price makes early repayment attractive to bondholders: if the company cannot issue equity to strengthen the balance sheet, the cash on hand becomes the only thing standing behind the put.

```python
btc, coins = 52_000, 852_500
nav = btc * coins
print(f"BTC value: ${nav/1e9:.1f}B")
# per-share NAV needs the share count; pull it from the latest 10-Q
shares = 280e6          # placeholder, replace with the filed number
print(f"NAV/share at ${btc:,}: ${nav/shares:,.2f}")
print(f"premium at $70.96: {70.96/(nav/shares) - 1:+.1%}")
```

Substitute the real share count. The point of the exercise is not the number, it is that you can compute the premium yourself from two public figures and stop guessing about whether dilution is accretive this quarter.

## The dilution spiral arithmetic

If the stock stays at $70 and the company needs dollars, the options are worse than they were at $200. Selling bitcoin to fund a put is a balance-sheet decision that the market reads as a signal. Issuing preferred at a higher rate raises the fixed cost that the coverage ratio is measured against. Issuing common below NAV transfers value from existing holders to new ones.

None of these is fatal at $4.5 billion of liquidity. All of them compound: a higher preferred rate means less runway, less runway means more pressure to sell bitcoin, selling bitcoin means a lower NAV, a lower NAV means a lower share price. The spiral does not need a bankruptcy to hurt equity holders. It only needs the premium to stay negative long enough.

One number summarizes the whole structure: the market capitalization of the equity against the market value of the bitcoin. When that ratio is above one, the company can create dollars by printing shares and every dollar raised buys more bitcoin than the share it diluted. Below one, it cannot, and the only funding left is asset sales and expensive preferred. Watch that ratio weekly; it moves before any filing does, and it is the single input that determines whether the September 2027 put is a manageable payment or the start of a forced liquidation.

That is the asymmetry worth understanding before you take a position in any of these vehicles. The debt holders have a date and a face value. The equity holders have a residual claim on a leveraged bitcoin position, and the leverage is priced in a market that can close for new issuance exactly when the company needs it most.

## What to watch between now and then

Three numbers, all public, all quarterly. The share count, because it tells you whether dilution is still accretive. The dollar reserve line, because it is the only asset that can pay a put without a sale. And the preferred dividend run rate, because it is the fixed cost that the liquidity has to outlast.

Put them in a spreadsheet with the filing date next to each, and recompute the coverage ratio every quarter. If the ratio falls below 2× while the premium is negative, the September 2027 date stops being a scheduling item and becomes the thing that sets the price of everything else. That is the threshold to write down now, while the arithmetic is still boring.

## FAQ

**What happens to Strategy's convertible notes on September 15, 2027?**

On that date, holders of $1.01 billion in convertible notes can require Strategy to repurchase them at face value plus accrued interest. This is a put, not a maturity: holders choose whether to exercise it. Because the notes convert at $183.19 while the stock traded at $70.96, taking the cash is the far more attractive option.

**How much cash does Strategy need to cover the September 2027 put and its other obligations?**

A stressed year costs about $2.38 billion: the $1.01 billion put, $1.34 billion of annualized preferred dividends, and $34 million of convertible interest. Against $4.5 billion of total near-term liquidity, that leaves roughly $2.1 billion. The stress year consumes just over half of current liquidity.

**Why does Strategy's share price matter more than the bitcoin price for the 2027 put?**

The bitcoin price sets the value of the collateral, but the share price determines whether Strategy can raise equity, which is how the structure has been financed. When the stock trades above its bitcoin value per share, issuing shares is accretive. Below that level, new issuance destroys value per share and the funding mechanism runs backwards.

**How long can Strategy cover its preferred dividends using only its dollar liquidity?**

With no asset sales and no capital raises, $4.5 billion of liquidity covers about 3.3 years of the current $1.34 billion annualized preferred dividend. The cushion is real but finite, and it shrinks if the dividend rate on new preferred issuance rises. Taxes, operating costs, and buybacks are not included in that figure.

**What coverage ratio signals that the September 2027 put has become a problem?**

If the coverage ratio falls below 2× while the stock's premium to net asset value is negative, September 2027 stops being a scheduling item and starts setting the price of everything else. Track the share count, the dollar reserve line, and the preferred dividend run rate each quarter, and recompute the ratio from the filings.

## Sources

- [MSTR Stock: Strategy May Have To Cough Up $1 Bil In ...](https://www.investors.com/news/mstr-stock-strategy-convertible-debt-put-option-bitcoin-price/)
- [Strategy: The Digital Credit Framework Changes The ...](https://seekingalpha.com/article/4918868-strategy-the-digital-credit-framework-changes-the-investment-case)
