---
title: "When 1.1.1.1 Leaves Your Country: Standing Up Unbound With DNSSEC"
date: 2026-12-11 10:29:04
updated: 2026-12-11 10:29:04
tags:
  - privacy
categories:
  - Self-Hosted
keywords: "dns, unbound, privacy, when 1 1 1 1 leaves your country standing up unbound with dnssec"
description: "Cloudflare is pulling 1.1.1.1 from Belgium under threat of a daily 100,000 euro fine, which makes a local recursive resolver the dependency you actually control"
cover: /img/covers/fee79975.webp
abbrlink: "fee79975"
---
*

If a public resolver can be withdrawn one country at a time, the only DNS dependency you control is one you run, and Unbound on a small box is [a two-hour job](/posts/04dc10d5/) with [a configuration file you can read](/posts/33b2f541/).

Tom's Hardware reported on December 11 that Cloudflare is set to remove the 1.1.1.1 DNS resolver from Belgium following complaints from soccer streaming firms, with the threat of a daily 100,000 euro fine behind the decision. The article's practical detail is the one that matters to anyone running equipment: devices configured to use that address stopped resolving.

A DNS server is not a website you can route around. It is the first hop for every connection your network makes, and it is usually configured once, in a DHCP option, a router field or [a firmware default](/posts/69140792/) that nobody has looked at since installation. When the resolver at that address goes away, the network does not degrade gracefully. It fails at the moment a user types a hostname.

## The three choices, and what each costs

| Option | Who sees your queries | Jurisdiction | Filtering | Failure mode |
|---|---|---|---|---|
| ISP resolver | Your ISP, in full | Local | Whatever the ISP applies | ISP outage or policy change |
| Public resolver (1.1.1.1, 8.8.8.8) | The operator, in full | Operator's home country | Whatever the operator applies | Withdrawal, as in Belgium |
| Local Unbound, recursive | Nobody upstream sees the full list | Yours | Yours | Your box goes down |

The privacy argument for a local resolver is often overstated. With qname minimisation and DNSSEC you stop sending full query names to a single third party, but [your ISP still sees the destination IP](/posts/94c9e92e/) of every connection you make. A local resolver does not make you anonymous. It makes you independent of a resolver vendor's legal exposure, which is a different and more durable benefit.

## A configuration you can audit

Unbound is in every major distribution's repository. The configuration below is the whole file for a resolver that serves one LAN, validates DNSSEC and refuses queries from anywhere else.

```conf
server:
    interface: 10.0.0.1
    port: 53
    access-control: 10.0.0.0/8 allow
    access-control: 0.0.0.0/0 refuse
    access-control: ::0/0 refuse

    do-ip6: no
    hide-identity: yes
    hide-version: yes
    qname-minimisation: yes
    prefetch: yes
    num-threads: 2

    msg-cache-size: 64m
    rrset-cache-size: 128m
    key-cache-size: 32m
    neg-cache-size: 8m

    harden-glue: yes
    harden-dnssec-stripped: yes
    harden-below-nxdomain: yes
    use-caps-for-id: yes

    root-hints: "/var/lib/unbound/root.hints"
    auto-trust-anchor-file: "/var/lib/unbound/root.key"
```

The ratio between `rrset-cache-size` and `msg-cache-size` is deliberate. Unbound's defaults are 4 MB each, which is fine for a laptop and too small for a household that browses constantly. The rrset cache holds individual records and should be the larger of the two; the message cache holds assembled answers and can be smaller because it duplicates pointers into the rrset cache.

## Bringing it up

```bash
apt install unbound unbound-anchor dnsutils
curl -fsSL -o /var/lib/unbound/root.hints https://www.internic.net/domain/named.cache
unbound-anchor -a /var/lib/unbound/root.key
unbound-checkconf
systemctl enable --now unbound
```

`unbound-anchor` needs outbound DNS or HTTPS on first run; if the box has no working resolver yet, point it at a public one temporarily with `-r`. Once the root key is written, Unbound can start cold and validate.

Verification is three commands, and each one answers a different question.

```bash
dig @10.0.0.1 example.com +dnssec +short
dig @10.0.0.1 dnssec-failed.org +dnssec
unbound-host -v -D example.com
```

The first should return addresses and an RRSIG. The second must fail, because `dnssec-failed.org` is deliberately broken and a validating resolver has to reject it. If that second query succeeds, your resolver is forwarding to something that strips DNSSEC and you have validation in name only. That single test has caught more misconfigured homelab resolvers than any log review, and it takes one second to run.

## What DNSSEC does not do

DNSSEC signs answers. It does not encrypt questions, and it does not stop a network from blocking an IP address. A resolver that validates correctly will still fail to reach a host that [the local network drops](/posts/dea153d1/), and it will still show your ISP which authoritative servers you asked.

| Mechanism | Hides the query from your ISP | Detects tampering | Blocks a domain |
|---|---|---|---|
| DNSSEC validation | no | yes | no |
| qname minimisation | partly, from authoritative servers | no | no |
| DNS over TLS to an upstream | yes, from the network | yes | no |
| Local blocklist in Unbound | no | no | yes |

That table is the honest version of the privacy pitch. If your threat model includes the local network, you need an [encrypted transport](/posts/f443d01e/) to an upstream you trust, which reintroduces the [jurisdiction problem](/posts/f99bb8df/) you were trying to escape. If your threat model is a vendor withdrawing a service, a local recursive resolver is the direct fix.

## The forwarder on your router is not a resolver

Most routers offer a DNS setting that looks like a local resolver and is actually a forwarder: it takes your query and passes it to whatever upstream the firmware chose, often the ISP. [The cache is small](/posts/f6e736ea/), [the logs are absent](/posts/25581af3/), and the upstream can change with a firmware update.

That design is fine for a household that wants nothing to do with DNS, and it is the wrong answer when the point is to stop depending on a vendor. A forwarder inherits every jurisdiction problem of its upstream and adds one more party that can see the full query list.

If you want encrypted transport without [running a full resolver](/posts/e817effe/), the middle path is Unbound forwarding to [a DNS-over-TLS upstream](/posts/f60389bc/) you have chosen, with `forward-zone` and `tls-cert-bundle`. You keep the local cache, you get a single place to change upstreams, and you still depend on that upstream. Write down which one, and put the date next to it.

## Running two so you can lose one

One resolver is a single point of failure for the whole network, and the failure is total. Run a second instance on a different host, advertise both through DHCP option 6, and make sure the clients actually use both rather than caching the first one forever. Many operating systems will stick to the first working server until it stops answering, which is fine, and some will stick to a server that answers slowly, which is not.

```bash
# does the client actually have both servers?
resolvectl status | grep -A3 "DNS Servers"
# cache effectiveness after a week
unbound-control stats_noreset | grep -E "cachehits|cachemiss|num.query"
```

The hit ratio is the number to watch. A residential resolver typically lands between 60% and 85% after a week, depending on how much of the household uses the same domains. A ratio near zero means something upstream is bypassing the cache or the clients are using a different resolver than you think, and both are worth a ten-minute check.

Point one VLAN at the new resolver for a week before you move the whole house. If the only complaints are about a streaming service that geo-blocks, that is the resolver working as intended rather than failing, and it is worth knowing before the change affects everyone who shares your network, including the people who will not read the changelog.

## FAQ

**Why did Cloudflare remove 1.1.1.1 from Belgium?**

Tom's Hardware reported on December 11 that Cloudflare is set to remove the 1.1.1.1 resolver from Belgium following complaints from soccer streaming firms, with the threat of a daily 100,000 euro fine behind the decision. Devices configured to use that address stopped resolving.

**What is the difference between a forwarder and a recursive resolver?**

A recursive resolver answers queries itself by walking the DNS hierarchy and validates DNSSEC locally. A forwarder takes your query and passes it to whatever upstream the firmware or administrator chose, often the ISP. A forwarder inherits every jurisdiction problem of its upstream and adds one more party that can see the full query list.

**How do I test whether my Unbound resolver actually validates DNSSEC?**

Query `dnssec-failed.org` with `dig @10.0.0.1 dnssec-failed.org +dnssec`. That domain is deliberately broken, so a validating resolver must reject it. If the query succeeds, your resolver is forwarding to something that strips DNSSEC and you have validation in name only. The article calls this the test that has caught more misconfigured homelab resolvers than any log review.

**Why should rrset-cache-size be larger than msg-cache-size in Unbound?**

The rrset cache holds individual records, while the message cache holds assembled answers and duplicates pointers into the rrset cache. That is why the rrset cache should be the larger of the two. Unbound's defaults are 4 MB each, which is fine for a laptop but too small for a household that browses constantly.

**What cache hit ratio should a residential Unbound resolver reach?**

A residential resolver typically lands between 60% and 85% after a week, depending on how much of the household uses the same domains. A ratio near zero means something upstream is bypassing the cache or clients are using a different resolver than you think. Both are worth a ten-minute check.

## Sources

- [Cloudflare set to remove 1.1.1.1 DNS resolver from ...](https://www.tomshardware.com/networking/cloudflare-set-to-remove-1-1-1-1-dns-resolver-from-belgium-following-complaints-from-soccer-streaming-firms-threat-of-daily-100-000-eur-fine-results-in-devices-suddenly-not-working-and-further-internet-balkanization)
- [Cloudflare to stop its 1.1.1.1 DNS service in Belgium on ...](https://www.bleepingcomputer.com/news/security/cloudflare-to-stop-its-1111-dns-service-in-belgium-on-january-2/)
