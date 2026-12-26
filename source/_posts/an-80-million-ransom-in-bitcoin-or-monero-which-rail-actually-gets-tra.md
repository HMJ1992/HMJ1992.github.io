---
title: "An $80 Million Ransom in Bitcoin or Monero: Which Rail Actually Gets Traced"
date: 2026-12-08 09:42:10
updated: 2026-12-08 09:42:10
tags:
  - bitcoin
categories:
  - Crypto & Web3
keywords: "ransomware, monero, bitcoin, an 80 million ransom in bitcoin or monero which rail actually gets tra"
description: "An $80 million demand in Bitcoin or Monero is a choice about the cash-out rather than the coins, and the cash-out is where large ransoms get recovered"
cover: /img/covers/78ce13fc.webp
abbrlink: 78ce13fc
---
*

The Monero option in an eighty million dollar ransom demand is not about hiding the coins, it is about hiding the cash-out, and the cash-out is where nearly every large crypto extortion has failed.

Decrypt reported on 7 December that Nestlé is investigating a possible incident after hackers demanded $80 million in Bitcoin or Monero to keep stolen internal data private. The attack is attributed to a group called Emperador, also blamed for last month's Holcim hack, and it follows a Roche incident earlier in the month. Swiss-listed industrial firms are being worked through in sequence.

The pairing of the two currencies is the part worth reading closely. Bitcoin is the liquid rail: deep order books, thousands of venues, and a public ledger that anyone can walk. Monero is the private rail: ring signatures, stealth addresses, and confidential amounts, which means an outside observer cannot see who was paid or how much. An extortion crew that offers both is offering the victim a choice between a payment that can be followed and a payment that cannot be converted easily.

That choice is not really about the coins. It is about where the money stops being crypto.

## What the ledger gives away

Bitcoin's traceability is a property of the ledger rather than of the asset, and it has three parts.

Every transaction is public and permanent. [Address clustering heuristics](/posts/0cbd2185/) link inputs that are spent together, so a wallet that consolidates is a wallet that announces its own boundaries. Timing correlations link an on-chain payment to an off-chain event, which is why a ransom demand that names a deadline produces a very narrow window. And the deposit addresses at exchanges are the choke point: converting a large balance into a bank transfer requires a venue with know-your-customer obligations, and those venues cooperate.

The 2021 Colonial Pipeline case is the clean illustration. Roughly $4.4 million in Bitcoin was paid, and US authorities recovered a substantial part of it by following the coins to a wallet whose private key they obtained. The payment did not stay anonymous for long.

## Where Monero differs, and where it does not

| Property | Bitcoin | Monero |
|---|---|---|
| Ledger visibility | Full, public, permanent | Amounts and recipients hidden by default |
| Sender ambiguity | None without heuristics | Ring signatures, plausible deniability by design |
| Address reuse | Visible | Stealth addresses, one per output |
| Liquidity for $80M | Deep, several venues | Thin, few regulated venues |
| Conversion choke point | Exchange KYC at deposit | Exchange KYC at deposit, plus OTC |
| Historical recovery | Colonial Pipeline, partial clawback | Rare, but the cash-out still touches banks |

The last row is the one people misread. Monero hides the transfer, not the conversion. To turn eight figures of Monero into something you can spend on equipment, lawyers, or a house, you need a counterparty, and counterparties who handle eight figures are either regulated or criminal. Regulated ones file reports. Criminal ones take a large cut and are, by construction, the people most likely to be arrested.

There is also a liquidity argument that gets ignored. An $80 million Monero position is large relative to the market's daily depth, which means selling it moves the price against you and leaves a visible trace in the order book even when the chain does not.

## How a payment actually gets followed

Chain analysis on a Bitcoin ransom payment is not magic. It is bookkeeping, and the first pass can be done with a [public API](/posts/3b8e1d07/) and forty lines of Python.

```python
import json, urllib.request

API = "https://blockstream.info/api"

def get(path):
    with urllib.request.urlopen(f"{API}{path}", timeout=30) as r:
        return json.load(r)

def walk(addr, hops=4, min_sat=100_000):
    """Follow outputs forward, printing where value goes."""
    frontier = [(addr, 0, None)]
    seen = set()
    while frontier:
        cur, depth, parent = frontier.pop(0)
        if cur in seen or depth > hops:
            continue
        seen.add(cur)
        txs = get(f"/address/{cur}/txs")
        for tx in txs:
            outs = [(o["scriptpubkey_address"], o["value"])
                    for o in tx["vout"] if o.get("scriptpubkey_address")]
            total = sum(v for _, v in outs)
            for a, v in outs:
                if v < min_sat:
                    continue
                share = v / total
                print(f"{'  ' * depth}{tx['txid'][:12]} -> {a[:16]} "
                      f"{v/1e8:.4f} BTC share={share:.2f}")
                if depth < hops:
                    frontier.append((a, depth + 1, cur))

walk("bc1qexampleaddressreplaceme")
```

Three signals come out of that walk. A peel chain, where each hop sends most of the value forward and a small amount to a new address, is the standard laundering shape. A fan-out into many equal-sized outputs is a mixer or a payout batch. A deposit into an address that has received from a known exchange hot wallet is the end of the trail, because the next step requires a subpoena rather than an API.

## What the defender side should do with this

The rail question is a negotiation question, and it is settled long before anyone demands money. A written policy that names which currencies you will not pay, and why, is worth more during an incident than any technical control, because it removes a decision that has to be made in a room full of lawyers at two in the morning.

Three practical points from the public record. Paying does not reliably stop a leak; the Holcim case and the Emperador attribution suggest a crew working a list rather than a one-off. A single payment address is a gift to investigators and a liability to you, since it ties every future demand to the same cluster. And the negotiation channel itself is evidence: keep it, timestamp it, and do not move it to a platform that deletes messages.

If you run infrastructure that could be the entry point, the useful work is boring. Inventory what is reachable from the internet, check whether the management plane of anything you own answers on a public address, and confirm that your backups are not mounted on the same host as the data they protect. Ransom crews pick the target that is cheapest to reach, not the one with the most interesting files.

## The size of the demand, in coins

Ransom demands are quoted in dollars and paid in coins, and the exchange rate at the moment of payment is part of the negotiation. The arithmetic is simple enough to do in advance.

| BTC price | BTC for $80M | What it means for the victim |
|---|---|---|
| $40,000 | 2,000 | more coins to acquire, thinner market |
| $47,500 | 1,684 | the level quoted alongside the Decrypt report |
| $60,000 | 1,333 | fewer coins, easier to source quietly |
| $100,000 | 800 | a single over-the-counter block trade |

That table is derived from the demand, not from any published payment. The point of writing it down is that the coin quantity is not fixed, so a demand denominated in dollars is really a demand for whatever the market will bear on the day, and a crew that accepts either rail is telling you it cares about the dollar value rather than the asset.

## The number to remember

Eighty million dollars is roughly 1,684 BTC at the $47,500 level quoted alongside the Decrypt report, and that is the smallest number in this story. The larger one is the cost of the recovery: rebuilding systems, notifying regulators, and explaining to a board why the file server was reachable from a hotel network.

Write the payment policy now, name the rail you will refuse, and put the person who will make the call on the document. The decision is free today.

## FAQ

**Why would a ransom crew offer both Bitcoin and Monero?**

Offering both rails lets the crew signal it cares about the dollar value rather than the asset, since the demand is quoted in dollars and paid in coins. Bitcoin is the liquid rail with deep order books, while Monero hides amounts and recipients by default. The victim is choosing between a payment that can be followed and one that cannot be converted easily.

**Does Monero make a ransom payment untraceable?**

No. Monero hides the transfer, not the conversion. Turning eight figures of Monero into spendable money requires a counterparty, and counterparties handling that size are either regulated, which means they file reports, or criminal, which means they are the people most likely to be arrested.

**How was the Colonial Pipeline Bitcoin payment recovered?**

Roughly $4.4 million in Bitcoin was paid, and US authorities recovered a substantial part of it by following the coins to a wallet whose private key they obtained. The payment did not stay anonymous for long. Bitcoin's traceability comes from the public permanent ledger, address clustering heuristics, and exchange know-your-customer choke points.

**How much Bitcoin is $80 million at the quoted price?**

At the $47,500 level quoted alongside the Decrypt report, $80 million is roughly 1,684 BTC. The coin quantity is not fixed because the demand is denominated in dollars, so it is really a demand for whatever the market will bear on the day of payment.

**What should a company do before a ransom demand arrives?**

Write a payment policy now that names which currencies you will not pay and why. That written policy is worth more during an incident than any technical control because it removes a decision that otherwise has to be made at two in the morning. Also put the person who will make the call on the document.

## Sources

- [Nestlé and the USD 80 million extortion: what's confirmed and what isn't – HIT B](https://www.hitcommunications.com/en-us/blog/nestle-data-breach-80-million-ransom-notihit)
- [Swiss food maker Nestle probing possible cyberattack after hackers demand US$80](https://www.straitstimes.com/business/swiss-food-maker-nestle-probing-possible-cyberattack-after-hackers-demand-us80-million)
- [Nestlé Says It Was Breached Amid $80 Million Bitcoin Demand](https://finance.yahoo.com/markets/crypto/articles/nestl-says-breached-amid-80-100007174.html)
