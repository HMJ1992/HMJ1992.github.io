---
title: "BN254 Is Now Insecure: Which of Your Contracts Actually Depends On It"
date: 2026-12-07 09:46:05
updated: 2026-12-07 09:46:05
tags:
  - ethereum
categories:
  - Crypto & Web3
keywords: "bn254, ethereum, snarks, bn254 is now insecure which of your contracts actually depends on it"
description: "The Ethereum Foundation called BN254 insecure on December 6; here is how to tell from bytecode whether your contracts verify proofs on that curve"
cover: /img/covers/95fb6771.webp
abbrlink: 95fb6771
---
*

The Ethereum Foundation declared BN254 insecure on December 6, and the exposure is not in your wallet — it is in any contract whose funds can only be moved by a BN254 proof. L1 and ordinary ETH balances are unaffected, and the dependency is detectable from bytecode with one regex.

The warning came from Justin Drake and Antonio Sanso on the foundation's blog. BN254, the pairing-friendly curve that Ethereum exposes through three precompiles, "should now be treated as insecure, including against classical, non-quantum attackers." [Tornado Cash users](/posts/80df45d8/) were told to [withdraw calmly over the coming weeks](/posts/e64f5478/), one transaction per deposit, to a fresh address each time. RAILGUN and Privacy Pools also depend on the curve and were pointed at their own teams for guidance. Rollups, bridges and applications using BN254 proofs, on any chain, were told to re-examine their [defence in depth](/posts/2f50482d/).

The sentence that matters for most readers is the one in the middle: Ethereum L1 is not at risk, and ETH and tokens held in ordinary wallets need no action. Consensus runs on BLS12-381, not BN254. Your balance is a state entry, not a proof.

## What the curve actually does

BN254 is a pairing-friendly elliptic curve. It is what makes a SNARK cheap enough to verify inside a block, and it has been in the EVM since 2017 through three precompiles whose gas costs are protocol constants.

| Precompile | Address | Operation | Gas |
|---|---|---|---|
| ecAdd | 0x06 | point addition | 150 |
| ecMul | 0x07 | scalar multiplication | 6,000 |
| ecPairing | 0x08 | pairing check | 45,000 + 34,000 per pair |

Anything that verifies a proof on Ethereum ends up at 0x08. That is the whole reason the dependency is greppable: a contract that verifies BN254 proofs contains a call to that address, and the address has to be pushed onto the stack immediately before the call.

| System | Uses BN254 | Funds at risk | Action |
|---|---|---|---|
| ETH in an EOA | no | none | nothing |
| ERC-20 in a wallet | no | none | nothing |
| Tornado Cash deposit | yes | deposit note | withdraw per EF guidance |
| RAILGUN shielded balance | yes | shielded funds | follow the app's guidance |
| Privacy Pools | yes | deposit | follow the app's guidance |
| Groth16 verifier on L1 | yes | whatever it gates | re-check defence in depth |
| zk rollup validity proof | yes | state finality | check the sequencer's plan |
| Bridge with BN254 verifier | yes | locked assets | treat as elevated risk |

## Finding it in your own bytecode

You do not need a security audit to answer "does this contract verify BN254 proofs". You need the [deployed code](/posts/5cf7aa0c/) and a pattern match for a push of 0x08 followed by a static or regular call.

```python
import json, re, urllib.request

RPC = "https://eth.llamarpc.com"

def code(addr):
    req = urllib.request.Request(RPC, method="POST",
        headers={"Content-Type": "application/json"},
        data=json.dumps({"jsonrpc":"2.0","id":1,"method":"eth_getCode",
                         "params":[addr,"latest"]}).encode())
    return json.load(urllib.request.urlopen(req))["result"]

def bn254_hits(addr):
    b = code(addr)
    # PUSH1 0x08 (6008) ... CALL/STATICCALL (f1/fa) within 40 bytes
    return len(re.findall(r"6008(?:[0-9a-f]{2}){0,40}?(?:fa|f1)", b))

for a in ["0xYourContract1", "0xYourContract2"]:
    print(a, bn254_hits(a))
```

A hit is a lead, not a verdict. Compilers reuse constants, proxies hide the implementation, and some verifiers batch several proofs behind one pairing call. Resolve the implementation address first, trace a real verification transaction, and confirm the call to 0x08 is on the path that releases funds. If you cannot trace it, you do not know.

## Why "L1 is fine" is not the same as "you are fine"

The distinction is between consensus and application logic. [Consensus signs blocks with BLS12-381](/posts/329333e9/), so a break in BN254 does not let anyone rewrite history. Application logic verifies proofs with BN254, so a break there can let someone satisfy a verifier without knowing the witness.

That difference decides who has a problem. If your funds sit behind a proof, the proof is now a weaker lock than it was last week. If your funds sit in an address you control, the proof never mattered.

The foundation's own framing is defence in depth, which is a polite way of saying that a single verifier is now a single point of failure and that systems should assume it can be bypassed. For a rollup, that means the escape hatch has to work without the sequencer. For a bridge, it means the rate limiter and the multisig are now load-bearing rather than decorative.

## The withdrawal window is also a scam window

Any event that tells thousands of users to move funds within weeks produces a second wave of losses that has nothing to do with cryptography. The foundation listed the four rules because they are the ones people break: withdraw to a wallet you control, use a fresh address per withdrawal, never share the note, and only enter a note into an interface you trust. Expect fake sites and fake "recovery services" offering to move a deposit for a fee.

Two operational details are worth writing down before you touch anything. One transaction per deposit means [gas costs scale with the number of deposits](/posts/59ee7c04/), so estimate the total before you start rather than after the third one. And a fresh address per withdrawal means you need somewhere to put the funds that is not itself a contract with the same dependency.

## What to do this week

Run the scan against every contract you have interacted with in the last year, starting with the ones holding value. Pull the list from your own [transaction history](/posts/7a389009/) rather than from memory. For each hit, find out what the proof gates: a withdrawal, a trade, a bridge release, or nothing at all. Then [write down the exit path](/posts/31413d27/) and the date you would use it, because the honest answer for most of these systems is that the exit is the only control you have.

## What a forged proof buys an attacker

A broken curve does not hand someone your keys. It hands them the ability to satisfy a verifier without knowing the witness, and what that is worth depends entirely on what the verifier gates.

In a privacy pool, the verifier is the withdrawal check. Satisfy it without a valid deposit and you can drain other people's notes. In a bridge, the verifier is the release condition, so a forged proof mints unbacked assets on the far side. In a rollup, the verifier is the state transition check, which means a forged validity proof could finalize a state nobody computed correctly, and the escape hatch becomes the only way out for users.

That last case is why the foundation's language shifted from "unaffected" to "defence in depth" in the same paragraph. A rollup that relies on a single BN254 verifier and a sequencer that is always up has no fallback if both assumptions fail at once. The systems that survive this month are the ones whose escape hatch does not need the sequencer, whose bridge has a rate limiter, and whose admin keys are not held by one person with a laptop.

If the scan comes back empty, you are done in an hour. If it comes back with three verifiers you had forgotten about, that is exactly the kind of finding that is cheap today and expensive in a month.

## FAQ

**What is BN254 and why is it insecure?**

BN254 is a pairing-friendly elliptic curve that makes SNARKs cheap to verify inside a block, and it has been in the EVM since 2017 through three precompiles. The Ethereum Foundation declared it insecure on December 6, stating it "should now be treated as insecure, including against classical, non-quantum attackers."

**Does the BN254 insecurity affect my ETH or ERC-20 tokens?**

No. Ethereum L1 is not at risk, and ETH and tokens held in ordinary wallets need no action. Consensus runs on BLS12-381, not BN254, and your balance is a state entry rather than a proof. The exposure sits in contracts whose funds can only be moved by a BN254 proof.

**How can I check whether a contract depends on BN254?**

You need the deployed code and a pattern match for a push of 0x08 followed by a static or regular call. The ecPairing precompile at address 0x08 is where anything verifying a proof on Ethereum ends up. A hit is a lead, not a verdict, so resolve the implementation address and trace a real verification transaction.

**Why is a forged BN254 proof dangerous for a bridge or rollup?**

A broken curve does not hand someone your keys; it lets them satisfy a verifier without knowing the witness. In a bridge, a forged proof mints unbacked assets on the far side. In a rollup, it could finalize a state nobody computed correctly, making the escape hatch the only way out for users.

**What should Tornado Cash users do about their deposits?**

They were told to withdraw calmly over the coming weeks, one transaction per deposit, to a fresh address each time. Gas costs scale with the number of deposits, so estimate the total before starting. Never share the note, and only enter it into an interface you trust, since fake sites and fake recovery services will appear.

## Sources

- [Ethereum Says BN254 Curve Is Insecure: What to Do · PlayCISO](https://playciso.com/blog/ethereum-bn254-curve-insecure-tornado-cash)
- [Sixteen Days After Ethereum Foundation Warns BN254 Is Insecure, ZKsync Rushes to](https://finance.biggo.com/news/c8c2b707-3510-44a4-9749-558eced6603a)
