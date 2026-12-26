---
title: "The Hidden FX Spread at Retail Brokers"
date: 2026-12-04 01:46:03
updated: 2026-12-04 01:46:03
tags:
  - cost
categories:
  - Investing
keywords: "spread, hidden, fee, the hidden fx spread at retail brokers"
description: "Retail brokers monetise currency conversion through a spread of 0.3–1.5% rather than a visible commission. On a $50,000 conversion that is $150–750…"
cover: /img/covers/5d34ba5e.webp
abbrlink: 5d34ba5e
---
*

Retail brokers monetise currency conversion through a spread of 0.3–1.5% rather than a visible commission. On a $50,000 conversion that is $150–750 per trade, paid silently on every buy of a foreign-listed security and every withdrawal. Compare conversion cost as a percentage, not as a fee line.

## Where it is charged

The quote you get is not the interbank mid. The difference is the margin, embedded in the rate:

```python
mid = 1.0850        # interbank
quoted = 1.0776     # what the broker gives
spread_bps = (mid - quoted) / mid * 10_000   # 68 bps
```

At 68 bps, converting $50,000 costs $340. Nothing on the statement calls it a fee.

## Why it hides

- Bundled into the execution price, so it does not appear in commission reports
- Charged again on the [reverse conversion when you withdraw](/posts/8e57885b/)
- Auto-converted on dividend receipt in a foreign currency

A round trip at 68 bps each way is 1.36% — larger than most funds' [annual expense ratio](/posts/9ad66aa5/), paid twice.

## Measuring your own

Compare the quoted rate against a public mid on the same second, three times across a week. The consistent gap is your margin. Do it before the account holds meaningful money, not after.

| Marker | Typical bps |
|---|---|
| Good | < 15 |
| Acceptable | 15–40 |
| Expensive | 40–100 |
| Punitive | > 100 |

## Mitigations

- Hold a multi-currency account and convert only when the spread is tight
- Convert in larger, rarer lumps rather than per trade
- Use the broker's FX-friendly tier if one exists, or a second broker purely for conversion and transfer the cash
- Avoid same-day round trips in a foreign currency entirely

## The comparison that matters

Compare [total cost of ownership across brokers](/posts/ab35df90/): spread plus commission plus custody plus platform. A broker with $0 commission and 80 bps FX is more expensive than one with $5 tickets and 20 bps for anything above a few hundred dollars per trade. Per-trade headline pricing systematically misleads here.

## Operating notes

Measure your own spread before funding the account. Quote against a public mid on the same second, three times across a week, and average. Under 40 bps is workable; above 100 bps, change broker before depositing.

```python
spread_bps = (mid - quoted) / mid * 10_000
```

## Reduce the count, not the size

Convert in fewer, larger lumps. A round trip at 68 bps twice is 1.36% — larger than most funds' annual fee, paid twice, invisibly.

## Multi-currency accounts

Hold the currency and convert when the spread is tight rather than per trade. Some brokers also offer a cheaper conversion tier; check whether it exists before assuming the retail rate is the only one.

## Statement check

Recompute the implied rate from the settlement amount on each conversion and compare with the mid at execution time. A widening trend is the earliest sign the account is being repriced.

## FAQ

**What is a hidden FX spread at a retail broker?**

It is the gap between the interbank mid rate and the rate the broker actually gives you, embedded in the quote rather than shown as a commission. Retail brokers monetise currency conversion through a spread of 0.3–1.5%. On a $50,000 conversion that is $150–750 per trade, paid silently.

**How do I measure my broker's FX spread?**

Compare the quoted rate against a public mid on the same second, three times across a week, and average the gap. The consistent difference is your margin. Do this before the account holds meaningful money, not after.

**What is a good FX spread in basis points?**

Under 15 bps is good and 15–40 bps is acceptable. 40–100 bps is expensive, and above 100 bps is punitive. Under 40 bps is workable; above 100 bps, change broker before depositing.

**Why is a round-trip currency conversion so costly?**

The spread is charged again on the reverse conversion when you withdraw. A round trip at 68 bps each way is 1.36% — larger than most funds' annual expense ratio, paid twice. Nothing on the statement calls it a fee.

**How can I reduce FX conversion costs?**

Hold a multi-currency account and convert only when the spread is tight, and convert in larger, rarer lumps rather than per trade. Use the broker's FX-friendly tier if one exists, or a second broker purely for conversion. Avoid same-day round trips in a foreign currency entirely.

## Sources

- [Foreign exchange pricing - Direct Investing](https://www.td.com/ca/en/investing/direct-investing/pricing/fx-pricing)
- [www.investor.gov](https://www.investor.gov/introduction-investing/investing-basics/glossary/currency-conversion-fees)
