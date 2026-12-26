---
title: "Sold Out Through 2027: What a 14-Quarter HDD Shortage Does to Cost per TB"
date: 2026-12-13 09:58:08
updated: 2026-12-13 09:58:08
tags:
  - hardware
categories:
  - Hardware
keywords: "hdd, nas, pricing, sold out through 2027 what a 14 quarter hdd shortage does to cost per "
description: "Seagate has committed four quarters of capacity and margins went from 20 to 60 percent. What that does to a NAS budget, and the arithmetic that decides buy now"
cover: /img/covers/be4663ac.webp
abbrlink: "be4663ac"
---
*

Seagate has already sold the capacity it expects to make over the next four quarters, so the drive you planned to buy in March is not waiting for a discount. The only decision left is whether today's cost per usable terabyte beats changing the array.

Tom's Hardware reported this week that Seagate has committed all the hard drive capacity it expects to produce across the next four quarters, and is still offering additional production at higher prices to test where demand breaks. Margins went from about 20% to about 60% through what the report describes as a 14-quarter shortage, and the company has not yet found a price ceiling. Sold out plus no ceiling is a specific combination: it means the supplier believes it can raise prices further without losing the order book.

For anyone running a NAS, that changes the question. It is no longer whether to wait for a sale. There will not be a sale.

## What four quarters of committed capacity means for you

The mechanics are simple and unfriendly. When a manufacturer commits its output forward, the spot channel gets whatever is left, which is small, expensive, and allocated by whoever bids highest rather than by who ordered first.

| Buyer | Typical channel | What four quarters of forward commitment does |
|---|---|---|
| Hyperscaler | Direct contract, multi-quarter | Takes the committed capacity, locks the price |
| Mid-size operator | Distributor allocation | Gets a quota, pays more for anything above it |
| Homelab, single unit | Retail and reseller | Pays spot, sees stockouts on popular capacities |
| Used market | Secondary, off-lease | Tightens last, stays expensive longest |

The last row is the one people misread. Used and recertified drives do not get cheap during a shortage, they get expensive with a lag, because the supply of off-lease drives is fixed by what was bought three to five years ago. A shortage that starts now shows up in the used market as rising prices eighteen months from now, not as a glut.

## The arithmetic that decides buy versus wait

The number that matters is not price per drive. It is price per usable terabyte after redundancy, because that is what your data actually costs.

```python
def usable_tb(raw_tb, count, raid="raidz2", parity=2):
    # RAIDZ2 loses `parity` disks of capacity, roughly, ignoring padding
    return (count - parity) * raw_tb if raid == "raidz2" else (count - 1) * raw_tb

def cost_per_usable(prices, count, raid="raidz2"):
    for raw_tb, price in prices:
        u = usable_tb(raw_tb, count, raid)
        print(f"{raw_tb:>3} TB x{count}  ${price:>5} each  usable {u:>6.1f} TB  "
              f"${price*count/u:>6.2f}/TB usable")

# eight-bay chassis, RAIDZ2, three capacity options
cost_per_usable([(12, 289), (16, 399), (20, 519)], 8)
```

Run that with today's prices and the ranking is rarely the one people expect. Larger drives usually win on cost per usable terabyte even at a premium, because the chassis, the PSU, the bays and the power bill are fixed costs that do not scale with capacity. A 20 TB drive at $519 in an eight-bay RAIDZ2 gives 120 TB usable; a 12 TB drive at $289 gives 72 TB, and the difference in drives is $1,400 against $1,950 for the extra 48 TB, which is $11.50 per terabyte for capacity you will use for years.

The counter-argument is [rebuild time](/posts/da6166dd/), and it is real. A RAIDZ2 of eight 20 TB drives takes days to rebuild, and during those days you are one failure from losing the pool. If your array already sits at 80% full, the larger drive buys you capacity and buys you a longer exposure window at the same time.

## Where the shortage bites first in a homelab

Three places, in this order.

The first is the number of drives you can afford to keep as cold spares. A spare is the cheapest insurance in storage and the first thing cut when prices rise. If you are running a pool with any parity at all, keep one spare on the shelf for the capacity you actually deployed, and buy it with the array rather than after the failure.

The second is the temptation to shuck. External drives have historically been cheaper per terabyte than bare drives because the retail channel is subsidised. During a shortage that arbitrage gets thin and then inverts, and shucked drives from the same batch share a failure mode that makes them poor array members. Check the model number against the SMR list before buying a stack of them, because a [shucked SMR drive](/posts/35b268a0/) in a RAIDZ pool is a performance cliff you discover during a rebuild.

The third is the upgrade you have been deferring. If your pool is above 75% full, ZFS write performance degrades as free space fragments, and the fix is capacity. Waiting for a price drop means waiting through a shortage with a pool that gets slower every month.

## The five-year cost, not the sticker price

The number that actually decides a storage purchase is cost per usable terabyte over the life of the drives, and at current prices the power term has become big enough to change the ranking.

A 3.5-inch drive at idle draws roughly 5 W and at load 8 to 9 W, and a NAS with eight drives is never fully idle. Call it 6 W average per drive, which is 52.6 kWh per drive per year. At $0.15 per kWh that is about $7.90 a year per drive, or $39.50 over five years, and that number does not change with capacity. Eight drives, five years, roughly $316 of electricity for the array.

| Item | 12 TB x8 | 20 TB x8 |
|---|---|---|
| Drive cost at the prices above | $2,312 | $4,152 |
| Usable capacity, RAIDZ2 | 72 TB | 120 TB |
| Power over five years, 6 W average | ~$316 | ~$316 |
| Cost per usable TB, five years | $36.50 | $37.23 |

The two columns land within 2% of each other, which is the real answer: at these prices capacity is close to linear and the chassis, the power and your time are the fixed part. That means the decision should be made on bays and rebuild time rather than on cost per terabyte, and it means a small price difference between capacities is not a reason to buy the smaller drive.

## The decision, with a date on it

Do three things this week and the decision makes itself.

Price one drive in each of three capacities from two vendors, write the numbers into a small CSV, and run the cost-per-usable calculation above on your actual bay count and parity choice. Then write down the date. If the cheapest option per usable terabyte is within 10% of what you paid last time, buy now, because the forward commitment says the next four quarters are already spoken for. If it is 40% higher, check whether the capacity you need can come from deleting data you are hoarding rather than from a new drive.

And record the price you paid, the date, and the vendor in the same file as your pool layout. In eighteen months, when the shortage reaches the used market, that line is the only reliable benchmark you will have for whether a recertified drive is a bargain or a trap.

## FAQ

**Is Seagate sold out of hard drives for the next year?**

Seagate has committed all the hard drive capacity it expects to produce across the next four quarters. It is still offering additional production at higher prices to test where demand breaks. For a buyer, that means the drive you planned to buy is not waiting for a discount.

**Why are used and recertified drives getting more expensive during the shortage?**

Used and recertified drives do not get cheap during a shortage; they get expensive with a lag. The supply of off-lease drives is fixed by what was bought three to five years ago. A shortage starting now shows up in the used market as rising prices eighteen months from now, not as a glut.

**Does a larger drive actually cost less per usable terabyte?**

Usually yes. Larger drives tend to win on cost per usable terabyte even at a premium, because the chassis, PSU, bays and power bill are fixed costs that do not scale with capacity. In an eight-bay RAIDZ2, a 20 TB drive at $519 gives 120 TB usable, while a 12 TB drive at $289 gives 72 TB.

**What is the downside of buying the largest drives for a RAIDZ2 array?**

Rebuild time. A RAIDZ2 of eight 20 TB drives takes days to rebuild, and during those days you are one failure from losing the pool. If your array already sits at 80% full, the larger drive buys capacity and a longer exposure window at the same time.

**When should I buy instead of waiting for prices to fall?**

Buy now if the cheapest option per usable terabyte is within 10% of what you paid last time, because the forward commitment says the next four quarters are already spoken for. If it is 40% higher, check whether the capacity you need can come from deleting data rather than from a new drive.

## Sources

- [Seagate has sold out all of next year's HDD supply, keeps ...](https://www.tomshardware.com/pc-components/hdds/seagate-has-sold-out-all-of-next-years-hdd-supply-keeps-raising-prices-to-test-demand-and-still-hasnt-hit-a-price-ceiling-margins-surge-from-20-percent-to-60-percent-amid-14-quarter-shortage)
- [Seagate Sold Out Its 2027 HDD Production, Sees Room for ...](https://www.techpowerup.com/355785/seagate-sold-out-its-2027-hdd-production-sees-room-for-higher-prices)
