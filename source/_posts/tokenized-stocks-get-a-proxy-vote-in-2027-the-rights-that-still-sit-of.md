---
title: "Tokenized Stocks Get a Proxy Vote in 2027: The Rights That Still Sit Off-Chain"
date: 2026-12-08 10:03:10
updated: 2026-12-08 10:03:10
tags:
  - investing
categories:
  - Investing
keywords: "equities, proxy-voting, tokenization, tokenized stocks get a proxy vote in 2027 the rights that still sit of"
description: "DTCC and Broadridge will bring proxy voting to tokenized equities in 2027, restoring the first shareholder right a wrapper quietly suspends"
cover: /img/covers/466162c5.webp
abbrlink: 466162c5
---
*

Proxy voting is the first shareholder right to move onchain, and until it does, a tokenized share is a claim on price rather than a claim on the company.

The Block reported on 7 December that the Depository Trust and Clearing Corporation and Broadridge will bring onchain asset servicing and governance to tokenized securities, starting with proxy voting for equities issued through DTCC's Tokenization Service. The service is planned for the first half of 2027, subject to regulatory review, and uses Broadridge's proxy-voting smart contracts to verify shareholder eligibility, reconcile positions and record votes across both traditional and tokenized holdings.

DTCC's tokenization service went live on 28 October on the Canton Network, with Solana planned for the second half of 2027. So the sequencing is visible: wrap the security first, then restore the rights that wrapping quietly suspended.

## A share is a bundle of rights

Ownership of a stock is not one thing. It is a set of claims, and different parts of the chain hold different pieces of them.

| Right | Who exercises it today | What tokenization changes |
|---|---|---|
| Price exposure | Holder | Nothing, it is the easy part |
| Dividends | Holder, via the issuer's paying agent | Timing and currency can change |
| Voting | Beneficial owner, via broker and Broadridge | Moves onchain in 2027 |
| Information rights | Holder of record | Often lost in a wrapper |
| Tender and dissenters' rights | Beneficial owner | Corporate actions are the hard case |
| Legal standing | Holder of record at the transfer agent | Unchanged by a token |

The bottom row is why this matters. A token issued against a share held in custody gives you an [economic claim on the custodian](/posts/38ee7644/), not a legal relationship with the issuer. You cannot attend a meeting, you cannot sue for books and records, and you cannot vote unless someone builds a pipe from your token balance to the issuer's tabulator. That pipe is what DTCC and Broadridge are building.

## The record date is the whole game

Every vote starts with a date, not a ballot. The issuer sets a [record date](/posts/d62a45fa/), typically a month or two before the meeting, and only positions held at the close of that date count. Everything downstream — entitlement calculation, ballot distribution, tabulation — is bookkeeping against that snapshot.

| Stage | Typical timing before the meeting | Failure mode for a token holder |
|---|---|---|
| Record date set | 45–60 days | Token bought after the date has no vote |
| Ballot materials sent | 30–45 days | Wrapper does not forward them |
| Voting deadline | 1–7 days before | Token venue settles after the cutoff |
| Meeting | day zero | No representative to attend |
| Results filed | 4 business days | Vote counted but unattributable |

A token that settles instantly does not solve this. It moves the problem from settlement to entitlement: the chain knows your balance at a block height, but the issuer's tabulator knows positions in a different ledger, and reconciling the two is exactly the work Broadridge's contracts are meant to do.

## Why reconciliation is harder than settlement

Settlement is a transfer between two parties. Voting is an aggregation across every holder, and the two ledgers disagree in ways that are boring and fatal.

Fractional ownership. A token can represent 0.0031 of a share. A vote cannot. Somebody has to decide how remainders are aggregated, and the answer has to be consistent across every venue holding the same underlying share.

Double counting. If the same share is wrapped on two networks, or wrapped and lent, two balances claim one vote. The smart contract has to verify eligibility against the custody record, not against the token supply, which is why the announcement describes the contracts as verifying eligibility rather than counting tokens.

Lending. A borrowed share usually carries the vote with it, and a tokenized share that is lent out may or may not. This is the part where a well-designed wrapper can be better than a broker, because the lending status can be recorded onchain rather than inferred.

## What you can check today

You cannot vote through this system until 2027, but you can find out what your current position entitles you to. Two checks, one on chain and one at the venue.

```bash
# 1. What does the token say you hold at a given block?
cast call $TOKEN "balanceOf(address)(uint256)" $YOU --block $BLOCK
cast call $TOKEN "totalSupply()(uint256)" --block $BLOCK

# 2. Does the venue publish proxy materials at all?
curl -s "https://api.example-venue.com/v1/assets/$SYMBOL/governance" | jq
```

If the first command returns a balance and the second returns nothing, you own price exposure and nothing else. That is not necessarily a reason to sell, but it should be priced: a wrapper without governance is a total return swap with extra steps.

Ask the venue three questions in writing. Who is the holder of record. What happens to my position at a record date. And can I direct a vote without moving the token off the platform. The answers will tell you whether the 2027 launch changes anything for you or only for the institutional desks.

## Corporate actions are the next hill

Voting is the visible right, but the harder category is the one that moves value: splits, mergers, tender offers, spin-offs, and rights issues. Each one requires the wrapper to do something at a specific moment, and each one has a failure mode where the token keeps trading while the underlying has already changed.

A two-for-one split is the simple case. The token contract has to be adjusted or the ratio has to change, and until it does, every price on the venue is wrong by a factor of two. A merger is worse: the token represents a share that no longer exists, and the holder has a claim on consideration that may be cash, stock, or a mixture, delivered on a timetable the venue does not control.

That is why the DTCC announcement is framed around asset servicing rather than trading. Servicing is the unglamorous machinery that keeps a wrapper honest when the thing inside it changes. Proxy voting is the first piece of it to be built, and the corporate-action pipeline is the piece that will decide whether tokenized equity is a product or a demo.

## The calendar to watch

| Date | Event | Why it matters |
|---|---|---|
| 28 Oct 2026 | Tokenization Service live on Canton | The wrapper exists |
| H1 2027 | Proxy voting service, pending review | The first restored right |
| H2 2027 | Solana expansion | Second network, more wrappers |
| Q1 2027 proxy season | First real test | Whether tokens get counted |

The first test is not the launch, it is the first annual meeting where a tokenized holder tries to vote and finds out whether the pipe works. That will happen in the spring of 2027, and the failure will be visible: a quorum that does not add up, or a holder who receives materials a day before the deadline.

Find the record date for the next annual meeting of anything you hold in token form. If there is no record date, you are holding a price feed with a logo, and the 2027 announcement is about someone else's shares.

## FAQ

**When will tokenized stocks get proxy voting?**

Proxy voting for equities issued through DTCC's Tokenization Service is planned for the first half of 2027, subject to regulatory review. It uses Broadridge's proxy-voting smart contracts to verify shareholder eligibility, reconcile positions and record votes across traditional and tokenized holdings. Until it launches, a tokenized share is a claim on price rather than a claim on the company.

**Why can't a token holder vote today even though the token settles instantly?**

Voting depends on the record date, typically set a month or two before the meeting, and only positions held at that close count. A token that settles instantly does not solve this: the chain knows your balance at a block height, but the issuer's tabulator tracks positions in a different ledger. Reconciling the two ledgers is the work Broadridge's contracts are meant to do.

**What happens if the same share is wrapped on two networks?**

Two balances would claim one vote, a double-counting problem. The smart contracts verify eligibility against the custody record rather than counting tokens, which is how the announcement describes them. The same issue arises if a share is both wrapped and lent, since a borrowed share usually carries the vote with it.

**What can I check today to see what my token entitles me to?**

You can query the token contract for your balance and total supply at a given block, and check whether the venue publishes proxy materials at all. If you get a balance but no governance data, you own price exposure and nothing else. You can also ask the venue in writing who the holder of record is and whether you can direct a vote without moving the token.

**Why are corporate actions harder than voting?**

Splits, mergers, tender offers, spin-offs and rights issues each require the wrapper to act at a specific moment, with a failure mode where the token keeps trading while the underlying has changed. In a two-for-one split, every price on the venue is wrong by a factor of two until the contract or ratio is adjusted. In a merger, the token represents a share that no longer exists.

## Sources

- [www.dtcc.com](https://www.dtcc.com)
- [www.broadridge.com](https://www.broadridge.com)
