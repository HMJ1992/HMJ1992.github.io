---
title: Testing Seed Phrase Backups With a Real Recovery Drill
date: 2026-12-04 11:46:18
updated: 2026-12-04 11:46:18
tags:
  - crypto
  - security
categories:
  - Crypto & Web3
  - Wallets
keywords: crypto, wallets, security, testing seed phrase backups recovery drill
description: A seed phrase backup that has never been restored from is a hypothesis, not a backup
cover: /img/covers/459e039f.webp
abbrlink: 459e039f
---



A [seed phrase backup](/posts/555eed1b/) that has never been restored from is a hypothesis, not a backup, and the only way to turn it into a fact is to wipe a device and rebuild from the paper.

A drill on a COLDCARD Mk4 with a BIP-39 seed generated from dice rolls plus a passphrase runs about 40 minutes end to end for the [wipe-and-restore](/posts/49b01238/). Roughly a third of that is the restore itself; the rest is verification, firmware handling, and two failure modes that no amount of reading prepares you for. The order below is the one that works, with the parts that go wrong left in.

> **Not investment advice.** This describes how the mechanism works and what the operational risks are. It does not tell you what to buy. See the [editorial policy](/disclaimer/).

## Why the drill beats the backup

Most people who lose funds to a seed backup problem lose them because the backup was never exercised. The paper was in the safe, the device booted, the balance showed, and everyone slept fine. Then the device died, or firmware had to be reflashed, or a [passphrase was forgotten](/posts/c1d1b19c/), and the restore revealed a transcription error on word 19 or a passphrase that had been typed once in 2022 and never again.

The mechanics are unforgiving. A BIP-39 seed is 12, 18, or 24 words drawn from a 2048-word list, with a checksum in the final word. The checksum catches *some* transcription errors — a single wrong word will almost always fail validation — but it cannot catch a correct word in the wrong position if the resulting checksum still validates, and it says nothing at all about a passphrase. BIP-39 passphrases are not stored anywhere on the device. They are mixed into the seed derivation at restore time, and [every distinct passphrase produces a different, valid, funded-looking wallet](/posts/c2cc401f/). Get it wrong and you get an empty wallet that validates perfectly and shows no error.

That asymmetry is the whole argument for a drill. You want the failure to happen on a Tuesday in your kitchen with zero funds on the line, not on the day your house floods.

## Preparing the drill properly

Three things need to be true before you wipe anything.

First, the device firmware must be current and verified. The COLDCARD documentation is blunt about this: check the security status, install verified fixed firmware, and do this *before* generating a seed for any wallet holding an amount whose loss would be materially harmful. There was a security update with a migration path for some seeds; if your device predates the fixed firmware, the drill is a good moment to deal with that rather than later.

Second, you need a record of the current state that is *not* the seed. For me that was:

- The master fingerprint and derivation path used for each account.
- The first and last receiving address of each account, written down from the device screen.
- A signed, low-value transaction that I could broadcast afterwards to prove the restored wallet could spend, not just watch.

Third, move the funds. I moved everything to a second, independent wallet for the duration. This is the step people skip, and it is the step that makes the drill safe. Do not test a restore by "just checking the address" while funds sit there — an address check proves the xpub derivation matches, not that the seed is correct.

| Check | Proves | Does not prove |
|---|---|---|
| Address matches written record | xpub derivation is right | Seed phrase is right |
| Master fingerprint matches | Same root key | Passphrase is right |
| Balance appears after restore | Same account set | You can spend |
| Small test transaction broadcasts | Full signing path works | Nothing further needed |

That last row is why I insist on an actual spend. Watch-only restores look identical to working restores until the moment you need to sign.

## The wipe and restore, step by step

I started from a device with the seed loaded and the passphrase applied. First, wipe.

```bash
# No host tooling for this step: the wipe is done on-device.
# Login -> Advanced/Tools -> Danger Zone -> Seed Functions -> Destroy Seed
# Then confirm the device reboots to a blank state.
# Verify: the device should show "Seed is not loaded" / no fingerprint on boot.
```

On the Mk4 the path is under Advanced/Tools, then Danger Zone, then Seed Functions. It asks for confirmation and, depending on your settings, a PIN. After the wipe the device boots with no seed loaded and no fingerprint. If it still shows a fingerprint, the wipe did not complete — stop and redo it.

Next, restore. I deliberately restored the *words only* first, without the passphrase, to reproduce the most common real-world mistake and see what it looks like.

```bash
# On-device: New Wallet -> Restore Seed -> 24 Words
# Enter the 24 words from the paper backup.
# Choose the same derivation path / account policy as before.
# Do NOT enter the passphrase yet. Record the resulting fingerprint and first address.
```

Without the passphrase the device accepted all 24 words, passed the checksum, and produced a valid wallet. The fingerprint was different from my recorded one and the first address was different, which is the only warning you get. If I had not written the original fingerprint down, this wallet would have looked entirely legitimate — empty, yes, but legitimate, and I might have concluded the backup was fine and the funds had "moved."

Then I wiped again and did it properly, this time with the passphrase.

```bash
# On-device: New Wallet -> Restore Seed -> 24 Words -> Passphrase -> enter passphrase
# Then compare against the written record:
#   - master fingerprint matches the pre-wipe value
#   - first receiving address of account 0 matches
#   - account xpub matches the export you took before the wipe
```

Both matched. I then built a small PSBT to one of my own addresses and signed it air-gapped, which required a working SD card workflow and a host wallet that could read the exported xpub. The transaction broadcast and confirmed. That was the point at which the backup became a fact.

## Comparing what you can actually restore from

The drill changed how I rank backup methods, because the restore path matters more than the storage medium. Here is how the options I have used compare on the axis that the drill tests.

| Method | Restore effort | Failure mode it invites | Drill cost |
|---|---|---|---|
| 24 words on paper, single copy | Low | Single point of loss (fire, flood, misplacement) | Low |
| 24 words, two geographically separate copies | Low | Both copies wrong in the same way if transcribed once | Low |
| Seed XOR (two or more shares) | Medium — needs all shares | Losing one share is total loss | Medium |
| SLIP-39 / Shamir shares | Medium — needs threshold | Share labels and thresholds forgotten | Medium-high |
| Seed Vault on-device (encrypted) | Medium — needs PIN + device | Device loss plus PIN loss | Medium |
| BIP-85 derived child seeds | Low per child | Parent seed loss loses everything below | High (must test each derivation) |

The lesson from the table is not that one method wins. It is that every method has a restore-shaped failure mode, and the only way to know which one you are exposed to is to walk the path. Shamir and XOR backups in particular are almost never drilled, and they are the ones where a lost share or a forgotten threshold turns a recoverable situation into an unrecoverable one.

One more thing worth testing: a temporary seed. If you use one for plausibility or travel, confirm you can get back to the real seed afterwards. A temporary seed that you cannot exit cleanly is a wipe with extra steps.

## Pitfalls and how to diagnose them

These are the ones I hit or have seen others hit. Each has a diagnostic.

**Passphrase produces a valid empty wallet.** The device gives no error. Diagnostic: always record the master fingerprint and first address of every account *before* the drill. After restore, compare. A fingerprint mismatch means the seed or passphrase is wrong; there is no ambiguity once you have the reference value.

**Checksum passes but the seed is wrong.** A word in the wrong position can occasionally still validate. Diagnostic: after restore, derive the first address and compare to your written record. Never trust "the device accepted it."

**Derivation path mismatch.** Restoring with a different account policy or script type gives a different wallet from the same seed. Diagnostic: record the path and script type alongside the fingerprint. If your host wallet shows a different account, check the path before touching anything else.

**Firmware version drift.** Restoring on old firmware may not support the seed features you used. Diagnostic: check the version on the device against the current documentation before you wipe, not after.

**SD card and host wallet friction.** The signing step failed for me the first time because the host wallet had the wrong account loaded. Diagnostic: do a dry run of the PSBT flow with the current wallet *before* the wipe, so the only variable during the drill is the seed.

**Physical backup damage.** Paper degrades, ink fades, and a backup read once in five years may be unreadable. Diagnostic: read the backup aloud, character by character, before you start. If any word is ambiguous, redo the backup now.

**Time pressure.** A drill done in a hurry is a drill done wrong. Diagnostic: schedule it, put the funds elsewhere, and give it an hour. If you cannot, do not start.

## Operational notes for organizations

If you hold keys on behalf of an organization rather than yourself, the drill needs a second person and a written procedure. Two people should independently transcribe and compare the seed, the fingerprint record should live with the procedure rather than in one person's head, and the restore should be performed by someone who did not create the backup. The point is to test the *organization's* recovery path, not one individual's memory.

Tax and accounting treatment does not change because you moved funds for a drill, but the movements are still on-chain. In most jurisdictions a transfer between wallets you control is not a disposal, but you should keep a record of why the transfer happened and where the funds went, because an auditor looking at a large outbound transfer will ask. Keep the drill log with the transaction IDs.

## FAQ

**How often should I run a recovery drill?**

I run one whenever the setup changes — new device, new firmware with a migration path, new passphrase, new backup method — and otherwise on a fixed schedule, roughly annually. The trigger matters more than the calendar. Any change to the seed, the passphrase, or the backup medium invalidates the previous drill.

**Do I need to move funds off the wallet to test a restore?**

For a meaningful test, yes. An address comparison only proves the xpub derivation is reproducible. A restore with funds in place cannot test the signing path, and signing is where passphrase and path errors actually surface. Move the funds, wipe, restore, sign, then move them back.

**What is the difference between a seed phrase and a passphrase in this context?**

The seed phrase is the 12, 18, or 24 words that encode the root key. The BIP-39 passphrase is an extra string mixed into the derivation that is not stored on the device and is not part of the word list. Every distinct passphrase yields a different valid wallet. The seed phrase backup alone does not recover a passphrase-protected wallet.

**Can I test the restore without wiping the device?**

You can restore onto a second device of the same model, which is safer but only tests the backup, not the wipe-and-recover path on the device you actually depend on. If you have a spare, do both: restore on the spare first, then wipe and restore the primary. The primary is the one that will fail on you.

**What should I write down before the wipe?**

The master fingerprint, the derivation path and script type for each account, the first and last receiving address of each account, and the account xpub. Store these separately from the seed. Without reference values, a successful restore and a wrong-wallet restore look identical.

**Does a Shamir or XOR backup need a different drill?**

Yes, and it needs more of them. Those schemes fail at the share level, so you need to test that any qualifying subset restores the wallet and that a non-qualifying subset does not. Test the loss case deliberately: remove one share and confirm the recovery fails cleanly rather than producing a wrong wallet.

## Sources

- [github.com — bip 0039.mediawiki](https://github.com/bitcoin/bips/blob/master/bip-0039.mediawiki)
- [coldcard.com — docs](https://coldcard.com/docs/)
