---
title: "Bitcoin's Quantum Exposure Sits in Old Address Types, Not the Curve"
date: 2026-12-07 09:53:05
updated: 2026-12-07 09:53:05
tags:
  - bitcoin
categories:
  - Crypto & Web3
keywords: "bitcoin, quantum, wallets, bitcoin s quantum exposure sits in old address types not the curve"
description: "Saylor says the curve is safe and Espresso says a laptop can shield coins, but your exposure depends on whether your public key is already on chain"
cover: /img/covers/395b410b.webp
abbrlink: 395b410b
---
*

Whether Bitcoin's quantum exposure matters to you depends on one property of your coins, not on the algorithm: is your public key already on chain. Saylor's claim that the cryptography is safe and Espresso's claim that a laptop can shield coins are both about that single fact, and P2PK and taproot outputs are the ones already exposed.

Michael Saylor told The Block this week that Bitcoin's cryptography remains secure against quantum threats, backed an optional "[Quantum Transition](/posts/b85576da/)" rather than a forced migration, and hinted at another Strategy purchase. Separately, a16z-backed Espresso Systems unveiled an experimental method it says lets holders lock coins against future quantum attacks without a network upgrade. Both statements are consistent with the protocol. Neither one tells you anything about your own UTXOs.

## What a quantum attacker actually needs

Shor's algorithm breaks elliptic-curve signatures by recovering a private key from a public key. It does not break hashes, and it does not break Bitcoin's proof of work. So the attack path is narrow: find a public key on chain, derive the private key, sign a spend, take the coins.

The consequence is that exposure is a function of script type. Some outputs publish the key the moment they are created. Others publish only a hash until the moment they are spent, which leaves a window of a few minutes between broadcast and confirmation.

| Script type | On chain at rest | Key revealed | Quantum exposure now |
|---|---|---|---|
| P2PK | full 33 or 65 byte public key | at creation | exposed since 2009 |
| P2PKH | 20 byte hash160 | on spend | safe until spent |
| P2SH | 20 byte script hash | on spend | safe until spent |
| P2WPKH | 20 byte hash160 | on spend | safe until spent |
| P2WSH | 32 byte script hash | on spend | safe until spent |
| P2TR | 32 byte tweaked x-only key | at creation | exposed at rest |

Taproot is the row people get wrong. The output key is a tweaked public key, not a hash of one, so every taproot UTXO publishes a key that a future quantum computer could attack directly. P2PK is the historical version of the same mistake, and it is why the earliest coins are the most exposed coins.

## The $414 million that moved

The Block reported this week that about $414 million of the [earliest mined bitcoin began moving](/posts/0cbd2185/) for the first time, with researchers attributing most of the transfers to a single early miner rather than to Satoshi Nakamoto. Those coins were mined into P2PK outputs, which means their public keys have been visible on chain for fifteen years.

Here is the part that reads backwards until you think about it: moving those coins does not increase their exposure, it reduces it. The keys were already public. Spending them into a fresh P2PKH or P2WPKH address puts the coins behind a hash, and a hash is the one part of the stack that Shor's algorithm does not touch.

That is also the shape of the migration everyone argues about. A "quantum transition" is mostly a [mass consolidation](/posts/555eed1b/) from exposed script types to unexposed ones, executed before the attacker exists, and it has to happen without anyone losing coins to a forged signature in the meantime.

## Espresso's laptop claim, read carefully

Espresso says its method lets holders lock coins against future quantum attacks without a network upgrade. The mechanism is a pre-commitment: coins are sent to an output whose spend condition can be tightened later, so the holder is not racing a quantum computer to move funds at some unknown future date.

Whether that is useful depends on the same table. If your coins are in P2PKH and you have never spent from that address, you are already in the safest available state and a pre-commitment adds little. If your coins are in P2PK or taproot, a lock that can be tightened is worth more than a plan to move later.

## Checking your own wallet

Bitcoin Core can tell you the script type of every output you control. The check takes one loop and produces a list you can act on.

```bash
# scriptPubKey type per unspent output
bitcoin-cli listunspent 0 | jq -r '.[] | [.address, .scriptPubKey] | @tsv' | while IFS=$'\t' read -r addr spk; do
  case "$spk" in
    21*ac|41*ac)        echo "P2PK   $addr";;
    76a914*88ac)        echo "P2PKH  $addr";;
    a914*87)            echo "P2SH   $addr";;
    0014*)              echo "P2WPKH $addr";;
    0020*)              echo "P2WSH  $addr";;
    5120*)              echo "P2TR   $addr";;
    *)                  echo "other  $addr";;
  esac
done
```

Anything printed as P2PK or P2TR is exposed at rest today. Everything else is exposed only during a spend, which is a problem you can defer by not reusing addresses and by not broadcasting a transaction you might want to cancel.

| Wallet situation | Exposure | Reasonable next step |
|---|---|---|
| Old P2PK coins, never moved | high | consolidate to a fresh native segwit address |
| Taproot UTXOs | high | spend to a P2WPKH address when fees are low |
| P2WPKH, address never spent | low | leave it, do not reuse |
| Exchange balance | none of yours | exchange custody is a different risk |
| Coins on a hardware wallet, taproot | high | check the account type, not the device |

## The decision that is actually yours

Saylor's position is that the curve is fine and migration should be optional. Espresso's is that optional migration is too slow and holders should pre-commit now. Both can be true at once, and neither changes what your wallet looks like this morning.

## Why "optional" is doing a lot of work

A quantum-resistant address format cannot be added by a client update. Bitcoin's validation rules are consensus, so a new output type that old nodes would reject needs either a soft fork that reinterprets an existing opcode or a hard fork that splits the network. That is why every serious proposal is framed as optional: the chain keeps accepting the old script types, and holders choose when to move.

The cost of optional migration is that the exposure stays concentrated in the coins that never move, and the coins that never move are disproportionately the oldest and largest. A voluntary transition protects the people who read the announcement and leaves the dormant supply exactly where it is.

| Approach | Consensus change | Who migrates | Failure mode |
|---|---|---|---|
| Optional new address type | soft fork | self-selected holders | dormant coins stay exposed |
| Forced sunset of P2PK | hard fork | everyone | unclaimed coins become unspendable |
| Pre-commitment (Espresso) | none | depositors | depends on the custodian's honesty |
| Do nothing | none | nobody | exposure grows with time |

Saylor's argument is that the first row is enough because the curve is not yet broken and quantum hardware is not yet close. The counterargument is that the migration window has to open before the attacker exists, since the coins that need moving are precisely the ones whose owners are not watching.

Run the loop above, count the P2PK and P2TR lines, and convert the exposed ones to a fresh native segwit address the next time the mempool is quiet. That single action moves your coins from the exposed column to the unexposed one, and it does not require anyone's protocol upgrade, foundation statement, or laptop-sized shield to ship first.

## FAQ

**What makes a Bitcoin UTXO exposed to a quantum attacker?**

A quantum attacker using Shor's algorithm needs a public key on chain to recover the private key. Outputs that publish the full key at creation are exposed at rest, while outputs that publish only a hash stay safe until they are spent. Exposure is therefore a function of script type, not of the signature algorithm itself.

**Which Bitcoin script types are exposed to quantum attack right now?**

P2PK and P2TR are exposed at rest. P2PK outputs publish the full public key at creation, and taproot outputs publish a tweaked x-only key rather than a hash. P2PKH, P2SH, P2WPKH and P2WSH reveal the key only when spent, leaving just a few minutes between broadcast and confirmation.

**Does moving old P2PK coins increase their quantum exposure?**

No, it reduces it. Those coins' public keys have already been visible on chain for fifteen years, so the exposure exists whether or not they move. Spending them into a fresh P2PKH or P2WPKH address puts the coins behind a hash, which Shor's algorithm does not break.

**What is Espresso Systems' method for protecting coins from quantum attack?**

Espresso says its experimental method lets holders lock coins against future quantum attacks without a network upgrade. It works by pre-commitment: coins go to an output whose spend condition can be tightened later, so the holder is not racing a quantum computer to move funds at an unknown future date. It helps most for coins already in P2PK or taproot.

**How do I check which of my Bitcoin outputs are exposed?**

Bitcoin Core can report the script type of every output you control. Running a loop over `bitcoin-cli listunspent` and matching each `scriptPubKey` against the known patterns prints a label per output. Anything listed as P2PK or P2TR is exposed at rest today; everything else is exposed only during a spend.

## Sources

- [Bitcoin Quantum Risk 2027: Addresses Ranked | QuanChain](https://www.quanchain.ai/guides/bitcoin-quantum-risk-assessment-guide)
- [Bitcoin Quantum Readiness: A Guide for Institutional Holders](https://bitcoinsuisse.com/industry-blog/bitcoin-quantum-readiness-institutional-holders)
- [Transaction - Bitcoin Wiki](https://en.bitcoin.it/wiki/Transaction)
