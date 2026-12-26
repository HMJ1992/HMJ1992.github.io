---
title: "Nine Days Locked Out of a 401(k): What a Recordkeeper Outage Does to Your Access"
date: 2026-12-12 10:02:40
updated: 2026-12-12 10:02:40
tags:
  - security
categories:
  - Investing
keywords: "retirement, outage, security, nine days locked out of a 401 k what a recordkeeper outage does to you"
description: "During a recordkeeper outage contributions keep flowing while loans, distributions and rollovers stop, and the evidence trail you keep decides the outcome"
cover: /img/covers/e64f5478.webp
abbrlink: "e64f5478"
---
*

When a recordkeeper goes down, your contributions keep flowing and your balance keeps moving with the market. What stops is every action that needs a human on the other side — loans, distributions, rollovers, beneficiary changes. Plan for the second list, and do not confuse a login failure with a data loss.

MarketWatch reported that a cyber incident at Principal Financial, one of the largest retirement-plan providers in the United States, left customers locked out of their 401(k) accounts for a ninth day as of Friday, and that the stock fell as the market absorbed how long the outage had run. Thousands of employees were affected across the plans the firm administers.

## What still works and what does not

| Action | During a recordkeeper outage | What to do instead |
|---|---|---|
| Payroll deferral continuing | Yes, it is a payroll instruction | Check one payslip for the deferral line |
| Balance moving with the market | Yes, holdings are custodied | Read the fund fact sheet, not the portal |
| Rebalancing | No | Nothing urgent; note the date you wanted to |
| Plan loan | No | Employer HR, and expect a queue |
| Hardship withdrawal | No | Employer HR; keep the reason documented |
| Rollover out or in | No | Wait; a partial rollover is worse than a late one |
| Beneficiary update | No | Do it in the first week the portal returns |
| Address or bank change | Usually no | Do not attempt it by email |

The distinction that matters is between money movement you initiate and money movement that happens to you. Contributions are deducted by payroll and forwarded by the employer; a recordkeeper outage does not stop the deduction, and the money lands in the plan when the recordkeeper's systems accept it again. Your balance is not frozen in the market sense either — the funds are held at a custodian and priced daily regardless of whether you can log in.

## Why nine days is a different category of event

A one-day portal outage is an inconvenience. Nine days starts to touch things with deadlines: a loan repayment scheduled to come from payroll, a distribution election tied to a separation date, a rollover check that expires, a required minimum distribution with a calendar year attached to it.

Most of those have relief mechanisms, and the relief runs through the plan sponsor — your employer, which is the fiduciary for the plan — not through the recordkeeper's call centre. That is the single most useful thing to know during an outage: your first call is HR, not the provider, because HR can open a case as a plan-level issue rather than as one of thousands of individual tickets.

Do not assume that a missed election is automatically excused. Assume instead that the burden of showing you tried on time falls on you, and that [the evidence is what you kept](/posts/da51b839/). Screenshots with timestamps, emails to HR, and the dates you attempted each action are the entire case.

```bash
# Build a timestamped evidence trail while the portal is down.
# Run once a day; the log is what you hand to HR or a regulator later.
ts=$(date -u +%Y-%m-%dT%H:%M:%SZ)
mkdir -p ~/401k-outage/$ts
cp ~/Downloads/statement-*.pdf ~/401k-outage/$ts/ 2>/dev/null
echo "$ts attempted login: $(curl -s -o /dev/null -w '%{http_code}' --max-time 20 https://your-plan-portal.example)" \
  >> ~/401k-outage/timeline.log
sha256sum ~/401k-outage/$ts/*.pdf >> ~/401k-outage/manifest.txt 2>/dev/null
tail -3 ~/401k-outage/timeline.log
```

A hash manifest looks excessive until someone asks whether the statement you are quoting is the one the system produced. It takes four seconds a day and settles that argument.

## The loan repayment that is still being deducted

[A 401(k) loan is repaid through payroll](/posts/ab35df90/), and the repayment schedule lives in the recordkeeper's system. If that system is offline, the deduction usually keeps happening at payroll and the credit may not post until the recordkeeper is back, which leaves a participant who looks delinquent through no fault of their own.

The consequence of a missed payment is not cosmetic: an outstanding loan that goes unpaid past the plan's cure period can be treated as a distribution, with tax and a possible early-withdrawal penalty attached. That is the one place where a nine-day outage can cost real money rather than convenience, and it is the reason to ask HR in writing whether loan repayments in the outage window were credited and whether any cure period has been extended.

Keep the payslips. A pay stub showing the deduction is the evidence that the money left your salary, and it moves the question from whether you paid to where the payment went.

## The phishing window is open now

Every long outage produces a wave of messages that look like the provider offering to "restore access" or "verify your identity to release your balance". The pattern is consistent: a link, a login form on a domain that is nearly right, and a request for the credentials you have been unable to use for nine days, which makes the request feel like relief.

Two rules cover it. Navigate to the portal by typing the address, never from a message. And treat any request for your plan PIN, one-time code, or full account number as hostile, because a provider restoring service does not need your credentials to do it.

## What the plan sponsor can and cannot do

Your employer is the plan fiduciary. That gives HR a route the recordkeeper's call centre does not have: they can ask the provider for a plan-level status, a remediation timeline, and a written statement about contributions in transit, and they can escalate through the provider's relationship manager rather than a queue.

What they cannot do is make a transaction happen. A distribution or a loan requires the recordkeeping system, and no amount of escalation substitutes for a system that is offline. This is why the useful question is not "can you process my rollover today" but "what is the plan's position on requests that were in flight when the outage began".

There is also a disclosure obligation that runs on a calendar. Plan-level events that affect participants' ability to direct their accounts are the sort of thing that ends up in a participant notice, and asking when that notice is due is a legitimate question that tends to produce a more precise timeline than asking when the portal will be back.

## What to ask HR for, in one message

Ask three things in a single email: whether contributions deducted during the outage were transmitted and invested, on what dates; whether any loan or distribution deadline has been extended for plan participants; and whether the plan will waive or reimburse fees triggered by the outage. Get the answers in writing, because the third one is negotiable and the first two are facts you will need if the timeline turns out to be longer than nine days.

Add a fourth question if you were mid-transaction when access stopped: what state is that request in. A half-submitted rollover is the one case where waiting can cost you, and the answer decides whether you chase it or drop it.

## The check to run the week access returns

Log in and verify four lines before you do anything else: the contribution amounts for each pay period in the outage window, the investment dates attached to them, any pending transaction that was queued, and your beneficiary designations. Then change your password if the provider has not forced it, and check that the contact email on file is still yours — an attacker who got into a recordkeeper often starts by changing where statements go.

## FAQ

**What still works during a recordkeeper outage?**

Payroll deferrals continue because they are a payroll instruction, and your balance keeps moving with the market because holdings are custodied and priced daily. What stops is anything needing a human on the other side: rebalancing, loans, hardship withdrawals, rollovers, beneficiary updates, and usually address or bank changes. Check one payslip for the deferral line.

**Who should I contact during a 401(k) recordkeeper outage?**

Your first call is HR, not the provider, because your employer is the plan fiduciary and can open a case as a plan-level issue rather than as one of thousands of individual tickets. HR can ask for a plan-level status, a remediation timeline, and a written statement about contributions in transit.

**Can a missed 401(k) loan payment during an outage be treated as a distribution?**

Yes. An outstanding loan unpaid past the plan's cure period can be treated as a distribution, with tax and a possible early-withdrawal penalty attached. Ask HR in writing whether loan repayments in the outage window were credited and whether any cure period has been extended, and keep the payslips showing the deduction left your salary.

**What should I check when portal access returns?**

Verify four lines before anything else: contribution amounts for each pay period in the outage window, the investment dates attached to them, any pending transaction that was queued, and your beneficiary designations. Then change your password if the provider has not forced it, and confirm the contact email on file is still yours.

**How do I protect myself from phishing during a recordkeeper outage?**

Navigate to the portal by typing the address, never from a message, and treat any request for your plan PIN, one-time code, or full account number as hostile. A provider restoring service does not need your credentials to do it. Outages produce messages offering to "restore access" or "verify your identity to release your balance."

## Sources

- [Principal Financial's 401(k) plans are back online following ...](https://www.marketwatch.com/story/principal-financials-401-k-plans-are-back-online-following-cybersecurity-outage-e7fa4735)
- [Principal CEO points to scary detail about its 401(k) outage](https://www.thestreet.com/retirement/principal-ceo-ai-cyberattack-401k-outage)
