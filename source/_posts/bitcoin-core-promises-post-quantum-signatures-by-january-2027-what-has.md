---
title: "Bitcoin Core Promises Post-Quantum Signatures by January 2027: What Has to Change"
date: 2026-12-04 09:41:57
updated: 2026-12-04 09:41:57
tags:
  - bitcoin
categories:
  - Crypto & Web3
keywords: "bitcoin, post-quantum, utxo, bitcoin core promises post quantum signatures by january 2027 what has"
description: "A proposal deadline is not a migration; PQ signatures are 30 to 60 times larger, and Taproot outputs already expose public keys"
cover: /img/covers/b85576da.webp
abbrlink: b85576da
---
*

Bitcoin Core developers promising post-quantum signature proposals by the end of January 2027 does not mean your coins migrate automatically. The signatures are 30 to 60 times larger than Schnorr, so the hard part is block space and which output types are exposed today, not the cryptography.

CoinDesk reported on December 3 that a group of [Bitcoin Core developers](/posts/3b8e1d07/) committed to delivering post-quantum proposals by the end of January 2027, with the line that matters buried in a quote: making post-quantum signatures available in Bitcoin is their top priority. The same week, US agencies and large technology companies pushed for faster adoption of quantum-resistant standards, and bitcoin fell 13% to $52,000 on the news cycle before recovering part of it.

Two things are being conflated in that reaction. A commitment to publish proposals is a scheduling statement about engineering work. It is not a consensus change, not an activation date, and not a claim that anything is broken this year. What it does tell you is that the shape of the migration is now being decided, and the shape is constrained by arithmetic anyone can check.

## What a proposal by January 2027 does and does not mean

A proposal has to answer four questions before it is worth arguing about: which signature scheme, which output type, how the coins get from old outputs to new ones, and what happens to outputs nobody moves. The first is nearly settled by standards bodies. NIST finalized ML-DSA as FIPS 204 and SLH-DSA as FIPS 205, and those are the two families anyone credible is choosing between.

The second question is the interesting one. Bitcoin has a versioned witness program space, and adding a new output type is the least invasive way to introduce a signature scheme: old nodes see an anyone-can-spend output they do not validate, new nodes enforce the new rules. That is how Taproot arrived, and it is almost certainly how this arrives.

The third and fourth questions are political. A soft fork cannot force anyone to move coins. Coins in vulnerable outputs stay vulnerable, and the only lever is social: exchanges refusing deposits from old output types, wallets nagging, or a flag day that nobody can actually enforce.

## Which coins are exposed today

The exposure is not uniform. What matters is whether a public key is already sitting on chain, because a quantum computer attacking Bitcoin would solve for a private key from a known public key, not from a hash.

| Output type | Public key on chain | Vulnerable before spend | Priority |
|---|---|---|---|
| P2PK (pay to pubkey) | yes, in the output | yes | highest |
| P2PKH, never spent | no, only hash | no | low |
| P2PKH, spent once, address reused | yes, in the spending input | yes | high |
| P2WPKH, never spent | no, only hash | no | low |
| P2WPKH, reused address | yes, in witness | yes | high |
| P2TR (Taproot) | yes, tweaked key in output | yes | highest |
| P2SH multisig, spent | yes, in redeem script | yes | high |

The Taproot row is the one people miss. A P2TR output commits to a tweaked public key directly, so [every Taproot output exposes a key](/posts/395b410b/) from the moment it is created, whether or not it has ever been spent. The same is true of the old P2PK outputs that Satoshi-era miners used, which is why the early coins are always named first in these discussions.

Everything in the low rows becomes high the moment you spend from it with a reused address. Address reuse converts a hash-protected output into a key-exposed one, permanently, in public.

## The size problem is a block-space problem

This is where the migration gets expensive, and where most commentary stops. Post-quantum signatures are large. Compare the numbers, all from the published standards:

| Scheme | Public key | Signature |
|---|---|---|
| ECDSA (secp256k1), DER | 33 B compressed | 71–72 B |
| Schnorr (BIP340) | 32 B x-only | 64 B |
| ML-DSA-44 | 1,312 B | 2,420 B |
| ML-DSA-65 | 1,952 B | 3,293 B |
| ML-DSA-87 | 2,592 B | 4,595 B |
| SLH-DSA-128s | 32 B | 7,856 B |

Witness data costs 1 weight unit per byte, and a block is 4,000,000 weight units. A P2WPKH input with a Schnorr signature is 264 weight units. Swap in ML-DSA-44 and the same input becomes:

```python
def varint(n):
    return 1 if n < 0xfd else 3 if n <= 0xffff else 5

sig, pk = 2420, 1312            # ML-DSA-44
witness = 1 + varint(sig) + sig + varint(pk) + pk
weight = witness + 4 * 41       # 41 non-witness bytes at 4 WU each
print(witness)                  # 3,739 bytes
print(weight)                   # 3,903 WU, versus 264 for Schnorr
print(4_000_000 // weight)      # 1,024 inputs per block
```

Those are derived, not measured: a 14.3× jump in per-input weight, so roughly 1,024 such inputs per block where the current limit fits about 15,000. Consolidating a wallet with 500 UTXOs turns from a cheap housekeeping transaction into a multi-block operation. For an exchange with millions of outputs, the migration is a capacity project measured in months of block space, and it competes with everyone else doing the same thing at the same time.

This is the argument for starting the proposal process now rather than when a quantum computer exists. The migration cost is a function of how many outputs move and how much [block space is available while they move](/posts/d5d67b9d/).

## What you can do before any soft fork

Three actions are worth taking regardless of what gets activated, and none of them require a code change.

Stop reusing addresses. This is the only one that changes your exposure today, because it prevents a hash-protected output from becoming a key-exposed one. Most wallets default to fresh addresses; the reuse usually comes from exchange withdrawal pages and from invoices pasted twice.

```bash
# check whether an address has been used before paying into it
bitcoin-cli getaddressinfo bc1q... | jq '.ismine, .iswatchonly, .labels'
# and on any explorer, confirm tx count == 0 before receiving
```

Inventory what you hold in P2PK and Taproot outputs, because those are the ones a migration has to move first and the ones where a rushed move is most expensive. A single-transaction sweep of a Taproot-heavy wallet at 4,000 weight units per input is not going to fit.

Keep a signed, offline record of which wallet software version produced each address type you hold. When a proposal activates, the wallets that support the new output type on day one will be a short list, and the ones that do not will either refuse to spend or, worse, spend to an old type.

## The decision you can defer

You do not need to move coins in December 2026 because a proposal is due in January 2027. You do need to know which of your coins sit in outputs with an exposed public key, because that set is the one with a deadline attached and the one where the cost of moving is highest. Count them now, while block space is cheap and nobody is queueing.

## FAQ

**Does a January 2027 post-quantum proposal mean my bitcoin will be migrated automatically?**

No. A proposal is a scheduling statement about engineering work, not a consensus change or an activation date. A soft fork cannot force anyone to move coins, so coins in vulnerable outputs stay vulnerable until their owners move them.

**Which bitcoin output types are most exposed to a quantum attacker today?**

Exposure depends on whether a public key already sits on chain. P2PK and P2TR are highest priority, because P2TR commits to a tweaked public key directly, so every Taproot output exposes a key from the moment it is created, spent or not.

**Are unspent P2PKH and P2WPKH outputs vulnerable?**

Not while they remain unspent. Those outputs contain only a hash, and an attacker would need to solve from a known public key. They become high priority the moment you spend from them with a reused address, which permanently exposes a key in public.

**Why are post-quantum signatures a block-space problem rather than a cryptography problem?**

ML-DSA-44 signatures are 2,420 bytes with a 1,312-byte public key, against 64 bytes for Schnorr. A P2WPKH input goes from 264 weight units to about 3,903, so a block fits roughly 1,024 such inputs instead of about 15,000. Consolidating large wallets becomes a multi-block operation.

**What can I do now, before any post-quantum soft fork activates?**

Stop reusing addresses, since that is the only action that changes your exposure today and keeps a hash-protected output from becoming key-exposed. Also inventory what you hold in P2PK and Taproot outputs, and keep a signed offline record of which wallet version produced each address type.

## Sources

- [Nine Bitcoin Core Devs Pledge Post-Quantum Proposals by End of January 2027 — Tr](https://www.tradingview.com/news/cryptonews:87f438702094b:0-nine-bitcoin-core-devs-pledge-post-quantum-proposals-by-end-of-january-2027/)
- [GitHub - bitcoin/bitcoin: Bitcoin Core integration/staging tree · GitHub](https://github.com/bitcoin/bitcoin)
- [FIPS 205, Stateless Hash-Based Digital Signature Standard | CSRC](https://csrc.nist.gov/pubs/fips/205/final)
