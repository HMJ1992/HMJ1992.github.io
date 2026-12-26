---
title: "What a 1% Rate Move Actually Does to a Bond"
date: 2026-12-04 01:25:03
updated: 2026-12-04 01:25:03
tags:
  - investing
categories:
  - Investing
keywords: "bond, duration, what a 1 rate move actually does to a bond"
description: "A bond's price change for a 1% rate move is approximately −duration percent, and duration rises as maturity extends. A 20-year zero at 4% has…"
cover: /img/covers/f11b1962.webp
abbrlink: f11b1962
---
*

A bond's price change for a 1% rate move is approximately −duration percent, and duration rises as maturity extends. A 20-year zero at 4% has duration near 18 — a 1% rise costs 18% of principal, which is more than a year's coupon by a wide margin.

## Duration is not a synonym for maturity

Macaulay duration is the [present-value-weighted time to cash flows](/posts/5f51f442/). A 10-year 2% coupon at a 5% yield has duration ~8.4; a 10-year zero has 10. The coupon shortens it.

| Bond | Duration | Price change, +1% |
|---|---|---|
| 2-yr, 4% coupon | 1.9 | −1.9% |
| 10-yr, 4% coupon | 8.1 | −8.1% |
| 20-yr, 4% coupon | 13.6 | −13.6% |
| 20-yr zero | 18.2 | −18.2% |

## Convexity

The price-yield curve is curved, so duration is a tangent. For a large down-move, actual gain exceeds the duration estimate; for a large up-move, actual loss is smaller than estimated. Convexity is worth paying for in volatility, and long zeros have plenty — which is why they are both the most volatile and the most convex instrument in the curve.

## Where retail goes wrong

Buying a 20-year bond for its 4% coupon and calling it safe. It is safe only if held to maturity with no mark-to-market need. Sold after a 1% rise, the 4% coupon does not cover an 18% [drawdown](/posts/e51ce614/) for four and a half years.

## Matching the horizon

- Cash needed inside 2 years: duration under 2, short bills
- Liability in 10 years: duration near 10, and accept the marks
- Speculating on cuts: long duration, sized for the drawdown rather than the coupon

## Duration of a portfolio

[Value-weighted average of holdings](/posts/fed94786/). A "[bond fund](/posts/9d2c5e18/)" with 6.5 duration moves about ±6.5% per 1% — the same risk as a 7-year bond, whether or not the label says short-term. Check the reported effective duration before believing a category name.

## The arithmetic to keep

`price_change ≈ −duration × Δyield + 0.5 × convexity × Δyield²`

At Δyield = 1%, a duration of 13.6 and convexity of 250 gives −13.6% + 1.25% = −12.35%. Complicated long-hand; the point is the first term dominates and the coupon rarely covers it.

## Operating notes

Read effective duration from the fund's or bond's own page, never infer it from the label. A "short-term" fund at 3.8 duration moves nearly 4% per point; the category name describes the mandate, not the risk.

```text
price_change ≈ −duration × Δyield + 0.5 × convexity × Δyield²
```

The second term is why long zeros lose slightly less than duration implies on a big move — and why they gain less than duration implies on a rally.

## Matching horizon

Cash inside two years gets duration under two. A liability in ten years gets duration near ten and accepts the marks. Anything in between is a deliberate bet on the [rate path](/posts/a9a9e0d1/), and should be sized by the drawdown rather than the coupon.

## When duration is a feature

Cutting cycles: long duration is the instrument, and the entry is sized so a 1% adverse move is survivable. Hiking cycles: short duration plus reinvestment, accepting lower coupon for less mark-to-market.

## What to check monthly

Portfolio duration, and [drift from target](/posts/d62a45fa/). A bond fund that was 4.5 duration and is now 6.2 has drifted through a rally and is carrying more risk than when bought.

## FAQ

**How much does a bond's price fall if rates rise 1%?**

A bond's price change for a 1% rate move is approximately −duration percent. A 20-year zero at 4% has duration near 18, so a 1% rise costs about 18% of principal. That loss is more than a year's coupon by a wide margin.

**Why is a bond's duration lower than its maturity?**

Macaulay duration is the present-value-weighted time to cash flows, and coupon payments shorten it. A 10-year 2% coupon at a 5% yield has duration of about 8.4, while a 10-year zero has duration of 10. The coupon brings cash flows forward, pulling duration below maturity.

**What is convexity and why does it matter for bond prices?**

The price-yield curve is curved, so duration is only a tangent to it. For a large down-move, the actual gain exceeds the duration estimate; for a large up-move, the actual loss is smaller than estimated. Long zeros have plenty of convexity, making them both the most volatile and most convex instrument in the curve.

**Is a 20-year bond with a 4% coupon a safe investment?**

It is safe only if held to maturity with no mark-to-market need. Sold after a 1% rate rise, the 4% coupon does not cover an 18% drawdown for four and a half years. Buying it for the coupon and calling it safe is where retail investors go wrong.

**How do I check the real interest-rate risk of a bond fund?**

Read the reported effective duration from the fund's own page, never infer it from the category label. A "short-term" fund at 3.8 duration moves nearly 4% per point, because the category name describes the mandate, not the risk. A fund with 6.5 duration moves about ±6.5% per 1%, the same risk as a 7-year bond.

## Sources

- [fm-duration-convexity-present-value. ...](https://www.soa.org/globalassets/assets/Files/Edu/2017/fm-duration-convexity-present-value.pdf)
- [Understanding Macaulay and Modified Duration](https://www.investopedia.com/ask/answers/051415/what-difference-between-macaulay-duration-and-modified-duration.asp)
