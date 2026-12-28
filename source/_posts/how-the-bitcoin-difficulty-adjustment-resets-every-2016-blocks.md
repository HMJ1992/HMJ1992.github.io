---
title: "How the Bitcoin Difficulty Adjustment Resets Every 2016 Blocks"
date: 2026-12-28 09:24:08
updated: 2026-12-28 09:24:08
tags:
  - bitcoin
  - crypto
categories:
  - Crypto & Web3
keywords: "bitcoin, mining, difficulty, consensus, crypto, how the bitcoin difficulty adjustment resets every 2016 blocks"
description: "Bitcoin difficulty fell 5.94 percent at block 981,792 and The Block reports 2026 is the first year it ends lower than it started; the 2016-block arithmetic behind the number, the clamp that limits a single change to 4x, and how to recompute the next value from a full node."
cover: /img/covers/eb60de4b.webp
abbrlink: "eb60de4b"
---
Bitcoin's mining difficulty fell 5.94 percent at block height 981,792, and The Block reported on 27 December 2026 that the drop makes 2026 the first year on record in which the network's difficulty ends lower than it started. The same report counts 14 negative adjustments out of 26 this year, with difficulty at 126.67 trillion against 148.26 trillion at the start of January and the seven-day hashrate averaging about 859 EH/s per Mempool data.

None of that is decided by anyone's opinion. The number is recomputed inside [every Bitcoin Core node](/posts/3b8e1d07/) from two block timestamps in a string of arithmetic that has not changed since 2009, and checking it takes less work than reading the news around it.

## What the 2016-block window actually covers

Mainnet parameters in Bitcoin Core's kernel/chainparams.cpp set nPowTargetTimespan to 14 * 24 * 60 * 60 seconds, which is 1,209,600, and nPowTargetSpacing to 10 * 60 seconds, which is 600. The division gives 2016: the interval after which difficulty is allowed to move. GetNextWorkRequired in src/pow.cpp returns the parent's nBits unchanged whenever `(pindexLast->nHeight + 1) % 2016 != 0`.

The two timestamps are not quite the ones the phrase "the last 2016 blocks" suggests. The code sets `nHeightFirst = pindexLast->nHeight - (DifficultyAdjustmentInterval() - 1)` and passes that block's time and pindexLast's time into CalculateNextWorkRequired. At a retarget height H, pindexLast is H - 1, so the first timestamp comes from H - 2016 and the span measured covers 2015 inter-block gaps while the divisor stays 2016 * 600 seconds. Feeding that formula blocks that land on exactly 600 seconds gives a 1,209,000 second span, 600 seconds under the target, so the target tightens by about 0.05 percent. That is arithmetic derived from the source, not an observed measurement.

## The formula the node runs

CalculateNextWorkRequired does the span clamp and the target multiply in a dozen lines:

```cpp
int64_t nActualTimespan = pindexLast->GetBlockTime() - nFirstBlockTime;
if (nActualTimespan < params.nPowTargetTimespan / 4)
    nActualTimespan = params.nPowTargetTimespan / 4;
if (nActualTimespan > params.nPowTargetTimespan * 4)
    nActualTimespan = params.nPowTargetTimespan * 4;
bnNew.SetCompact(pindexLast->nBits);
bnNew *= nActualTimespan;
bnNew /= params.nPowTargetTimespan;
return bnNew.GetCompact();
```

The target is the threshold a block hash must fall below, so a smaller target is harder. Difficulty is the inverse of that target: the Bitcoin Wiki defines it as difficulty_1_target divided by current_target, where difficulty 1 corresponds to the genesis-style target 0x00000000FFFF0000 and its compact form 0x1d00ffff. Because the node multiplies the target by the measured span, the easy-to-remember version for difficulty is difficulty_new = difficulty_old * 1,209,600 / span.

One detail matters when you compare your own arithmetic to a block explorer: nBits is a four-byte floating-point encoding with one exponent byte and three mantissa bytes, and the node rounds when it calls GetCompact(). The difficulty value published by explorers is derived from that rounded nBits, so a long decimal will not always match a hand calculation to the last digit.

## Where the fourfold clamp bites

The two if statements that clamp the span cap how far one period can move. A span shorter than a quarter of the target is raised to 302,400 seconds, which at most multiplies the target by 0.25 and therefore multiplies difficulty by four. A span longer than four times the target is cut to 4,838,400 seconds, which at most multiplies the target by four and divides difficulty by four. The table below is what those clamps produce for spans a miner might watch, calculated from the consensus rule rather than sampled from the chain.

| Measured span | Span used by the node | Difficulty change |
| --- | --- | --- |
| 2 days (172,800 s) | 3.5 days (302,400 s), clamped | +300% |
| 3.5 days (302,400 s) | 3.5 days | +300% |
| 7 days (604,800 s) | 7 days | +100% |
| 10 days (864,000 s) | 10 days | +40% |
| 14 days (1,209,600 s) | 14 days | 0% |
| 21 days (1,814,400 s) | 21 days | -33.33% |
| 28 days (2,419,200 s) | 28 days | -50% |
| 56 days (4,838,400 s) | 56 days | -75% |

The clamp also puts a floor under how fast the network can absorb a hashrate collapse. Four times the target is the largest span the node will use, so the biggest single adjustment is a 75 percent difficulty drop; a collapse that slows blocks beyond that has to unwind over several periods. The 2021 case The Block cites fits well inside the boundary: the Chinese mining ban produced a 28 percent drop in a single adjustment, and difficulty still ended that year up about 30 percent.

## Read the numbers from a full node

Two RPC calls cover the raw inputs. getblockchaininfo returns the current difficulty, block height and chain time; getblockhash and getblockheader return the timestamp and compact bits of any height.

```
H=$(bitcoin-cli getblockcount)
bitcoin-cli getblockchaininfo | jq '{blocks, difficulty}'
bitcoin-cli getblockheader "$(bitcoin-cli getblockhash $H)" | jq '{height, time, bits}'
```

getblockheader takes a block hash rather than a height, which is why the command pipes through getblockhash first. The `bits` field is the compact target encoding from the previous section, and `time` is the header timestamp the difficulty formula subtracts.

The next retarget is at height 983,808, the next multiple of 2016 after the 981,792 retarget. A short script reproduces the next value once the period is complete:

```python
import json, subprocess

TARGET = 2016 * 600  # nPowTargetTimespan

def cli(*args):
    return json.loads(subprocess.check_output(["bitcoin-cli", *args]))

retarget = 983808  # set to the retarget height you want to score
first, last = retarget - 2016, retarget - 1
d0 = cli("getblockchaininfo")["difficulty"]
t0 = cli("getblockheader", cli("getblockhash", str(first)))["time"]
t1 = cli("getblockheader", cli("getblockhash", str(last)))["time"]
span = min(max(t1 - t0, TARGET // 4), TARGET * 4)
print(f"raw {t1 - t0}s, used {span}s")
print(f"{d0:,.0f} -> {d0 * TARGET / span:,.0f} ({(TARGET / span - 1) * 100:+.2f}%)")
```

Run it after block 983,807 exists. Before then, substitute the current tip for `last` and read the printed percentage as a running estimate rather than a consensus result, because the period is still being filled.

## Follow a retarget without waiting for it

Mempool's REST API exposes the countdown that the explorer's mining page uses. The documented endpoint returns the progress through the current period and the projected change:

```
curl -s https://mempool.space/api/v1/difficulty-adjustment   | jq '{progressPercent, difficultyChange, remainingBlocks, nextRetargetHeight, previousRetarget}'
```

Called at 09:24 CST on 28 December 2026, the endpoint returned previousRetarget -5.9447, nextRetargetHeight 983808, remainingBlocks 1894 and progressPercent 6.05. The -5.94 matches the drop reported at block 981,792, which is the first block of the current period (981792 / 2016 = 487). difficultyChange is the site's projection from the block times seen so far, with 1894 blocks still to be mined; treat it as a live estimate, not as the next consensus value.

## Turn difficulty into a hashrate

Expected hashes per second is difficulty * 2^32 divided by the block time in seconds. Plug in the post-adjustment difficulty of 126,670,117,964,737 and the protocol's 600 second spacing:

```python
d = 126670117964737.3  # difficulty at block 981,792, per mempool.space
print(f"{d * 2**32 / 600 / 1e18:,.1f} EH/s")
```

That prints 906.7 EH/s. Mempool's trailing three-day estimate returned 873 EH/s the same morning, and The Block quoted a seven-day average of about 859 EH/s. The differences come from the window length and from blocks arriving unevenly, not from the formula; the formula gives the hashrate that would hold 600-second blocks at that difficulty, and the real chain oscillates around it.

## What a lower difficulty changes for a miner

Revenue per unit of hashrate moves inversely with difficulty when the subsidy and fees are unchanged. Multiply the previous period's hashprice by 1 / 0.94055 and you get 1.063, so the same hardware should earn about 6.3 percent more bitcoin per day, the figure The Block reports for this adjustment. The block subsidy is 3.125 BTC after the April 2024 halving at block 840,000 and falls again at 1,050,000, derived from the 210,000-block schedule. The clamp in the previous section means the subsidy side cannot move, so the difficulty side carries the whole adjustment.

Everything outside the consensus rules moves faster. The Block's report puts hashprice, the revenue-per-hashrate metric Luxor coined, at an intraday low of $18.27 per PH/s per day on 5 December, recovered to about $25, still below October's $37.97 average, while bitcoin traded near $49,700, down about 43 percent over the year. The same article quotes JPMorgan analysts in November estimating the cost of producing one bitcoin at about $86,000. Those are analyst figures and vendor estimates, not protocol constants, and they change every day.

The next retarget is due at height 983,808, which The Block expected around 10 January. Run the Python snippet against blocks 981,792 and 983,807 after that block is mined, then compare its printed difficulty with the value `bitcoin-cli getblockchaininfo` reports. If the two match, your node and the explorer are reading the same nBits; if they differ, check that you used the first block of the period rather than the retarget block itself.

## Sources

- [Bitcoin mining difficulty drops 5.9%, making 2026 its first down year ever](https://www.theblock.co/news/ecosystems/2026-12-27-bitcoin-mining-difficulty-drops-5-9-making-2026-its-first-down-year-ever-457880)
- [Bitcoin Core src/pow.cpp](https://github.com/bitcoin/bitcoin/blob/master/src/pow.cpp)
- [Difficulty - Bitcoin Wiki](https://en.bitcoin.it/wiki/Difficulty)
- [getblockchaininfo - Bitcoin Developer Reference](https://developer.bitcoin.org/reference/rpc/getblockchaininfo.html)
- [mempool.space REST API](https://mempool.space/docs/api/rest)

## FAQ

**How often does Bitcoin's mining difficulty adjust?**

Bitcoin's difficulty is recomputed every 2016 blocks, which is the interval after which the protocol allows it to move. The mainnet parameters set nPowTargetTimespan to 1,209,600 seconds and nPowTargetSpacing to 600 seconds, and dividing the two gives 2016. GetNextWorkRequired returns the parent's nBits unchanged whenever the height plus one is not a multiple of 2016.

**How much can difficulty change in a single adjustment?**

The span used in the calculation is clamped between a quarter and four times the 1,209,600-second target. A span shorter than 302,400 seconds is raised to that value, which at most multiplies difficulty by four; a span longer than 4,838,400 seconds is cut to that value, which at most divides difficulty by four. The largest single adjustment is therefore a 75 percent drop.

**Why doesn't my difficulty calculation match the block explorer exactly?**

nBits is a four-byte floating-point encoding with one exponent byte and three mantissa bytes, and the node rounds when it calls GetCompact(). The difficulty value published by explorers is derived from that rounded nBits, so a long decimal will not always match a hand calculation to the last digit. The underlying formula is difficulty_new = difficulty_old * 1,209,600 / span.

**What happened to Bitcoin's difficulty in 2026?**

Difficulty fell 5.94 percent at block height 981,792, making 2026 the first year on record in which the network's difficulty ends lower than it started. The year saw 14 negative adjustments out of 26, with difficulty at 126.67 trillion against 148.26 trillion at the start of January. The seven-day hashrate averaged about 859 EH/s.

**How do I check the next difficulty adjustment myself?**

Call getblockchaininfo for the current difficulty and use getblockhash then getblockheader to fetch the timestamps of the first and last blocks in the period. The next retarget is at height 983,808; run the calculation after block 983,807 exists, since before then the period is still being filled and any result is a running estimate rather than a consensus value.
