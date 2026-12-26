---
title: "Twelve Seconds, Eleven Flash Loans: How a 13% Rate Gap Drained $9.86 Million From Hylo"
date: 2026-12-13 09:44:08
updated: 2026-12-13 09:44:08
tags:
  - defi
categories:
  - Crypto & Web3
keywords: "defi, solana, exploit, twelve seconds eleven flash loans how a 13 rate gap drained 9 86 milli"
description: "The July audit named the stale epoch window and Hylo judged the risk small. Twelve seconds and eleven flash loans later, depositors were short $9.86 million"
cover: /img/covers/d6047484.webp
abbrlink: "d6047484"
---
*

The July audit named the exact window and the protocol priced the risk as small. That judgement cost $9.86 million of depositor money in twelve seconds.

Hylo, a Solana lending and stablecoin protocol, lost about 9.86 million hyUSD on Friday evening after an attacker used 11 flash loans to open a gap between two exchange rates the protocol used for the same token. The Block reported the incident on 12 December, including the attacker's onchain victory message forty minutes later: "gg no re see you on x.com." Net proceeds were roughly $5.2 million.

The part worth reading twice is not the size. It is that the mechanism was documented in an audit five months earlier, acknowledged by the team, and left in place.

## Twelve seconds, eleven transactions

The whole extraction fits in a table because the protocol's own incident report timestamps it.

| Time (ET, Friday) | Action | Value |
|---|---|---|
| 1:09 pm | Attacker deploys a custom Solana program | ~4 hours of lead time |
| earlier | Wallet funded from Ethereum | ~$875,000 bridged |
| 5:16 pm | Attack begins, 11 flash loan transactions from one wallet | 12 seconds total |
| within | Flash borrow via Kamino and Solend | ~322,000 SOL, ~$18M |
| within | 25,000 SOL sent to the hyloSOL stake pool, no tokens received | ~$1.4M donated |
| within | Public balance-update function called | rate gap opens at ~13% |
| 5:29 pm | Protocol emergency pause | 13 minutes too late |
| 5:57 pm | Attacker posts onchain message | "gg no re" |
| Saturday 10:40 am | hyUSD trading | ~$0.72 |
| Saturday morning | eHYUSD, the locked-yield token | ~$0.34, down ~78% |

Two numbers in that table do the damage. Twelve seconds is the entire attack. Thirteen minutes is the response time. An emergency pause that fires in thirteen minutes is fast by the standards of a team that has to notice, confirm and coordinate. It is meaningless against a loop that completes before a human has finished reading the alert.

## The two rates and the 13% gap

hyloSOL is a liquid staking token, one token representing a share of SOL in a stake pool. Hylo valued it using two sources: an exchange rate that tracks the pool live, and a rate that updates once per Solana epoch, roughly every two days. Between updates the second rate is a snapshot, and the first rate is whatever the pool's current balance implies.

That is a normal design. It is also a two-price system, and any two-price system has a gap you can widen on one side.

The attacker widened it from the cheap side. Sending SOL into a stake pool without minting tokens raises the pool's balance, which raises the live rate for every existing share, while the epoch-snapshot rate stays where it was. Donate 25,000 SOL into the pool and the live rate moves immediately. Anyone can call the function that refreshes the pool's recorded balance, so the attacker did.

```python
# sketch: read both rates, print the gap. account layouts differ per protocol,
# so this is the shape of the check, not a drop-in script.
from solana.rpc.api import Client

c = Client("https://api.mainnet-beta.solana.com")
pool = c.get_account_info(POOL_STATE)["result"]["value"]["data"]

live_rate   = decode_live_rate(pool)        # pool balance / share supply
epoch_rate  = decode_epoch_rate(pool)       # written once per epoch
gap_bps     = (live_rate / epoch_rate - 1) * 10_000
print(f"live={live_rate:.6f} epoch={epoch_rate:.6f} gap={gap_bps:.0f} bps")

# anything above ~50 bps on a stable pair is worth a human reading it
```

At 13% the gap is not subtle. A 13% difference between two prices the protocol treats as equivalent is a free trade in whichever direction the protocol's accounting lags, and the loop is: borrow, distort the cheap side, trade against the expensive side, repay the loan in the same transaction. [Flash loans remove the capital requirement](/posts/7a389009/), which is why the attacker's own funding was only $875,000 against $18 million of borrowed SOL.

## What "acknowledged without fixing" actually costs

Accretion audited Hylo's V2 protocol in July and flagged that stored token prices could go stale within an epoch, and that an attacker could use that window to drain value. Hylo acknowledged the finding without changing it, citing low intra-epoch value differentials. The auditors separately noted that the swap path priced hyloSOL directly off the stake pool's live balance. That was also acknowledged and also not changed.

Read that sequence without the benefit of hindsight and it is not obviously negligent. Intra-epoch price moves on a liquid staking token are usually small, the pool is monitored, and every fix has a cost in complexity and risk. Teams make this call constantly and are right almost every time. The distribution of outcomes is what makes it a bad bet: the cost of being wrong once is the entire pool, and the cost of the fix is a rate oracle with a sanity bound.

The asymmetry is the lesson, and it generalises past this incident. Any acknowledged finding whose blast radius is "the whole TVL" needs a compensating control, not a judgement call. A cap on how far the live rate may deviate from the epoch rate before the swap path halts would have turned a $9.86 million loss into a paused market for one epoch.

There is a second-order version of this that is easier to miss. The auditor wrote down a number, "low intra-epoch value differentials", and that number was an estimate of typical movement made from historical data. Estimates of typical movement are exactly the wrong input for a bound on catastrophic movement, because the distribution of rate gaps on a stake pool is not symmetric: the ordinary case is a few basis points and the tail case is whatever an [attacker with an $18 million flash loan](/posts/5b0f7f6a/) decides it should be. Sizing a control by the median is how a protocol ends up with no control at all.

## The check you can run on your own protocol today

Grep your own codebase for the pattern rather than for the bug. Two prices for one asset, one of which refreshes on a schedule.

```bash
# 1. find every place the protocol reads a stored price
grep -rn "price\|rate\|exchange_rate" --include=*.rs src/ | grep -i "store\|cache\|snapshot\|last_update"

# 2. find the update cadence for each
grep -rn "last_update\|updated_at\|epoch" --include=*.rs src/ | head -30

# 3. find any deviation bound between stored and live values
grep -rn "max_deviation\|sanity\|bound\|clamp" --include=*.rs src/
```

Step 3 returning nothing is the finding. If a protocol holds two prices for one asset and nothing compares them, the size of the gap is set by whoever is most motivated to widen it, not by the team's estimate of typical movement.

Then write the number down. For each stored price, record the maximum deviation you have observed over the last 30 days, and set the halt threshold at three times that. A number you measured beats a differential you described as low.

Hylo's pause is still on, the bounty is 10% for 90% returned inside 48 hours, and the auditors' July note is now the most expensive paragraph in the repository. If your own audit backlog contains a sentence about a stale window with a size estimate attached, that sentence is the one to act on this week.

## FAQ

**How did the Hylo attack work?**

The attacker used 11 flash loans to exploit a gap between two exchange rates Hylo used for hyloSOL: a live rate tracking the stake pool balance and an epoch-snapshot rate updated roughly every two days. By donating 25,000 SOL into the pool without minting tokens, the attacker raised the live rate while the snapshot rate stayed fixed, opening a gap of about 13%. The attacker then traded against the mispriced side and repaid the loans, all within twelve seconds.

**Why did the two exchange rates diverge by 13%?**

hyloSOL's live rate reflects the pool's current balance divided by share supply, while the epoch rate is a snapshot written once per Solana epoch, roughly every two days. Sending SOL into the stake pool without minting tokens raises the pool balance and therefore the live rate for every existing share, but the epoch-snapshot rate does not move until the next update. The attacker widened that gap deliberately by donating 25,000 SOL, then called the public balance-update function.

**What did the July audit find, and why wasn't it fixed?**

Accretion's July audit flagged that stored token prices could go stale within an epoch and that an attacker could use that window to drain value. The auditors also noted that the swap path priced hyloSOL directly off the stake pool's live balance. Hylo acknowledged both findings without changing them, citing low intra-epoch value differentials, and the protocol was exploited five months later.

**How much did the attacker actually profit?**

The protocol lost about 9.86 million hyUSD, but net proceeds were roughly $5.2 million. The attacker's own funding was only about $875,000 bridged from Ethereum, against roughly $18 million of SOL borrowed through flash loans from Kamino and Solend. The gap between gross loss and net proceeds reflects the cost of servicing and repaying those loans.

**What control would have prevented the loss?**

A cap on how far the live rate may deviate from the epoch rate before the swap path halts would have turned the $9.86 million loss into a paused market for one epoch. The article frames this as a compensating control rather than a judgement call, and recommends setting the halt threshold at three times the maximum deviation observed over the last 30 days.

## Sources

- [Hylo Confirms Exploit in Preliminary Incident Report, Earn ...](https://www.tradingview.com/news/binance_news:9a01b6c50094b:0-hylo-confirms-exploit-in-preliminary-incident-report-earn-pool-loses-about-9-86-million-hyusd/)
- [Hylo Exploit: 11 Flash Loans Drain $9.86M in 12 Seconds](https://airdropalert.com/blogs/hylo-exploit/)
