---
title: "A One-Character Typo Locked $1M in USDC and No Court Reversed It"
date: 2026-12-09 09:44:17
updated: 2026-12-09 09:44:17
tags:
  - ethereum
categories:
  - Crypto & Web3
keywords: "ethereum, usdc, addresses, a one character typo locked 1m in usdc and no court reversed it"
description: "A mistyped address is a transfer to a stranger, and checksum validation plus a one dollar test send is the only defence that changes the outcome"
cover: /img/covers/7eec822b.webp
abbrlink: 7eec822b
---
*

A mistyped Ethereum address is not a support ticket, it is a transfer to a stranger, and no issuer can reverse it. The only defence is rejecting the address before you sign — checksum validation plus a one-dollar test send — because after the transaction confirms, every recovery path is a negotiation with whoever holds the key.

The Block reported this week that Circle defeated a medical technology company's attempt to recover roughly $1 million in USDC that it sent to an address produced by a typo. The funds sit at an Ethereum address the sender says nobody controls. The court outcome is less interesting than the mechanics: the tokens were never Circle's to return, and the chain has no concept of a mistaken payment.

## What the chain does and does not record

| Action | Technically possible | Who can do it |
|---|---|---|
| Reverse a confirmed transfer | no | nobody |
| Freeze an address | yes, for USDC | issuer, via blacklist |
| Move tokens out of a frozen address | no | nobody |
| Recover via court order to the issuer | no, unless the issuer holds the keys | court cannot create keys |
| Recover via exchange, if address is a deposit address | yes | the exchange |
| Recover via the recipient, if they cooperate | yes | the key holder |

The blacklist row is the one people misread. USDC's contract can block an address from sending or receiving, which is useful against sanctioned wallets. It does not give the issuer a withdrawal function over user balances. A frozen address is stuck, not refundable, and freezing someone's funds because a different party mistyped is not a remedy the issuer offers.

## The checksum is the only automated defence

An Ethereum address is 20 bytes, written as 40 hex characters. EIP-55 encodes a checksum in the capitalisation of the letters: hash the lowercase address with keccak-256, and for each alphabetic character, uppercase it if the corresponding hash nibble is 8 or above. That is the entire scheme, and it costs nothing to verify.

```python
from eth_utils import is_checksum_address, to_checksum_address

addr = "0x5aaeb6053f3e94c9b9a09f33669435e7ef1beaed"
print(is_checksum_address(addr))        # False: one letter has the wrong case
print(to_checksum_address(addr.lower()))  # 0x5aAeb6053F3E94C9b9A09f33669435E7Ef1BeAed
```

The catch probability is easy to derive and worth understanding. Changing any character changes the keccak hash entirely, which re-randomises the case of every letter in the address. A typo therefore passes the checksum only if all the letters happen to land on the same case as before. For an address with n letters that is 2^-n, so a typical 40-character address with roughly 30 letters fails the check about 999,999,999 times out of a billion. The checksum does not make typos impossible; it makes them detectable before broadcast.

Wallets that accept a lowercase address without complaint have opted out of this. So have the many internal transfer forms that validate length and the 0x prefix and stop there.

## Validate at the boundary, not in the UI

The check belongs in the code path that builds the transaction, so that a script, an API client and a form all get it.

```python
from web3 import Web3

def safe_recipient(w3, raw, book):
    if not Web3.is_checksum_address(raw):
        raise ValueError("address fails EIP-55")
    addr = Web3.to_checksum_address(raw)
    if addr.lower() not in book:
        raise ValueError("address not in allowlist")
    if w3.eth.get_code(addr) not in (b"", b"0x"):
        raise ValueError("contract address: confirm deposit flow")
    if w3.eth.get_transaction_count(addr) > 0 and addr.lower() not in book:
        raise ValueError("address has history but is unknown to you")
    return addr
```

Four conditions, each catching a different mistake. The checksum catches keystroke errors. The [allowlist](/posts/56d73ad5/) catches the case where a correct-looking address belongs to someone else, which is what clipboard malware produces. The code check catches the exchange deposit address that needs a memo or a different chain. The history check is a heuristic: a brand new address with zero transactions is more likely to be a typo target than an active one, though plenty of legitimate [fresh addresses](/posts/c2cc401f/) exist.

Two failure modes produce a valid-but-wrong address. The first is a single-character substitution, which the checksum catches. The second is truncation and paste, where the user copies 40 characters of a longer string or drops the last character and types a plausible one. Some tools pad a short address with zeros, producing a well-formed address that is not anyone's.

| Mistake | Result | Caught by |
|---|---|---|
| one character changed | different address | EIP-55 |
| last character dropped, replaced | different address | EIP-55 |
| address pasted from a different chain's format | invalid length or prefix | length check |
| correct address, wrong owner | valid, wrong recipient | allowlist only |
| clipboard swapped by malware | valid, attacker's address | allowlist only |

The bottom two rows are why checksums alone are insufficient. They are also why exchange withdrawal forms that only validate checksums still lose money.

## Test sends are cheap insurance

For any amount above a threshold you set, send a small unit first — a dollar of USDC, 0.001 ETH — and confirm the recipient sees it before sending the rest. This is standard practice at treasuries and almost never done by individuals, which is backwards, because individuals have less ability to absorb the loss.

The test send does not help when the address is a fresh typo, since the test lands in the same wrong place. It helps when the address is a deposit address that requires a tag, or a contract that rejects the transfer, or a chain mismatch. Those are the failures that a test send surfaces and a checksum does not.

## Address poisoning makes history a trap

The most common way a correct-looking address becomes wrong is not a typo at all. An attacker generates an address whose first and last four characters match one you have transacted with, then sends your wallet a zero-value token transfer from it. Your wallet's history now shows two nearly identical addresses, and the next time you copy from history rather than from your address book, you have a coin flip.

```bash
# compare the ends, not the middle, because that is what your eye checks
cast code 0x5aAeb6053F3E94C9b9A09f33669435E7Ef1BeAed --rpc-url $RPC
```

The defence is structural: never copy an address from transaction history, and keep an allowlist that is written once and read many times. A hardware wallet that displays the full address on its own screen closes the remaining gap, because the device shows what it will sign rather than what your computer claims.

## Recovery, in the order that actually works

If the address is an exchange or custodial deposit address, contact the operator immediately with the transaction hash. Custodians can credit an internal transfer that arrived without the expected memo, and many do, for a fee.

If the address is an externally owned account with on-chain activity, look at what it interacts with. A wallet that has swapped tokens on a DEX or received from a known service is someone's active wallet, and a polite message with a recovery bounty occasionally works. It is a negotiation, not a right.

If the address has never moved and holds nothing else, assume the key is lost. Funds sent there are burned in every sense that matters.

Do the cheap thing now: run your saved addresses through a checksum validator, delete any that fail, and set your wallet to reject non-checksummed input. It takes a minute and it is the only step that changes the outcome.

## FAQ

**Can a USDC transfer be reversed after it confirms?**

No. Once a transfer confirms on Ethereum, no party can reverse it — not Circle, not a court, not the sender. USDC's issuer can freeze an address via blacklist, but freezing only blocks sending and receiving; it does not create a withdrawal function over user balances. A frozen address is stuck, not refundable.

**What is EIP-55 checksum validation and how does it catch typos?**

EIP-55 encodes a checksum in the capitalisation of an address's letters by hashing the lowercase address with keccak-256 and uppercasing letters where the corresponding hash nibble is 8 or above. Changing any character re-randomises the case of every letter, so a typo passes only if all letters land on the same case as before — roughly a 2^-n chance.

**Why isn't a checksum enough to prevent sending funds to the wrong address?**

Two failure modes produce valid-but-wrong addresses: a correct address belonging to someone else, and a clipboard-swapped address from malware. Both pass checksum validation because they are well-formed addresses. Only an allowlist written once and read many times catches these cases, which is why exchange forms that validate only checksums still lose money.

**What is address poisoning and how does it work?**

An attacker generates an address whose first and last four characters match one you have transacted with, then sends your wallet a zero-value token transfer from it. Your history now shows two nearly identical addresses, and copying from history instead of your address book becomes a coin flip. The defence is never copying from transaction history and keeping an allowlist.

**What can I actually do to recover funds sent to a wrong address?**

If it's an exchange or custodial deposit address, contact the operator immediately with the transaction hash — custodians can credit internal transfers that arrived without the expected memo, often for a fee. If the address has on-chain activity, a polite message with a recovery bounty occasionally works as a negotiation. If it has never moved and holds nothing else, assume the key is lost.

## Sources

- [ERC-55: Mixed-case checksum address encoding](https://eips.ethereum.org/EIPS/eip-55)
- [GitHub - circlefin/stablecoin-evm: Source repository for smart contracts used by](https://github.com/circlefin/stablecoin-evm)
