---
title: "AdGuard Home vs Pi-hole: One Encrypted Upstream Against Per-Group Blocklists"
date: 2026-12-13 10:12:08
updated: 2026-12-13 10:12:08
tags:
  - cost
categories:
  - Self-Hosted
keywords: "dns, adguard, pihole, adguard home vs pi hole one encrypted upstream against per group block"
description: "Both filters blocked the same name in a head to head test. The difference is one daemon against device groups, and neither fixes a leaky secondary DNS entry"
cover: /img/covers/f443d01e.webp
abbrlink: "f443d01e"
---
*

Both filters block the same name. AdGuard Home saves you a daemon, Pi-hole gives you per-group policy. Neither fixes the thing that actually takes a home network down, which is the second DNS entry in your router pointing at something unfiltered.

FOSSFEED published a comparison on 12 December that ran AdGuard Home 1.0.2 and Pi-hole FTL 6.9 on an isolated network with the same two jobs: answer one local test name, block another. Both returned the expected answers over TCP and UDP. The author is explicit that it is a behavioural check rather than a speed benchmark, which is [the right scope](/posts/9140c6b4/) and also the reason the useful conclusions are all about operations rather than throughput.

That framing matters because the choice between these two is not usually decided by blocking. Default blocklists differ, and anyone who cares will replace them. It is decided by how you want to run DNS and manage exceptions, and those are the parts that cost you time at 11pm.

## What the comparison actually covered

| Dimension | AdGuard Home 1.0.2 | Pi-hole FTL 6.9 |
|---|---|---|
| Local DNS rewrite | Yes, labelled in query log | Yes, via local DNS records |
| Blocking over TCP and UDP | Yes | Yes |
| Encrypted upstream (DoH/DoT) | Native, in DNS settings | Needs dnscrypt-proxy alongside |
| Per-group blocklists | Per-client settings, different upstream per client | Group management, lists assigned to groups |
| Recursive resolver path | DoH/DoT to a provider | Documented Unbound guide |
| Query log clarity | Labels the reason: rewrite vs filtering rule | Green/red rows, client shown per request, one-click allow/deny |
| Services to maintain | One | Two, if you want encrypted upstream |

The query log difference is worth more than it looks. AdGuard Home telling you that an answer came from a DNS rewrite rather than a filtering rule is the difference between "the blocklist did this" and "my own override did this", and that distinction is the first thing you need at 11pm. Pi-hole's log puts the client next to every request and gives you a one-click allow or deny, which is faster for the single-domain case and worse for the "why did this happen" case.

## The upstream encryption difference in practice

AdGuard Home accepts a DNS over HTTPS or DNS over TLS upstream directly. Pi-hole needs a helper daemon for the same result. The author's judgement is that [one less service to maintain](/posts/ec1b1897/) is worth more than the extra flexibility, and that is a defensible default for a home network.

```yaml
# AdGuard Home: encrypted upstream, one container, no helper
services:
  adguard:
    image: adguard/adguardhome:latest
    restart: unless-stopped
    ports: ["53:53/tcp", "53:53/udp", "3000:3000/tcp"]
    volumes:
      - ./work:/opt/adguardhome/work
      - ./conf:/opt/adguardhome/conf
# in the UI: Settings -> DNS settings -> Upstream
#   https://dns.quad9.net/dns-query
#   tls://one.one.one.one
```

```yaml
# Pi-hole: same result, two containers, one extra config file
services:
  pihole:
    image: pihole/pihole:latest
    restart: unless-stopped
    ports: ["53:53/tcp", "53:53/udp", "8053:80/tcp"]
    environment:
      FTLCONF_dns_upstreams: "127.0.0.1#5053"   # point at dnscrypt-proxy
    volumes:
      - ./etc-pihole:/etc/pihole
  dnscrypt:
    image: klutchell/dnscrypt-proxy:latest
    restart: unless-stopped
    volumes:
      - ./dnscrypt:/config
```

Note what the encryption does and does not cover. It is the hop between your filter and its upstream resolver. It is not encryption between the devices on your network and the filter, and it does nothing about the fact that your filter still sees every query in plaintext on port 53. If your threat model is the ISP, this hop is the one that matters. If your threat model is the local network, neither product helps and you want [DNS over HTTPS on the client](/posts/8f8b8e94/).

## The failover test that decides more than the comparison

The part of that write-up with the highest value per word is the pause test, because it measures what happens when the filter is not there rather than what it does when it is.

The method is five attempts at a blocked name under three configurations. With a synthetic unfiltered backup as the router's secondary DNS, the blocked name resolved on all five attempts for either primary filter. With the other local filter as the backup, the blocked name stayed blocked on all five while the allowed name still resolved. With no backup at all, the client got no answers.

```bash
# five attempts, three configurations, record what comes back
for i in 1 2 3 4 5; do
  dig +short +time=1 +tries=1 @192.168.1.10 doubleclick.net A
  dig +short +time=1 +tries=1 @192.168.1.10 example.com A
done
```

Read the first line of the result rather than the middle. A single `0.0.0.0` or `NXDOMAIN` on every attempt means your filter is answering and blocking. A real address from your ISP on any attempt means the client fell through to the secondary, and the filter you spent the weekend configuring was bypassed. That is the most common misconfiguration in home DNS filtering, and it is invisible until you test for it.

The fix is either a second filtered resolver on a different machine with the same rules, or a secondary entry that points at the primary again so a dead primary produces a failure instead of a leak. A failure is louder and easier to diagnose than a silent bypass.

The five-attempt method is worth keeping as a script rather than a one-off, because the failure it catches comes back. Every time a device rejoins the network, every time a DHCP lease renews with a different option set, and every time someone [reboots the router after a firmware update](/posts/da1a166f/), the secondary can change. Run the five attempts after any of those events and you will catch the leak while it is still a curiosity.

## Choosing by the shape of your exception list

If you have one network and one policy, take AdGuard Home. Encrypted upstreams without a helper daemon is one less thing to update, and the query log tells you why an answer happened.

If you think about filtering in terms of device sets, take Pi-hole. Group management assigning lists to groups of devices is the feature that survives contact with a household: strict on the televisions, permissive on the work laptop, no policy rewrite required.

There is a third consideration that neither product advertises and both share: the query log is a record of every domain every device on your network has asked for. That file is more sensitive than most of the data you are trying to protect, it grows without bound, and it is the single most useful thing an attacker could take from your network. Both tools let you cap retention and both default to keeping more than you probably want.

```bash
# find the retention setting before you find the disk full
grep -ri "querylog\|query_log\|max_days\|retention" ./conf/AdGuardHome.yaml ./etc-pihole/pihole.toml 2>/dev/null
du -sh ./work/data/querylog.json ./etc-pihole/logs 2>/dev/null
```

Set the retention to something you would be comfortable publishing, back up the configuration but not the log, and put the log on a separate volume so a runaway query log cannot take DNS down with it. That failure is common enough to have its own pattern: the filter fills its disk, the database write fails, and the whole network loses name resolution because a logging table ran out of room.

If neither description fits because you have never written down what you are blocking and why, the choice is premature. Export the current blocklist, count how many entries you have manually overridden in the last year, and write those overrides into a file you keep. That file is the actual policy, and it is the thing you will need to reapply no matter which filter you end up running.

## FAQ

**Does AdGuard Home support DNS over HTTPS and DNS over TLS natively?**

Yes. AdGuard Home accepts a DNS over HTTPS or DNS over TLS upstream directly in its DNS settings, with no helper daemon required. Pi-hole needs dnscrypt-proxy alongside it to get the same encrypted upstream result. That leaves AdGuard Home with one service to maintain instead of two.

**What does encrypted upstream actually protect against?**

It encrypts only the hop between your filter and its upstream resolver. It does not encrypt traffic between devices on your network and the filter, and the filter still sees every query in plaintext on port 53. If your threat model is the ISP, this hop is the one that matters; if it is the local network, neither product helps.

**Why does my blocklist stop working when the router's secondary DNS is set?**

If the secondary DNS points at a synthetic unfiltered resolver, clients fall through to it and blocked names resolve anyway. In the five-attempt test, a blocked name resolved on all five attempts whenever an unfiltered backup was configured. A real ISP address on any attempt means the filter was bypassed.

**How do I test whether my DNS filter is actually blocking?**

Run five lookups of a blocked name and an allowed name against the filter and read the first line of each result. A single `0.0.0.0` or `NXDOMAIN` on every attempt means the filter is answering and blocking. A real address on any attempt means the client fell through to the secondary.

**Which tool should I pick if I filter different devices differently?**

Take Pi-hole. Its group management assigns blocklists to groups of devices, so you can be strict on the televisions and permissive on the work laptop without rewriting policy. AdGuard Home offers per-client settings and different upstreams per client, but group management is the feature that survives contact with a household.

## Sources

- [GitHub - AdguardTeam/AdGuardHome: Network-wide ads & trackers blocking DNS serve](https://github.com/AdguardTeam/AdGuardHome)
- [AdGuard Home | Network-wide software for any OS: Windows, macOS, Linux](https://adguard.com/en/adguard-home/overview.html)
