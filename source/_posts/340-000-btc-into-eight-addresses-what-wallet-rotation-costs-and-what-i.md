---
title: "340,000 BTC Into Eight Addresses: What Wallet Rotation Costs and What It Fixes"
date: 2026-12-08 09:49:10
updated: 2026-12-08 09:49:10
tags:
  - bitcoin
categories:
  - Crypto & Web3
keywords: "bitcoin, custody, quantum, 340 000 btc into eight addresses what wallet rotation costs and what i"
description: "Binance moved 340,525 BTC into eight fresh addresses for a few thousand dollars in fees, which removes static key exposure and nothing else"
cover: /img/covers/555eed1b.webp
abbrlink: 555eed1b
---
*

Binance's rotation of 340,000 BTC into fresh addresses cost a few thousand dollars in fees and removes exactly one risk — public keys already published on chain — while leaving the signature scheme that creates the risk untouched.

Decrypt reported on 7 December that Binance moved 340,525.76 BTC, about $15 billion, out of nine cold-storage addresses and into eight new SegWit addresses whose public keys had never appeared on chain, according to Galaxy Research. The exchange had announced a post-quantum strategy the day before, including at least $10 million for research and migration work. One source address held 248,597 BTC, 73 percent of the total. The first transfer was a 0.1 BTC test, followed by eight large moves the next day, the biggest of them 66,000 BTC.

Galaxy traced the source addresses to Binance's 31 October [proof-of-reserves disclosure](/posts/d7da0a7b/), which is [the part that makes the whole exercise auditable](/posts/466162c5/). The coins did not appear from nowhere and they did not go to a mystery counterparty; they moved between addresses the exchange had already published.

## What the move costs

A Bitcoin transaction pays for weight, not for value. A native SegWit input is about 68 virtual bytes, a taproot input about 57.5, and an output is 31 to 43. That means the fee for moving any amount of BTC depends almost entirely on how many unspent outputs you have to spend, and hardly at all on how many coins they hold.

| Inputs | Outputs | vsize (vB) | Fee at 2 sat/vB | Fee at 10 sat/vB | Fee at 50 sat/vB |
|---|---|---|---|---|---|
| 10 | 1 | 742 | 1,484 sat | 7,420 sat | 37,100 sat |
| 50 | 1 | 3,462 | 6,924 sat | 34,620 sat | 173,100 sat |
| 100 | 1 | 6,862 | 13,724 sat | 68,620 sat | 343,100 sat |
| 200 | 1 | 13,662 | 27,324 sat | 136,620 sat | 683,100 sat |
| 500 | 1 | 34,062 | 68,124 sat | 340,620 sat | 1,703,100 sat |

These are derived from the standard input and output sizes, not measured from Binance's transactions. Even at the top of the table and the top feerate, the whole rotation is under a tenth of a bitcoin. At a normal feerate the eight transfers together cost less than the electricity in the room where they were planned.

```bash
# Reproduce the sizing on any transaction you can see
bitcoin-cli getrawtransaction <txid> true | jq '{vsize, weight, fee: .fee}'

# And check what an address reveals about its own key
bitcoin-cli getaddressinfo bc1q...
#   isscript: true/false, solvable, desc  -> witness_v0 / tr() / pkh()
```

## What the rotation does not fix

Bitcoin spends with [ECDSA or Schnorr signatures](/posts/020391e4/) over the secp256k1 curve. A sufficiently capable quantum computer running Shor's algorithm derives the private key from the public key. The address formats Binance moved into — P2WPKH and P2TR — hash the public key, so the key is not on chain until the coins are spent. That is the entire benefit: it removes a static, decades-long exposure and replaces it with an exposure measured in minutes.

The minutes matter. Once a transaction spending from a fresh address enters [the mempool](/posts/88f5687c/), the public key is visible, and an attacker with a fast enough machine would have until confirmation to derive the key and broadcast a competing spend. At ten minute blocks that is a race, not a certainty, and it is a race that gets easier for the attacker as hardware improves.

Binance said as much in its own announcement: there is no public evidence that a quantum computer can break these signatures today, and full resistance requires changing Bitcoin itself. Nine Bitcoin Core developers committed last week to drafting proposals for [post-quantum signatures by the end of January 2027](/posts/b85576da/). Proposals are not activation, and activation is not deployment.

## The exposure number that moved

Galaxy's other figure is the one to write down. The amount of Bitcoin with an exposed public key fell 3.7 percent over the week to below seven million BTC. That is still roughly a third of circulating supply, and most of it is old: pay-to-public-key outputs from the early mining era, addresses that have already spent once, and any wallet that has ever signed a transaction from a reused address.

| Address type | Key on chain | When exposed | Typical holder |
|---|---|---|---|
| P2PK | Always | At creation | 2009–2012 mining outputs |
| P2PKH | On first spend | After any outgoing tx | Legacy wallets, reused addresses |
| P2WPKH | On first spend | After any outgoing tx | Modern wallets, exchanges |
| P2TR | On first spend | After any outgoing tx | Taproot wallets |

The distinction that matters for planning: a [P2PK output is exposed whether or not it has ever moved](/posts/395b410b/), while a P2PKH output is exposed only after it has been spent from. An address that received coins in 2013 and never sent any is in better shape than one that received and sent in 2015.

## The audit you can run on your own wallet

Two commands and a spreadsheet. For each address that holds a meaningful balance, determine the type, whether the key is on chain, and whether the coins have ever moved.

```bash
#!/usr/bin/env bash
# classify every address in a wallet export (one address per line)
while read -r addr; do
  info=$(bitcoin-cli getaddressinfo "$addr" 2>/dev/null) || continue
  desc=$(echo "$info" | jq -r '.desc // "n/a"')
  case "$desc" in
    pkh\(*)      type="P2PKH";;
    wpkh\(*)     type="P2WPKH";;
    tr\(*)       type="P2TR";;
    sh\(wpkh*)   type="P2SH-P2WPKH";;
    *)           type="other";;
  esac
  spent=$(bitcoin-cli listunspent 0 9999999 "[\"$addr\"]" | jq 'length')
  echo "$addr,$type,$spent"
done < addresses.txt > wallet-types.csv
```

Sort that file by balance, and the top of it is your migration list. Move the largest balances to fresh native SegWit or taproot addresses that have never been spent from, and do it [in one transaction per destination](/posts/bea48ae9/) rather than consolidating everything into a single output, because consolidation is what makes the new cluster easy to identify.

Then record the date. A migration is a snapshot, not a state: the coins become exposed again the moment you spend from the new address, and any change output goes to an address whose key you have just published. Use a fresh change address every time — most modern wallets do this by default, and the ones that do not are the ones to replace.

## Why an exchange can do this and a person cannot

The operation is cheap in fees and expensive in preparation. To move a third of a million coins between addresses without touching the market, you need the private keys under a process that two people control, a signed transaction that has been reviewed by someone who did not build it, and a way to verify the destination addresses against a written record rather than a chat message.

The failure mode this prevents is the one that has cost exchanges more than any exploit: a single person constructing a transaction to an address they believe is correct. Every large custody operation has a version of this control, and the public proof-of-reserves disclosure is what makes it checkable from outside. Binance's source addresses were in the October disclosure, which is why Galaxy could attribute the move within a day.

For an individual, the equivalent is a hardware wallet, a written address list, and a test transaction. The amounts are smaller and the process should be the same, because the mistake is identical.

## The order of work

Rotation is cheap and it is not urgent, which is an unusual combination and the reason to do it now rather than during a panic. Pick the three addresses holding the most, verify their type, and move them. Leave a note in the repository saying what you moved, when, and where the new keys live.

The part that is urgent is the signature scheme, and you cannot fix that yourself. What you can do is stop treating "we moved to fresh addresses" as a completed migration, because the exchange that just did it said the same thing in its own announcement: the underlying algorithm is unchanged.

## FAQ

**How much did Binance pay in fees to move 340,000 BTC?**

Transaction fees depend on transaction weight, not the value moved. A native SegWit input is about 68 virtual bytes and an output 31 to 43. Even at 50 sat/vB with 500 inputs, the whole rotation comes in under a tenth of a bitcoin, which is a few thousand dollars.

**Does moving Bitcoin to a fresh address make it quantum-safe?**

No. The move only keeps the public key off chain until the coins are spent. Bitcoin still spends with ECDSA or Schnorr over secp256k1, and a quantum computer running Shor's algorithm could derive the private key from a published one. Full resistance requires changing Bitcoin itself.

**How long is a Bitcoin public key exposed after spending from a fresh address?**

From the moment a spending transaction enters the mempool, the public key is visible, and an attacker has until confirmation to derive the key and broadcast a competing spend. At ten minute blocks that is a race rather than a certainty, and it gets easier for the attacker as hardware improves.

**Which Bitcoin address types have their public key exposed on chain?**

P2PK outputs are exposed from creation, which is why early mining outputs are the oldest exposure. P2PKH, P2WPKH and P2TR keys are exposed only on first spend, so an address that received coins and never sent any is in better shape than one that has spent.

**Can an individual do the same wallet rotation as an exchange?**

Yes, with the same steps at a smaller scale: a hardware wallet, a written address list and a test transaction. Move the largest balances to fresh native SegWit or taproot addresses, one transaction per destination, and use a fresh change address every time.

## Sources

- [bips/bip-0141.mediawiki at master · bitcoin/bips · GitHub](https://github.com/bitcoin/bips/blob/master/bip-0141.mediawiki)
- [604,431 BTC Move to Fresh Addresses Amid Cryptography Threats | Galaxy](https://www.galaxy.com/insights/research/bitcoin-post-quantum-address-migration)
