---
title: Running a Seed Recovery Drill on Trezor and Ledger Hardware Wallets
date: 2026-12-31 05:40:21
updated: 2026-12-31 05:40:21
tags:
  - crypto
  - security
categories:
  - Crypto & Web3
  - Wallets
keywords: crypto, wallets, security, trezor ledger seed recovery drill
description: A seed recovery drill is the only way to know a backup works, and it should be run on a spare device before the original is ever lost.
cover: /img/covers/057ba251.webp
abbrlink: "057ba251"
---

A [seed recovery drill](/posts/459e039f/) is the only way to know a backup works, and it should be run on a spare device before the original is ever lost. The procedure below restores a wiped hardware wallet from its mnemonic on a second unit, checks that the derived addresses match a known BIP-39 test vector, and records how long the whole thing takes so that recovery is a measured capability rather than an assumption.

> **Not investment advice.** This describes how the mechanism works and what the operational risks are. It does not tell you what to buy. See the [editorial policy](/disclaimer/).

A hardware wallet protects a private key behind a secure element and a PIN, but the seed phrase is the actual recovery mechanism. If the device is lost, destroyed, or bricked by a firmware fault, the seed is what reconstitutes the wallet. A drill exercises that path end to end: wipe, restore, verify, time. It also exposes the failure modes that only appear under pressure — a mistyped word, a wrong passphrase, a backup stored in a place nobody can reach, a derivation path that does not match the vendor default.

## What a drill actually proves

A recovery drill answers four questions that documentation cannot answer for a specific setup:

- Does the written seed restore to the same wallet, or was a word transcribed incorrectly when the backup was made?
- Is the optional BIP-39 passphrase recorded and recoverable, or does it exist only in someone's memory?
- Do the derived addresses match what the original device showed, across both vendors' default derivation paths?
- How long does recovery take, including locating the backup, entering 12 or 24 words, and confirming the first address?

The last point matters operationally. Recovery time is a real constraint during an incident, and it is usually longer than people expect because word entry on a hardware device is slow and error-prone. A drill converts that unknown into a number.

The drill uses a spare device of the same model, or a device from the other vendor, and a known test vector so the expected result is fixed in advance. Nothing about the production seed is typed into a general-purpose computer.

## The BIP-39 mechanics the drill depends on

BIP-39 defines two stages: mnemonic generation and mnemonic-to-seed conversion. The reference implementation is the `python-mnemonic` library maintained by Trezor, which supports the English, Chinese (simplified and traditional), French, Italian, Japanese, Korean, Spanish, Turkish, Czech, and Portuguese wordlists.

The library exposes the operations the drill relies on:

```python
from mnemonic import Mnemonic

mnemo = Mnemonic("english")

# Generate a fresh 24-word mnemonic from 256 bits of entropy
words = mnemo.generate(strength=256)

# Convert a mnemonic plus optional passphrase into the 64-byte BIP-39 seed
seed = mnemo.to_seed(words, passphrase="")

# Recover the original entropy from a mnemonic (validates the checksum)
entropy = mnemo.to_entropy(words)
```

Two properties matter for a drill. First, `to_seed` takes the passphrase as a separate argument, so a passphrase-protected wallet produces a completely different seed from the same words. Second, `to_entropy` validates the checksum — if a word is wrong or out of order, the checksum fails and the call raises. That checksum is the first line of defence against a transcription error, and it is why a restore that "looks right" but produces a different address is almost always a passphrase problem rather than a word problem.

The seed itself is not the wallet. It feeds BIP-32 key derivation, and the derivation path determines which addresses appear. A device that restores the correct seed but uses a different account path will show an empty wallet. That is the single most common false alarm in a recovery.

## Setting up the test vector

A drill needs a known input and a known expected output. The `python-mnemonic` repository ships a `vectors.json` file containing official BIP-39 test vectors — mnemonic, passphrase, and expected seed — which can be used to confirm that the tooling in the drill is behaving correctly before any real backup is touched.

Run the vector check on an air-gapped or disposable machine:

```bash
python3 -m venv /tmp/drill-venv
source /tmp/drill-venv/bin/activate
pip install mnemonic

python3 - <<'PY'
import json
from mnemonic import Mnemonic

mnemo = Mnemonic("english")

with open("vectors.json") as f:
    vectors = json.load(f)

# The English vector set is keyed by "english"
for entry in vectors["english"][:3]:
    seed = mnemo.to_seed(entry[1], passphrase=entry[2])
    expected = entry[3]
    assert seed.hex() == expected, f"mismatch for {entry[0]}"
    print(f"vector {entry[0]}: ok")
PY
```

If those assertions pass, the library and the wordlist are correct, and any mismatch later in the drill is attributable to the device or the backup — not the tooling. That separation is the point of using a vector at all.

For the device-level check, the expected output is the first receiving address of the restored wallet. Record it from the original device before wiping anything. The drill then compares the restored device's first address against that recorded value. If they match, the seed and passphrase are correct and the derivation path is the vendor default.

## Running the restore on each vendor

The two vendors differ in how the restore flow is entered and what it asks for. The table below summarises the operational differences that affect a drill.

| Aspect | Trezor (Model T / Safe) | Ledger (Nano S Plus / Nano X) |
|---|---|---|
| Restore entry point | Boot into firmware, choose "Recover wallet" from the host app | "Restore from recovery phrase" in Ledger Live, or on-device recovery |
| Word entry | On-device touchscreen (Model T) or host-assisted with on-device confirmation | On-device buttons, or advanced on-device entry |
| Word count options | 12, 18, 24 | 12, 18, 24 |
| Passphrase | Optional, set as a hidden wallet after restore | Optional, set as a passphrase-protected wallet after restore |
| Default derivation path | BIP-44 account 0 (`m/44'/0'/0'` for Bitcoin) | BIP-44 account 0, plus native segwit and taproot accounts |
| Verification step | "Check backup" feature on supported models | Address confirmation on-device against Ledger Live |
| Wipe before drill | Settings → Device → Wipe device | Settings → Security → Reset device |

The sequence for either vendor is the same in outline:

1. Record the first receiving address from the production device, on-device, and write it down.
2. Confirm the backup's location and that the passphrase (if any) is recorded separately from the words.
3. Wipe the spare device so it is in factory state.
4. Start the restore flow and enter the words in order.
5. If a passphrase is in use, apply it and confirm the resulting wallet.
6. Compare the first receiving address against the recorded value.
7. Note the elapsed time from "start restore" to "address confirmed".

Step 6 is non-negotiable. A restore that completes without an address comparison proves only that the device accepted 24 words, not that it accepted the right ones.

For a cross-vendor check, restore the same seed on the other vendor's device and confirm the address matches. Both vendors implement BIP-39 and BIP-44, so the same seed and passphrase on the default account path should produce the same address. A mismatch here usually means a different account type was selected — for example, a native segwit account on one device and a legacy account on the other — rather than a seed error.

## Timing the drill and recording the result

The timing should cover the full recovery, not just word entry. Break it into segments so the slow part is identifiable:

```bash
# Simple timing harness for the drill log — run on the host, not the device
start=$(date +%s)

read -p "Backup located? Press enter when in hand." _
t_locate=$(date +%s)

read -p "Restore complete and first address confirmed? Press enter." _
t_done=$(date +%s)

echo "locate: $((t_locate - start))s"
echo "restore+verify: $((t_done - t_locate))s"
echo "total: $((t_done - start))s"
```

Record the result in a drill log alongside the date, the device models used, the word count, whether a passphrase was involved, and whether the address matched. A drill that is not logged is not repeatable, and the log is what turns "we think recovery works" into "recovery was verified on this date in this many minutes".

Run the drill on a schedule — annually is a common cadence, and after any change to the backup location, the passphrase, or the device fleet. The drill is also the moment to confirm that the backup medium itself is intact: paper degrades, metal plates can be mis-stamped, and a backup stored in a second location may not be reachable when needed.

## Pitfalls and how to diagnose them

**Address mismatch after a correct-looking restore.** Almost always a passphrase issue or a derivation path issue. Check whether the passphrase was applied, then check which account type the device is displaying. Compare the extended public key or the first address on both devices rather than the balance, which can be zero for reasons unrelated to the seed.

**Checksum failure during word entry.** A word is wrong, out of order, or not in the device's wordlist. BIP-39 checksums catch most single-word errors but not all transpositions. Re-read the backup character by character; do not guess the last word from the first three letters.

**Restore completes but the device shows an empty wallet.** The seed is correct but the passphrase is missing, or the wrong account is selected. This is the most common false negative in a drill.

**Backup cannot be located within a reasonable time.** The drill has found a real operational problem. The backup's location is part of the recovery procedure and needs to be documented and reachable.

**Spare device will not enter restore mode.** Firmware version mismatch or a device that has not been initialised. Update the spare device's firmware before the drill, not during it.

**Cross-vendor restore produces a different address on the same path.** Confirm both devices are on the same coin and account type. Different default account types (legacy versus native segwit) produce different addresses from the same seed, which is expected behaviour and not a recovery failure.

**Drill log shows a much longer time than expected.** Word entry on-device is the usual culprit. If the time is unacceptable, the fix is a better backup format (for example, a stamped metal backup with clear word boundaries) rather than a different device.

## FAQ

**Does a recovery drill require moving funds?**

No. The drill restores the seed on a spare device and compares addresses. The production wallet is untouched, and no transaction is needed. The only action on the production device is reading its first receiving address, which is a read-only operation.

**Can the same seed be restored on both a Trezor and a Ledger?**

Yes. Both implement BIP-39 for the mnemonic and BIP-32/44 for derivation, so the same words and passphrase produce the same keys on the default account path. Differences appear when the account type differs, such as legacy versus native segwit.

**What happens if the BIP-39 passphrase is lost?**

The passphrase is not stored on the device and cannot be recovered from the seed. A wallet protected by a passphrase is unrecoverable without it, which is why the passphrase must be backed up separately from the words and tested in the drill.

**How often should the drill be run?**

Annually is a reasonable baseline, plus after any change to the backup location, the passphrase, the device fleet, or the firmware. The drill log should show the date and the measured recovery time.

**Is it safe to type the seed into a computer during the drill?**

No. The seed should only ever be entered on the hardware device. The `python-mnemonic` tooling is for validating test vectors and checking checksums on a disposable machine, not for handling a production seed.

**What should the drill log contain?**

The date, the device models, the word count, whether a passphrase was used, the recorded first address, the restored first address, whether they matched, and the elapsed time broken into locate and restore-plus-verify segments.

## Sources

- [trezor/python-mnemonic](https://github.com/trezor/python-mnemonic)
- [BIP-0039 specification](https://github.com/bitcoin/bips/blob/master/bip-0039.mediawiki)