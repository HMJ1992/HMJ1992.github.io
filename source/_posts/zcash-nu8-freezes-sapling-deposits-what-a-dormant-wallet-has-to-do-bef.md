---
title: "Zcash NU8 Freezes Sapling Deposits: What a Dormant Wallet Has to Do Before Mainnet"
date: 2026-12-12 09:55:40
updated: 2026-12-12 09:55:40
tags:
  - privacy
categories:
  - Crypto & Web3
keywords: "zcash, privacy, upgrade, zcash nu8 freezes sapling deposits what a dormant wallet has to do bef"
description: "Zcash NU8 is live on testnet with post-quantum signatures and a Sapling deposit freeze, so a dormant shielded wallet has one week to plan its migration"
cover: /img/covers/6ccaf592.webp
abbrlink: "6ccaf592"
---
*

Zcash's NU8 upgrade went live on public testnet on 11 December with post-quantum signatures, a new transaction format, and a freeze on new deposits into the old Sapling pool. Mainnet is expected next week. If any of your ZEC sits in Sapling, the window to move it without publishing the amount is closing, and the move itself is the thing that reveals it.

Decrypt reported that NU8 activated at height 4,726,000 at 06:13 UTC on Friday, with post-quantum transparent addresses, version 7 transactions, and the Sapling deposit freeze all active. Node operators need zebrad 8.0.0-rc.0 or Zakura 1.9.3 to follow the upgraded test network. Zcash said the mainnet date was still to be determined, while Valar Group co-founder Dev Ojha told CoinDesk the network carrying real ZEC would upgrade the following week.

## What the upgrade actually changes

Bonsai is a hash-based signature scheme for transparent addresses — the ones whose balances and transfers are public, like Bitcoin's. It was unveiled on 3 December by Zakura, a joint effort of Project Tachyon and Valar Group, which said a Ledger hardware wallet could produce a Bonsai signature in about 24 seconds against nearly 11 minutes for an existing standardized alternative. Hash-based signatures are expected to survive quantum attacks that would break the elliptic curve signatures used today.

The transaction format change is the quieter one. Version 7 transactions are what the new signature scheme rides on, and any tooling that parses transactions by version — an indexer, an accounting export, a block explorer clone in a homelab — needs to handle a version it has never seen. That is the sort of change that works in testing and fails on the first unusual input.

The Sapling change is the one with a deadline attached. Deposits into the old shielded pool stop; withdrawals do not. About 2% of all ZEC still sits in Sapling according to a Shielded Labs post that founder Zooko Wilcox amplified, and that post sets out a migration path for exactly this situation.

| Pool | Deposit after NU8 | Withdraw after NU8 | Post-quantum | What a holder should do |
|---|---|---|---|---|
| Transparent, legacy | Yes | Yes | No, until Bonsai addresses are used | Move to a Bonsai address after mainnet |
| Transparent, Bonsai | Yes | Yes | Yes | Destination, not source |
| Sapling (shielded) | No | Yes | No | Withdraw and migrate before you forget |
| Orchard (shielded) | Yes | Yes | Not in this upgrade | Nothing forced |

## The 2% problem is a dormancy problem

Two percent sounds small until you ask who holds it. Coins in Sapling tend to be either recently received or forgotten, and the forgotten ones are the risk: [a wallet restored once in 2021](/posts/c2cc401f/), an exchange withdrawal that went to a shielded address and was never touched again, [a paper backup whose owner reads the news twice a year](/posts/0cbd2185/).

The freeze does not confiscate anything. Withdrawals keep working, which means the coins are not at risk of being stranded by the protocol. What changes is the cost of waiting: a migration after the pool is frozen is still possible, but every migration publishes the amount on-chain by design, so that anyone can verify the balances are sound. Shielded Labs' zero-indexer tool routes migrations through a hub that publishes them in shuffled batches every 60 blocks, about 25 minutes, to stop wallet servers from linking a migration to a user's IP address.

```bash
# How long a batching window is, and how many windows you have before mainnet.
python3 - <<'PY'
block_seconds = 75          # Zcash target block time
batch_blocks = 60           # zero-indexer publish interval
print("batch window:", batch_blocks * block_seconds / 60, "minutes")

# Blocks until a hypothetical mainnet activation, from testnet height today
height_now, activation = 4_726_000, 4_760_000
print("blocks left:", activation - height_now)
print("windows left:", (activation - height_now) // batch_blocks)
PY
```

The arithmetic is not a prediction of the mainnet height. It is the shape of the decision: a fixed number of 25-minute windows, each of which you can use to migrate with IP-linkage protection, and after which the same move still works but with less cover.

## Governance already settled the direction

The coinholder poll that closed on 2 December backed both changes with unusual margins: 99.95% of around 1.63 million ZEC cast supported adopting a SPHINCS-based post-quantum signature scheme for transparent transactions as soon as possible, and 99.99% backed disabling Sapling deposits. When 99.99% of a stake-weighted vote agrees, the remaining argument is about timing, not direction, and holders who disagree are choosing between migrating on their own schedule and migrating under pressure.

That is the practical difference between this upgrade and the usual contentious fork. There is no chain split to watch for, no competing ticker to price, and no reason to wait for clarity. The only open variable is the mainnet date, and the people who know it are saying next week.

## The signature cost lands on hardware wallets

Twenty-four seconds to produce a Bonsai signature is fast for a hash-based scheme and slow for a payment. A transparent spend from a hardware wallet becomes a twenty-four-second press-and-hold, and a wallet that batches many inputs into one transaction signs each input, so the wait multiplies with the number of UTXOs.

This is the trade the design makes deliberately: hash-based signatures are large and slow, and they are the ones that do not fall to a quantum computer. Expect consolidation to become a routine chore, and expect the advice "consolidate when fees are low" to acquire a second meaning, since consolidating also caps the signature count on any one key.

## Testnet first is not ceremony

Two node versions are named as the ones that follow the upgraded network, and that is the whole compatibility surface for an operator: zebrad 8.0.0-rc.0 or Zakura 1.9.3. Running either against the test network for a week exercises the version 7 transaction format against your indexers, your RPC clients and your monitoring before real balances are involved.

The failures that show up in that week are mundane and expensive if deferred. An indexer that rejects an unknown transaction version. A dashboard that silently stops updating because a field changed shape. A backup script that assumes a database schema it has not seen. None of them are protocol bugs, and all of them look like protocol bugs at the moment they happen.

```bash
# Verify which network and version you are actually following.
zebrad --version
curl -s localhost:8232 -X POST -H 'Content-Type: application/json' \
  -d '{"jsonrpc":"1.0","id":"1","method":"getblockchaininfo","params":[]}' \
  | python3 -c 'import json,sys; d=json.load(sys.stdin)["result"]; print(d["chain"], d["blocks"], d["upgradeinfo"] if "upgradeinfo" in d else "")'
```

The second line is the one worth keeping: the chain name tells you whether you are on testnet or mainnet, which is the mistake that turns a rehearsal into an incident.

## What to do before mainnet

Find out where your ZEC actually is. A wallet that shows a balance without telling you which pool it is in is not answering the question; both major wallets expose the pool breakdown, and a shielded balance is either Sapling or Orchard. If it is Sapling, withdraw and re-shield into Orchard, or move to a transparent Bonsai address after activation if you are willing to trade privacy for post-quantum safety.

If you run a node, update now rather than at activation. Following the test network for a week is the cheapest way to find out that your monitoring, your RPC clients, and your backup scripts all survive a version 7 transaction format, and the failure you do not want is discovering that at mainnet height with a wallet that cannot parse blocks.

## FAQ

**What does the NU8 upgrade change for Zcash?**

NU8 activates post-quantum Bonsai signatures for transparent addresses, introduces version 7 transactions, and freezes new deposits into the old Sapling shielded pool. Withdrawals from Sapling still work. Node operators need zebrad 8.0.0-rc.0 or Zakura 1.9.3 to follow the upgraded network. The upgrade went live on public testnet on 11 December, with mainnet expected the following week.

**Can I still withdraw ZEC from Sapling after NU8?**

Yes. The freeze stops new deposits into Sapling, but withdrawals keep working, so the protocol does not strand your coins. What changes is the cost of waiting: a migration after the freeze is still possible, but every migration publishes the amount on-chain by design. Moving before you forget is the practical advice.

**How much ZEC is still in the Sapling pool?**

About 2% of all ZEC still sits in Sapling, according to a Shielded Labs post that founder Zooko Wilcox amplified. Coins there tend to be either recently received or forgotten, and the forgotten ones are the risk. That post sets out a migration path for exactly this situation.

**How long does a Bonsai signature take on a hardware wallet?**

About 24 seconds, according to Zakura, against nearly 11 minutes for an existing standardized alternative. That is fast for a hash-based scheme and slow for a payment. A wallet that batches many inputs into one transaction signs each input, so the wait multiplies with the number of UTXOs.

**What should I do before the Zcash mainnet activation?**

Find out which pool your ZEC is in, since a shielded balance is either Sapling or Orchard. If it is Sapling, withdraw and re-shield into Orchard, or move to a transparent Bonsai address after activation if you will trade privacy for post-quantum safety. If you run a node, update now and follow testnet for a week rather than updating at activation.

## Sources

- [zips.z.cash](https://zips.z.cash/)
- [github.com](https://github.com/ZcashFoundation/zebra)
