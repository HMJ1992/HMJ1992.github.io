---
title: Interactive Brokers API Order Types and Fees for Automated Trading
date: 2026-12-28 05:40:28
updated: 2026-12-28 05:40:28
tags:
  - investing
  - brokers
  - cost
categories:
  - Investing
  - Brokers
keywords: investing, brokers, fees, interactive brokers api order types fees
description: "The commission on a stock order at Interactive Brokers is determined by more than the order type: the pricing plan (Fixed or Tiered)"
cover: /img/covers/4da27020.webp
abbrlink: "4da27020"
---

The commission on a stock order at Interactive Brokers is determined by more than the order type: the [pricing plan (Fixed or Tiered)](/posts/ab35df90/), the routing destination, the monthly volume tier, and the exchange and regulatory pass-throughs all change the final number. Two limit orders for the same quantity of the same symbol can settle at different all-in costs because one routes to a maker-taker venue and the other to a midpoint or dark pool, and because the Tiered plan adds exchange fees and credits that the Fixed plan folds into a flat per-share rate.

This post maps the order types exposed through the TWS and [Client Portal APIs](/posts/6c590ab1/) to their commission and fee consequences. It covers how the pricing plans differ, which order attributes affect routing and therefore fees, how to pull the actual commission report back through the API, and where the common cost surprises come from.

> **Not investment advice.** This describes how the mechanism works and what the operational risks are. It does not tell you what to buy. See the [editorial policy](/disclaimer/).

## Fixed vs Tiered: what the plan actually changes

IBKR Pro offers two stock commission structures. Fixed charges a flat rate per share with a minimum per order and a percentage cap; Tiered starts at a lower per-share rate but adds exchange, ECN, and regulatory pass-throughs on top, and applies volume tiers that reduce the rate as monthly traded volume rises. IBKR Lite is a separate $0-commission account with its own routing constraints and is not the same product as either Pro plan.

The practical difference for automated trading is that Fixed gives a predictable per-order cost you can compute before sending, while Tiered gives a lower base rate but a variable all-in cost that depends on where the order executes and what the venue charges or rebates. For a strategy that sends many small orders, the per-order minimum on Fixed dominates. For a strategy that sends large orders to venues with maker rebates, Tiered can come out cheaper, but only if the routing actually lands on a rebate venue.

The published stock commission schedule is the authority here; the exact per-share rates and minimums change and should be read from the live page rather than hard-coded. What matters structurally:

| Plan | Base charge | Pass-throughs | Volume tiers | Best fit |
|---|---|---|---|---|
| Fixed | Flat per-share rate, per-order minimum, percentage cap | Included in the flat rate | No | Predictable cost per order, small orders |
| Tiered | Lower per-share rate | Exchange/ECN fees and credits, regulatory fees added | Yes, monthly volume | Larger orders, rebate-friendly routing |
| Lite | $0 commission | Routing is restricted | N/A | Long-term holds, not active automation |

The regulatory pass-throughs (SEC Section 31 fee on sales, FINRA TAF, and similar) apply on both Pro plans and are separate from the commission itself. On Fixed they are typically bundled into the displayed commission; on Tiered they appear as separate line items. Either way they hit the account, and any cost model that ignores them will understate sell-side costs.

## Order types and what they do to routing

The API exposes the standard order types through the `orderType` field: `MKT`, `LMT`, `STP`, `STP LMT`, `TRAIL`, `TRAIL LIMIT`, `MOC`, `LOC`, `MIDPRICE`, and others. The type does not set the commission directly, but it constrains which destinations are eligible, and destination is what drives the Tiered pass-throughs.

- `MKT` orders take liquidity. On Tiered they incur taker fees at the venue. They also expose the order to slippage, which is a cost the commission report will not show.
- `LMT` orders can rest and become makers. On Tiered a resting limit order that executes against incoming flow can earn a maker rebate, reducing net cost below the base rate. Whether it does depends on the venue and the routing decision.
- `MIDPRICE` orders peg to the midpoint and are routed to venues that support midpoint execution; the fee treatment differs from a standard limit order.
- `MOC` and `LOC` are closing-auction orders. Auction execution has its own fee treatment and cutoff times, and an order submitted after the cutoff is rejected rather than repriced.

The API call below places a limit order with an explicit routing choice. The `smartRouting` and `route` fields are what determine venue selection; leaving them at defaults hands the decision to IBKR's smart router, which optimizes for execution quality, not for your commission tier.

```python
from ibapi.client import EClient
from ibapi.wrapper import EWrapper
from ibapi.contract import Contract
from ibapi.order import Order

class App(EWrapper, EClient):
    def __init__(self):
        EClient.__init__(self, self)

    def nextValidId(self, orderId: int):
        contract = Contract()
        contract.symbol = "AAPL"
        contract.secType = "STK"
        contract.exchange = "SMART"
        contract.currency = "USD"
        contract.primaryExchange = "NASDAQ"

        order = Order()
        order.action = "BUY"
        order.totalQuantity = 100
        order.orderType = "LMT"
        order.lmtPrice = 185.00
        order.tif = "DAY"
        order.outsideRth = False
        # Leave smartRouting at default to let IBKR choose the venue,
        # or set an explicit destination to pin routing.
        order.smartRouting = True

        self.placeOrder(orderId, contract, order)

app = App()
app.connect("127.0.0.1", 7497, clientId=1)
app.run()
```

Pinning `contract.exchange` to a specific venue instead of `SMART` forces routing and therefore fixes the fee schedule, at the cost of worse fills. That trade-off is the core of the cost question: the cheapest commission is not the cheapest execution.

## Reading the actual commission back through the API

The commission is not known at order submission. It is reported after execution through the commission report callback, and it can be retrieved historically through the executions and commissions requests. Any cost model should reconcile against these rather than against a spreadsheet of assumed rates.

The callback fires per execution:

```python
def commissionReport(self, commissionReport):
    print(
        f"execId={commissionReport.execId} "
        f"commission={commissionReport.commission} "
        f"currency={commissionReport.currency} "
        f"realizedPNL={commissionReport.realizedPNL} "
        f"yield={commissionReport.yield_} "
        f"yieldRedemptionDate={commissionReport.yieldRedemptionDate}"
    )
```

To pull the full day's executions and their commissions after the fact, request executions with the client ID filter:

```python
from ibapi.execution import ExecutionFilter

def reqExecutionsAll(self):
    filt = ExecutionFilter()
    filt.clientId = 0        # 0 returns all clients for this account
    filt.acctCode = ""       # empty returns all sub-accounts
    filt.time = ""           # empty returns the current day
    filt.symbol = ""
    filt.secType = ""
    filt.exchange = ""
    filt.side = ""
    self.reqExecutions(9001, filt)
```

The `commission` field is the broker commission. Exchange fees and regulatory fees on a Tiered account appear as separate components in the statement and in the Flex report, not always inside this single field. Reconcile against the daily statement or a Flex query to capture the full all-in number.

## A worked cost comparison

The table below shows the structure of the cost difference for a 1,000-share order. The rates are placeholders for the published schedule; substitute the current per-share rates and minimums from the commission page. The point is the shape of the calculation, not the specific cents.

| Component | Fixed plan | Tiered plan (taker) | Tiered plan (maker) |
|---|---|---|---|
| Base commission | Flat rate × shares, subject to per-order minimum | Lower rate × shares | Lower rate × shares |
| Exchange/ECN fee | Bundled | Taker fee added | Maker rebate credited |
| Regulatory fees | Bundled or separate | Separate | Separate |
| Volume tier discount | None | Applied by monthly volume | Applied by monthly volume |
| Predictability | High | Low | Low |

The same 1,000-share order therefore has three different all-in costs depending on plan and on whether it takes or makes liquidity. On Tiered, a marketable limit order that crosses the spread pays the taker fee; the identical order entered as a passive limit that rests and fills as a maker earns the rebate. The commission line on the report reflects this, which is why backtests that assume a single commission rate misprice strategies that rely on passive fills.

For sell orders, add the regulatory pass-throughs. The SEC Section 31 fee applies to sales of covered securities and is charged on the sale proceeds; FINRA TAF applies per share with a cap. Both are small per trade but scale with volume and are easy to omit from a model that only looks at the commission field.

## Pitfalls and how to diagnose them

**Commission field does not match the statement.** The `commissionReport.commission` value is the broker commission; exchange and regulatory fees may be itemized separately. Diagnose by pulling a Flex query for the same date and comparing line items, not by trusting a single field.

**Per-order minimum dominates small orders.** On Fixed, an order below the share count that hits the minimum pays the minimum. Diagnose by computing the minimum divided by shares for typical order sizes and comparing to the per-share rate; if the minimum binds, batching orders changes the cost.

**Routing silently changes the fee.** Leaving `exchange` at `SMART` lets the router pick venues, and on Tiered the venue determines the pass-through. Diagnose by logging the execution venue from the execution report and joining it to the commission report per `execId`.

**Auction orders rejected after cutoff.** `MOC` and `LOC` orders submitted after the exchange cutoff are rejected, not queued. Diagnose by checking order status and the rejection reason; do not assume a rejected auction order will fill at the close.

**Tiered volume tiers reset monthly.** The tier is based on monthly traded volume, so the effective rate at the start of a month differs from the end. Diagnose by tracking cumulative monthly volume and recomputing the expected tier rather than assuming a fixed rate.

**Paper account commissions differ.** Paper trading simulates fills and commissions but does not reproduce real venue fees and rebates. Diagnose by treating paper commission figures as indicative only and reconciling live costs against statements.

**Currency conversion on non-base-currency trades.** Trades in a currency other than the account base currency incur conversion costs that are separate from the commission. Diagnose by checking the FX conversion line on the statement, not just the trade commission.

## FAQ

**Does the order type itself change the commission rate?**

No. The commission rate is set by the pricing plan and, on Tiered, by monthly volume. The order type changes routing and therefore which exchange and ECN pass-throughs apply, and whether the order takes or makes liquidity.

**What is the difference between Fixed and Tiered for a small automated strategy?**

Fixed charges a flat per-share rate with a per-order minimum, so many small orders tend to hit the minimum. Tiered has a lower base rate but adds pass-throughs, which can be lower or higher depending on routing and volume. The right comparison is all-in cost per order at the actual order sizes.

**Where do exchange and regulatory fees appear in the API?**

The commission report carries the broker commission per execution. Exchange, ECN, and regulatory fees may appear as separate components in the statement and Flex report. Reconcile against those rather than relying on the single commission field.

**Can routing be pinned to control fees?**

Yes. Setting `contract.exchange` to a specific venue instead of `SMART` forces routing and fixes the fee schedule, at the cost of potentially worse fills. The trade-off between commission and execution quality has to be evaluated per strategy.

**Do maker rebates apply on the Fixed plan?**

No. On Fixed the per-share rate is flat and pass-throughs are bundled. Maker rebates and taker fees are a Tiered-plan mechanic tied to the execution venue.

**How should commission be modeled in a backtest?**

Model the plan explicitly: per-share rate, per-order minimum, volume tier, and a routing assumption for maker versus taker. Then reconcile the model against actual commission reports and statements, because the modeled rate and the realized all-in cost diverge whenever routing differs from the assumption.

## Sources

- [Commissions Stocks | Interactive Brokers LLC](https://www.interactivebrokers.com/en/pricing/commissions-stocks.php)
- [IBKR APIs](https://www.interactivebrokers.com/en/trading/ib-api.php)
- [Order Types](https://www.interactivebrokers.com/en/trading/order-types.php)
- [Reporting](https://www.interactivebrokers.com/en/trading/reporting.php)