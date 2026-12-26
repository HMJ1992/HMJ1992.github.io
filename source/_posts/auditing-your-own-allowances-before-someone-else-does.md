---
title: "Auditing Your Own Allowances Before Someone Else Does"
date: 2026-12-04 00:36:03
updated: 2026-12-04 00:36:03
tags:
  - cost
categories:
  - Crypto & Web3
keywords: "contract, allowance, audit, auditing your own allowances before someone else does"
description: "Every live infinite approval is an unauthenticated key to your balance. Enumerate approvals, rank them by contract age, owner type and TVL at risk,…"
cover: /img/covers/56d73ad5.webp
abbrlink: 56d73ad5
---
*

Every live [infinite approval](/posts/873292b4/) is an unauthenticated key to your balance. Enumerate approvals, rank them by contract age, owner type and TVL at risk, and revoke everything you are not actively using. This is a 20-minute job that removes most of the tail risk from ordinary DeFi use.

## Enumerate

Per chain, scan `Approval` events for your address:

```bash
cast logs --from-block 0 --address $TOKEN \
  --topic1 $(cast keccak "Approval(address,address,uint256)") \
  --topic2 $(cast to-bytes32 $ME) --rpc-url $RPC
```

Collect `spender` from `topic3` and the amount from data. Do this per token you have ever touched — approvals live on the token, not the router.

## Rank

| Signal | Worse |
|---|---|
| Amount | 2^256-1 |
| Spender age | newer |
| Spender owner | EOA |
| Spender audit | none |
| Last used | long ago |

An infinite approval to a contract created two weeks ago by an EOA with no audit is the top of the list regardless of amount.

## Revoke

`approve(spender, 0)` per spender. [Batch through a revoker contract](/posts/63d3c41a/) to save gas: one transaction, a loop of zeroing approvals.

```solidity
function revoke(address[] calldata tokens, address spender) external {
    for (uint i; i < tokens.length; ++i)
        IERC20(tokens[i]).approve(spender, 0);
}
```

Some tokens require the allowance to be zeroed before a new approve (USDT-style). Zeroing is always safe for those; `approve(x)` alone reverts.

## Policy that keeps the list short

- Exact-amount approvals for one-off swaps
- Capped approvals (not infinite) for routers used weekly
- Monthly sweep of anything untouched for 60 days
- [Never approve a spender](/posts/e5098697/) you found in a DM or a reply

## The check worth automating

A [nightly job](/posts/f379006d/) comparing `allowance(me, spender)` for every known spender against last night's snapshot, alerting on any increase. An increase you did not initiate is a [compromised key](/posts/459e039f/) or a [phishing signature](/posts/d6047484/) — that alert is worth more than the revocations combined.

## Operating notes

Scan `Approval` events per token, not per router — approvals live on the token contract and a router-only scan misses most of them. Resolve `topic3` into a [spender address](/posts/7eec822b/) and join against creation block for age.

```bash
cast logs --from-block 0 --address $TOKEN \
  --topic1 $(cast keccak "Approval(address,address,uint256)") \
  --topic2 $(cast to-bytes32 $ME)
```

Rank by spender age, then owner type, then amount. An infinite approval to a two-week-old EOA-owned contract outranks a 500 USDC approval to a two-year-old audited router.

## Revoke cheaply

Batch through a revoker contract: one transaction, loop of `approve(spender, 0)`. Some tokens require the zeroing step before any new approve, so zeroing is never wasted.

## The nightly diff

Snapshot every known allowance nightly and alert on any increase you did not initiate. An increase nobody claims is either a [compromised key](/posts/e2b15681/) or a phishing signature, and it is the highest-value alert in the whole audit — the sweep is cleanup, the diff is detection.

## FAQ

**How do I find all the token approvals I've made?**

Scan `Approval` events per token contract, filtering by your address as the owner topic. Approvals live on the token, not the router, so a router-only scan misses most of them. Collect the spender from `topic3` and the amount from the event data, and repeat for every token you have ever touched.

**Which approvals should I revoke first?**

Rank by spender age, then owner type, then amount. An infinite approval to a contract created two weeks ago by an EOA with no audit is the top of the list regardless of amount. Revoke everything you are not actively using.

**How do I revoke multiple approvals without paying gas for each one?**

Batch through a revoker contract: one transaction containing a loop of `approve(spender, 0)` calls across the token list. Zeroing is always safe, and some tokens require the allowance to be zeroed before any new approve, so the zeroing step is never wasted.

**Why does my approve transaction revert on some tokens?**

Some tokens require the existing allowance to be zeroed before a new approve is set. Calling `approve(x)` directly on those reverts. Zeroing with `approve(spender, 0)` first is always safe for those tokens.

**What should I automate in an allowance audit?**

A nightly job comparing `allowance(me, spender)` for every known spender against the previous night's snapshot, alerting on any increase. An increase you did not initiate means a compromised key or a phishing signature. That alert is worth more than the revocations combined — the sweep is cleanup, the diff is detection.

## Sources

- [ERC-20 Allowances: Risks and Controls | Proof of Talk](https://proofoftalk.io/blog/institutional-token-approval-allowances/)
- [ERC20 | OpenZeppelin Docs](https://docs.openzeppelin.com/contracts/5.x/api/token/ERC20)
- [ERC-20 Token Standard | ethereum.org](https://ethereum.org/developers/docs/standards/tokens/erc-20/)
