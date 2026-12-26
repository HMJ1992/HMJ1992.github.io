---
title: "600 Million Poisoned Records: Auditing a Dataset You Did Not Build"
date: 2026-12-05 09:36:39
updated: 2026-12-05 09:36:39
tags:
  - ai
categories:
  - AI
keywords: "datasets, poisoning, dedup, 600 million poisoned records auditing a dataset you did not build"
description: "A 600-million-record poisoning campaign against scraped data is cheap to run, so provenance, dedup and a self-built eval set are the checks that scale"
cover: /img/covers/561a42db.webp
abbrlink: 561a42db
---
*

Any dataset you did not build yourself is untrusted at the row level, and a 600-million-record poisoning campaign is cheap enough that the attacker's budget is no longer the limiting factor. Provenance, near-duplicate clustering and a small evaluation set you generated yourself are the three checks that still work at that scale.

Sogen Handa told Tom's Hardware this week that he generated roughly 600 million fake records with AI and published them through a deliberately flimsy website, on the theory that scrapers would hoover them up and sell them on. Whatever you think of the tactic, the numbers behind it are worth sitting with, because they say something unflattering about how training data gets bought.

## What 600 million records costs to make

The campaign is only interesting because it is affordable. Take a record as 150 to 250 tokens of synthetic text. At 200 tokens, 600 million rows is 120 billion tokens. At a [bulk API price](/posts/5a2dad84/) of 15 cents per million input tokens and 60 cents per million output, generating that volume costs somewhere in the low five figures. Generating it once, at low quality, with a smaller local model, costs less than the electricity.

| Item | Value | Note |
|---|---|---|
| Records | 600,000,000 | as claimed by the artist |
| Tokens per record | ~200 | assumed, typical for a short profile |
| Total tokens | 1.2e11 | derived |
| Generation cost at $0.60/M output | ~$72,000 | derived, list price |
| Generation cost on a local 8B model | power only | days of GPU time |
| Storage at 1 KB per record | ~600 GB | derived |

Now compare that to the price of a scraped dataset with a plausible-looking row count. The asymmetry is the whole attack: defense requires reviewing rows, offense requires generating them.

## Why dedup catches more than it should

Poisoned corpora are repetitive in a way that organic text is not. A generator asked for 600 million distinct records produces families of near-identical rows with swapped names and numbers. That is exactly what MinHash and its variants are built to find, and it runs in linear time with a fixed memory budget.

The check is worth running even on data you trust, because the same clustering exposes ordinary crawl duplication, which silently multiplies the weight of whatever got mirrored most.

```python
from datasketch import MinHash, MinHashLSH
import re, sys

def shingles(text, k=5):
    w = re.findall(r"[a-z0-9]+", text.lower())
    return {" ".join(w[i:i+k]) for i in range(max(0, len(w)-k+1))}

lsh = MinHashLSH(threshold=0.8, num_perm=128)
dupes = 0
for i, line in enumerate(open("corpus.jsonl")):
    text = line.strip()
    m = MinHash(num_perm=128)
    for s in shingles(text):
        m.update(s.encode())
    if lsh.query(m):
        dupes += 1
        continue
    lsh.insert(str(i), m)

print(f"near-duplicates: {dupes}", file=sys.stderr)
```

A threshold of 0.8 catches templated output while leaving genuinely similar prose alone. Run it at 0.9 first, look at what survives, then loosen. If more than a few percent of a purchased corpus collapses into clusters, the corpus is generated or mirrored and its effective size is a fraction of what you paid for.

## Canary strings and provenance

Two cheaper checks come before any clustering. The first is a canary: seed your own published text, your internal docs, and a handful of nonsense sentences with unique tokens, then grep the candidate dataset for them. If your canary appears, the dataset contains your data, which tells you the seller's [provenance claim is false](/posts/e082785a/) and gives you a legal argument.

The second is a provenance chain. Every row should carry a URL, a fetch timestamp and a hash of the fetched bytes. Rows without a URL are not data, they are assertions. When a supplier cannot produce a URL for a row, that row costs you more in risk than it returns in signal.

| Check | Cost per 1M rows | Catches |
|---|---|---|
| Canary grep | seconds | leakage of your own text |
| URL presence and hash | seconds | unverifiable rows |
| Domain entropy | minutes | single-site floods |
| MinHash at 0.8 | minutes | templated generation, mirrors |
| Perplexity outlier scan | GPU hours | machine text, garbled rows |
| Manual sample of 200 rows | an afternoon | everything else, sometimes |

Domain entropy is the underrated one. Count distinct registrable domains per 10,000 rows. A healthy crawl spreads across hundreds. A poisoned or farmed corpus clusters on a handful, and the cluster is visible before you read a single row.

## The evaluation set you have to own

[Contamination is the failure that hurts quietly](/posts/dc7052ae/). If two percent of your eval set appears in training data, your scores are inflated by an amount you cannot estimate, and every decision downstream inherits the error. The defense is boring: write the eval set yourself, keep it out of every pipeline, and version it with a hash so you notice when it changes.

| Contamination | Effect on a 70% baseline | Detectable? |
|---|---|---|
| 0.1% | ~0.3 points | no |
| 1% | ~3 points | marginally |
| 5% | ~12 points | yes, with n-gram overlap |
| 20% | model memorizes answers | obviously |

Those point estimates are derived from the usual assumption that a memorized item scores near 100 percent, so a contaminated fraction f adds roughly f times the gap to the ceiling. They are a sanity model, not a measurement.

Check overlap with 13-gram matching against the training shards before you train, and again after, because pipelines get re-run with different data and nobody updates the eval.

## The seller's incentives

Dataset marketplaces are paid per row or per token, and almost none of them sample what they ship. That is not malice, it is the structure of the business: verifying a billion rows costs more than scraping them.

| Claim on the listing | How to test it | Failure looks like |
|---|---|---|
| "Unique records" | MinHash at 0.8 | 40% collapse into clusters |
| "Human written" | perplexity spread, burstiness | uniform sentence lengths |
| "Scraped from N domains" | registrable domain count | three domains, 90% of rows |
| "No PII" | regex plus a model pass | phone numbers in free text |
| "License: research only" | read the license | no license file at all |

The license row is the one that gets ignored until a lawyer asks. A dataset with no license file is not public domain; it is unlicensed, which is a worse position than a restrictive license you can evaluate.

## What to do with a dataset you already have

Pick 200 rows at random, read them, and count how many you would defend in public. Then run the four cheap checks in order: canary, URL presence, domain entropy, MinHash at 0.8. Whatever survives, hash and freeze, and record the hash in the training config so a future run cannot silently pick up a different file with the same name.

The poisoning campaign is not the threat model for most teams. The threat model is buying a corpus, never looking at it, and shipping a model whose failure mode nobody can trace back to a row.

## FAQ

**How much does it cost to generate 600 million fake records with AI?**

At roughly 200 tokens per record, 600 million rows is about 120 billion tokens. At a bulk API price of 15 cents per million input tokens and 60 cents per million output, generating that volume costs somewhere in the low five figures — around $72,000 at list price. Generating it once with a smaller local model costs less than the electricity.

**How do you detect near-duplicate or templated rows in a dataset?**

Run MinHash or a similar clustering method at a threshold of 0.8, which catches templated output while leaving genuinely similar prose alone. A generator asked for 600 million distinct records produces families of near-identical rows with swapped names and numbers, and those collapse into clusters. If more than a few percent of a purchased corpus clusters together, the corpus is generated or mirrored.

**What is a canary string and what does it tell you about a dataset?**

A canary is a unique token seeded into your own published text, internal docs, or nonsense sentences, which you then grep for in the candidate dataset. If the canary appears, the dataset contains your data, which shows the seller's provenance claim is false and gives you a legal argument. It takes seconds per million rows.

**How do you check whether a dataset was scraped from many domains?**

Count distinct registrable domains per 10,000 rows. A healthy crawl spreads across hundreds of domains, while a poisoned or farmed corpus clusters on a handful. The cluster is visible before you read a single row, and the check takes minutes per million rows.

**How much does eval set contamination inflate benchmark scores?**

Under the assumption that a memorized item scores near 100 percent, a contaminated fraction f adds roughly f times the gap to the ceiling. On a 70% baseline, 1% contamination adds about 3 points, 5% adds about 12 points, and 20% means the model memorizes answers. These are a sanity model, not a measurement.

## Sources

- [A Japanese Artist Built a Trap for Hackers Using 600 Million Fake Identities On](https://tech.yahoo.com/cybersecurity/articles/japanese-artist-built-trap-hackers-172305678.html)
- [Japanese Artist Uses AI to Generate 600 Million Fake Records to Disrupt Stolen D](https://ainewsreport.org/blog/japanese-artist-uses-ai-to-generate-600-million-fake-records-to-disrupt-stolen-data-market)
- [Tom's Hardware](https://www.tomshardware.com/tech-industry/cyber-security/japanese-artist-creates-600-million-fake-records-with-ai-to-poison-the-well-of-stolen-data-sold-online-spoof-database-hosted-on-deliberately-flimsy-website-envision-every-country-having-fictional-information-in-the-future)
