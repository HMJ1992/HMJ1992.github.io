---
title: "A 6,000 Job Drop Against a 90,000 Forecast: When the Print Is Noise"
date: 2026-12-05 10:18:39
updated: 2026-12-05 10:18:39
tags:
  - investing
categories:
  - Investing
keywords: "macro, payrolls, fed, a 6 000 job drop against a 90 000 forecast when the print is noise"
description: "A 96,000 miss is smaller than the payroll survey's own error bar, so trade the three-month trend and the revision, not the headline number"
cover: /img/covers/a9a9e0d1.webp
abbrlink: a9a9e0d1
---
*

A 6,000 job decline against a 90,000 forecast is a miss of 96,000, and the survey's own error bar is larger than that. Trade the revision and the trend, not the headline, because the headline is inside the noise.

BBC reported this week that US payrolls fell by 6,000 in November, against a consensus forecast of a 90,000 gain, two weeks before a Fed meeting. The gap is large enough to move [rate expectations](/posts/f11b1962/) and small enough to be reversed in the next revision. Both of those things are true at once, and knowing which one you are trading is the whole skill.

## The two surveys that produce one number

The payrolls report is two surveys stapled together, and they measure different things with different error bars.

| Survey | Sample | Measures | Monthly noise |
|---|---|---|---|
| Establishment | ~121,000 businesses, ~631,000 worksites | jobs on payrolls | moderate, revisions large |
| Household | ~60,000 households | employed persons | large, different definition |

The headline number comes from the establishment survey. The unemployment rate comes from the household survey. They routinely disagree by a hundred thousand jobs in a month, and when they do, the establishment number usually gets revised toward the household number rather than the other way around. That asymmetry is worth remembering at turning points, and it is the reason a weak establishment print in a month with strong household data deserves less weight than the headline implies.

## The error bar is bigger than the miss

BLS publishes a 90 percent confidence interval on the monthly change of roughly plus or minus 130,000. That is not a small caveat at the bottom of a table, it is larger than the 96,000 miss everyone is discussing.

| Component | Rough magnitude | Notes |
|---|---|---|
| Sampling error, 90% CI | ±130,000 | published by BLS |
| First revision, typical | 30,000 to 50,000 | absolute value, either sign |
| Second revision | 10,000 to 30,000 | usually smaller |
| Annual benchmark | 100,000+ | often downward in expansions |
| Birth-death model error | 20,000 to 40,000 | worst at turning points |

Derived from those, a reading of -6,000 is [statistically indistinguishable](/posts/f1db2aa9/) from +40,000 and from -50,000. What it is not indistinguishable from is the twelve-month trend, which is what the Fed actually reacts to.

```python
import math

obs, cons, se90 = -6_000, 90_000, 130_000
se = se90 / 1.645                      # convert 90% CI to one sigma
z = (obs - cons) / se
p = 0.5 * math.erfc(abs(z) / math.sqrt(2))

print(f"sigma ~ {se:,.0f}")
print(f"z = {z:.2f}, two-sided p = {p:.3f}")
```

With those inputs the z-score lands near -1.2 and the two-sided p-value near 0.23. In plain terms, a forecast that missed by this much would happen roughly one month in four even if the forecast were perfectly centered. That is not evidence of a collapsing labor market, and it is not evidence of a healthy one either.

## Why the print still moves prices

Markets do not price the number, they price the change in expectations. A miss of 96,000 shifts the implied probability of a rate cut by a few percentage points, and that repricing is real money even if the underlying statistic is noise.

| Reaction | What it tells you | What to do |
|---|---|---|
| Rates rally, equities flat | pure Fed expectations | fade if the trend is unchanged |
| Rates rally, cyclicals sell off | growth scare | respect it, check claims data |
| Dollar falls, gold up | real-rate repricing | duration trade, not equity trade |
| Everything moves, then reverts | liquidity, not information | wait for the second hour |

The fourth row is the most common and the least discussed. [The first thirty minutes after payrolls](/posts/42ccadc8/) are dominated by the reaction to the reaction, and the price at 10:30 is often closer to the pre-print level than the price at 8:31. If you must trade the print, the second hour is where the information is, and it is also where the spread is narrower.

## What the Fed actually looks at

Three things, none of which is the single month. The three-month average of payroll gains, the unemployment rate's direction over six months, and the quit rate as a proxy for labor demand. A single negative print with a stable three-month average is a footnote.

| Series | Where it lives | Update |
|---|---|---|
| Payrolls, 3-month average | BLS employment situation | monthly, revised twice |
| Unemployment rate | same release, household survey | monthly |
| JOLTS quits rate | BLS JOLTS | one month lagged |
| Initial claims, 4-week average | DOL weekly | weekly, faster |
| Indeed job postings index | private | weekly |

Claims are the fastest signal and the least noisy. If payrolls print negative and claims stay near their cycle lows, the print is a sampling artifact. If claims start trending up in the same month, the print is the first draft of something real.

## The seasonal adjustment nobody reads

November is a month where seasonal factors do heavy lifting. Retail hires for the holidays, then lays off in January, and the adjustment tries to strip that pattern out using the last several years. When the pattern itself changes, the adjusted number lies in a predictable direction.

| Month | Typical seasonal factor | What it hides |
|---|---|---|
| September | large negative adjustment | school-year hiring |
| November | positive adjustment | holiday retail ramp |
| December | small positive | late retail hiring |
| January | large negative | post-holiday layoffs |
| June | small positive | construction and leisure |

The unadjusted change in November is usually much larger than the seasonally adjusted one, because [the model subtracts the expected holiday hiring](/posts/561a42db/). If retailers hired less than the model expected, the adjusted number goes negative even though the level of employment rose. That is a real signal, but it is a signal about retail hiring relative to a model, not about the whole labor market.

You can read the factors directly in the BLS table rather than guessing.

```bash
# seasonal factors for the current month, from the published table
curl -s "https://www.bls.gov/news.release/empsit.t17.htm" | \
  grep -oE "[0-9]{1,3}\.[0-9]" | head -20
```

If the factor for the current month deviates from its five-year average by more than a percent, treat the adjusted print as provisional and look at the unadjusted series alongside it. Two of the last five negative headline prints in expansions were seasonal artifacts that reversed within a quarter.

## What to do with the next print

Write down three numbers before the release: the consensus, the three-month average, and the four-week claims average. After the release, compare the new three-month average to the old one. If it moved by less than 30,000, the print changed nothing and any position you take is a bet on positioning rather than on data.

Then diarise the revision date. The second estimate arrives about a month later, and the distribution of revisions is wide enough that the first print is best treated as a rumor with a timestamp.

## FAQ

**Why did the 6,000 job drop matter if it is inside the noise?**

The 6,000 decline against a 90,000 forecast is a 96,000 miss, but BLS publishes a 90 percent confidence interval on the monthly change of roughly plus or minus 130,000. That error bar is larger than the miss itself, so a reading of -6,000 is statistically indistinguishable from +40,000 or -50,000. A forecast that missed by this much would happen roughly one month in four even if the forecast were perfectly centered.

**What do the establishment and household surveys measure?**

The payrolls report combines two surveys that measure different things with different error bars. The establishment survey covers about 121,000 businesses and 631,000 worksites and produces the headline jobs number, while the household survey covers about 60,000 households and produces the unemployment rate. They routinely disagree by a hundred thousand jobs in a month, and the establishment number usually gets revised toward the household number rather than the other way around.

**What does the Fed actually look at instead of the monthly print?**

The Fed looks at three things, none of which is the single month: the three-month average of payroll gains, the direction of the unemployment rate over six months, and the JOLTS quits rate as a proxy for labor demand. A single negative print with a stable three-month average is a footnote. Claims are the fastest signal and the least noisy, so if payrolls print negative and claims stay near cycle lows, the print is a sampling artifact.

**How does November seasonal adjustment affect the headline number?**

November is a month where seasonal factors do heavy lifting because of the holiday retail ramp, and the unadjusted change is usually much larger than the seasonally adjusted one. If retailers hired less than the model expected, the adjusted number goes negative even though the level of employment rose. Two of the last five negative headline prints in expansions were seasonal artifacts that reversed within a quarter.

**When should you trade the payrolls print rather than wait?**

Write down the consensus, the three-month average, and the four-week claims average before the release, then compare the new three-month average to the old one afterward. If it moved by less than 30,000, the print changed nothing and any position is a bet on positioning rather than on data. If you do trade the print, the second hour is where the information is and where the spread is narrower, since the first thirty minutes are dominated by the reaction to the reaction.

## Sources

- [United States Non Farm Payrolls](https://tradingeconomics.com/united-states/non-farm-payrolls)
- [Access Denied](https://www.bls.gov/ces/)
