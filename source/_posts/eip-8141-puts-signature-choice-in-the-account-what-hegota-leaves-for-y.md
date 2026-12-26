---
title: "EIP-8141 Puts Signature Choice in the Account: What Hegota Leaves for You to Do"
date: 2026-12-10 09:50:59
updated: 2026-12-10 09:50:59
tags:
  - ethereum
categories:
  - Crypto & Web3
keywords: "ethereum, quantum, wallets, eip 8141 puts signature choice in the account what hegota leaves for y"
description: "Hegota makes quantum-resistant signatures possible on Ethereum but not automatic, and every existing wallet stays on elliptic curves until moved"
cover: /img/covers/329333e9.webp
abbrlink: "329333e9"
---
*

Hegotá's Frame Transactions make quantum-resistant signatures possible on Ethereum, not automatic — the upgrade changes what an account can accept, and every existing externally owned wallet stays on elliptic-curve signatures until its owner moves it.

The Ethereum Foundation published its position on December 8, and Decrypt reported it the same day. The post declares that "until Ethereum is post-quantum on Mainnet, the EF is in war mode", and moves the target for Hegotá from the second quarter of 2027 to the first. The timetable has now moved twice in three months: in September the protocol team was targeting December 2029 for a quantum-resistant base network, by December 2 the Foundation was arguing for full post-quantum security before the end of 2027, and now the wallet-side upgrade is penciled in for March.

Two things are being conflated in most coverage of this. One is the consensus layer — how validators sign blocks. The other is the account layer — how you prove you own an address. Hegotá addresses the second. The first is still a proposal that has not been scheduled, and the Foundation says a consensus-layer design is expected at an upcoming All Core Devs meeting.

## The timetable, and what each date actually commits to

| Date | Commitment | Status |
|---|---|---|
| September 2026 | Quantum-resistant base network by December 2029 | Superseded |
| December 2, 2026 | Full post-quantum security before end of 2027 | Policy statement |
| December 8, 2026 | Hegotá moved to Q1 2027, previously Q2 | Target, not a confirmed date |
| Within days of Dec 8 | leanSPHINCS and leanXMSS parameters finalized | In progress |
| Next ACD call | Consensus-layer proposal presented | Not scheduled |

Read the right-hand column carefully. Only one row is a commitment with a date attached, and it is the signature parameter finalization. The March 2027 mainnet release is described by the Foundation as a target. Anyone who tells you Ethereum will be quantum-safe in March is reading a target as a schedule.

## What Frame Transactions change, and what they leave alone

Hegotá introduces a feature the Foundation calls Frame Transactions, specified as EIP-8141. The mechanism is that an Ethereum account can define its own transaction verification rules instead of inheriting a fixed signature scheme from the protocol. That is the whole unlock. Once verification is account-defined, a wallet can accept a signature from leanSPHINCS or leanXMSS, both of which are hash-based schemes with no [elliptic-curve assumption to break](/posts/95fb6771/).

What it does not do is migrate anyone. Installing the network upgrade does not change what your existing address accepts, because your existing address was created under the old rules and its owner key is an elliptic-curve key. To get post-quantum protection you have to move your assets into an account that has adopted a new verification rule. That is a user action, performed by a wallet, on a timetable the user controls — which means the migration is a distribution problem, not a protocol problem.

| Address type | What Hegotá gives it | What the owner must do |
|---|---|---|
| Existing EOA with a published public key | Nothing until migrated | Move funds to a Frame Transaction account |
| Existing EOA that has never sent a transaction | Time — the public key is not yet on chain | Migrate before the first outgoing transaction |
| Smart contract account | Can adopt account-defined verification | Upgrade the implementation, if it supports it |
| New account created after Hegotá | Choice of verification rule at creation | Nothing, if the wallet defaults to a PQ scheme |

The second row is the one worth thinking about. An address that has only ever received has never revealed its public key on chain — the key is implied by the signature the first time you spend. That is a real and temporary advantage, and it is why the Foundation's own research argues that exposure is concentrated in old, active address types rather than in the curve itself.

## Sizing your own exposure with one RPC call

You do not need a dashboard to find out which of your addresses are already exposed. An address that has sent at least one transaction has published its public key, and that fact is queryable.

```bash
# eth_getTransactionCount over a public RPC. Non-zero means the public key
# for that address is already on chain and recoverable from a signature.
RPC="https://ethereum-rpc.publicnode.com"
for addr in 0xYOURADDR1 0xYOURADDR2 0xYOURADDR3; do
  n=$(curl -s -X POST "$RPC" -H 'Content-Type: application/json' \
    -d "{\"jsonrpc\":\"2.0\",\"id\":1,\"method\":\"eth_getTransactionCount\",\"params\":[\"$addr\",\"latest\"]}" \
    | python3 -c 'import sys,json; print(int(json.load(sys.stdin)["result"],16))')
  echo "$addr sent=$n"
done
```

Sort the output into three buckets and the migration plan writes itself. Sent-zero addresses are cheap to protect because they have nothing to migrate — you can move them to a post-quantum account before they ever sign. Sent-nonzero addresses with meaningful balances are the work: each one needs a transaction signed with the old key to move the funds, and that transaction is exactly the thing an attacker with a quantum computer would wait for. Sent-nonzero addresses with dust in them are not worth the gas.

```python
# Rough migration cost. Derived from current gas prices you supply, not measured.
addresses_to_migrate = 6
gas_per_transfer = 21000        # plain ETH transfer
gas_price_gwei = 12             # fill in from your own observation
eth_usd = 2400                  # fill in
cost = addresses_to_migrate * gas_per_transfer * gas_price_gwei * 1e-9 * eth_usd
print(f"${cost:.2f} to move {addresses_to_migrate} addresses")
```

The point of running that is to discover that the cost is trivial and the coordination is not. Gas is not the obstacle. Remembering which addresses hold what, and doing it before a deadline you do not control, is the obstacle.

## The part the Foundation has not solved

Frame Transactions solve account-layer signatures. They do not solve the consensus layer, and they do not solve the fact that a validator's signing key is also elliptic-curve.

| Layer | What breaks under a quantum attacker | Where the fix stands |
|---|---|---|
| Account signatures | A forged signature spends your balance | Frame Transactions, target Q1 2027 |
| Consensus signatures | A forged block attestation splits or stalls the chain | Proposal not yet scheduled |
| Mempool and peer identity | Transcript-level forgery and impersonation | Out of scope of both |
| Key derivation and backups | Old keys remain recoverable from chain data | User action, no protocol change |

A quantum attacker who can forge a validator signature does not need your wallet — they can produce blocks. The Foundation is explicit that this is a separate proposal and that it is not scheduled.

There is also a second threat the Foundation flagged in November and repeated in the December post: artificial intelligence advancing cryptanalysis faster than quantum hardware advances. That is a different risk model with a different timeline, and it is the reason the post moves the priority of security ahead of other planned network improvements. An AI system that finds a weakness in a security assumption does not need to be quantum at all.

So the honest summary of Ethereum's quantum posture right now is this. The account layer has a design, a target date, and finalized signature parameters within days. The consensus layer has a meeting scheduled. Everything else is a roadmap.

## What to do with your own keys

Inventory first. Run the transaction-count check against every address you control, label each one by balance and by whether it has signed, and write the migration order down.

```python
# Derived triage. Replace the address list with your own; balances are fetched.
import json, urllib.request

RPC = "https://ethereum-rpc.publicnode.com"
addrs = ["0xYOURADDR1", "0xYOURADDR2"]

def call(method, params):
    req = urllib.request.Request(RPC, json.dumps(
        {"jsonrpc": "2.0", "id": 1, "method": method, "params": params}
    ).encode(), {"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(req))["result"]

for a in addrs:
    sent = int(call("eth_getTransactionCount", [a, "latest"]), 16)
    wei = int(call("eth_getBalance", [a, "latest"]), 16)
    bucket = "exposed-funded" if sent and wei else ("exposed-empty" if sent else "unexposed")
    print(f"{a} sent={sent} eth={wei/1e18:.4f} -> {bucket}")
```

Migrate the empty-but-exposed addresses first because they cost nothing, then the funded ones in descending order of value.

Then check your wallet, not the protocol. The question that decides whether you are protected is not "is Ethereum post-quantum" but "does my wallet support account-defined verification, and does it default to a hash-based scheme". If the answer is no, the March target changes nothing about your exposure, and you should be asking the wallet vendor for a date rather than the Foundation.

## FAQ

**Does Hegotá make my existing Ethereum wallet quantum-safe?**

No. Installing the Hegotá upgrade does not change what your existing address accepts, because that address was created under the old rules and its owner key is an elliptic-curve key. To get post-quantum protection you must move your assets into an account that has adopted a new verification rule. That is a user action performed by a wallet, not something the protocol does for you.

**What are Frame Transactions in EIP-8141?**

Frame Transactions let an Ethereum account define its own transaction verification rules instead of inheriting a fixed signature scheme from the protocol. Once verification is account-defined, a wallet can accept signatures from hash-based schemes like leanSPHINCS or leanXMSS, which have no elliptic-curve assumption to break. The mechanism changes what an account can accept; it does not migrate anyone.

**Which of my addresses are already exposed to a quantum attacker?**

Any address that has sent at least one transaction has published its public key on chain, and that is queryable with eth_getTransactionCount over a public RPC. A non-zero result means the key is already recoverable from a signature. An address that has only ever received has never revealed its public key, which is a real but temporary advantage.

**Does Hegotá also fix quantum risk at the consensus layer?**

No. Frame Transactions address account-layer signatures only. A validator's signing key is also elliptic-curve, and a quantum attacker who can forge a validator signature can produce blocks without needing your wallet. The Foundation says a consensus-layer design is expected at an upcoming All Core Devs meeting, and that proposal is not yet scheduled.

**When will Ethereum be quantum-safe, and is the March 2027 date confirmed?**

The March 2027 mainnet release is described by the Foundation as a target, not a confirmed date. Only one item carries a commitment with a date attached: finalization of the leanSPHINCS and leanXMSS signature parameters within days of December 8. Anyone saying Ethereum will be quantum-safe in March is reading a target as a schedule.

## Sources

- [eips.ethereum.org](https://eips.ethereum.org/EIPS/eip-8141)
- [Ethereum Has a Post-Quantum Plan. Here's What Crypto ...](https://finance.yahoo.com/markets/crypto/articles/ethereum-post-quantum-plan-heres-192002154.html)
