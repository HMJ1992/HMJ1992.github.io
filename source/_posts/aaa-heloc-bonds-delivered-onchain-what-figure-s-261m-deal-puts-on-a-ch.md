---
title: "AAA HELOC Bonds Delivered Onchain: What Figure's $261M Deal Puts on a Chain"
date: 2026-12-11 09:54:04
updated: 2026-12-11 09:54:04
tags:
  - cost
categories:
  - Crypto & Web3
keywords: "rwa, securitization, custody, aaa heloc bonds delivered onchain what figure s 261m deal puts on a ch"
description: "Figure's $261 million HELOC securitization moved issuance, custody and financing onchain, while the credit risk stayed in the loan pool"
cover: /img/covers/f8bd5b55.webp
abbrlink: "f8bd5b55"
---
*

Figure's $261 million HELOC securitization is a genuine step for onchain credit, but what moved onchain is the bond's issuance, delivery, custody and financing; the credit risk still sits in a pool of home equity lines, and the number that decides whether the AAA tranche is safe is its attachment point, not the chain it lives on.

The Block reported on December 10 that an asset manager and a family office used Navra to buy, take custody of and finance AAA-rated bonds issued natively onchain as part of Figure Technology's $261 million HELOC securitization. The senior bonds sit in Navra MPC wallets, the asset manager uses embedded qualified custody through tZERO, and both investors financed their positions through Figure's Prime lending marketplace. Navra calls it the first transaction to combine purchase, onchain delivery, qualified custody and financing of a AAA-rated security through a single platform.

That is a real operational milestone. It is also narrower than the phrase "onchain bonds" suggests, and the difference matters if you are being asked to treat a tokenised AAA as collateral.

## What moved, and what did not

| Layer | Onchain? | Who holds the obligation |
|---|---|---|
| HELOC origination and servicing | No | Originator and servicer, reported periodically |
| Securitisation trust and waterfall | Registry on Provenance, payments offchain | Trustee |
| Bond issuance and delivery | Yes, natively on Provenance | Trust, token as book-entry claim |
| Custody | MPC wallets plus tZERO qualified custody | Navra and tZERO |
| Financing against the position | Figure Prime marketplace | Figure |

The distinction is not pedantry. A token that represents a beneficial interest in a trust is only as good as the trust agreement, the servicer's reporting and the trustee's willingness to act. The chain shortens settlement and makes the holder register legible to software. It does not make a delinquent borrower pay.

Figure's own numbers give a sense of the pipeline behind the deal. Provenance carries more than $28 billion in real-world assets according to Navra, Figure's ecosystem originates more than $2 billion per month onchain, second-quarter net income rose 192% year over year to $87 million, and consumer loan marketplace volume rose 132% to $4.3 billion.

## Attachment point is the whole story

A HELOC pool is not a bond. A home equity line is revolving credit drawn against a house, usually behind a first mortgage, and the loss timing is slow: draw period, repayment, delinquency, foreclosure, liquidation. A pool that looks clean for eighteen months can produce its losses in year four, which is why the attachment point has to be compared against a cumulative loss curve rather than a single quarter's delinquency number.

Losses arrive when borrowers default and home prices fall below the amount owed. A tranche structure converts those losses into a waterfall, and the AAA tranche only takes a loss after everything below it is wiped out. That threshold is the attachment point, and it is the only number that answers "how safe is AAA" without reading the rating agency's model.

```python
def tranche_loss(pool_loss, attach, detach):
    """Loss allocated to a tranche as a share of its own principal."""
    width = detach - attach
    absorbed = min(max(pool_loss - attach, 0.0), width)
    return absorbed / width

# illustrative 80/12/8 stack, not Figure's actual structure
for loss in (0.02, 0.05, 0.10, 0.20):
    print(loss, "pool loss ->",
          f"AAA {tranche_loss(loss, 0.20, 1.00):.0%},",
          f"mezz {tranche_loss(loss, 0.08, 0.20):.0%},",
          f"equity {tranche_loss(loss, 0.00, 0.08):.0%}")
```

With an 8% equity piece and a 12% mezzanine piece, the senior tranche attaches at a 20% cumulative pool loss. A 5% pool loss wipes out 62.5% of the equity and touches nothing else. A 20% pool loss is where the AAA starts to bleed. Those percentages are illustrative, and the structure in Figure's deal is not public in the reporting, so the first job for anyone buying the token is to [get the actual attachment and detachment points](/posts/e5098697/) from the offering documents.

## Qualified custody changes keys, not credit

MPC custody splits a signing key into shares so that no single machine can move the asset. Qualified custody adds a regulated entity with segregated accounts and audited controls. Both are improvements over a [single hot wallet](/posts/873292b4/). Neither tells you what happens if the servicer stops reporting or the trustee resigns.

The operational details are where these structures fail quietly. Ask how shares are held, what the policy engine allows without a second approver, and whether the signing quorum is spread across legal entities or just across machines in one data centre. A three-of-five quorum that all sits behind one cloud account is a single point of failure with a compliance certificate attached.

| Question | Why it changes the answer |
|---|---|
| Who is the trustee, and what are their duties on servicer default? | Determines whether token holders have a path to the cash flows |
| Who services the HELOCs, and how often is pool data published? | Without reporting, the token price is a guess |
| What is the weighted average CLTV and FICO at origination? | The two inputs that drive default and loss severity |
| What is the advance rate at issuance? | Sets how much cushion exists before the equity is gone |
| Can the position be refinanced, and at what haircut? | Figure Prime financing is the exit route for these holders |
| What are the transfer restrictions on the token? | A security token with no secondary market is a hold-to-maturity instrument |

The financing leg is the one that deserves the most scepticism. Both investors financed through Figure's Prime marketplace, which means the same group originated the loans, issued the bonds, provided the marketplace and lent against the position. That is not fraud, and Figure has done it for years offchain. It does mean the "onchain" label describes the rails, not the independence of the parties.

## What to ask before using a token like this as collateral

The pitch from Navra cofounder Mike Cagney is that DeFi protocols will set up lending pools against these securities, and that disintermediation lowers borrowing costs. That only works if the pool can price the collateral, which requires the six data points above to be machine-readable and current.

```bash
# what a collateral adapter needs to fetch before it can price the token
# 1. trust terms: attachment, detachment, coupon, maturity
# 2. pool report: delinquency buckets, cumulative loss, CLTV distribution
# 3. servicer identity and replacement trigger
# 4. trustee confirmation of the payment waterfall
curl -s "$POOL_REPORT_URL" | jq '.delinquency, .cumulative_loss, .wa_cltv'
```

If those fields are not available as a feed, the token is a private placement with a blockchain receipt, and any DeFi pool lending against it is underwriting on a PDF. Ask for the feed before the pool, not after.

Get the offering document for the deal, find the attachment point of the tranche you would hold, and compute the pool loss at which it first takes a dollar. If the number is above the worst cumulative loss on Figure's comparable HELOC pools, the structure is doing its job. If nobody will give you the number, the rating is the only thing you have, and a rating is an opinion with a date on it.

## FAQ

**What does it mean that Figure's HELOC bonds were issued onchain?**

It means the bond's issuance, delivery, custody and financing happened natively on Provenance, with the senior bonds held in Navra MPC wallets under tZERO qualified custody and financed through Figure's Prime lending marketplace. The HELOC origination and servicing, the securitisation trust and waterfall, and the payments remain offchain.

**What is the attachment point of a AAA tranche?**

The attachment point is the cumulative pool loss at which the AAA tranche first takes a dollar, and it is the only number that answers how safe AAA is without reading the rating agency's model. Losses flow through the waterfall, so the senior tranche only takes a loss after everything below it is wiped out. In an illustrative 8% equity and 12% mezzanine stack, the senior tranche attaches at a 20% cumulative pool loss.

**Why does qualified custody not make the bond safer?**

MPC custody splits a signing key into shares so no single machine can move the asset, and qualified custody adds a regulated entity with segregated accounts and audited controls. Both improve on a single hot wallet, but neither tells you what happens if the servicer stops reporting or the trustee resigns. Credit risk still sits in the HELOC pool, not in the keys.

**What should I check about the signing quorum?**

Ask how shares are held, what the policy engine allows without a second approver, and whether the signing quorum is spread across legal entities or just across machines in one data centre. A three-of-five quorum that all sits behind one cloud account is a single point of failure with a compliance certificate attached.

**Who financed the investors' positions, and why does that matter?**

Both investors financed their positions through Figure's Prime lending marketplace, meaning the same group originated the loans, issued the bonds, provided the marketplace and lent against the position. That is not fraud, and Figure has done it for years offchain. It does mean the "onchain" label describes the rails, not the independence of the parties.

## Sources

- [tZERO.com](https://www.tzero.com)
- [Figure - Fast, Easy Online HELOC Lender](https://www.figure.com)
