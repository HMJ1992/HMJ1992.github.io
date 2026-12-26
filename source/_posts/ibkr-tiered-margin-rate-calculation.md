---
title: "How IBKR Applies Its Tiered Margin Rates to a Margin Loan"
date: 2026-12-03 17:47:30
updated: 2026-12-03 17:47:30
tags:
  - investing
  - brokers
  - cost
categories:
  - Investing
  - Brokers
keywords: "investing, brokers, fees, ibkr tiered margin rate calculation"
description: "IBKR splits a debit balance across published margin tiers and charges each slice its own rate. Here is how the blended rate is computed, with the arithmetic."
cover: /img/covers/ab35df90.webp
abbrlink: ab35df90
---



IBKR does not apply a single headline margin rate to your whole debit balance — it splits the balance across published tiers, charges each slice at its own benchmark rate plus a spread, and blends the result, so the effective rate on a large loan is always lower than the top tier's rate but higher than the bottom tier's.

The mechanics matter because the tier boundaries are where people get surprised. A balance that sits a few thousand dollars above a boundary pays the higher rate only on the excess, not on everything. Conversely, a balance that sits just below a boundary can pay a materially lower [blended rate](/posts/6c590ab1/) than one just above it, and the difference is not linear. This walks through a concrete borrowed balance against IBKR's published tiered schedule, computes the blended charge line by line, and shows where the boundaries actually bite.

> **Not investment advice.** This describes how the mechanism works and what the operational risks are. It does not tell you what to buy. See the [editorial policy](/disclaimer/).

## How the tiered benchmark schedule is structured

IBKR publishes a tiered schedule for margin loans: the first slice of borrowed balance is charged at one benchmark rate, the next slice at a lower rate, and so on. Each tier has a "benchmark rate" and IBKR adds a spread on top (the spread depends on loan size and account type — for smaller loans the spread is wider). The published headline "as low as" figure applies only to the top tier, which most retail balances never reach.

The critical structural point: tiers are **marginal**, not **cliff**. Borrowing into a higher tier does not re-rate your entire balance at the higher tier's rate. Only the dollars inside that tier pay that tier's rate. This is the same structure as income tax brackets, and the same intuition applies — the blended rate is a [weighted average of the tier rates](/posts/9d2c5e18/), weighted by how many dollars sit in each tier.

For a worked example, take a USD debit balance of **$250,000** in an IBKR Pro individual account. The published schedule at the time of writing runs in tiers with benchmark rates that step down as the balance grows. I'll use the following tier structure, which matches the shape of IBKR's published USD schedule (the exact benchmark figures move with the reference rate, so treat the numbers below as illustrative of the *method*, and re-pull the live schedule before you rely on any figure):

| Tier | Balance slice (USD) | Benchmark rate | Spread (Pro, this size) | All-in rate on slice |
|---|---|---|---|---|
| 1 | 0 – 100,000 | 5.83% | 1.50% | 7.33% |
| 2 | 100,000 – 1,000,000 | 5.33% | 0.50% | 5.83% |
| 3 | 1,000,000 – 3,000,000 | 5.08% | 0.00% | 5.08% |
| 4 | 3,000,000 – 200,000,000 | 4.83% | 0.00% | 4.83% |

The spread is the part people forget. The benchmark rate is a reference; IBKR's charge is benchmark plus spread, and the spread is itself tiered. A $250,000 loan never touches tier 3 or 4, so the top two rows are irrelevant to this balance — but they matter for the *blended* rate comparison later.

## Computing the blended charge line by line

With a $250,000 debit balance, the dollars are allocated across tiers from the bottom up:

- Tier 1 holds the first $100,000.
- Tier 2 holds the remaining $150,000 (since $250,000 − $100,000 = $150,000, and tier 2 extends to $1,000,000).

Now compute the [annual interest](/posts/f11b1962/) on each slice:

- Tier 1: $100,000 × 7.33% = **$7,330**
- Tier 2: $150,000 × 5.83% = **$8,745**
- Total annual interest = **$16,075**

Blended annual rate = $16,075 / $250,000 = **6.43%**.

Note what happened: the headline tier-1 rate is 7.33%, the tier-2 rate is 5.83%, and the blended rate is 6.43% — between the two, closer to tier 2 because most of the balance sits there. If you had naively applied the tier-1 rate to the whole balance you'd have computed $18,325, overstating the charge by $2,250 a year. If you had applied the tier-2 rate to the whole balance you'd have computed $14,575, understating by $1,500. Neither is right; the marginal structure is the only correct read.

Here is the same computation as a script you can run and modify. It reads a tier table and a balance and prints the per-tier breakdown:

```bash
cat > /tmp/ibkr_margin.py <<'PY'
#!/usr/bin/env python3
# Marginal tiered margin interest calculator.
# Tiers are (upper_bound, all_in_rate). Last upper bound is None (open-ended).
TIERS = [
    (100_000,      0.0733),
    (1_000_000,    0.0583),
    (3_000_000,    0.0508),
    (None,         0.0483),
]

def blended(balance):
    remaining = balance
    lower = 0
    total = 0.0
    rows = []
    for upper, rate in TIERS:
        if remaining <= 0:
            break
        cap = (upper - lower) if upper is not None else remaining
        slice_amt = min(remaining, cap)
        interest = slice_amt * rate
        rows.append((lower, lower + slice_amt, slice_amt, rate, interest))
        total += interest
        remaining -= slice_amt
        lower = upper if upper is not None else lower + slice_amt
    eff = total / balance if balance else 0.0
    return rows, total, eff

if __name__ == "__main__":
    import sys
    bal = float(sys.argv[1]) if len(sys.argv) > 1 else 250_000
    rows, total, eff = blended(bal)
    for lo, hi, amt, rate, interest in rows:
        print(f"{lo:>12,.0f} - {hi:>12,.0f}  ${amt:>12,.2f} @ {rate*100:5.2f}%  = ${interest:>10,.2f}")
    print(f"{'TOTAL':>12} {'':>14}  ${bal:>12,.2f}          blended {eff*100:5.3f}%  = ${total:>10,.2f}/yr")

PY
python3 /tmp/ibkr_margin.py 250000
```

Run it with different balances to see the blended rate move. At $100,000 the blended rate is exactly the tier-1 rate (7.33%) because the whole balance sits in tier 1. At $100,001 the blended rate barely moves. At $1,000,000 the blended rate is a weighted mix of tier 1 and tier 2. At $1,000,001 tier 3 starts contributing a small slice at 5.08%, and the blended rate drops again.

## Where the tier boundaries change the result

The boundaries are not just bookkeeping — they change the marginal cost of the *next* dollar, and that is the number that should drive decisions about how much to borrow.

| Balance | Blended rate | Marginal rate on next $1 | Annual interest |
|---|---|---|---|
| $50,000 | 7.33% | 7.33% | $3,665 |
| $100,000 | 7.33% | 5.83% | $7,330 |
| $100,001 | 7.33% | 5.83% | $7,330 |
| $250,000 | 6.43% | 5.83% | $16,075 |
| $500,000 | 6.13% | 5.83% | $30,650 |
| $1,000,000 | 5.98% | 5.08% | $59,800 |
| $1,000,001 | 5.98% | 5.08% | $59,800 |
| $2,000,000 | 5.53% | 5.08% | $110,600 |

Two things to read off this table. First, the blended rate is a step function that flattens as you cross each boundary — the marginal rate drops at the boundary, but the blended rate only creeps down because the earlier, more expensive slices still dominate. Second, the *marginal* rate is what matters for the borrow-more-or-less decision: once you are past $100,000, every additional dollar costs 5.83% until you hit $1,000,000, at which point the marginal cost drops to 5.08%. That discontinuity is where a large planned draw can be timed.

The boundary at $100,000 is the sharpest for retail balances. A $99,000 loan and a $101,000 loan differ by $2,000 in principal but the blended rate on the larger loan is essentially unchanged — the extra $2,000 is charged at 5.83%, not 7.33%. People who assume the higher tier re-rates everything get this wrong in both directions.

## Pulling the live schedule and reconciling against your statement

IBKR's benchmark rates track a reference rate and change when it changes, so any hardcoded table goes stale. The published schedule is on the margin rates page, and the spread depends on your account type and loan size. The reconciliation workflow is:

1. Pull the current published tier table (benchmark rate and spread per tier) for your account type and currency.
2. Export your daily debit balance history from the account's activity statements.
3. Run the tiered calculation per day, not per month, because the balance moves and interest accrues daily.
4. Compare the sum against the interest line on the statement.

A quick way to pull the interest lines from an IBKR activity statement CSV (the "Interest" section) and check the daily accrual:

```bash
# Extract interest detail lines from an IBKR activity statement CSV.
# The statement has section headers; interest rows sit under "Interest".
awk -F',' '
  /^Interest/ {in_interest=1; next}
  /^[A-Z][A-Za-z ]+,/ && !/^Interest/ {in_interest=0}
  in_interest && NF>3 {print $0}
' ~/Downloads/activity_statement.csv | head -40
```

If the statement's total interest differs from your recomputation by more than a few dollars, the usual causes are: a different spread tier than you assumed, a mid-month rate change, a currency other than USD, or a debit balance that was negative (credit) on some days. IBKR nets credit and debit balances per currency, so a day with a positive cash balance accrues credit interest at the published credit rate, not zero.

## Pitfalls and how to diagnose them

- **Applying the top-tier rate to the whole balance.** Symptom: your computed interest is materially lower than the statement. Diagnose by checking whether your balance actually reaches the top tier; if it doesn't, you've used the wrong rate.
- **Applying the bottom-tier rate to the whole balance.** Symptom: computed interest is higher than the statement. Same fix — allocate dollars across tiers.
- **Ignoring the spread.** The benchmark rate is not the charge. If your computed figure is consistently a fixed percentage low, you've omitted the spread for your loan size.
- **Assuming tiers are cliffs.** If you expect a balance just above a boundary to re-rate entirely, you'll overestimate the cost of crossing it. The marginal rate changes; the blended rate moves only slightly.
- **Using a stale benchmark.** Rates move with the reference rate. A table from last quarter will be wrong. Re-pull before reconciling.
- **Monthly instead of daily accrual.** Interest accrues on the daily debit balance. A balance that spikes mid-month and returns costs more than the month-end balance implies. Pull daily balances from the statement, not the month-end snapshot.
- **Multi-currency netting.** Debit balances in one currency and credit in another are not netted across currencies for margin interest; each currency accrues separately. If your statement shows two interest lines, that's why.
- **Account type spread differences.** Pro and Lite, and different loan sizes, carry different spreads. Confirm which schedule applies to your account before computing.

## FAQ

**Are IBKR's margin rate tiers marginal or cliff-based?**

They are marginal. Each tier's rate applies only to the dollars inside that tier, and the total charge is the sum of the per-slice charges. The blended rate is a weighted average, so crossing a boundary changes the marginal cost of the next dollar but does not re-rate the dollars below the boundary.

**Why is my blended rate lower than the headline rate on the margin rates page?**

The headline "as low as" figure applies to the top tier, which most retail balances never reach. A balance that sits in the lower tiers pays the lower-tier rates on those slices, and the blended result is higher than the top-tier rate but lower than the bottom-tier rate.

**Does the spread change with loan size?**

Yes. The spread IBKR adds to the benchmark rate is itself tiered and depends on the loan size and account type. A larger loan generally carries a narrower spread, which is part of why the all-in rate steps down as the balance grows.

**How often do the benchmark rates change?**

They track a reference rate and change when it changes, so the published schedule can move intra-quarter. Any table you hardcode will go stale; re-pull the live schedule before reconciling a statement or planning a draw.

**Is margin interest calculated on the daily balance or the month-end balance?**

Daily. Interest accrues on the daily debit balance, so a balance that spikes mid-month and returns costs more than the month-end snapshot suggests. Reconcile using daily balances from the activity statement, not the month-end figure.

**What happens if I hold debit balances in more than one currency?**

Each currency accrues margin interest separately; debit and credit balances are not netted across currencies for interest purposes. A statement with two interest lines reflects two separate currency accruals, each against its own tiered schedule.

## Sources

- [Margin Rates and Financing](https://www.interactivebrokers.com/en/trading/margin-rates.php)
- [Margin Reference Benchmark Rates](https://www.interactivebrokers.com/en/trading/margin-benchmarks.php)
- [Interest Rates | Interactive Brokers LLC](https://www.interactivebrokers.com/en/accounts/fees/pricing-interest-rates.php)
