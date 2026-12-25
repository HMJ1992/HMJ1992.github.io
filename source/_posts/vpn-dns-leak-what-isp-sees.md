---
title: What Your VPN Actually Hides From Your ISP About DNS
date: 2026-12-25 05:40:54
updated: 2026-12-25 05:40:54
tags:
  - privacy
  - security
  - software
categories:
  - Software
  - Privacy
keywords: privacy, security, software, vpn dns leak what isp sees
description: "A VPN hides DNS from your ISP only when the query is actually carried inside the tunnel to the VPN provider's resolver."
cover: /img/covers/94c9e92e.webp
abbrlink: "94c9e92e"
---

A VPN hides DNS from your ISP only when the query is actually carried inside the tunnel to the VPN provider's resolver. Everything else — a plaintext query to port 53 on a LAN resolver, a [DoH request to a third-party endpoint](/posts/f15face8/), or a split-tunnel route that excludes the resolver's address — leaves the tunnel and is visible to the network operator on the path.

The confusion is structural. A VPN encrypts packets between the client and the VPN gateway, and it rewrites the default route so those packets go through the tunnel. DNS is just another application protocol riding on top of IP. If the resolver address is inside the tunnel's allowed IPs, the query is encrypted and the ISP sees only ciphertext to the VPN endpoint. If it is not, the query goes out the physical interface in whatever form the client sends it — UDP/53 in cleartext, or TLS to a DoH endpoint that the ISP can still see by SNI and destination IP, even though the query name inside is encrypted. The VPN is doing its job in both cases; the question is whether DNS was ever pointed at the tunnel.

This post walks through how to determine which of those situations is true on a given host, using `dig`, `tcpdump`, and a split-tunnel WireGuard configuration as the test rig.

## What a tunnel actually covers

WireGuard's model is route-based. The interface is created and addressed, peers are configured with `allowed-ips`, and then the routing table decides what enters the tunnel. The quickstart documents the primitives directly:

```bash
ip link add dev wg0 type wireguard
ip address add dev wg0 192.168.2.1/24
wg set wg0 listen-port 51820 private-key /path/to/private-key \
  peer ABCDEF... allowed-ips 192.168.88.0/24 endpoint 209.202.254.14:8172
ip link set up dev wg0
```

`allowed-ips` is doing double duty: it is the cryptokey routing table (which peer may send which source addresses) and, via `wg-quick`, the set of prefixes inserted into the system routing table. A full-tunnel configuration uses `allowed-ips 0.0.0.0/0, ::/0`. A split tunnel uses something narrower. In the split-tunnel case, any destination not covered by `allowed-ips` follows the ordinary route and exits the physical interface unencrypted.

DNS follows exactly the same rule. There is no special case for port 53. If the resolver's IP is covered by `allowed-ips`, the query is encrypted. If it is not, the query is not. A VPN client that sets `allowed-ips 0.0.0.0/0` but leaves the system resolver pointed at the router's LAN address (say `192.168.1.1`) will send DNS to the router over the physical link, because the LAN prefix is typically reached via a more specific connected route that wins over the default route inside the tunnel. That is the single most common leak, and it has nothing to do with malice or misconfiguration of the VPN itself.

## Reading the resolver configuration

Start by establishing what the host is actually configured to use. On systemd-resolved systems:

```bash
resolvectl status
resolvectl query example.com
```

`resolvectl status` prints the per-link DNS servers, the current default route for DNS, and whether DNS-over-TLS is in use. On a host with a VPN up, there will typically be a link for the physical interface and a link for the tunnel; the split between them is what determines whether queries are tunnelled.

For a quick check of which server answers a given name, `dig` with `+short` and the server explicitly named is unambiguous:

```bash
dig +short example.com @9.9.9.9
dig +short example.com @192.168.1.1
```

Both commands will succeed if both resolvers are reachable. Reachability is not the question. The question is which one the stub resolver picks by default, and whether that server's address is inside the tunnel.

## Watching the wire

`tcpdump` settles the argument. Capture on the physical interface and on the tunnel interface simultaneously, filter for port 53 and port 443, and generate some queries. The physical-interface capture is what the ISP sees.

```bash
# terminal 1: what leaves via the physical NIC
sudo tcpdump -ni eth0 -vv 'udp port 53 or (tcp port 443 and (tcp[tcpflags] & tcp-syn != 0))'

# terminal 2: what enters the tunnel
sudo tcpdump -ni wg0 -vv 'udp port 53 or tcp port 443'

# terminal 3: generate traffic
dig +short example.com
dig +short @1.1.1.1 example.com
```

Interpretation:

- A UDP/53 packet to a LAN resolver appearing on `eth0` is a plaintext leak. The query name is in the packet, in the clear, and the ISP or anyone on the path can read it.
- A TCP/443 SYN to a DoH endpoint appearing on `eth0` is not a DNS leak in the sense of exposing the query name, but it does expose the fact that the host is talking to that resolver, plus the SNI in the TLS ClientHello unless Encrypted Client Hello is in use. The query itself is inside TLS.
- A UDP/53 or TCP/443 packet appearing on `wg0` is tunnelled. The ISP sees ciphertext to the VPN endpoint only.

Run the same capture with the VPN down as a control. The difference between the two captures is the actual protection the tunnel is providing, which is usually less than the marketing implies.

## DoH changes the shape of the leak, not always its existence

RFC 8484 defines DNS over HTTPS: each query-response pair is mapped to an HTTP exchange, with the query carried as `application/dns-message` and the response returned with the same media type. The RFC is explicit that this is "more than a tunnel over HTTP" — it uses normal HTTP content negotiation and HTTP/2, and it is designed to look like ordinary HTTPS traffic.

That has a real privacy consequence and a real limit. The consequence: an observer on the path cannot read the query name from the packet, because it is inside TLS. The limit: the observer can still see the destination IP and, absent ECH, the SNI. A DoH query to a well-known [public resolver](/posts/fee79975/) is therefore not invisible to the ISP — it is opaque in content but not in metadata. The ISP learns "this host talks to resolver X", not "this host looked up example.com".

The bigger practical issue is that DoH bypasses the tunnel entirely when it is configured at the application layer. A browser configured to use its own DoH endpoint will open a TCP/443 connection to that endpoint. If the endpoint's IP is not in `allowed-ips`, that connection exits via the physical interface regardless of what the OS resolver is set to. The VPN is up, the browser is "using secure DNS", and the query still leaves the tunnel. This is the most common form of DNS theatre: the user believes the VPN is protecting DNS, and the browser has quietly routed around it.

## Comparison: what each configuration exposes

| Configuration | Query content visible to ISP | Resolver identity visible to ISP | Path |
|---|---|---|---|
| No VPN, system resolver on LAN | Yes — full QNAME in UDP/53 | Yes — LAN resolver IP | Physical |
| Full tunnel, resolver inside `allowed-ips` | No | Only VPN endpoint IP | Tunnel |
| Full tunnel, resolver on LAN, LAN route more specific | Yes — full QNAME in UDP/53 | Yes — LAN resolver IP | Physical |
| Split tunnel, resolver outside `allowed-ips` | Depends on resolver — plaintext if UDP/53 | Yes | Physical |
| DoH to third party, endpoint outside `allowed-ips` | No — inside TLS | Yes — endpoint IP and SNI | Physical |
| DoH to third party, endpoint inside `allowed-ips` | No | Only VPN endpoint IP | Tunnel |
| DoT (port 853) to resolver outside tunnel | No — inside TLS | Yes — resolver IP and SNI | Physical |

The pattern is consistent: encryption protects content, routing protects metadata. A VPN provides both only when the resolver address is inside the tunnel's allowed IPs. DoH or DoT without tunnelling provides content protection only.

## Pitfalls and how to diagnose them

**Resolver on the LAN, tunnel up.** The most common leak. The system resolver points at the router, the router's prefix is a connected route, and connected routes beat the tunnel's default route. Diagnose with `resolvectl status` to see which link owns the DNS default route, then confirm with `tcpdump -ni eth0 udp port 53`. Fix by pointing the resolver at an address inside `allowed-ips`, or by adding the resolver's prefix to `allowed-ips` so the query is routed into the tunnel.

**Browser-level DoH.** The browser ignores the OS resolver and talks to its own endpoint. Diagnose by capturing TCP/443 on the physical interface while loading a page in a fresh profile; a persistent connection to a known DoH endpoint IP is the tell. Fix by disabling browser DoH when the VPN is expected to handle DNS, or by ensuring the endpoint's IP is in `allowed-ips`.

**Split tunnel with an incomplete `allowed-ips`.** The tunnel is up and most traffic is encrypted, but the resolver prefix was omitted. Diagnose by comparing `wg show` output against `ip route get <resolver-ip>`; if the route lookup returns the physical interface, the query is not tunnelled.

**IPv6.** A tunnel configured with only `0.0.0.0/0` in `allowed-ips` leaves IPv6 traffic on the physical interface. If the resolver has an IPv6 address, queries may prefer it. Diagnose with `ip -6 route get <resolver-ip>` and capture on the physical interface with `tcpdump -ni eth0 'ip6 and udp port 53'`. Fix by adding `::/0` to `allowed-ips` or by disabling IPv6 on the physical link while the tunnel is up.

**Application-pinned resolvers.** Some applications ship with hardcoded resolvers and ignore system configuration entirely. Diagnose by capturing all UDP/53 and TCP/443 traffic on the physical interface during application startup and identifying destinations that are not the configured resolver or the VPN endpoint.

**Stale resolver cache.** After changing configuration, the stub resolver may keep answering from cache and the capture shows nothing. Flush with `resolvectl flush-caches` before re-testing, and generate a query for a name that has not been looked up recently.

## FAQ

**Does a VPN always hide DNS queries from the ISP?**

No. It hides them only when the query is routed into the tunnel, which requires the resolver's address to be covered by the tunnel's allowed IPs and to win the route lookup. A resolver on the LAN, a split tunnel that excludes the resolver prefix, or an application using its own DoH endpoint will all send queries outside the tunnel.

**Is DNS over HTTPS enough on its own?**

It protects the query content from observers on the path, because the query travels inside TLS. It does not hide the destination IP or, absent Encrypted Client Hello, the SNI. An ISP can still see which resolver the host is talking to, just not what was asked. RFC 8484 is explicit that DoH is an HTTP exchange, so it inherits HTTP's metadata exposure.

**Why does my VPN show as connected while `tcpdump` shows plaintext DNS on the physical interface?**

Because the route to the resolver is more specific than the tunnel's default route, or because the resolver's prefix is not in `allowed-ips`. Connected routes for the LAN typically win over a `0.0.0.0/0` route inside the tunnel. Check `ip route get <resolver-ip>` and `resolvectl status` to see which interface owns the DNS path.

**What does `allowed-ips` actually control in WireGuard?**

It is the cryptokey routing table: it defines which source addresses a peer is permitted to send, and which destination prefixes are routed to that peer. With `wg-quick`, those prefixes are also inserted into the system routing table. A destination not covered by `allowed-ips` is not sent through the tunnel.

**Can I verify DNS tunnelling without root?**

`dig` and `resolvectl query` work without root and confirm which server answers, but they do not show the path. Packet capture requires `CAP_NET_RAW` or root. A non-root alternative is to query a resolver that echoes the client IP, such as a resolver with an ECS-aware or debugging endpoint, and compare the reported source address with and without the tunnel.

**Does DNS over TLS on port 853 change the analysis?**

It changes the content exposure — the query is inside TLS — but not the routing analysis. A DoT query to a resolver outside `allowed-ips` still exits the physical interface, and the ISP still sees the resolver IP and SNI. The same rule applies: encryption protects content, routing protects metadata, and only tunnelling provides both.

## Sources

- [RFC 8484: DNS Queries over HTTPS (DoH)](https://www.rfc-editor.org/rfc/rfc8484)
- [Pi-hole: Upstream DNS Providers](https://docs.pi-hole.net/guides/dns/upstream-dns-providers/)
- [WireGuard Quick Start](https://www.wireguard.com/quickstart/)