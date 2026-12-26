---
title: "Rotating Host Keys to Ed25519 Without Breaking Every known_hosts"
date: 2026-12-05 10:25:39
updated: 2026-12-05 10:25:39
tags:
  - cost
categories:
  - Self-Hosted
keywords: "ssh, keys, hardening, rotating host keys to ed25519 without breaking every known hosts"
description: "An RSA-4096 host key is the slow part of your SSH handshake, and the migration is safe if you stage the new key instead of replacing it"
cover: /img/covers/f644f327.webp
abbrlink: f644f327
---
*

Your SSH handshake is slower than it needs to be because the host key is still RSA-4096, and swapping it for Ed25519 is a fifteen minute job if you plan the known_hosts migration. Do the migration wrong and every client on the network learns to ignore host key warnings, which is worse than the slow handshake.

A guide to finding and upgrading 256-bit curve keys made the rounds on Hacker News this week, covering P-256, Ed25519 and Curve25519 across SSH and PGP. The premise is simple: keys generated five or ten years ago are bigger and slower than what the current defaults offer, and most fleets never rotate because rotation breaks things.

## What the key types actually cost

SSH authentication happens once per connection, and the server's signature over the exchange hash is on [the critical path](/posts/8f8b8e94/). RSA-4096 with SHA-512 does that signature with a big-integer operation; Ed25519 does it with a curve operation that fits in cache.

| Host key type | Public key bytes | Signature bytes | Relative sign cost |
|---|---|---|---|
| rsa-sha2-512, 4096-bit | 535 | 512 | 1.0 (baseline) |
| rsa-sha2-256, 3072-bit | 407 | 256 | ~0.5 |
| ecdsa-sha2-nistp256 | 65 | 72 | ~0.05 |
| ssh-ed25519 | 32 | 64 | ~0.03 |

The last column is derived from the standard operation counts for modular exponentiation versus scalar multiplication, not from a benchmark on your hardware. The absolute numbers will differ; the ratio will not. On a Raspberry Pi or a router-class CPU, an RSA-4096 handshake can take tens of milliseconds of pure CPU, which is why bulk transfers over a slow link feel like they start late.

| Scenario | RSA-4096 | Ed25519 | Practical effect |
|---|---|---|---|
| Interactive login, LAN | ~5 ms | ~1 ms | imperceptible |
| 1,000 short connections | ~5 s of CPU | ~1 s | visible in monitoring |
| rsync over 500 files | one handshake | one handshake | no difference |
| Embedded ARM router | 40 to 80 ms | 3 to 6 ms | noticeable |
| Automated health checks | accumulates | negligible | real |

## Check what you are actually running

Before changing anything, find every key the host will present. Most servers still carry an RSA key from installation plus whatever was added later.

```bash
# what the daemon will offer, in order
ssh -o "PreferredAuthentications=none" -o "StrictHostKeyChecking=no" \
    -v localhost 2>&1 | grep -A20 "peer server KEXINIT"

# what is on disk
for f in /etc/ssh/ssh_host_*_key.pub; do
  printf "%s: " "$f"; ssh-keygen -lf "$f"
done

# what clients are configured to accept
grep -rEi "hostkeyalgorithm|pubkeyaccepted" /etc/ssh/sshd_config /etc/ssh/sshd_config.d/ 2>/dev/null
```

The `ssh-keygen -lf` output gives you the bit length and fingerprint in one line, which is the fastest way to spot a 4096-bit RSA key that has been sitting there since the install.

## Generate and stage the new key

Generate the Ed25519 host key alongside the old one, do not replace it. Both can coexist, and coexistence is what makes the migration survivable.

```bash
ssh-keygen -t ed25519 -a 100 -f /etc/ssh/ssh_host_ed25519_key -N ""
chmod 600 /etc/ssh/ssh_host_ed25519_key
ssh-keygen -lf /etc/ssh/ssh_host_ed25519_key.pub

# offer both, prefer the new one
cat >> /etc/ssh/sshd_config.d/10-hostkeys.conf <<'EOF'
HostKey /etc/ssh/ssh_host_ed25519_key
HostKey /etc/ssh/ssh_host_rsa_key
HostKeyAlgorithms ssh-ed25519,rsa-sha2-512,rsa-sha2-256
EOF

sshd -t && systemctl reload ssh
```

The `-a 100` flag raises the KDF rounds for the passphrase-protected case; for a host key with no passphrase it costs nothing and keeps the file format consistent with user keys. Reload rather than restart so existing sessions survive.

## Migrate known_hosts without training users to ignore warnings

This is the part that goes wrong. If the new key appears and clients do not know it, they print a big warning, and users learn to type yes. That habit is the actual security loss.

| Approach | Effort | Risk |
|---|---|---|
| Do nothing, let users accept | none | trains people to ignore warnings |
| UpdateHostKeys yes on server | one line | works only for clients that support it |
| Distribute known_hosts via config management | moderate | stale copies on laptops |
| SSHFP records in DNS | moderate | needs DNSSEC |
| CA-signed host keys | high | best long-term answer |

The cheap win is `UpdateHostKeys yes` in `sshd_config`. A client that authenticates with a key gets the new host keys pushed to it and added to known_hosts automatically, so the second connection is clean.

```bash
# server side
grep -q "^UpdateHostKeys" /etc/ssh/sshd_config || \
  echo "UpdateHostKeys yes" >> /etc/ssh/sshd_config
systemctl reload ssh

# client side: verify the old entry gets the new key appended
ssh -o UpdateHostKeys=yes user@host true
ssh-keygen -F host | grep -E "ed25519|rsa"
```

For the machines that cannot be reached that way, batch the update from a jump host you already trust.

```bash
ssh-keyscan -t ed25519 host1 host2 host3 > /tmp/newkeys
ssh-keygen -H -f /tmp/newkeys          # hash the hostnames
sort -u ~/.ssh/known_hosts /tmp/newkeys -o ~/.ssh/known_hosts
```

## Retire the RSA key on a schedule, not on a whim

Keep the RSA host key for one full client-refresh cycle, typically 60 to 90 days, then remove the `HostKey` line and reload. During that window you can watch for clients still presenting RSA-only negotiation.

```bash
# who is still negotiating RSA
journalctl -u ssh --since "7 days ago" | grep -oE "rsa-sha2-[0-9]+" | sort | uniq -c
```

If that count is zero at the end of the window, delete the RSA key files and remove them from the config. If it is not zero, you have found a device with an old SSH client, which is itself useful information about your fleet.

## The PGP half of the same audit

GPG keys age worse than SSH keys, because a signing key is embedded in every message you have ever published and revocation is social rather than technical. The curve migration here is not about speed, it is about the 4096-bit RSA key you generated in 2016 and never looked at again.

| Algorithm | Key size | Signature size | Status |
|---|---|---|---|
| RSA 4096 | large | 512 bytes | fine, slow, ubiquitous |
| RSA 2048 | medium | 256 bytes | acceptable, old |
| Ed25519 | 32 bytes | 64 bytes | current default |
| cv25519 | 32 bytes | n/a | encryption subkey |

```bash
gpg --list-secret-keys --keyid-format long
gpg --quick-add-key $FPR cv25519 encr 2y
gpg --quick-add-key $FPR ed25519 sign 2y
```

Adding subkeys is the least disruptive path: the primary key and its fingerprint stay, so signatures and WKD entries keep resolving, and only new messages use the new subkey. Set an expiry while you are in there. A key without an expiry is a key nobody will ever rotate.

## Do the same audit for user keys

The same reasoning applies to authorized_keys, with a twist: an Ed25519 user key is smaller and faster, but the security win comes from the FIDO2 variants that require a physical touch. Check what is installed before you rotate anything.

```bash
# list every authorized key with type and comment
awk '{print $1, $NF}' ~/.ssh/authorized_keys | sort | uniq -c | sort -rn
```

Anything starting with `ssh-rsa` and a comment you do not recognize gets removed the same day. Anything with `sk-ssh-ed25519` is a hardware key and should stay. The audit takes two minutes and is the highest-yield part of the whole exercise, because a forgotten key from a contractor is a live credential, while a slow handshake is only an inconvenience.

## FAQ

**How much faster is an Ed25519 host key than RSA-4096?**

Ed25519 has a relative sign cost of about 0.03 against an RSA-4096 baseline of 1.0, so it is roughly thirty times cheaper per signature. On a LAN interactive login the difference is about 5 ms versus 1 ms, which is imperceptible. On an embedded ARM router an RSA-4096 handshake can take 40 to 80 ms, while Ed25519 takes 3 to 6 ms.

**What does UpdateHostKeys yes do for known_hosts?**

It lets the server push its new host keys to clients that authenticate with a key, so the keys are added to known_hosts automatically and the second connection is clean. You set it in sshd_config and reload ssh. It only works for clients that support the feature, so it is not a complete migration on its own.

**How long should I keep the old RSA host key before removing it?**

Keep it for one full client-refresh cycle, typically 60 to 90 days, then remove the HostKey line and reload. During that window you can check whether any clients are still negotiating RSA. If the count is zero at the end of the window, delete the RSA key files and remove them from the config.

**Why should I add GPG subkeys instead of replacing the primary key?**

Adding subkeys keeps the primary key and its fingerprint, so existing signatures and WKD entries keep resolving. Only new messages use the new subkey, which makes it the least disruptive path. You can add a cv25519 encryption subkey and an ed25519 signing subkey with gpg --quick-add-key.

**How do I update known_hosts for machines I cannot reach with UpdateHostKeys?**

Batch the update from a jump host you already trust. Run ssh-keyscan for the hosts to collect the new keys, hash the hostnames with ssh-keygen -H, then merge and deduplicate them into your known_hosts with sort -u.

## Sources

- [man.openbsd.org](https://man.openbsd.org/ssh-keygen)
- [man.openbsd.org](https://man.openbsd.org/sshd_config)
