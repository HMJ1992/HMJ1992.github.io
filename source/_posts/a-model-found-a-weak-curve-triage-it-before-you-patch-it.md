---
title: "A Model Found a Weak Curve. Triage It Before You Patch It"
date: 2026-12-07 09:39:05
updated: 2026-12-07 09:39:05
tags:
  - local llm
  - security
categories:
  - AI
keywords: "llm, cryptography, security, a model found a weak curve triage it before you patch it"
description: "The labs' December disclosure is unverifiable by design, so the actionable work is inventorying which curves and key types your systems still depend on"
cover: /img/covers/ab6c555f.webp
abbrlink: ab6c555f
---
*

[OI] and Anthropic said on December 5 that unreleased models found weaknesses in internet cryptography that have always existed, and the only part an operator can act on is the inventory: which curves and key types your systems actually depend on. NIST's post-quantum standards are unaffected, and the labs' migration target moved to the first half of 2027.

The joint statement is short and unusually careful. Researchers at both labs found, separately, weaknesses in "some of the cryptography that protects the internet", described them as mathematical and pre-existing, reported them to the US government, and then declined to publish methods or timelines. The NSA's December 2 advisory had already told agencies to move to post-quantum cryptography immediately. Both labs say their own migration, previously "several years out", now finishes in the first half of 2027, with critical systems earlier.

You cannot patch a weakness nobody will describe. What you can do is find out what you are standing on. That is a boring afternoon of inventory work, and it is the only task in this story with a verifiable end state.

## What the statement does and does not claim

Read the qualifiers before you forward it to anyone.

| Claim in the statement | What it means operationally | What to do |
|---|---|---|
| Weaknesses are in "some" cryptography | Not a blanket break | Inventory, do not panic-rotate |
| Weaknesses "have always existed" | Not a new attacker capability today | No emergency change window |
| NIST PQC standards unaffected | ML-KEM, ML-DSA, SLH-DSA still sound | Accelerate, do not replace them |
| Findings not published | You cannot verify or reproduce | Track advisories, not rumors |
| Migration moved to H1 2027 | Vendor timelines will slip too | Put dates in contracts |

The line that matters most for a small operator is the third. If the weakness is in the elliptic-curve family, the post-quantum standards do not share it, because they are built on lattices and hashes instead of discrete logarithms. That is the entire point of the migration, and it is now being pulled forward by a decade of schedule.

## Inventory first, decisions second

You cannot migrate what you have not listed. Four commands get you most of the way on a Linux estate.

```bash
# host keys and user keys, by type
ssh -Q key
for f in /etc/ssh/ssh_host_*_key.pub ~/.ssh/*.pub; do ssh-keygen -lf "$f"; done

# what your TLS endpoints actually negotiate
nmap --script ssl-enum-ciphers -p 443 example.com | grep -E "TLS|ciphers"

# certificate key algorithms across a list of hosts
while read -r h; do
  echo | openssl s_client -connect "$h:443" -servername "$h" 2>/dev/null \
    | openssl x509 -noout -text \
    | grep -E "Public Key Algorithm|ASN1 OID|NIST CURVE"
done < hosts.txt

# what your own code links against
grep -rIl --include='*.py' --include='*.go' --include='*.rs' \
  -e 'secp256k1' -e 'P-256' -e 'prime256v1' -e 'ed25519' -e 'RSA' .
```

The output is usually dull: RSA-2048 on the load balancer, P-256 on the API, Ed25519 for SSH, secp256k1 somewhere in a wallet library nobody remembers adding. Dull is good. Dull is a plan.

## The three buckets

Sort every hit into one of three buckets and the migration writes itself.

| Primitive | Where it turns up | Status after December | Bucket |
|---|---|---|---|
| RSA-2048, ECDH P-256 | TLS, S/MIME, old VPNs | Quantum-vulnerable, classical break unknown | Migrate to hybrid |
| secp256k1, Ed25519 | Signatures, wallets, SSH | Under review, no published break | Watch, do not rotate blindly |
| BN254 | zkSNARK verifiers, some bridges | Declared insecure December 6 | Exit exposure |
| ML-KEM-768, ML-DSA-65 | Post-quantum TLS, code signing | Unaffected | Keep, finish rollout |
| AES-256-GCM, SHA-384 | Symmetric, hashing | Not the problem | Nothing |

The BN254 row is not hypothetical. The Ethereum Foundation published a warning on December 6 saying the curve should be treated as insecure against classical attackers, and told Tornado Cash users to withdraw calmly over the coming weeks. That is a curve used inside SNARK verifiers, which means the exposure lives in applications, not in the base chain.

## Where model-found findings break down

An AI model that reports a cryptographic weakness is producing a claim, not a CVE. The useful discipline is the one security teams already apply to scanner output, and it has [three gates](/posts/5c1599ee/).

Reproduction. If you cannot re-derive the claim from the primitive's definition, it is a hypothesis. Both labs withheld methods, so any third-party claim you read this month that "explains" the finding [should be treated as speculation](/posts/e082785a/) until it survives review.

Scope. A break in a signature scheme does not imply a break in a key exchange that uses the same curve, and neither implies a break in a hash-based construction. Ask which operation fails, not which algorithm is named.

Blast radius. A curve used to verify a proof of a $200 swap is not the same risk as a curve used to verify a bridge's withdrawal proofs. Rank by value at risk, not by algorithm age.

## What the 2027 date costs

Moving a mid-sized estate to hybrid key exchange is mostly certificate and endpoint work, and it is measurable in weeks per system rather than days.

| Work item | Typical effort | Blocking dependency |
|---|---|---|
| TLS terminator to hybrid X25519MLKEM768 | 1 to 2 days | OpenSSL or BoringSSL version |
| Internal CA to ML-DSA roots | 2 to 6 weeks | Client trust store rollout |
| SSH host keys to hybrid KEX | 1 day per fleet | sshd version on both ends |
| Code signing to ML-DSA | 4 to 8 weeks | Build pipeline and verifier support |
| Long-lived firmware trust anchors | quarters | Hardware replacement cycles |

The pattern is that the cryptography is ready and the trust stores are not. That is also why the labs moved their own deadline rather than their own algorithms.

## How to check a vendor's post-quantum claim

Most of the confusion this month comes from marketing pages that say "quantum-safe" without naming a primitive. Six questions settle it.

| Question | Good answer | Red flag |
|---|---|---|
| Which KEM group is negotiated? | X25519MLKEM768 or MLKEM768 | "military-grade" |
| Is it hybrid? | Yes, classical plus PQC | PQC only, no fallback |
| Which signature algorithm? | ML-DSA-65 or SLH-DSA | "proprietary" |
| Can you verify the cert chain yourself? | Public roots, standard OIDs | Pinned to a vendor CA |
| What happens on downgrade? | Connection fails, not silently falls back | Automatic fallback to RSA |
| Is the old path still reachable? | Disabled by policy | Enabled "for compatibility" |

The downgrade row is the one that gets missed. A hybrid handshake that silently falls back to classical when the peer does not support it is a classical handshake with extra steps, and an attacker who can strip the extension gets the old security back. Test it by connecting with a client that offers only the classical group and watching whether the server refuses.

```bash
openssl s_client -connect example.com:443 -groups X25519 -brief < /dev/null 2>&1 | head -5
# if this succeeds, the hybrid offer is optional, not enforced
```

Run the four commands above today, paste the output into one file, and count the distinct key types. If the number is above five, the migration is a project with an owner, not a weekend. Put the date you can actually defend in writing, then check whether any of your vendors will contract to it. The labs just showed what happens to a schedule that was set before the inventory existed.

## FAQ

**What did OpenAI and Anthropic announce on December 5?**

The two labs said unreleased models found weaknesses in internet cryptography that have always existed. The findings were described as mathematical and pre-existing, reported to the US government, and the methods and timelines were not published. Both labs moved their own migration target to the first half of 2027, with critical systems earlier.

**Are the NIST post-quantum standards affected by the findings?**

No. The statement says the NIST PQC standards are unaffected, so ML-KEM, ML-DSA and SLH-DSA remain sound. They are built on lattices and hashes rather than discrete logarithms, so a weakness in the elliptic-curve family would not be shared. The guidance is to accelerate that rollout, not replace the standards.

**Should I rotate keys or open an emergency change window?**

Neither. The weaknesses have always existed, so there is no new attacker capability today and no emergency window is warranted. The statement also says the weaknesses are in "some" cryptography, not a blanket break. Do inventory work first rather than panic-rotating.

**How do I find out which curves and key types my systems use?**

Four commands cover most of a Linux estate. Use `ssh -Q key` plus `ssh-keygen -lf` on host and user keys, `nmap --script ssl-enum-ciphers` on TLS endpoints, `openssl s_client` with `x509 -noout -text` across a host list for key algorithms, and a grep for `secp256k1`, `P-256`, `prime256v1`, `ed25519` and `RSA` in your own code. Typical output is RSA-2048, P-256, Ed25519 and secp256k1.

**What did the Ethereum Foundation say about BN254?**

It published a warning on December 6 saying BN254 should be treated as insecure against classical attackers. It told Tornado Cash users to withdraw calmly over the coming weeks. Because the curve is used inside SNARK verifiers, the exposure lives in applications rather than in the base chain.

## Sources

- [Newsroom \ Anthropic](https://www.anthropic.com/news)
- [Post-Quantum Cryptography | CSRC](https://www.nist.gov/pqcrypto)
