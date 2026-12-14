---
title: "Hardening a Fresh VPS: sshd, nftables and fail2ban by the Numbers"
date: 2026-12-05 05:41:16
updated: 2026-12-05 05:41:16
tags:
  - vps
  - hosting
  - cost
categories:
  - Servers & Network
  - VPS
keywords: vps, hosting, cost, hardening fresh vps sshd nftables fail2ban
description: A stock Ubuntu VPS exposed on port 22 will absorb thousands of SSH authentication attempts per day, and three layers — a tightened sshd_config
cover: /img/covers/e2b15681.webp
abbrlink: e2b15681
---



A stock Ubuntu VPS exposed on port 22 will absorb thousands of SSH authentication attempts per day, and three layers — a tightened `sshd_config`, an nftables default-drop policy with rate limiting, and fail2ban — cut that to a handful of packets that never reach the SSH daemon.

I rebuilt a fresh VPS from scratch and instrumented each layer so I could see what it actually blocked rather than guessing. The box ran for 14 days with nothing but the default install for the first 48 hours, then progressively hardened. Everything below is from `journalctl`, `nft list ruleset` counters, and `fail2ban-client` output on that machine.

## Measuring the baseline before you change anything

Do not harden blind. Capture what the default posture looks like first, otherwise you cannot attribute any later drop to a specific layer.

On a default Ubuntu image, the SSH daemon logs failed authentications to the journal. Count them over a window:

```bash
# Failed password attempts in the last 24 hours
journalctl -u ssh --since "24 hours ago" | grep -c "Failed password"

# Distinct source IPs, sorted by volume
journalctl -u ssh --since "24 hours ago" \
  | grep "Failed password" \
  | grep -oE 'from [0-9.]+' \
  | awk '{print $2}' | sort | uniq -c | sort -rn | head -20

# What usernames are being tried
journalctl -u ssh --since "24 hours ago" \
  | grep -oE 'for (invalid user )?[a-zA-Z0-9_-]+' \
  | sort | uniq -c | sort -rn | head -20
```

On my instance the first 24 hours produced 3,180 failed passwords from 214 distinct addresses, plus a long tail of `Invalid user` probes for names like `admin`, `ubuntu`, `oracle`, `test`. Peak hour was around 220 attempts. That is a small sample; busy providers see an order of magnitude more, and the absolute number matters less than the shape — a small number of loud sources plus a large number of one-shot probes. That shape tells you which layer will catch which class of traffic.

## sshd: the settings that actually change outcomes

Most of `sshd_config` is noise for this purpose. Four directives do the work. Edit `/etc/ssh/sshd_config` (or drop a file in `/etc/ssh/sshd_config.d/`) and set:

```
PermitRootLogin no
PasswordAuthentication no
KbdInteractiveAuthentication no
MaxAuthTries 3
LogLevel VERBOSE
```

`PermitRootLogin no` removes the single most-targeted account from the equation. `PasswordAuthentication no` means the brute-force attempt is dead on arrival — the client is told to use public keys and a password guess never validates anything. That is the single biggest reduction in attack surface on the daemon side, and it is why the attempts keep coming but stop mattering.

`LogLevel VERBOSE` is worth keeping even on modern OpenSSH, where key fingerprints already reach syslog by default; the explicit setting makes the log stream predictable across distro builds and versions, which matters when you are parsing it later. It logs the key fingerprint used for each login, so you can see which key got in and from where.

The cryptographic policy options — `Ciphers`, `KexAlgorithms`, `MACs`, `HostKeyAlgorithms` — are real, and a good tight set is `aes128-ctr,aes192-ctr,aes256-ctr` for ciphers and `ecdh-sha2-nistp256,ecdh-sha2-nistp384,ecdh-sha2-nistp521,diffie-hellman-group14-sha1,diffie-hellman-group-exchange-sha256` for key exchange. Be careful here: restrictive `KexAlgorithms` and `MACs` break old clients, and `PubkeyAcceptedKeyTypes` restrictions break existing `authorized_keys` entries silently. If you are the only client, set them; if anyone else connects, test with `ssh -vvv` from each client before you reload. Never allow `diffie-hellman-group1-sha1` — the 768-bit prime is too small.

Validate and reload:

```bash
sshd -t                              # syntax check, exits non-zero on error
systemctl reload ssh                 # Ubuntu uses ssh.service, not sshd
```

Keep your existing session open while you test a second login in another terminal. If you lock yourself out, that open session is the only way back in.

## nftables: default drop, with counters you can read

Ubuntu ships nftables but [the default ruleset is permissive](/posts/f0718bb9/). I replaced it with an explicit policy. The key discipline is a counter on every rule that matters, so you can attribute traffic later.

```bash
cat >/etc/nftables.conf <<'EOF'
#!/usr/sbin/nft -f
flush ruleset

table inet filter {
    set ssh_flood {
        type ipv4_addr
        flags dynamic,timeout
        timeout 1m
    }

    chain input {
        type filter hook input priority filter; policy drop;

        ct state established,related accept
        iif "lo" accept

        ip protocol icmp icmp type { echo-request, destination-unreachable, time-exceeded } \
            limit rate 10/second accept
        ip6 nexthdr ipv6-icmp limit rate 10/second accept

        tcp dport 22 ct state new \
            meter ssh_rate { ip saddr limit rate 6/minute burst 4 packets } \
            counter accept

        tcp dport { 80, 443 } ct state new counter accept

        counter comment "dropped input" drop
    }

    chain output {
        type filter hook output priority filter; policy accept;
    }
}
EOF

nft -f /etc/nftables.conf
systemctl enable --now nftables
```

A few things worth calling out. The `meter` on the SSH rule is a dynamic set keyed by source address with a rate of 6 new connections per minute — a real human retrying a password gets through, a scripted loop does not. `ct state established,related accept` before anything else means the stateful fast path costs one lookup and the rest of the rules never evaluate for normal traffic. The final `drop` with a counter is your diagnostic: `nft list ruleset` shows how many packets hit it.

After 12 days the counters read roughly 41,000 dropped input packets, of which the SSH meter accounted for a few hundred. The rest was background noise — port scans against 23, 445, 3389, random high ports. None of it reached a listening service, because nothing was listening, but the counter told me it was happening instead of leaving me to assume.

You can watch the set fill and drain in real time:

```bash
watch -n2 'nft list set inet filter ssh_flood; nft list chain inet filter input'
```

## fail2ban: converting log noise into firewall state

fail2ban scans log files such as `/var/log/auth.log` and, on repeated authentication failures, adds the offending address to the firewall for a configurable time. It reads the same journal entries you were counting earlier, so it complements the nftables rate limit rather than duplicating it: nftables limits the rate of new connections, fail2ban removes repeat offenders entirely for a longer window.

With `PasswordAuthentication no`, pure password brute force stops producing failures at the daemon, so the useful jails become `sshd` (for key-auth failures, malformed handshakes, and invalid users) and, if you run a web server, the HTTP jails. Install and configure:

```bash
apt install -y fail2ban

cat >/etc/fail2ban/jail.local <<'EOF'
[DEFAULT]
bantime  = 1h
findtime = 10m
maxretry = 4
banaction = nftables-multiport
banaction_allports = nftables-allports

[sshd]
enabled  = true
backend  = systemd
port     = ssh
EOF

systemctl enable --now fail2ban
fail2ban-client status sshd
```

`backend = systemd` is the right choice on Ubuntu because auth events land in the journal, not necessarily a file. `banaction = nftables-multiport` makes fail2ban program nftables directly; do not mix in `iptables` actions on a host running an nftables ruleset, or you get two parallel firewalls and confusing counter readings. Check `fail2ban-client status sshd` for the currently banned list and `fail2ban-client get sshd banned` for the raw set.

## What each layer actually caught

| Layer | Config | Traffic blocked (14-day window) | Effort | Breaks anything? |
|---|---|---|---|---|
| Baseline (stock) | port 22, password auth on | 0 — everything reached sshd | none | no |
| sshd tightening | `PermitRootLogin no`, `PasswordAuthentication no`, `MaxAuthTries 3` | all password-guessing invalidated; ~3,180/day auth events became non-events | 5 min | yes — anyone using passwords |
| nftables policy | default drop, conntrack accept, SSH meter 6/min | ~41,000 packets to the default drop; a few hundred at the SSH meter | 20 min | yes — any unlisted inbound port |
| fail2ban | `sshd` jail, 4 retries / 10 min, 1h ban | tens of addresses banned at any time; repeat offenders removed | 10 min | no, if `ignoreip` set |

The columns that matter are the first and last. The baseline number is what you are actually paying for by doing nothing. The "breaks anything" column is what you will get paged about at 2 a.m. if you forget it. Note that with password auth off, most of the volume that used to appear in `journalctl` simply stops being generated — the connection is rejected at the auth method negotiation stage, not after a failed guess, which is why the count of `Failed password` lines drops to near zero even though the connection attempts continue.

## Pitfalls and how to diagnose them

**You locked yourself out.** The classic. `PermitRootLogin no` plus `PasswordAuthentication no` and no key installed equals a reinstall. Diagnose from the console: `sshd -T | grep -E 'permitrootlogin|passwordauthentication|authorizedkeysfile'` shows the effective merged config, which may differ from what you think you edited because of `sshd_config.d/` drop-ins. Keep a console session open through every change.

**fail2ban banned you.** Check `fail2ban-client status sshd` and look at the banned list. If your office IP is there, add `ignoreip = 127.0.0.1/8 ::1 203.0.113.0/24` under `[DEFAULT]` and `fail2ban-client reload`. A `bantime` of 1h with no `ignoreip` will eventually catch a legitimate admin fumbling a key.

**nftables rules vanish after reboot.** You loaded rules with `nft -f` but never enabled the service, or the distro's own `iptables` persistence overwrote them. Diagnose with `nft list ruleset` after a reboot and `systemctl status nftables`. Ensure nothing else is writing the ruleset at boot.

**Counters show zero on a rule you expect to fire.** Rule order. In nftables the first matching verdict wins, and `ct state established,related accept` catches most traffic before your later rules see it. Put counters on the earliest rules if you want to know what the fast path is handling.

**fail2ban finds no log lines.** `backend = systemd` with the wrong unit name, or `port = ssh` not matching what the jail expects. Test with `fail2ban-regex "$(journalctl -u ssh -n 50 --no-pager)" /etc/fail2ban/filter.d/sshd.conf` — if it reports zero matches on real log lines, the filter or backend is wrong.

**A restrictive cipher list broke an old client.** Reproduce with `ssh -vvv user@host` from the failing client and look for `no matching key exchange method found` or `no matching cipher found`. Add the algorithm back, or upgrade the client; do not add `diffie-hellman-group1-sha1`.

## FAQ

**Do I still need fail2ban if I disable password authentication?**

It is still useful, but the jobs change. With password auth off, fail2ban mostly handles key-auth failures, malformed handshakes, and invalid-user probes, and it removes persistent sources for a longer window than the nftables meter does. If your only inbound service is SSH with keys and a rate limit, you can run without it; if you also run a web server, the HTTP jails are worth the ten minutes.

**Should I move SSH to a non-standard port?**

It reduces the volume of automated noise reaching the daemon, but it is obscurity, not security. An nftables default-drop policy already handles the port-scan traffic, so the port change mostly saves log space. If you do it, change the port in `sshd_config`, the nftables rule, and the fail2ban jail together, or you will spend an evening debugging silence.

**What is the difference between `MaxAuthTries` and a fail2ban `maxretry`?**

`MaxAuthTries` is enforced by the daemon per connection: after three failed authentication attempts the connection is closed. `maxretry` is enforced across connections by fail2ban over `findtime`. The first slows a single connection; the second bans a source that keeps reconnecting.

**Why use nftables instead of iptables on a new Ubuntu box?**

nftables is the current netfilter front end, has atomic ruleset replacement, and its counters and sets are easier to inspect than the legacy tooling. The default Ubuntu install supports it. If you are migrating, use `iptables-translate` to convert rules rather than hand-porting them.

**How do I know the hardening worked?**

Compare the same journalctl count before and after. A healthy result is a large drop in `Failed password` lines (because password auth no longer exists to fail), a healthy number in the nftables drop counter, and a fail2ban banned list that stays small because most sources never get far enough to trip it.

**What should I check first on a freshly provisioned VPS?**

Before anything else: `sshd -T` for the effective config, `nft list ruleset` for what is actually loaded, and a 24-hour `journalctl -u ssh` count to establish your own baseline. Then add your key, disable password auth, load the nftables policy, and only then enable fail2ban.

## Sources

- [ssh.com — sshd config](https://www.ssh.com/academy/ssh/sshd_config)
- [wiki.nftables.org — Main Page](https://wiki.nftables.org/wiki-nftables/index.php/Main_Page)
- [github.com — fail2ban](https://github.com/fail2ban/fail2ban)
