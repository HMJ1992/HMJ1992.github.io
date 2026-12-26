---
title: "61 Signatures on One Taproot Address: What the Ledger Flaw Actually Keyed On"
date: 2026-12-12 09:48:40
updated: 2026-12-12 09:48:40
tags:
  - bitcoin
  - security
categories:
  - Crypto & Web3
keywords: "bitcoin, wallets, security, 61 signatures on one taproot address what the ledger flaw actually key"
description: "Ledger's Taproot flaw only reached accounts spent from on app versions below 2.6.0, and the drained addresses all carried dozens of signatures on one key"
cover: /img/covers/020391e4.webp
abbrlink: "020391e4"
---
*

Ledger's advisory is narrower than the headlines and worse than it sounds. Only Taproot accounts that were spent from with a Bitcoin app older than 2.6.0 are in scope, and the addresses that were actually drained all had dozens of signatures on one key. If you ever sent from a `bc1p` address on an old app version, the next address in the same account is not a safe destination.

The Block reported on 11 December that Ledger told users who had sent bitcoin from Taproot addresses using app versions below 2.6.0 to treat the whole account as at risk and move funds that day. Developer Robert Clarke had flagged the issue days earlier after helping people whose Taproot addresses were emptied; in each case, he said, only the Taproot address was taken and balances on other addresses from the same seed phrase were untouched.

## What is in scope and what is not

| Address type | Prefix | In scope | Action |
|---|---|---|---|
| Taproot, spent from on app below 2.6.0 | `bc1p` | Yes, whole account | Update, then move to a new seed |
| Taproot, receive-only | `bc1p` | No | Nothing forced; still update |
| Native SegWit | `bc1q` | No | None |
| Nested SegWit | `3` | No | None |
| Legacy | `1` | No | None |

Ledger's spokesperson told The Block that 2.6.0 was general security hardening, not a patch written for this bug, and that the hardening closed the avenue as a side effect. That matters for how you read the advisory: there is no CVE with a root cause written up, and the safe/unsafe line is drawn by version number and address type rather than by a description of the flaw.

## Signature count is the tell

Galaxy Research's estimate is the most useful number published. It put potential exposure at roughly 1,211 BTC, about 0.006% of supply, and identified around 52,000 addresses where the same address had signed roughly 55 or more inputs before the fix — excluding exchanges and bridges, and counting all signers rather than only Ledger devices.

The realized losses look much smaller and much more specific. Galaxy counted 22 Taproot addresses emptied between 1 and 10 December in a pattern that fits the reports, each having signed 61 or more inputs, for a total of 1.1 BTC that had not moved since.

That gap between 1,211 BTC of exposure and 1.1 BTC of observed loss is the whole story. An address that has signed once is not the same risk as an address that has signed sixty times. Every spend from a Taproot key-path output puts another signature on the same key, and the correlation Galaxy found says the attack got easier as that pile grew. Address reuse is usually framed as a privacy problem; here it is the variable that separated the drained addresses from the rest.

```python
# Classify an exported address list and flag the ones that fit the pattern.
# Input: CSV with address, type, spend_count (from your own wallet export or a block explorer API)
import csv

def risk(addr, spend_count):
    if not addr.startswith("bc1p"):
        return "not taproot, out of scope"
    if spend_count == 0:
        return "receive-only, no signatures"
    if spend_count >= 55:
        return "high: 55+ signatures, move now"
    return "exposed but not in the observed pattern"

with open("addresses.csv") as f:
    for row in csv.DictReader(f):
        print(row["address"], risk(row["address"], int(row["spend_count"])))
```

The threshold is Galaxy's, not Ledger's. Ledger's own line is simpler and stricter: if you spent from `bc1p` on an old app version at all, the account is in scope regardless of how many signatures it carries.

## The migration order matters more than the migration

Ledger's guidance has an order and the order is the part people skip. Update Ledger OS first if needed, then the Bitcoin app to 2.6.0, and only then move funds. Moving funds on an old app version signs the transaction with the same code you are trying to get away from.

For anything beyond the minimum, [move to a new seed](/posts/459e039f/) generated on the updated device. The minimum acceptable action, per Ledger, is a different account or a `bc1q` address — and explicitly not the next address in the same Taproot account. That last point is the one that will catch people who treat address rotation as a fix: a new address in the same Taproot account is still the same account in the advisory's language.

Nano S owners get a narrower instruction, because the device cannot run the newer app: move Taproot funds immediately to a native SegWit account, pay a fee high enough to confirm quickly, [verify the destination on the device screen](/posts/49b01238/), and do not use Taproot on that account again.

Verify the receiving address on the device display, not on the computer. The failure mode this protects against is clipboard replacement, which is the standard move for malware that watches for exactly this kind of hurried migration.

Pay enough fee to confirm in the next few blocks. A migration that sits in the mempool for a day is a migration that is still signed by the old app version and still spendable by whoever has the key material, and the whole point of moving today rather than next week is to close that window while the coins are still there to move.

## Two incidents, one brand, different causes

This lands two months after Ledger began investigating drains from devices bought through a Southeast Asian reseller, with losses estimated in the tens of millions, and a month after it acknowledged the investigation had expanded into the United Arab Emirates and Germany. Those cases involved physical tampering in the supply chain. This one is a software flaw in one app's handling of one address type.

Keeping them apart matters, because the mitigations are unrelated: supply-chain tampering is answered by buying direct and verifying the device's attestation, while this is answered by updating software and rotating keys. A user who conflates them will rotate keys on a tampered device and feel safe.

## The safe list is broader than the at-risk list

Four address types are explicitly out of scope: native SegWit, nested SegWit, legacy, and Taproot accounts that only ever received. That is most wallets in most configurations, and it means the correct response for the majority of Ledger users is to update and stop worrying, not to start moving coins at whatever the mempool charges today.

The group that needs to act is defined by a single historical fact: did this device ever spend from a `bc1p` address while running an app older than 2.6.0. Ledger's own framing is deliberately blunt — treat the whole account as potentially at risk — because the account, not the address, is the unit that shares a key lineage. Someone who has been rotating Taproot addresses for privacy is exactly the person in scope, since rotation produces many addresses under one account and the advisory covers the account.

The recovery phrase being unaffected is worth repeating, because the instinct after any hardware wallet incident is to assume the seed is compromised. It is not: this is a signing-path flaw in an app version, and the seed generated on an updated device is the recommended destination precisely because it is untouched by the flaw.

## What to do this week

Update the app even if you believe you never spent from Taproot, because the cost is a few minutes and the version number is the only reliable record of what your device did. Then export your addresses and count signatures per address; the script above is enough to sort the list.

If you are in scope, move first and investigate second. Ledger's advisory language — treat the whole account as potentially at risk — is the correct posture for a key that has already signed sixty times, and the on-chain record shows that funds taken in this pattern have not moved, which means tracing is possible but recovery is not something to plan around.

## FAQ

**Does the Ledger Taproot flaw affect bc1q or legacy addresses?**

No. Native SegWit (`bc1q`), nested SegWit (`3`), legacy (`1`), and receive-only Taproot addresses are all explicitly out of scope. Only Taproot accounts that were spent from using a Bitcoin app older than 2.6.0 are affected. For most Ledger users, the correct response is to update the app and stop worrying.

**How many signatures put a Taproot address in the observed attack pattern?**

Galaxy Research identified around 52,000 addresses that had signed roughly 55 or more inputs before the fix, and the 22 addresses actually drained between 1 and 10 December had each signed 61 or more inputs. Ledger's own threshold is stricter: any spend from `bc1p` on an old app version puts the whole account in scope, regardless of signature count.

**Can I just move funds to the next address in the same Taproot account?**

No. Ledger explicitly says the next address in the same Taproot account is not a safe destination, because a new address in that account still shares the same key lineage. The minimum acceptable action is a different account or a `bc1q` address; anything beyond that means moving to a new seed generated on the updated device.

**What order should I update and move funds in?**

Update Ledger OS first if needed, then the Bitcoin app to 2.6.0, and only then move funds. Moving funds on an old app version signs the transaction with the same code you are trying to escape. Pay enough fee to confirm within the next few blocks so the migration does not sit in the mempool.

**What should Nano S owners do about Taproot funds?**

The Nano S cannot run the newer app, so owners should move Taproot funds immediately to a native SegWit account, pay a fee high enough to confirm quickly, verify the destination on the device screen, and not use Taproot on that account again. Verifying on the device display protects against clipboard replacement malware during a hurried migration.

## Sources

- [Ledger Urges Affected Users to Move Funds as Signing Flaw Risks Private Keys in](https://thehackernews.com/2026/12/ledger-urges-affected-users-to-move.html)
- [Ledger Taproot Bitcoin and Ordinals Loss Investigation | Hall Attorneys](https://www.hallattorneys.com/investigations/ledger-taproot)
- [Ledger Taproot Flaw: Is Your Ledger Safe? What to Do Now](https://onrampbitcoin.com/knowledge-center/ledger-taproot-flaw-what-to-do)
