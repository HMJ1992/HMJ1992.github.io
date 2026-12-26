---
title: "Coins Mined in 2010 Moved This Week: Reading a Sixteen-Year Dormant Spend"
date: 2026-12-06 09:48:37
updated: 2026-12-06 09:48:37
tags:
  - bitcoin
categories:
  - Crypto & Web3
keywords: "bitcoin, utxo, on-chain, coins mined in 2010 moved this week reading a sixteen year dormant spe"
description: "Roughly $414 million of early bitcoin moved after sixteen years, and the output type, fee rate and input count date the signer before anyone names them"
cover: /img/covers/0cbd2185.webp
abbrlink: 0cbd2185
---
*

Roughly $414 million of bitcoin mined in 2010 moved this week for the first time, and The Block reports that most of it is attributed to one early miner rather than Satoshi. The interesting part is not the number, it is that a 16-year-old UTXO is a fingerprint: the age, the output type, and the fee it pays tell you who could have signed it long before anyone names them.

The spend started appearing in mempool data on December 5. At $42,000 a coin, $414 million is about 9,860 BTC, or 197 block rewards at the 50 BTC subsidy that applied until the first halving at block 210,000. Those coins sat through four halvings, two bull markets, and the entire history of custodial exchanges without moving once. Then they moved.

Reading a spend like this is a four-command exercise and it does not require [running a node](/posts/3b8e1d07/). What it requires is knowing which fields to distrust.

## The signature of an old output

Bitcoin's output format changed over time and the change is visible in the transaction itself. Coins from 2009 and 2010 are almost always pay-to-public-key, an [output type](/posts/395b410b/) that puts the full public key in the script and leaves no address in the modern sense. Wallets abandoned P2PK in 2011 in favour of pay-to-pubkey-hash, which is shorter and slightly cheaper to spend. A P2PK output being spent today is therefore a strong age signal before you look at the block height at all.

| Era | Typical output | Spend signature | What it implies |
|---|---|---|---|
| 2009–2010 | P2PK | One signature, no redeem script | Mined by early software, likely solo |
| 2011–2012 | P2PKH | Standard single-sig | Early wallets, key reuse common |
| 2013–2016 | P2PKH, some P2SH | Single-sig, increasing input counts | Exchange era begins |
| 2017–2020 | P2SH, bech32 | SegWit witness | Modern fee management |
| 2021+ | bech32, taproot | Schnorr, script paths | Current defaults |

One protocol detail is worth keeping in view when you read these numbers. A coinbase output cannot be spent until 100 blocks have been mined on top of it, so an early miner's coins were locked for roughly sixteen hours after each block. That does not change the interpretation, but it does explain why early spends tend to arrive in batches: the wallet could not move a block's reward until the chain had advanced, and consolidations therefore cluster around moments when the holder chose to sweep rather than whenever a block was found.

The age of the coins is not the age of the spender. A 2010 output spent in 2026 was signed by whoever held the key in 2026, which may be an heir, a bankruptcy trustee, or a company that bought the wallet file. The chain records the coin's birthday, not the signer's.

## Reading the transaction from a public endpoint

The mempool.space API exposes confirmed transactions and block headers without an account. Fetch the transaction, then walk to the block that created the inputs.

```bash
TX=0000000000000000000000000000000000000000000000000000000000000000
curl -s "https://mempool.space/api/tx/$TX" | jq '{
  txid: .txid,
  block: .status.block_height,
  fee_sats: (.fee // ((.vin | map(.prevout.value) | add) - (.vout | map(.value) | add))),
  ins: (.vin | length),
  outs: (.vout | length),
  out_types: (.vout | map(.scriptpubkey_type) | unique)
}'

# the block that matured these coins
curl -s "https://mempool.space/api/block-height/71000" | jq -r '.'
curl -s "https://mempool.space/api/block/0000000000000000000000000000000000000000000000000000000000000000" \
  | jq '{height, timestamp: .timestamp, ntx: .tx_count}'
```

With a [local node](/posts/d5d67b9d/) the same data comes from `bitcoin-cli getrawtransaction $TX 1` and `getblockheader`. The node is worth the disk if you do this often, because it also gives you the whole input history in one call instead of twenty.

Fee rate is also a proxy for the software. A wallet built in 2010 had no fee estimator because there was no fee market to estimate, and coins spent by one still carry the flat 10,000 satoshi fee of that era or, more often, whatever the modern wallet that imported the key decided. When the fee is round and the input count is one, an imported key is more likely than a preserved wallet file. When the fee rate is competitive and the inputs are many, someone with current tooling did the consolidation.

Two fields matter more than the rest. The fee rate, expressed in satoshis per virtual byte, tells you what the spender expected. A 2010 coin spent at 2 sat/vB is a person who did not check a mempool estimator, or a wallet that predates them. And the number of inputs tells you whether the coins were consolidated. A spend that sweeps 197 separate block rewards into one output is a consolidation, which is a deliberate, planned act rather than a payment.

## Why attribution is a guess with a confidence interval

Attribution to a single early miner rests on a pattern, and the pattern is statistical. Early blocks show a specific nonce distribution and an extraNonce that increments in a particular way, which suggests one operator running a modified client. Researchers named that operator Patoshi and argued it was probably one person. The claim is a clustering argument, and clustering arguments have error rates.

| Evidence | Supports | Weakness |
|---|---|---|
| Identical nonce scanning pattern | Same mining software | One operator can run several clients |
| extraNonce increment | Sequential block discovery | Pool software mimics it |
| Coinbase payout to a reused P2PK key | Same wallet | Keys get sold and inherited |
| Spend timing clustering | Same holder | Coordinated custodians look identical |

Applying that to a 2026 spend gives you a probability, not a name. The Block's reporting reflects the consensus reading: most of the movement is one early miner, not Satoshi. The consensus reading is the right prior, and it is still a prior.

The practical value of the attribution is smaller than the practical value of the mechanics. A UTXO that has not moved in sixteen years and then moves is a signal about supply, and supply signals are what you can trade on. Whether the key belonged to a person, an estate, or a fund is a story you can only lose money on.

## What you should take from the move

Three things transfer to your own holdings. First, coin age is public. If you have held since 2013, anyone watching the chain knows it, and a future spend links your old identity to your new one unless you are careful about change addresses. Second, consolidation is visible. Sweeping many small UTXOs into one output reduces your future fee exposure and permanently records that all those coins had one owner. Third, the fee you pay when you finally move is a statement about your assumptions: old coins moved at old fee rates are a tell.

```bash
# what your own wallet looks like from outside, before you spend anything
ADDR=bc1q...
curl -s "https://mempool.space/api/address/$ADDR" \
  | jq '{funded: .chain_stats.funded_txo_sum, spent: .chain_stats.spent_txo_sum,
         utxos: (.chain_stats.funded_txo_count - .chain_stats.spent_txo_count)}'
```

If that count comes back above fifty, your next spend is a consolidation whether you call it one or not, and you should decide the fee rate and the change strategy before the network decides them for you. Run the call on every address you control this week, write the UTXO counts down, and pick the two that need consolidation at the next quiet mempool rather than the next panic.

## FAQ

**How much bitcoin mined in 2010 moved this week?**

About $414 million worth, which is roughly 9,860 BTC at $42,000 a coin, or 197 block rewards at the 50 BTC subsidy. The Block reports that most of the movement is attributed to one early miner rather than Satoshi. The coins had sat through four halvings and two bull markets without moving once.

**How can you tell old bitcoin from the transaction itself?**

Coins from 2009 and 2010 are almost always pay-to-public-key outputs, which put the full public key in the script and leave no address in the modern sense. Wallets abandoned P2PK in 2011 for pay-to-pubkey-hash. A P2PK output being spent today is a strong age signal before you look at block height at all.

**Why can't a coinbase reward be spent right away?**

A coinbase output cannot be spent until 100 blocks have been mined on top of it, which locked an early miner's coins for roughly sixteen hours after each block. That is why early spends tend to arrive in batches: the wallet could not move a block's reward until the chain had advanced, so consolidations cluster around moments the holder chose to sweep.

**Does an old coin mean the spender is the original miner?**

No. A 2010 output spent in 2026 was signed by whoever held the key in 2026, which may be an heir, a bankruptcy trustee, or a company that bought the wallet file. The chain records the coin's birthday, not the signer's. Age of the coins is not age of the spender.

**What does the fee rate say about who is spending old coins?**

Fee rate is a proxy for the software. A wallet built in 2010 had no fee estimator because there was no fee market, so those spends often carry the flat 10,000 satoshi fee of that era or whatever the modern wallet that imported the key chose. A round fee with one input suggests an imported key; a competitive rate with many inputs suggests current tooling.

## Sources

- [Dormant Bitcoin Whales Move $343M in 45 Hours](https://www.bitkub.com/en/blog/dormant-bitcoin-whales-move-over-343m-in-45-hour-spree-fCNhNDTCDLzFfEEKmSLyXK)
- [OG Bitcoin Miner Wakes After 15 Years to Move $27M in BTC - Decrypt](https://decrypt.co/384935/og-bitcoin-miner-wakes-after-15-years-to-move-27m-in-btc)
- [Bitcoin OG moves $714M in dormant BTC as reactivation surge continues — TradingV](https://www.tradingview.com/news/cryptobriefing:1abfb6708094b:0-bitcoin-og-moves-714m-in-dormant-btc-as-reactivation-surge-continues/)
