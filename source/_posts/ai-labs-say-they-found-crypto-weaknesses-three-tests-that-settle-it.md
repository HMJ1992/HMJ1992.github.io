---
title: "AI Labs Say They Found Crypto Weaknesses: Three Tests That Settle It"
date: 2026-12-06 09:41:37
updated: 2026-12-06 09:41:37
tags:
  - local llm
  - verification
categories:
  - AI
keywords: "cryptography, llm, verification, ai labs say they found crypto weaknesses three tests that settle it"
description: "OpenAI and Anthropic reported weaknesses in deployed cryptography on December 5; three checks separate a real break from a rediscovered assumption"
cover: /img/covers/5c1599ee.webp
abbrlink: 5c1599ee
---
*

OpenAI and Anthropic said on December 5 that their models found weaknesses in cryptography used online, and that NIST's post-quantum standards are unaffected. That sentence is testable in an afternoon: check whether the weakness is new, check whether it applies at the parameters you deploy, then reproduce it on one primitive. Until a reproducible artifact exists, the correct action is to inventory, not to panic.

The joint statement is short and unusually careful. It names some cryptography in use online as weaker than assumed, endorses faster adoption of the post-quantum standards, and states that those standards are not affected. The Block reported the same day that both labs attributed the findings to their models, and CoinDesk reported that [bitcoin recovered to $44,600](/posts/8f5c0c4f/) after an earlier slide below $42,000 as researchers clarified that the underlying mathematical weaknesses are not new. Two labs, one statement, a 6% intraday bounce, and no paper.

That gap is the whole story. A model is a search process with a very good prior over mathematics. When it reports a weakness, the report may be a genuine reduction, a known result it rediscovered, or a statement that is only true for parameters nobody uses. The three tests below separate those cases, and none of them require trusting the lab.

## Test one: is the break new, or newly emphasized

Every few years a decades-old observation about a hardness assumption gets rediscovered and reported as news. The tell is in the parameter set. A break of RSA-1024 in 1999 and a break of RSA-2048 in 2026 are different claims with the same shape.

| Reported claim | What confirms it | What makes it old news |
|---|---|---|
| "Factoring is easier than assumed" | A new algorithm with a complexity bound, or a record factorization | The record was already 250 digits in 2020 |
| "Discrete logs fall faster" | Published runtime on a named group | The group was already known to be weak (small subgroup, anomalous curve) |
| "Lattice problems are weaker" | A reduction with a concrete gate count | The estimate was already revised downward by NIST in 2022 |
| "The standard is broken" | A forgery or a decryption on standard parameters | A break of a toy parameter set in a paper's appendix |

The cheapest version of this test is to ask [what would have to be published](/posts/e082785a/) for the claim to be checkable, and then look for that artifact. [A model transcript is not an artifact](/posts/ab6c555f/). A model transcript plus a verification script that a second party can run is.

There is a reason to expect more of the second category from a model than from a human. A model can enumerate the parameter space of a family of curves in an afternoon, which is exactly the kind of search that produces statements true for a subset of weak parameters and false for the standard ones. That makes the findings useful as a filter on what to deploy and unhelpful as a claim about what is broken, and the two readings are one sentence apart in the same press release.

## Test two: does it touch the parameters you actually deploy

Most deployed cryptography is boring and well past the margin. The interesting question is where your stack sits close to an edge: legacy RSA-1024 certificates in an internal CA, [secp256k1 in wallets](/posts/95fb6771/), 2048-bit DH groups inherited from an old VPN profile, or a firmware image signed with something nobody has rotated since 2016.

```bash
# what key exchange does the endpoint actually negotiate
openssl s_client -connect example.com:443 -servername example.com </dev/null 2>/dev/null \
  | grep -E "Server Temp Key|Peer signature type|Protocol"

# inventory certificate key sizes across a host list
while read -r h; do
  echo | openssl s_client -connect "$h:443" -servername "$h" 2>/dev/null \
    | openssl x509 -noout -subject -dates -text 2>/dev/null \
    | grep -E "subject=|notAfter|Public-Key"
done < hosts.txt
```

Run that over your estate once and you have the real list. On this machine the output is X25519 for [key exchange](/posts/eb880639/) and an RSA-2048 signature, which is the boring case and the one that most of the internet is in. X25519 offers roughly [128-bit security against classical attackers](/posts/4625b861/); RSA-2048 offers about 112. Both are far from a 2026-vintage break and neither is post-quantum.

| Primitive | Where it usually lives | Post-quantum today | Action |
|---|---|---|---|
| X25519 key exchange | TLS 1.3 | No, replaced by ML-KEM hybrids | Enable X25519MLKEM768 where the stack supports it |
| RSA-2048 signature | TLS, S/MIME, code signing | No | Plan a migration, no emergency |
| Ed25519 | SSH, signatures | No | Long-lived host keys deserve attention |
| secp256k1 | Bitcoin, Ethereum | No | Signature migration is a protocol change, not a config change |
| SHA-256 | everywhere | Reduced margin, not broken | Nothing to do this year |

The distinction that matters is confidentiality against signatures. Key exchange can be swapped in a maintenance window and old traffic stays safe because it was never recorded at scale. Signatures are different: a key that signs for twenty years is exposed to anything that can break it inside those twenty years, which is why long-lived firmware and root keys migrate first.

## Test three: reproduce it on one primitive

Claims from a lab become engineering facts when a third party can run them. You do not need the model. You need a known-answer test at the parameters in question and a timing or complexity measurement that matches the claim's direction.

```bash
# pull the reference implementation and run its self-test at the standard parameter set
git clone --depth 1 https://github.com/pq-crystals/kyber.git
cd kyber/ref && make test && ./test_kyber768

# and check what your own TLS stack offers, sorted by preference
testssl.sh --quiet --protocols --groups example.com:443 \
  | grep -Ei "group|kem|hybrid"
```

If the primitive passes its known-answer vectors and the observed cost of the attack is far above the claimed cost, you have found a claim that does not reproduce. If the vectors pass and the attack runs in the claimed time, you have found something to act on, and the action is specific: that parameter set, in the places it is deployed.

The reverse error is also common. A break that reproduces on a laptop for a 512-bit modulus says nothing about your 2048-bit certificate, and a model that reports both in the same paragraph is not making a distinction it cares about. You are.

## What to do before the paper exists

Two actions survive regardless of how the statement resolves. First, write the inventory: every endpoint, every key size, every algorithm, with the date it was issued and the date it expires. Second, mark which of those keys are long-lived signatures, because those are the ones where a multi-year exposure window actually costs something.

The inventory is not glamorous and it does not depend on any lab being right. It is the artifact that turns the next announcement, from either company or from a competitor, into a diff against a list you already have instead of a scramble. Start with the twenty hosts that terminate TLS for money, run the two commands, and put the output in a file with today's date on it. The next statement will arrive faster than the paper, and the file is how you answer it in an hour rather than a week.

## FAQ

**Did OpenAI and Anthropic actually find new cryptographic weaknesses?**

The joint statement said their models found weaknesses in cryptography used online, but researchers clarified that the underlying mathematical weaknesses are not new. No paper accompanied the December 5 announcement. Until a reproducible artifact exists, the article's guidance is to inventory your systems rather than panic.

**Are NIST's post-quantum standards affected by these findings?**

No. The joint statement explicitly states that NIST's post-quantum standards are not affected. It also endorses faster adoption of those standards. The article notes NIST had already revised lattice estimates downward in 2022, which is a separate matter from these findings.

**How do I know if my own systems use the affected cryptography?**

Run an inventory of what your endpoints actually negotiate. The article's OpenSSL commands show key exchange, signature type, and certificate key sizes; its example output is X25519 key exchange with an RSA-2048 signature. Legacy RSA-1024 certificates, old 2048-bit DH groups, and unrotated firmware signing keys are the places to check.

**What's the difference between key exchange and signatures for this risk?**

Key exchange can be swapped in a maintenance window, and old traffic stays safe because it was never recorded at scale. Signatures are different: a key that signs for twenty years is exposed to anything that can break it within those years. That is why long-lived firmware and root keys migrate first.

**What should I do before the paper is published?**

Write the inventory: every endpoint, key size, and algorithm, with issue and expiry dates. Mark which keys are long-lived signatures, since those carry a multi-year exposure window. The inventory does not depend on any lab being right, and it turns the next announcement into a diff against a list you already have.

## Sources

- [Newsroom \ Anthropic](https://www.anthropic.com/news)
- [OpenAI News | OpenAI](https://openai.com/news/)
