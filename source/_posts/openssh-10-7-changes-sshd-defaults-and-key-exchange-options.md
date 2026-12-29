---
title: "OpenSSH 10.7 Changes sshd Defaults and Key Exchange Options"
date: 2026-12-29 09:24:33
updated: 2026-12-29 09:24:33
tags:
  - security
  - linux
categories:
  - Self-Hosted
keywords: "openssh, ssh, security, linux, openssh 10 7 changes sshd defaults and key exchange options"
description: "OpenSSH 10.7 switches the ssh-keygen default to ECDSA P-384, reorders key exchange toward post-quantum hybrids, and announces the end of compression in SSH."
cover: /img/covers/eb880639.webp
abbrlink: "eb880639"
---
OpenSSH 10.7 shipped on 28 December 2026, and the release notes make the size of it plain: in the two and a half months since 10.6 the project committed more than it did in the whole of 2025. The notes credit a large number of community reports plus findings from Anthropic's OSS scanner, and Phoronix covered the release the same day as the first one to land after that surge in AI-assisted security reports.

Most of the diff is bug fixes, and the notes say so: apart from the first three security items, the rest are hard to reach or need unlikely combinations of configuration. What matters for anyone running sshd on a VPS or a handful of homelab hosts is narrower. This release moves defaults that a stock sshd_config never spells out, it reorders the algorithm preferences the binaries ship with, and it announces retirements that arrive in the releases after this one.

Those three things take effect at different times. Compiled-in defaults change the moment the binary is replaced, deprecations only bite when a later release drops the feature, and any KexAlgorithms or PubkeyAcceptedAlgorithms line you already wrote overrides both.

## A faster release cadence and a version string that reads 10.7p2

The notes explain the shorter cycle. The team has received a large number of security bug reports, many of them findings from AI models or made with AI assistance. Most are judged to have no security impact under a realistic threat model, but the notes say several bugs found by an AI tool were later independently discovered by a different researcher, and draw the conclusion that adversaries who do not report bugs can probably find them too. Fixes will therefore ship more often instead of being batched until the next planned release.

One packaging quirk comes with it. Because of an oversight, the portable build identifies itself as 10.7p2 rather than 10.7p1. Identical tarballs were published under both names and the V_10_7_P1 and V_10_7_P2 tags point at the same commit. A provisioning script that asserts the version string contains 10.7p1 will fail on the portable build; accept either spelling.

## Defaults that moved

None of these need a config edit, which is exactly why they are easy to miss.

| What changed | Behaviour in 10.7 | Back to the old behaviour |
| --- | --- | --- |
| Default type from ssh-keygen | ECDSA over NIST P-384 | `ssh-keygen -t ed25519` |
| Preferred key exchange | nistp384 and nistp521 ahead of curve25519-sha256 and nistp256 | explicit KexAlgorithms list |
| Signature preference | post-quantum hybrids ssh-mldsa44-ed25519 and ssh-mldsa87-p384 first | explicit PubkeyAcceptedAlgorithms list |
| Loaded identities in ssh-agent | capped at 2048 | no documented switch |
| sftp-server on Linux | refuses procfs | `-O allow-procfs` |
| Forwarded agent keys | no adding FIDO keys, no removing PKCS#11 providers | `-O allow-remote-fido`, `-O allow-remote-pkcs11` |
| ControlPath %C and %j | recalculated | start from a fresh socket path |

The key exchange line is the one most operators will notice. The notes say default non-post-quantum key exchange now prefers ecdh-sha2-nistp384 and ecdh-sha2-nistp521 ahead of curve25519-sha256 and ecdh-sha2-nistp256, so among the classical options the 256-bit curves moved to the back. The sshd_config manual page lists the full compiled-in default as mlkem768x25519-sha256 first, then the sntrup761x25519-sha512 variants, then ecdh-sha2-nistp384, ecdh-sha2-nistp521, curve25519-sha256 and ecdh-sha2-nistp256 last.

That ordering only applies to hosts using the defaults. A KexAlgorithms line replaces the list outright, so a server that pinned curve25519-sha256 years ago has not moved at all and will not lose anything until the server-side disable described below lands.

## Ed25519 is no longer the ssh-keygen default

The release notes state it in one line: ssh-keygen now generates ECDSA keys on a 384-bit prime field by default, where it used to generate Ed25519. Existing keys are untouched; this changes only what a bare `ssh-keygen` produces, and the ssh-keygen manual page now marks ecdsa as the default for -t. The accepted key types are ecdsa, ecdsa-sk, ecdsa384-sk, ed25519, ed25519-sk, mldsa44-ed25519, mldsa87-p384 and rsa.

The notes frame the change as a hedge. They describe 10.7 as the project's initial response to uncertainty about classical cryptography, with the aim of moving to post-quantum algorithms quickly and preferring interim classical ones with a larger security margin in the meantime. Ed25519 is not known broken; it is simply not the direction the project points. Provisioning scripts and runbooks that assume a bare ssh-keygen yields ed25519 need the type spelled out:

```
ssh-keygen -t ed25519 -f ~/.ssh/id_ed25519 -C "name@host"
ssh-keygen -t ecdsa -b 384 -f ~/.ssh/id_ecdsa384 -C "name@host"
ssh-keygen -l -f ~/.ssh/id_ecdsa384.pub
```

Leaving -t off is the quiet failure mode. The command still succeeds, the file still looks like an SSH key, and the type shows up only when an older client refuses it. For host keys, ssh-keygen -A generates keys of all the default types (rsa, ecdsa, mldsa44-ed25519, mldsa87-p384 and ed25519) rather than just one.

Two smaller ssh-keygen changes matter if you sign certificates or files. RequiredRSASize is now enforced on certificate CA keys as well as leaf keys, so a short CA key that used to pass is rejected by both ssh and sshd. Signature verification through ssh-keygen -Y verify now refuses RSA/SHA-1 CA signatures. The new -Y rawsign and -Y rawverify emit and check bare wire-format signatures; the notes call them developer test helpers and point general use back at -Y sign and -Y verify.

## Composite post-quantum signatures and the new preference order

10.7 adds signature and certificate support for the composite scheme in draft-ietf-sshm-composite-sigs-01: ML-DSA-87 combined with ECDSA over NIST P-384, exposed as ssh-mldsa87-p384 and ssh-mldsa87-p384-cert. The notes credit RuSSH and AsyncSSH for interoperability testing. The same release adds ES384 FIDO/U2F security keys and WebAuthn signature verification, described as a short-term migration path off P-256 and Ed25519 FIDO credentials until post-quantum tokens and supporting libraries exist. If your hardware key setup is built around ed25519-sk, the [FIDO2 hardening checklist](/posts/3e03d385/) still applies, and ecdsa384-sk is now the option the project is steering toward.

Because the default signature preference lists ssh-mldsa44-ed25519 and ssh-mldsa87-p384 first, a 10.7 client meeting a 10.7 server tries the composite algorithms before the classical ones and falls back when either side lacks them. The notes add a deployment hint that holds for any of these rollouts: clients and servers choose the best algorithms available at the time they were written, so updating clients and downstream packages first gives the new preference order something to negotiate against.

Listing what a binary actually supports is one command per category:

```
ssh -Q KexAlgorithms
ssh -Q key
ssh -Q key-sig
ssh -Q sig
```

ssh -Q also accepts any keyword from ssh_config or sshd_config that takes an algorithm list, so `ssh -Q KexAlgorithms` and `ssh -Q PubkeyAcceptedAlgorithms` both work. Two smaller additions sit alongside: `ssh -Q addressfamily` was added, and ssh-keyscan gained -O json, which emits one JSON object per connection with the server banner, key exchange proposals, negotiated algorithms and presented host key, with certificate metadata when -c is given. The notes say it targets cryptography bill of materials tooling, which makes it an easier source for a host inventory than scraping sshd -T output.

## Compression and short-field Diffie-Hellman are on the way out

Two deprecation notices matter more than the feature list.

A future release will begin removing compression support, starting with disabling it by default in the server. The notes give the reason: a number of cryptographic vulnerabilities come from the way compression is integrated into the SSH protocol, and the project does not believe they can be reliably fixed. Applications that use SSH as a transport are told to bring their own compression. The sshd_config manual page still documents Compression as yes, delayed or no with a default of yes in 10.7, so the flip has not happened yet. Setting it to no now costs bandwidth on slow links and makes the coming change a no-op.

The next release will disable finite-field Diffie-Hellman by default in the client, where diffie-hellman-* is already off by default in sshd, and disable elliptic-curve Diffie-Hellman over prime fields smaller than 384 bits by default in the server. That removes ecdh-sha2-nistp256 from the server default set. Since the default client order already puts P-384 and P-521 ahead of it, the practical effect is that a server offering only P-256 needs an update rather than a workaround.

Both can be anticipated with the subtract-from-defaults syntax the manual documents, where a leading minus removes patterns from the compiled default set instead of replacing it:

```
# sshd_config
Compression no
KexAlgorithms -diffie-hellman-*

# ssh_config
Host *
    KexAlgorithms -diffie-hellman-*
    Compression no
```

Using a plain list instead of the minus form is the trap here. `KexAlgorithms curve25519-sha256,ecdh-sha2-nistp384,ecdh-sha2-nistp521` looks reasonable and silently drops the post-quantum hybrids that the defaults put first.

Two more items in the deprecation notices are narrower but real. scp -R, the remote-to-remote mode that runs scp on the remote host, has been emitting a deprecation warning since 10.6 and will be ignored in a future release; scp will fall back to copying through the host running the client. The legacy SCP/RCP protocol itself can be turned off early with the SSH_SCP_LEGACY_DISABLE environment variable. On the build side, the portable LDNS integration for DNSSEC resolution is downgraded to experimental: --with-ldns no longer enables it and --with-experimental-ldns is required instead. That changes nothing for a binary distribution package, and everything for a rebuild that leans on VerifyHostKeyDNS.

## Changes that break long-lived setups

These do not announce themselves as deprecations, and several were listed under potentially incompatible changes.

- ControlPath tokens. %C is now NUL-delimited and %j carries the full ProxyJump specification instead of only the last jump host, so multiplexing sockets created by an older release will not match the new names. Hosts using ControlMaster auto will quietly open a second master, and the stale sockets sit in the directory until someone removes them. Check the directory by hand before deleting anything from it.
- Size limits on authorization data. Lines in authorized_keys and authorized_principals are capped at 256 KiB, usernames and certificate principals at 64 KiB, AcceptEnv names at 2 KiB and values at 16 KiB. A key line with an unquoted space or a trailing comma in its options is now refused outright rather than having its later options dropped, which can turn a long working login into a failure after the upgrade.
- Agents and forwarding. A forwarded agent no longer lets clients add FIDO keys or remove PKCS#11 providers unless ssh-agent was started with -O allow-remote-fido or -O allow-remote-pkcs11, and the number of loaded identities is capped at 2048. Agent socket directories outside $HOME must be owned by the user or root and must not be group- or world-writable.
- Kerberos. KerberosAuthentication with MIT Kerberos now requires KDC verification against the host keytab, and account authorisation uses the principal returned by the KDC rather than the one requested. A keytab missing the server principal produces a login failure instead of a silently spoofable session.
- Account expiry on Linux. The portable build now enforces shadow password-inactivity expiry, and an off-by-one in the expiry field is fixed so accounts expire on the exact date rather than the day after. Accounts with a date on the boundary are worth a look.
- Client side. A remotely exploitable use-after-free in the client's -O proxy multiplexing mode is fixed, and a bypass that let a client advertising an old banner authenticate with RSA/SHA-1 despite PubkeyAcceptedAlgorithms is closed; that one required an RSA key already authorised for the user. Upgrade the client if -O proxy is part of your workflow.
- File transfer. sftp-server on Linux refuses procfs by default unless given -O allow-procfs, scp legacy mode no longer pulls dotfiles when '*' is requested, and directory recursion is capped at depth 64 to match sftp.

## What to run before and after the upgrade

Capture the effective server configuration first, because sshd -T prints the merged result rather than what the file literally says:

```
ssh -V
sshd -T | grep -Ei '^(kexalgorithms|pubkeyacceptedalgorithms|compression|permitrootlogin)'
ssh -G somehost | grep -Ei '^(kexalgorithms|pubkeyacceptedalgorithms|compression|controlpath)'
ssh-keyscan -O json somehost | head -3
awk '{print FILENAME, length($0)}' ~/.ssh/authorized_keys | sort -k2 -n | tail -3
```

Run the sshd -T line before replacing the binary and keep the output. After the upgrade, run it again and diff the two. If KexAlgorithms appears in both with the same value, that host is pinned to an explicit list and none of the new preference order reaches it until the config line is edited; if the values changed, the host is on the 10.7 defaults and the only question left is whether an older peer can still negotiate. The authorized_keys line shows whether any key sits near the 256 KiB cap or carries options the stricter parser rejects, and it is cheap enough to run across the fleet before the upgrade window rather than during it.

## Sources

- [OpenSSH 10.7 release notes](https://www.openssh.com/txt/release-10.7)
- [OpenSSH release notes index](https://www.openssh.com/releasenotes.html)
- [ssh-keygen manual page](https://man.openbsd.org/ssh-keygen.1)
- [sshd_config manual page](https://man.openbsd.org/sshd_config.5)
- [draft-ietf-sshm-composite-sigs-01](https://datatracker.ietf.org/doc/html/draft-ietf-sshm-composite-sigs-01)
- [Phoronix: OpenSSH 10.7 Released, More Frequent Releases Expected Due To AI Security Reports](https://www.phoronix.com/news/OpenSSH-10.7-Released)

## FAQ

**Why does my provisioning script fail on the OpenSSH 10.7 portable build?**

Because of an oversight, the portable build identifies itself as 10.7p2 rather than 10.7p1. Identical tarballs were published under both names, and the V_10_7_P1 and V_10_7_P2 tags point at the same commit. A script that asserts the version string contains 10.7p1 will fail, so accept either spelling.

**Did OpenSSH 10.7 change the default key type generated by ssh-keygen?**

Yes. ssh-keygen now generates ECDSA keys on a 384-bit prime field by default, where it used to generate Ed25519. Existing keys are untouched, and the ssh-keygen manual page now marks ecdsa as the default for -t. To keep Ed25519, pass `ssh-keygen -t ed25519` explicitly.

**Which key exchange algorithms does OpenSSH 10.7 prefer by default?**

The compiled-in default lists mlkem768x25519-sha256 first, then the sntrup761x25519-sha512 variants, then ecdh-sha2-nistp384, ecdh-sha2-nistp521, curve25519-sha256 and ecdh-sha2-nistp256 last. Among the classical options, the 256-bit curves moved to the back. A KexAlgorithms line in your config replaces the list outright, so pinned servers are unaffected.

**Is compression being removed from OpenSSH?**

A future release will begin removing compression support, starting with disabling it by default in the server. The notes say a number of cryptographic vulnerabilities come from how compression is integrated into the SSH protocol and cannot be reliably fixed. In 10.7, Compression still defaults to yes, so setting it to no now makes the coming change a no-op.

**What happens to ecdh-sha2-nistp256 in the next release?**

The next release will disable finite-field Diffie-Hellman by default in the client and disable elliptic-curve Diffie-Hellman over prime fields smaller than 384 bits by default in the server. That removes ecdh-sha2-nistp256 from the server default set. A server offering only P-256 needs an update rather than a workaround.
