---
title: "Tailscale vs Plain WireGuard for a Homelab"
date: 2026-12-04 04:41:03
updated: 2026-12-04 04:41:03
tags:
  - wireguard
categories:
  - Self-Hosted
keywords: "tailscale, plain, wireguard, tailscale vs plain wireguard for a homelab"
description: "Plain WireGuard costs zero dollars and about two hours of NAT, DNS and key management; Tailscale costs free-tier limits or $6 per user and removes…"
cover: /img/covers/b1a2cd98.webp
abbrlink: b1a2cd98
---
*

Plain WireGuard costs zero dollars and about two hours of NAT, DNS and key management; Tailscale costs free-tier limits or $6 per user and removes all of it, plus NAT traversal that WireGuard cannot do alone. Choose on whether you want to maintain the plumbing.

## What each gives you

| Feature | WireGuard | Tailscale |
|---|---|---|
| NAT traversal | manual port forward | automatic, DERP relay fallback |
| Key distribution | manual, per device | automatic |
| MagicDNS | manual dnsmasq | built in |
| ACLs | iptables by hand | declarative file |
| Cost | $0 | free tier / $6 per user |
| Traffic path | direct | direct when possible, relay otherwise |

## Where plain WireGuard bites

Every new device is a config block on both ends, a shared key, a NAT rule and an `AllowedIPs` line. Roaming phones change IP and need DDNS. Two devices behind CGNAT need a relay. A lost phone means manually revoking a key from every peer.

Tailscale does all of it from one `tailscale up` per device and a web console.

## Where Tailscale bites

- The coordination server sees your device list and ACLs (self-host with headscale to keep it)
- Relay fallback routes traffic through their DERP servers, decrypted at the relay
- Small teams hit the per-user price quickly

## The DERP caveat

A peer-to-peer path fails behind symmetric CGNAT, so traffic goes via DERP. Latency rises 60–120 ms and throughput caps around 20–50 Mbit/s. For SSH and dashboards that is fine; for a 4K Plex stream it is not.

## Choosing honestly

One person, a handful of trusted devices, and no interest in maintaining plumbing: Tailscale, and never think about it again. A strict no-third-party rule, a fixed set of devices, or a site-to-site between two offices: WireGuard, or headscale for the control plane without the vendor.

## The mixed answer

Plain WireGuard for the [fixed site-to-site links](/posts/8368f554/), Tailscale for the roaming laptops and phones. Both are WireGuard underneath and both can run at once; the split puts the effort where it earns something.

## Operating notes

Choose on who maintains the plumbing. Tailscale removes NAT traversal, key distribution and ACLs; plain WireGuard costs $0 and hours.

```text
one person, few trusted devices → Tailscale
fixed site-to-site, no vendor → WireGuard
```

## DERP caveat

Symmetric CGNAT forces relay: +60–120 ms and 20–50 Mbit/s. Fine for SSH and dashboards, not for a 4K stream.

## Plain WireGuard cost

Every device is a config block on both ends, a shared key, a NAT rule. Roaming phones need DDNS, CGNAT needs a relay, a lost phone means revoking by hand.

## The mixed answer

Plain WireGuard for fixed links, Tailscale for roaming laptops and phones. Both are WireGuard underneath and can run together.

## FAQ

**How much does Tailscale cost compared to plain WireGuard?**

Plain WireGuard costs zero dollars. Tailscale has a free tier with limits, or $6 per user. The tradeoff is that WireGuard costs about two hours of NAT, DNS and key management, while Tailscale removes that work.

**What happens to Tailscale traffic when a direct peer-to-peer connection fails?**

Traffic falls back to Tailscale's DERP relay servers. Latency rises 60–120 ms and throughput caps around 20–50 Mbit/s. That is fine for SSH and dashboards but not for a 4K Plex stream.

**Can I use Tailscale and plain WireGuard together?**

Yes. Both are WireGuard underneath and both can run at once. A common split is plain WireGuard for fixed site-to-site links and Tailscale for roaming laptops and phones.

**What does plain WireGuard require for each new device?**

Every new device needs a config block on both ends, a shared key, a NAT rule and an `AllowedIPs` line. Roaming phones change IP and need DDNS, and a lost phone means manually revoking a key from every peer.

**Can I avoid Tailscale's coordination server seeing my device list?**

Yes, by self-hosting with headscale to keep the control plane without the vendor. Headscale is also an option if you want WireGuard with a control plane but a strict no-third-party rule.

## Sources

- [DERP servers · Tailscale Docs](https://tailscale.com/kb/1232/derp-servers)
- [WireGuard: fast, modern, secure VPN tunnel](https://www.wireguard.com/)
