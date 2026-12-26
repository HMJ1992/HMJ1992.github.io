---
title: "A Crypto Trust Bank Charter: What It Changes About Where Your Coins Sit"
date: 2026-12-05 09:50:39
updated: 2026-12-05 09:50:39
tags:
  - cost
categories:
  - Crypto & Web3
keywords: "custody, regulation, reserves, a crypto trust bank charter what it changes about where your coins sit"
description: "A national trust charter changes the legal container around customer coins, not the coins, so custody terms and insolvency remoteness still decide your risk"
cover: /img/covers/de627402.webp
abbrlink: de627402
---
*

A trust bank charter changes the legal container around your coins, not the coins. It is a real upgrade in fiduciary duty and a real downgrade in the assumption that anyone is insuring you, and the custody agreement still decides what happens to your balance if the entity fails.

CoinDesk reported this week that Payward, the parent of Kraken, cleared a key regulatory hurdle toward becoming a US crypto trust bank. The temptation is to read that as regulated now, therefore safer. The accurate reading is narrower and more useful: the entity holding your assets acquires a fiduciary standard and a supervisory exam cycle, and it explicitly does not become a bank in the deposit-insurance sense.

## Trust bank, commercial bank, exchange

These are three different legal animals with three different failure modes, and the marketing around them is deliberately blurry.

| Structure | Takes deposits | Insured | Customer assets on balance sheet | Primary duty |
|---|---|---|---|---|
| Commercial bank | yes | FDIC up to the limit | yes, they are liabilities | prudential safety |
| Trust bank | no | no | no, held in fiduciary capacity | fiduciary duty to beneficiary |
| Exchange, custodial | no | no | depends on terms, often yes | contract terms |
| Self-custody | n/a | n/a | no | yours |

The third row is the one that matters. On an exchange, your coins are frequently commingled with the firm's own inventory, and in an insolvency you are an unsecured creditor standing in line with everyone else. In a trust arrangement the assets are supposed to be segregated and outside the estate. Supposed to be is doing work in that sentence, and the work is done by the [custody agreement](/posts/56d73ad5/) and by whether the segregation is operationally true.

## What the charter does not do

It does not insure anything. There is no FDIC coverage on a trust bank balance, and no equivalent of SIPC for coins. If the custodian loses keys through negligence, the fiduciary duty gives you a claim, not a payout.

| Assumption | Reality under a trust charter |
|---|---|
| My coins are insured | no deposit insurance, no SIPC |
| The regulator guarantees repayment | the regulator supervises, it does not backstop |
| Segregated means off balance sheet | only if the agreement and audits say so |
| Trust charter means no counterparty risk | staking and lending still create it |
| A federal charter removes state rules | state money transmission can still apply |

The last row trips people up. A federal trust charter does not automatically preempt state licensing for every activity the group performs, and the group usually runs several entities. Which entity holds your coins has a specific answer in the terms of service, and the answer changes when you move between products.

## Read the custody terms like an engineer

Four clauses decide almost everything. Find them, quote them, and keep the version you signed.

```bash
# the entity that actually holds the assets
curl -s https://exchange.example/legal/terms |   grep -oiE "custod(ian|y)|trust (company|bank)|segregat[a-z]*" | sort | uniq -c

# who the sub-custodians are, if listed
curl -s https://exchange.example/legal/custody-policy |   grep -oiE "(sub-?custodian|third[- ]party custodian)[^.]{0,120}"
```

Grep is crude but it beats reading forty pages of prose. Then confirm three things by hand: whether assets sit in a segregated account titled to customers, whether the custodian may lend or rehypothecate them, and what happens on insolvency.

| Clause | Good | Bad |
|---|---|---|
| Segregation | titled accounts, named trustee | pooled in our omnibus wallet |
| Rehypothecation | prohibited | may lend in the ordinary course |
| Insolvency | assets return to customers | subject to claims of creditors |
| Sub-custody | named, audited | affiliates and third parties |
| Staking | opt-in, slashing disclosed | automatic, slashing socialized |

An opt-in staking clause with disclosed slashing is fine. Automatic staking where slashing losses are socialized across all customers is a transfer of risk you never agreed to, and it shows up as a smaller balance during a network incident rather than as a line in a document.

A fifth clause is worth reading even though it is not in the custody section: the fee schedule. Custody fees at trust banks are often charged in basis points per year on assets held, which quietly changes the calculus for a long-term holder sitting on a large balance in a low-yield asset. Read the number before you decide the arrangement is free.

## Proof of reserves is a weaker instrument than it looks

A reserves attestation proves a point-in-time snapshot of assets, not liabilities, unless the firm also publishes customer balances. Most do not, and the ones that do use a Merkle tree so you can [verify your own leaf](/posts/e5098697/) without seeing anyone else's.

```python
import json, hashlib

def leaf(account_id, balance, salt):
    return hashlib.sha256(f"{account_id}:{balance}:{salt}".encode()).hexdigest()

def verify(path, root):
    h = leaf(*path["self"])
    for side, sib in path["siblings"]:
        h = hashlib.sha256((sib + h if side == "left" else h + sib).encode()).hexdigest()
    return h == root

att = json.load(open("attestation.json"))
print("included:", verify(att["path"], att["root"]))
print("total liabilities:", att["total_liabilities"])
print("coverage:", att["total_assets"] / att["total_liabilities"])
```

The number that matters is coverage, and a coverage of 1.00 at one timestamp says nothing about the next block. What you can verify is inclusion: your leaf exists in a tree whose root the auditor signed. That is a real check, just a small one.

## Where the custody chain actually breaks

Custody is a chain of four links, and the charter only strengthens the second one. Knowing which link failed in past incidents is the fastest way to size the risk you are carrying.

| Link | Failure mode | Past example shape | Charter helps |
|---|---|---|---|
| Your own access | phishing, SIM swap, lost 2FA | account takeover | no |
| Platform operations | commingling, bad internal controls | estate fights over customer funds | partly |
| Sub-custodian | insolvency, jurisdictional freeze | assets trapped in a bankruptcy | partly |
| Blockchain | chain halt, stuck withdrawals | withdrawal queues for weeks | no |

The second link is where a trust charter does real work, because fiduciary custody imposes books-and-records and audit obligations that an ordinary exchange licence does not. The third link is where it does least, since the charter covers the entity, not the offshore sub-custodian holding the keys.

That distinction has a practical test. Ask which legal entity holds the coins, then ask which jurisdiction that entity's sub-custodian sits in. If the answer is a different country with different insolvency law, the charter is protecting you from one failure and not from the next.

## What to change on Monday

Open your exchange's terms, search for segregat, lien, rehypothecat and insolvency, and write the four answers into a note with the date and the URL. Then compare the balance you keep there against the amount you would need to recover in a ninety-day freeze. Anything above that number belongs in self-custody, where the only custodian risk is your own key handling.

A charter improves the odds. It does not remove the question.

## FAQ

**Does a crypto trust bank charter mean my coins are insured?**

No. A trust bank charter does not provide FDIC deposit insurance, and there is no SIPC equivalent for coins. If the custodian loses keys through negligence, the fiduciary duty gives you a claim, not a payout. The regulator supervises the entity but does not backstop it.

**What is the difference between a trust bank and a commercial bank for holding crypto?**

A commercial bank takes deposits, is FDIC-insured up to the limit, and holds customer assets on its balance sheet as liabilities. A trust bank takes no deposits, is not insured, holds assets in a fiduciary capacity rather than on its balance sheet, and owes a fiduciary duty to the beneficiary instead of a prudential safety mandate.

**Does a trust charter mean my coins are segregated and outside the estate if the firm fails?**

Only if the custody agreement and audits say so. In a trust arrangement assets are supposed to be segregated and outside the estate, but "supposed to be" depends on whether the segregation is operationally true. Check whether assets sit in titled accounts with a named trustee or are pooled in an omnibus wallet.

**Which custody clauses decide what happens to my coins?**

Four clauses decide almost everything: segregation, rehypothecation, insolvency treatment, and sub-custody. Also check the staking clause—opt-in with disclosed slashing is fine, while automatic staking with socialized slashing losses is risk you never agreed to. Read the fee schedule too, since custody fees are often charged in basis points per year on assets held.

**Does proof of reserves prove my coins are safe?**

No. A reserves attestation proves a point-in-time snapshot of assets, not liabilities, unless the firm also publishes customer balances, and most do not. The number that matters is coverage, and a coverage of 1.00 at one timestamp says nothing about the next block. What you can verify is inclusion: your leaf exists in a tree whose root the auditor signed.

## Sources

- [Payward receives conditional approval to charter ...](https://www.payward.com/press-release/payward-conditional-approval-national-trust-charter)
- [Payward National Trust Company – Charter Application ...](https://www.occ.treas.gov/topics/charters-and-licensing/public-comment/payward-national-trust-company.pdf)
- [Corporate Decision #1399 December 2026](https://www.occ.gov/topics/charters-and-licensing/interpretations-and-decisions/2026/cd1399.pdf)
