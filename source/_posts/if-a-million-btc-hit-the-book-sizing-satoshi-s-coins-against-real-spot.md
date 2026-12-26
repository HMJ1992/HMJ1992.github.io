---
title: "If a Million BTC Hit the Book: Sizing Satoshi's Coins Against Real Spot Depth"
date: 2026-12-13 09:51:08
updated: 2026-12-13 09:51:08
tags:
  - bitcoin
categories:
  - Crypto & Web3
keywords: "bitcoin, liquidity, quantum, if a million btc hit the book sizing satoshi s coins against real spot"
description: "A million coins is a supply number, not an impact number. Block weight caps how fast they move and order book depth decides what they cost"
cover: /img/covers/3bfc77d3.webp
abbrlink: "3bfc77d3"
---
*

A million coins is a supply number, not a market-impact number. What the price does depends on how many coins can move in one block and how much bid sits within a few percent of the last trade, and both of those you can look up.

BitGo chief executive Mike Belshe told The Block's The Starting Block podcast on 11 December that the bitcoin market would survive if Satoshi Nakamoto's estimated holdings were ever cracked and liquidated. His phrasing was that it would recover "pretty fast", and that it is unlikely an attacker could break all of the coins at once and dump them together. He also argued for retiring obsolete transaction formats after a migration window, and criticised Bitcoin Core developers for [deferring the post-quantum problem](/posts/b85576da/).

Those are two separate claims and only one of them is testable. "It recovers" is a statement about market depth over weeks. "They cannot dump it all at once" is a statement about block space, and block space is arithmetic.

## The supply number everyone quotes

The commonly cited estimate for Satoshi's holdings is around one million BTC, derived from early mining patterns. Nobody has proven it and nobody can, which is part of why the debate stays philosophical. For sizing purposes the exact figure barely matters: one million against a circulating supply near 20 million is 5% of everything, and 5% of everything does not trade in a day.

The relevant property of those coins is not their size. It is their age and their output type. Many early outputs pay to a public key directly rather than to a hash of one, which means the [public key is already on the chain](/posts/395b410b/). That is the exposure a quantum computer would exploit, and it is why Belshe's point about retiring old formats is about those coins specifically rather than about bitcoin generally.

Belshe's other claim, that an attacker could not crack all of them at once, is doing more work than it looks. Cracking one key does not give you the next, so a theft would be incremental: whoever did it would have to spend time and compute per coin, and would be selling into a market that can see the [coins moving](/posts/555eed1b/). The scenario where a million BTC arrive as one event requires an assumption nobody has argued for, which is that a single machine becomes able to break a million keys in one pass.

## The block ceiling is the real brake

This is where the discussion usually stops being quantitative, and it does not have to. Bitcoin's [block weight limit](/posts/16248f62/) is 4 million weight units, and for a transaction with no witness data the weight is four times its size, so a block holds about 1 million virtual bytes of legacy input data.

| Quantity | Value | Where it comes from |
|---|---|---|
| Block weight limit | 4,000,000 WU | Consensus rule |
| Legacy (non-witness) capacity | ~1,000,000 vB | 4,000,000 / 4 |
| Typical pay-to-pubkey input size | ~113 vB | 36 outpoint + 73 scriptSig + 4 sequence |
| Inputs per block, all-input | ~8,800 | 1,000,000 / 113, derived |
| Blocks per day | 144 | 10-minute target |
| Inputs per day, theoretical ceiling | ~1.27 million | Derived, and unreachable in practice |

So the arithmetic ceiling is that a million separate coins would occupy roughly a full day of blocks containing nothing else. Not a minute. A day, at the theoretical maximum, with every block packed solid and no other transaction in the world getting in. Real blocks run well below the ceiling, and a spend that wants to move a million coins is competing for space with everyone else, which pushes the fee rate up and slows it further.

That is the quantitative version of Belshe's intuition, and it is stronger than his phrasing. An attacker cannot dump a million coins in one block because the block will not hold them. The dump is necessarily a multi-day campaign with visible onchain progress, and a market watching a known set of coins move has days to price the supply in.

```python
# derived, not measured: how long a given spend takes at a given block fill
import math

def blocks_to_move(utxos, input_vbytes=113, block_vbytes=1_000_000,
                   other_tx_share=0.5):
    per_block = math.floor(block_vbytes * (1 - other_tx_share) / input_vbytes)
    return math.ceil(utxos / per_block), per_block

for n in (10_000, 100_000, 1_000_000):
    b, pb = blocks_to_move(n)
    print(f"{n:>9,} inputs -> {pb:,} per block, {b:,} blocks, {b*10/60:.1f} hours")
```

Run it with a realistic `other_tx_share` and the number for a million inputs lands in the range of days, not hours. Every assumption is visible in the call, which is the point of writing it as a function rather than quoting a figure.

## Depth is what sets the price

The block ceiling bounds how fast coins arrive. The [order book](/posts/6de3613a/) bounds what they cost. Those are different numbers and the second one is the one that moves the price.

Spot depth within a few percent of the mid is the quantity to measure, and it is measurable on any exchange that publishes an [order book](/posts/88f5687c/). Pull the book, walk it, and compute the average fill price for a given notional.

```bash
# walk a public order book and price a sale, no API key needed on most venues
curl -s "https://api.exchange.example/api/v3/depth?symbol=BTCUSDT&limit=500" \
 | python3 -c "
import json,sys
b=json.load(sys.stdin)['bids']
rem=500_000_000  # notional to sell, in quote currency
cost=0
for px,qty in b:
    px=float(px); qty=float(qty)
    take=min(rem, px*qty)
    cost+=take; rem-=take
    if rem<=0: break
print('unfilled' if rem>0 else f'avg fill {cost/ (500_000_000/float(b[0][0])):.0f}')
"
```

Two things fall out of that exercise every time. Depth within 2% is small relative to daily volume, often a low single-digit percentage, so a large seller eats through it fast and then trades against resting bids much lower down. And depth is not a constant: it thickens when price is rising and evaporates when it is falling, which is exactly backwards for anyone trying to sell.

The third thing that falls out is that daily volume is the wrong denominator. Reported volume counts every trade, including the ones that never touched the book, and it is inflated by wash trading on venues that do not police it. Depth at a moment is what you can actually sell into, and it is a live number rather than a daily total. When someone says a market can absorb a million coins because daily volume is $30 billion, they have divided a supply figure by a turnover figure and called the result liquidity.

## What to do with the headline

Treat the million-coin story as a supply-overhang scenario with a known schedule, not as a single-day crash risk. Then write down the three numbers that would change your position: the block-space ceiling for the relevant output type, the spot depth within 2% on the venues you would actually use, and the fee rate at which a large spend stops being economic.

The third one is underrated. A spend of a million legacy inputs at a high fee rate pays a fee proportional to 113 vbytes per coin, and that fee is denominated in the same asset being sold. In a fee spike, the sale gets slower and more expensive at the same time, which makes the campaign even more visible.

Do the arithmetic before the headline, with your own numbers, and keep the script. When the story actually lands, the question will be "how much depth is there right now", and the answer will need a fresh pull, not an opinion.

## FAQ

**Would bitcoin survive if Satoshi's million BTC were liquidated?**

The article cites BitGo CEO Mike Belshe, who said the market would recover "pretty fast." That claim is about market depth over weeks rather than a single event. The article treats the scenario as a supply overhang with a known schedule, not a single-day crash risk.

**Why couldn't an attacker dump all the coins in one block?**

Bitcoin's block weight limit is 4 million weight units, and legacy input data is capped at about 1 million virtual bytes per block. At roughly 113 vB per pay-to-pubkey input, a block holds about 8,800 inputs. Moving a million separate coins would take roughly a full day of blocks at the theoretical ceiling, with nothing else in them.

**How long would it take to move a million coins onchain?**

At the theoretical maximum of about 1.27 million inputs per day across 144 blocks, a million coins would occupy roughly a full day of blocks. Real blocks run well below that ceiling, and a large spend competes for space with other transactions. Run with a realistic share of other transactions, the article's script puts a million inputs at days, not hours.

**Why is daily trading volume the wrong way to judge liquidity?**

Reported volume counts every trade, including ones that never touched the order book, and it is inflated by wash trading on venues that do not police it. Spot depth within a few percent of the mid is what a seller can actually sell into. Depth is also live: it thickens when price rises and evaporates when price falls.

**What numbers should I check before reacting to the story?**

The article names three: the block-space ceiling for the relevant output type, spot depth within 2% on the venues you would actually use, and the fee rate at which a large spend stops being economic. The fee point matters because a spend of a million legacy inputs pays a fee proportional to 113 vbytes per coin, denominated in the asset being sold.

## Sources

- [github.com](https://github.com/bitcoin/bips/blob/master/bip-0141.mediawiki)
- [What Is Block Weight? How SegWit Changed Block Size ...](https://scryptwallet.io/glossary/block-weight)
