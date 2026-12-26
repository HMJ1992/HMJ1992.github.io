---
title: "A 5.5% Mortgage Against Inherited IRA Money: The Ten-Year After-Tax Comparison"
date: 2026-12-13 10:26:08
updated: 2026-12-13 10:26:08
tags:
  - investing
categories:
  - Investing
keywords: "tax, mortgage, retirement, a 5 5 mortgage against inherited ira money the ten year after tax comp"
description: "Paying off a 5.5% loan from an inherited IRA is not a 5.5% return. At a 32% marginal rate you liquidate $441,000 to retire $300,000 of debt"
cover: /img/covers/fc0e0a54.webp
abbrlink: "fc0e0a54"
---
*

Paying a 5.5% mortgage with inherited IRA money is not a 5.5% return. It is 5.5% minus the tax you pay to get the money out, and the ten-year distribution clock decides how much of that tax you can spread.

MarketWatch published a reader question on 13 December from a 55-year-old who inherited an $850,000 IRA and owes $300,000 on a house at 5.5%. The reader's own framing was that it is a luxury problem and that they do not want to waste the opportunity. Fair. The question has a clean structure, which makes it worth running properly rather than arguing about.

The comparison people usually make is 5.5% guaranteed versus whatever the portfolio earns. That is the right instinct and the wrong arithmetic, because the money is not sitting in a taxable account. Every dollar that goes to the mortgage comes out of an inherited IRA, and every dollar that comes out is ordinary income.

## The gross-up is the whole calculation

To pay down $300,000 you need to withdraw more than $300,000. The difference is the tax, and it is not a rounding error.

| Marginal rate on the distribution | Withdrawal needed for $300,000 | Tax paid | Effective return on the $300,000 |
|---|---|---|---|
| 22% | $384,615 | $84,615 | 5.5% |
| 24% | $394,737 | $94,737 | 5.5% |
| 32% | $441,176 | $141,176 | 5.5% |
| 35% | $461,538 | $161,538 | 5.5% |

Read the last column carefully, because it is where most of these discussions go wrong. The effective return on the money that actually reaches the mortgage is still 5.5%, guaranteed, and that is genuinely attractive. What changed is the size of the cheque you have to write to get there. At a 32% marginal rate you are liquidating $441,176 of a tax-deferred account to retire $300,000 of debt.

The tax is not a cost of the decision, in the strict sense, because you owe it eventually anyway. It is a cost of the timing. That is the honest way to frame it, and it moves the question from "is 5.5% a good return" to "is this a good year to realise $441,000 of income".

## The ten-year clock changes the baseline

An inherited IRA from a non-spouse decedent generally has to be emptied within ten years. That rule does the work most people miss: you are not choosing between withdrawing and not withdrawing. You are choosing between withdrawing now and withdrawing later, and later is inside a ten-year window that is already running.

| Plan | What happens | Where the risk sits |
|---|---|---|
| Withdraw $441k now, pay off the house | Mortgage gone, one large income year | Bracket spike, possible IRMAA and credit effects next year |
| Withdraw over ten years, keep the mortgage | $30k a year plus growth, mortgage at 5.5% | Market return must beat 5.5% after tax, for a decade |
| Withdraw over ten years, pay down gradually | Partial paydown, interest falls each year | Same bracket exposure, smaller in any single year |
| Do nothing until year ten | Forced large distribution, house still financed | Worst bracket outcome, least flexibility |

The third row is the one that rarely gets modelled and often wins. Paying down $100,000 in year one and the rest as distributions happen naturally reduces the interest bill without spiking a single year's income. The mortgage becomes a smaller, cheaper obligation rather than a binary.

The second row has a trap that deserves naming. Keeping a 5.5% mortgage while [holding a portfolio](/posts/9d2c5e18/) is [a leveraged bet](/posts/ab35df90/) that the portfolio beats 5.5% after tax over ten years. That bet has historically paid, and it has not paid in every decade. The guaranteed 5.5% is a risk-free rate, and [risk-free rates above 5%](/posts/f65fdc25/) are rare enough that they deserve respect.

There is also a liquidity argument on the other side that gets overstated. Retiring the mortgage converts a liquid asset into home equity, and home equity is the least liquid thing in most balance sheets. At 55 with an inherited account, the flexibility of the IRA is worth something real, and emptying a third of it into a house is a decision you cannot reverse cheaply if the roof, the job or a family situation changes.

## What the mortgage deduction does to the comparison

A common objection is that mortgage interest is deductible, so the effective rate is lower than 5.5%. It can be, and for most people it is not.

Interest is only deductible if you itemise, and itemising only beats the standard deduction when your itemised total exceeds it. A $300,000 loan at 5.5% generates $16,500 of interest in year one. Add state and local taxes up to the cap, and compare the total to the standard deduction for your filing status. If the interest is not pushing you over the line, its deductibility is worth zero, and the 5.5% is the full 5.5%.

There is also an acquisition debt limit that caps the loan amount on which interest is deductible for post-2017 mortgages. At $300,000 you are under it, so the limit is not your problem. The standard deduction is.

One more detail that changes the year-one number: mortgage interest accrues on the balance, so a partial paydown reduces interest immediately and the reduction compounds. Paying $100,000 against a $300,000 loan at 5.5% cuts the annual interest from $16,500 to $11,000 in the following year, which is $5,500 of guaranteed cash flow before any tax effect. That is the cheapest version of the decision, because it does not require liquidating the whole $441,000 in one year.

```python
# year-one after-tax cost of the mortgage, three ways
loan, rate = 300_000, 0.055
interest_y1 = loan * rate
std_deduction = 0        # fill in the current figure for your filing status
other_itemised = 0       # state and local taxes, charity, up to the caps

for marginal in (0.22, 0.24, 0.32):
    itemised = other_itemised + interest_y1
    deductible = max(0, itemised - max(std_deduction, other_itemised)) if itemised > std_deduction else 0
    benefit = min(deductible, interest_y1) * marginal
    print(f"marginal {marginal:.0%}: interest ${interest_y1:,.0f}, "
          f"tax benefit ${benefit:,.0f}, effective rate {(interest_y1-benefit)/loan:.3%}")
```

Fill in the two blanks from your own return and the output tells you whether the deduction is real for you. For most people in the first years of a modest mortgage, it is close to zero, and the comparison should use the full 5.5%.

## The three numbers that settle it

Do the arithmetic with your own figures rather than the reader's, because the answer flips on them.

Write down the marginal rate you would pay on an extra $100,000 of distribution this year, not last year's average rate. Then write down the mortgage rate after any deduction you can actually claim. Then write down the number of years left on the loan and the balance.

If the after-deduction mortgage rate is above what you expect a balanced portfolio to return after tax, pay it down, and spread the withdrawals enough to avoid a bracket spike. If it is below, keep the loan and let the ten-year clock do the work, but check the balance in year eight: the forced distribution at the end is where the plan usually breaks, and it breaks quietly.

One more thing worth doing before any of this: confirm the inherited IRA's actual distribution requirement with the plan custodian in writing. The ten-year rule has variations depending on whether the original owner had started taking required distributions, and getting that wrong is a penalty, not an inconvenience.

## FAQ

**Is paying off a 5.5% mortgage with inherited IRA money a 5.5% return?**

No. Every dollar withdrawn from an inherited IRA is ordinary income, so you must withdraw more than the amount that reaches the mortgage. At a 32% marginal rate, retiring $300,000 of debt requires liquidating $441,176. The effective return on the money that actually reaches the mortgage is still 5.5%, but the cheque you write is larger.

**How much do I need to withdraw to pay off $300,000 at a 5.5% mortgage rate?**

It depends on your marginal rate on the distribution. At 22% you need $384,615, at 24% $394,737, at 32% $441,176, and at 35% $461,538. The tax paid ranges from $84,615 to $161,538. The article frames the tax as a cost of timing, since you owe it eventually anyway.

**Does the ten-year rule apply to an inherited IRA from a non-spouse?**

Generally yes. An inherited IRA from a non-spouse decedent has to be emptied within ten years. That means you are not choosing between withdrawing and not withdrawing, but between withdrawing now and withdrawing later inside a window that is already running. Confirm the actual requirement with the plan custodian in writing, because the rule has variations.

**Is mortgage interest on a $300,000 loan deductible?**

Only if you itemise, and itemising only beats the standard deduction when your itemised total exceeds it. A $300,000 loan at 5.5% generates $16,500 of interest in year one; add state and local taxes up to the cap and compare to the standard deduction for your filing status. For most people the deductibility is close to zero, so use the full 5.5%.

**What happens if I pay down the mortgage gradually instead of all at once?**

Paying down $100,000 in year one cuts annual interest from $16,500 to $11,000 the following year, which is $5,500 of guaranteed cash flow before any tax effect. Spreading distributions over ten years reduces the interest bill without spiking a single year's income. The article calls this the cheapest version of the decision and notes it rarely gets modelled.

## Sources

- [Inherited IRA Distribution Rules | Charles Schwab](https://www.schwab.com/ira/inherited-and-custodial-ira/inherited-ira-withdrawal-rules)
- [Inherited IRA RMD Rules & SECURE Act 2.0 | Vanguard](https://investor.vanguard.com/investor-resources-education/retirement/rmd-rules-for-inherited-iras)
- [Final RMD rules retain 10-year rule for inherited retirement accounts | Grant Th](https://www.grantthornton.com/insights/newsletters/tax/2024/hot-topics/jul-30/final-rmd-rules-retain-10-year-rule-for-inherited-retirement-accounts)
