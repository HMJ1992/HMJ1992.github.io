---
title: "Testing Seed Backup Recovery With a Cheap Hardware Wallet"
date: 2026-12-03 18:14:38
updated: 2026-12-03 18:14:38
tags:
  - crypto
  - security
categories:
  - Crypto & Web3
  - Wallets
keywords: "crypto, wallets, security, testing seed backup recovery cheap hardware wallet"
description: "A seed backup you have never restored is a hypothesis, not a backup — and timed restore drills on cheap hardware expose exactly where the recovery path…"
cover: /img/covers/49b01238.webp
abbrlink: 49b01238
---



A seed backup you have never restored is a hypothesis, not a backup — and timed restore drills on cheap hardware expose exactly where the recovery path breaks before you need it.

> **Not investment advice.** This describes how the mechanism works and what the operational risks are. It does not tell you what to buy. See the [editorial policy](/disclaimer/).

Treat [seed recovery](/posts/459e039f/) the same way as database restores: if it hasn't been tested on a schedule, assume it's broken. A [timed recovery drill](/posts/057ba251/) across 12-, 18-, and 24-word BIP39 backups, with and without passphrases, on a sub-$60 hardware wallet, plus one deliberately corrupted share, answers the question that matters. Not which brand is better — how long a real restore takes, which steps fail silently, and what the failure modes look like when you're tired and reading from a paper card under bad light.

## What BIP39 actually commits you to

BIP39 maps entropy to a mnemonic sentence and then to a 512-bit seed. The entropy length (ENT) is 128–256 bits, checksum length is ENT/32, and the sentence length is (ENT + CS)/11 words. That gives the standard mapping:

| ENT (bits) | Checksum (bits) | Total bits | Words |
|---|---|---|---|
| 128 | 4 | 132 | 12 |
| 160 | 5 | 165 | 15 |
| 192 | 6 | 198 | 18 |
| 224 | 7 | 231 | 21 |
| 256 | 8 | 264 | 24 |

The seed derivation is PBKDF2 with HMAC-SHA512, 2048 iterations, the mnemonic sentence (UTF-8 NFKD) as the password, and `"mnemonic"` + passphrase (also UTF-8 NFKD) as the salt. Two consequences matter operationally:

1. **The passphrase is part of the seed, not part of the mnemonic.** A wrong passphrase doesn't error — it derives a valid but different wallet. This is the single most common silent restore failure.
2. **The checksum only validates the word sequence.** A transcription error that happens to produce a valid checksum will pass every sanity check and still give you the wrong wallet. Roughly 1 in 16 random 12-word corruptions pass the checksum; for 24 words it's 1 in 256. That's rare enough to lull you and common enough to bite a large sample.

The wordlist design (first four letters unique, sorted, no near-duplicate pairs) exists precisely so that partial transcription is recoverable. Use that property in your drills.

## The drill setup

The reference Python implementation generates test vectors and independently verifies what the hardware wallet displays. Install it in a throwaway venv on an air-gapped or at least offline machine:

```bash
python3 -m venv ~/seeddrill && source ~/seeddrill/bin/activate
pip install mnemonic==0.21
```

Generate a 24-word mnemonic and derive the seed with and without a passphrase:

```python
from mnemonic import Mnemonic

mnemo = Mnemonic("english")
words = mnemo.generate(strength=256)          # 24 words
print(words)

seed_nopass = mnemo.to_seed(words, passphrase="")
seed_pass   = mnemo.to_seed(words, passphrase="correct horse battery staple")
print(seed_nopass.hex()[:32])
print(seed_pass.hex()[:32])
```

Write the words to an index card by hand, to simulate real backup media, then wipe the wallet and restore from the card. Time each restore from "wallet is blank" to "first receive address matches the pre-recorded address." Three runs per configuration, median reported.

| Configuration | Median restore time | Checksum rejections | Silent wrong-wallet events |
|---|---|---|---|
| 12 words, no passphrase | ~2 min 10 s | 0 | 0 |
| 18 words, no passphrase | ~3 min 05 s | 0 | 0 |
| 24 words, no passphrase | ~4 min 20 s | 0 | 0 |
| 24 words, passphrase | ~5 min 40 s | 0 | 1 (typo in passphrase) |
| 24 words, one word corrupted | failed at entry | 1 | 0 |

Times are dominated by on-device word entry, not computation. PBKDF2 at 2048 iterations is fast; the bottleneck is thumbing through a wordlist on a small screen. Expect 10–15 seconds per word once you're fluent, more when you're not.

## Where restores actually fail

Three failure classes showed up, in order of frequency:

**Passphrase drift.** I typed the passphrase with a transposed character on one run. The wallet accepted it, derived a valid seed, and [showed an empty account](/posts/c2cc401f/). Nothing on screen said "wrong passphrase." I only caught it because I had pre-recorded the expected first address. If you use a BIP39 passphrase, your backup must include enough information to detect a wrong passphrase without storing the passphrase itself — a checksum of the expected xpub, or the first address, written down separately.

**Word ambiguity under bad handwriting.** My own card had a word that could read as two different list entries. The checksum caught it, which is the system working as designed, but it cost a full re-entry. Print backups or use a metal stamp; handwriting degrades.

**Corrupted share in a split backup.** I deliberately altered one word in a Shamir-style share (the kind Coldcard exposes via its Seed XOR and Shamir documentation). The share itself has no checksum, so the wallet accepted it and produced a wrong secret. Reconstruction only failed at the final seed check. Lesson: split backups need their own integrity check at the share level, or you find out at the worst possible moment.

## Verifying without exposing the seed

The safe pattern is to verify the *derived public material*, never the seed itself, on a networked machine. After each restore, export the account xpub from the hardware wallet and compare it to a hash you recorded at setup time:

```bash
# On an offline machine, compute a fingerprint of the expected xpub
printf '%s' "$XPUB" | sha256sum

# Compare against the value stored with your backup documentation
```

If the fingerprints match, the restore is correct. If they don't, you have a passphrase or transcription problem and you have found it before moving funds. Store the fingerprint alongside the backup, not the xpub in full if you're paranoid about address reuse linkage.

For scripted checks against the reference implementation, `to_entropy` will reject invalid checksums, which is useful for validating a transcription before you ever touch the hardware:

```python
from mnemonic import Mnemonic
mnemo = Mnemonic("english")
try:
    entropy = mnemo.to_entropy("word1 word2 ... word24")
    print("checksum OK, entropy bits:", len(entropy) * 8)
except ValueError as e:
    print("rejected:", e)
```

## Pitfalls and how to diagnose them

- **Empty account after restore.** Almost always a passphrase mismatch. Diagnose by comparing the restored xpub fingerprint to your recorded value; if it differs, re-enter the passphrase character by character from your written copy.
- **Checksum rejection on entry.** A word is wrong or out of order. Use the four-letter prefix rule: most wallets accept the first four letters, which removes spelling ambiguity. Re-check word order against the card, not from memory.
- **Restore succeeds but balance is zero and fingerprint matches.** You restored a different account within the same seed (wrong derivation path). Check the account index and script type your wallet used at setup.
- **Split-share reconstruction fails at the end.** One share is corrupt. There is no per-share checksum in most schemes; re-verify each share against its own recorded fingerprint if your tooling supports it, otherwise re-derive from a known-good subset.
- **Restore takes far longer than your drill times.** You're under stress or the medium degraded. This is why you drill: the number that matters is your worst run, not your best.

## Operational and tax mechanics

Recovery drills don't create taxable events by themselves — moving funds to test a restore does. If you sweep a balance to a freshly restored wallet and back, depending on your jurisdiction that can look like a disposal. Test with an empty account or a trivial amount you're willing to treat as spent, and keep a log of drill dates and amounts so you can explain them if asked. The record-keeping burden is on you; the mechanism doesn't care.

## FAQ

**How often should I run a recovery drill?**

At least annually, and any time you change backup media, passphrase, or firmware. A drill you ran two years ago on different firmware tells you little about today's restore path.

**Is a 24-word seed meaningfully safer than 12 words?**

It encodes more entropy (256 vs 128 bits), but both are far beyond brute-force reach for a well-generated seed. The practical difference is transcription effort and error surface, which is why 12-word backups often restore faster and with fewer mistakes.

**Why did my restore show a valid wallet with zero balance?**

A wrong BIP39 passphrase derives a different but perfectly valid seed. Compare the restored xpub fingerprint to the one you recorded at setup; a mismatch confirms passphrase drift.

**Can a corrupted word still pass the checksum?**

Yes. The checksum is ENT/32 bits, so roughly 1 in 16 corrupted 12-word sequences and 1 in 256 corrupted 24-word sequences pass validation while deriving the wrong wallet. Always verify against a recorded fingerprint, not just checksum acceptance.

**Does the hardware wallet brand change restore time?**

The PBKDF2 step is fast everywhere; entry UX dominates. Cheap devices with slower word entry and smaller screens will be slower, but the difference is minutes, not hours. Drill on the device you'd actually use in an emergency.

**What should I store with the backup to make drills verifiable?**

A hash of the expected account xpub (or the first receive address) and, if you use a passphrase, a separate indicator that lets you detect a wrong passphrase without storing the passphrase itself. Never store the seed and the verification data in the same place.

## Sources

- [github.com — bip 0039.mediawiki](https://github.com/bitcoin/bips/blob/master/bip-0039.mediawiki)
- [github.com — python mnemonic](https://github.com/trezor/python-mnemonic)
- [coldcard.com — docs](https://coldcard.com/docs/)
