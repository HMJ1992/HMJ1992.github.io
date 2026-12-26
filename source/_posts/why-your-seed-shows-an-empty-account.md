---
title: "Why Your Seed Shows an Empty Account"
date: 2026-12-04 00:22:03
updated: 2026-12-04 00:22:03
tags:
  - cost
categories:
  - Crypto & Web3
keywords: "derivation, paths, why your seed shows an empty account"
description: "The same seed derives different addresses under different derivation paths, and wallet defaults changed between versions. A restored seed \"losing\"…"
cover: /img/covers/c2cc401f.webp
abbrlink: c2cc401f
---
*

The same seed derives different addresses under different derivation paths, and wallet defaults changed between versions. A restored seed "losing" funds is almost always a path mismatch, not a wrong seed — import with the original path instead of generating a new account.

## What a path is

`m/44'/60'/0'/0/0` — purpose, coin type, account, change, index. BIP-44 wallets increment the index per account; HD wallets built for other chains use different coin types. The seed is identical; the derived key differs entirely.

| Path | Origin |
|---|---|
| `m/44'/60'/0'/0/0` | MetaMask, most EVM wallets |
| `m/44'/60'/0'/0` | some Ledger builds |
| `m/44'/0'/0'/0/0` | Bitcoin-style, wrong for EVM |
| `m/44'/501'/0'/0'` | Solana (ed25519, not secp256k1) |

## Restoring properly

In the wallet, choose "import existing" and set the path explicitly, or use the "[add account](/posts/e5098697/)" flow that [scans indexes 0–20](/posts/1b4f526e/) of the standard path. Scanning is what finds an account at index 7 that the default only created up to index 2.

```python
from eth_account import Account
Account.enable_unaudited_hdwallet_features()
for i in range(20):
    a = Account.from_mnemonic(mnemonic, account_path=f"m/44'/60'/0'/0/{i}")
    print(i, a.address)
```

Compare against the address you expect. A match at any index confirms the seed is right and the path was the problem.

## Solana and other curves

A 12-word seed imported into an EVM wallet produces a valid but unrelated address on Solana: different derivation and a different curve. Multi-chain "one seed" claims are true only via the same wallet supporting both schemas, not by pasting the phrase anywhere.

## The habit that prevents this

Record the path alongside the seed whenever you create an account, and for anything with real value [use a hardware wallet](/posts/49b01238/) where the path is pinned by the device. Recovery notes without a path are half a backup.

Never generate "a new account" from a seed you are trying to recover — you will get index 0 of the default path and conclude the funds are gone.

## Operating notes

Never generate a new account from a seed you are trying to recover. Generating gives you index 0 of the default path, and if the funds are at index 7 you will conclude the seed is wrong while holding a perfectly good one.

```bash
# scan before concluding anything
for i in $(seq 0 19); do cast wallet address --mnemonic "$SEED" --mnemonic-index $i; done
```

Compare against the expected address. A match at any index confirms the seed and locates the account.

## Recording the path

Store the path next to the seed whenever an account is created, and for anything with real value use hardware whose path is pinned by the device. A recovery note without a path is half a backup.

## Cross-curve confusion

A 12-word seed pasted into a Solana wallet derives an ed25519 key at `m/44'/501'/0'/0'`; pasting the same words into an EVM wallet gives an unrelated secp256k1 address. Neither is wrong, both are different accounts, and neither recovers the other's funds on the other chain.

## Passphrase, not seed length

A BIP-39 passphrase produces an entirely separate wallet set from the same words. Losing the passphrase loses those accounts even with the seed intact — record that it exists, separately from the seed.

## FAQ

**Why does my seed phrase show an empty account after restoring?**

The same seed derives different addresses under different derivation paths, and wallet defaults changed between versions. A restored seed showing empty is almost always a path mismatch, not a wrong seed. Import with the original path instead of generating a new account.

**What derivation path does MetaMask use?**

MetaMask and most EVM wallets use `m/44'/60'/0'/0/0`. Some Ledger builds use `m/44'/60'/0'/0`. The seed is identical across these, but the derived key differs entirely, so the same words can produce a different address.

**How do I find an account that sits at a higher index?**

Use the "add account" flow that scans indexes 0–20 of the standard path. Scanning is what finds an account at index 7 that the default only created up to index 2. A match at any index confirms the seed is right and the path was the problem.

**Why does my seed produce a different address on Solana?**

A 12-word seed pasted into a Solana wallet derives an ed25519 key at `m/44'/501'/0'/0'`, while an EVM wallet gives an unrelated secp256k1 address. Neither is wrong, but neither recovers the other's funds on the other chain. Multi-chain "one seed" claims hold only when the same wallet supports both schemas.

**Can a BIP-39 passphrase cause an empty account?**

Yes. A BIP-39 passphrase produces an entirely separate wallet set from the same words. Losing the passphrase loses those accounts even with the seed intact, so record that it exists, separately from the seed.

## Sources

- [eth_account — eth-account 0.14.0 documentation](https://eth-account.readthedocs.io/en/stable/eth_account.html)
- [bips/bip-0044.mediawiki at master · bitcoin/bips · GitHub](https://github.com/bitcoin/bips/blob/master/bip-0044.mediawiki)
