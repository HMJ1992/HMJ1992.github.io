---
title: Finding the MTU Mismatch That Only Breaks Your VPN Tunnel
date: 2026-12-14 08:41:46
updated: 2026-12-14 08:41:46
tags:
  - wireguard
categories:
  - Servers & Network
  - Networking
keywords: networking, dns, vpn, mtu mismatch vpn tunnel packet loss
description: If your VPN tunnel carries small packets fine but stalls on large ones
cover: /img/covers/dea153d1.webp
abbrlink: "dea153d1"
---



If your VPN tunnel carries small packets fine but stalls on large ones, you almost certainly have a [path MTU black hole](/posts/f0718bb9/) hiding behind a TCP MSS clamp on the outer tunnel, and you fix it by [measuring the real payload ceiling](/posts/f81fd1b7/) and then setting a per-interface MTU plus an MSS clamp on the inner link.

TCP MSS clamping is a negotiation trick, not a fix. It rewrites the MSS field in SYN packets so the two TCP endpoints agree on a smaller segment size than the path could carry. That works for TCP. It does nothing for the outer encapsulation overhead, nothing for UDP, nothing for ICMP, and nothing for the case where the clamp is applied at the wrong layer. What survives is a path where TCP happens to be sized correctly and everything else walks into a black hole. The signature shows up on a WireGuard link where SSH sessions are perfect and `git clone` over HTTPS hangs at random, with the clamp on the wrong interface.

## The failure signature: small packets pass, large ones vanish

A path MTU black hole has a specific fingerprint. ICMP echo with small payloads succeeds. ICMP with a payload near the path MTU disappears entirely, with no error, no ICMP "fragmentation needed", nothing. TCP handshakes complete because SYNs are tiny. Then the first full-sized data segment after the handshake gets dropped, and depending on the stack you get a stall until retransmission gives up, or a connection that trickles at a few kilobytes per second.

The reason there is no error is the whole problem. A correct network would send back ICMP type 3 code 4 (IPv4) or ICMPv6 type 2 (packet too big), and the sender would lower its PMTU and retry. A black hole is a device that drops the oversized packet and stays silent, or a firewall that filters the ICMP error because it looks like noise. Once the ICMP feedback is gone, PMTUD is dead, and the sender keeps trying the same too-big packet forever.

WireGuard is a good example of why this bites. The outer packet is UDP with a WireGuard header wrapped around your inner IP packet, so the outer datagram is larger than the inner one by a fixed overhead. If the underlay path can't carry that outer datagram, the packet dies on the wire and the inner TCP endpoint never learns why. MSS clamping on the outer interface reduces the TCP segment size inside the tunnel for traffic that traverses it, but it is a blunt instrument applied at one layer while the failure lives at another.

## Why MSS clamping on the outer tunnel isn't enough

MSS clamping works by editing the MSS option in TCP SYN and SYN-ACK packets as they cross a router. The usual iptables recipe uses the `TCPMSS` target with `--clamp-mss-to-pmtu` or an explicit `--set-mss`. That is a TCP-only mechanism. It cannot help:

- UDP traffic, including QUIC, which now carries a large fraction of web traffic and does its own PMTU discovery via DPLPMTUD (RFC 8899). If the path black-holes, QUIC falls back to smaller datagrams only if it gets the signal, and if the signal is filtered it can stall.
- ICMP, which is exactly the traffic you need to diagnose the problem.
- Non-TCP protocols inside the tunnel, including anything you encapsulate.
- TCP flows where the clamp didn't apply, for example because the SYN was generated before the rule existed, or the rule matched the wrong chain, or the traffic was forwarded through a path the rule doesn't cover.

There is a second, subtler failure. If the clamp is applied on the outer interface with a value computed for the underlay path, it sizes the *inner* TCP segment for the *outer* path. That is only correct if the clamp accounts for the full encapsulation overhead of every layer between the tunnel endpoint and the far endpoint. Get the overhead wrong by even a few bytes, or forget a second encapsulation (VLAN tag, PPPoE, another tunnel), and the clamp produces segments that still don't fit.

The reliable fix is to constrain the inner interface's MTU so that the kernel never hands the tunnel a packet too big to encapsulate, and then clamp MSS on the inner link so TCP endpoints inside the tunnel never try to send a segment larger than that inner MTU allows.

## Measuring the real payload ceiling with ping -M do

You need the actual number, not a guess. The Linux `ping` from iputils has `-M` for PMTU discovery mode, and `-M do` sets the DF (don't fragment) bit so the packet either fits or fails. Combined with `-s` for payload size and `-c` for count, you can binary-search the ceiling.

Start with something you know works and something you know fails:

```bash
# Small payload, should succeed
ping -M do -s 1200 -c 2 10.8.0.1

# Large payload, likely to fail if there is a black hole
ping -M do -s 1472 -c 2 10.8.0.1
```

The `-s` value is the ICMP payload in bytes. For IPv4, add 28 bytes (20 IP header + 8 ICMP header) to get the IP packet size. `-s 1472` gives a 1500-byte IP packet, the classic Ethernet MTU. If that succeeds end to end, the path carries a full 1500-byte packet and the problem is elsewhere.

If it fails, bisect. A quick loop that finds the largest working size:

```bash
#!/bin/sh
# Binary search the largest ICMP payload that passes with DF set
lo=0
hi=1472
target="$1"
while [ $((hi - lo)) -gt 1 ]; do
    mid=$(( (lo + hi) / 2 ))
    if ping -M do -s "$mid" -c 1 -W 1 "$target" >/dev/null 2>&1; then
        lo=$mid
    else
        hi=$mid
    fi
done
echo "largest working payload: $lo bytes"
echo "implied IP MTU: $((lo + 28)) bytes"
```

Run it against the far end of the tunnel, not the tunnel's own interface address. Pinging the local tunnel address tests the local stack and proves nothing about the path. Run it from inside the tunnel to a host on the far side, and separately from the tunnel endpoint to the peer's underlay address to see where the ceiling drops.

Two caveats on the measurement. First, some networks treat ICMP specially, so a passing ping is not proof that TCP of the same size passes. Treat the ping result as an upper bound and confirm with a real TCP transfer. Second, the `-s` interpretation differs for IPv6: the ICMPv6 header is 8 bytes and the IPv6 header is 40, so a 1500-byte IPv6 packet needs `-s 1452`. Always state which family you measured.

## Turning the measurement into configuration

Suppose the binary search says the largest working IPv4 payload through the tunnel is 1372 bytes. That implies an IP MTU of 1400 bytes end to end. Set the inner tunnel interface's MTU to 1400, and clamp MSS on the inner link to 1360 (1400 minus 40 bytes of TCP/IP headers). Setting MTU on the tunnel interface alone handles the local kernel's view; the MSS clamp handles TCP endpoints that would otherwise advertise a larger MSS because their own interface MTU is still 1500.

On Linux, with a WireGuard interface `wg0`:

```bash
# Set the inner MTU on the tunnel interface
ip link set dev wg0 mtu 1400

# Clamp MSS for TCP traversing the tunnel
iptables -t mangle -A FORWARD -o wg0 -p tcp --tcp-flags SYN,RST SYN \
    -j TCPMSS --set-mss 1360
iptables -t mangle -A FORWARD -i wg0 -p tcp --tcp-flags SYN,RST SYN \
    -j TCPMSS --set-mss 1360
```

For IPv6, add the equivalent rules with `ip6tables`. Note the direction: you want both the outbound and inbound SYN paths clamped, otherwise one side's SYN-ACK will advertise the wrong MSS back. Also confirm the rules land in a chain that actually sees the traffic. On a host that routes, `FORWARD` is right; on a host that only originates traffic to the tunnel, the chain may need to be `OUTPUT` instead.

For persistent configuration on a WireGuard interface, put `MTU = 1400` in the interface section of the `wg0.conf` that `wg-quick` consumes, so the MTU is applied at bring-up rather than after the fact. The MSS clamp still needs a firewall rule or an `iptables-restore` snippet in `PostUp`.

If the tunnel is not WireGuard, the same numbers apply but the syntax differs. OpenVPN has `tun-mtu` and `mssfix`; IPsec has `mtu` on the `ip xfrm` policy and needs an MSS clamp too. The principle is identical: shrink the inner interface, clamp the inner MSS.

| Scenario | Outer overhead | Suggested inner MTU (1500 underlay) | MSS clamp |
|---|---|---|---|
| WireGuard over IPv4 | 60 bytes (20 IP + 8 UDP + 32 WG) | 1420 | 1380 |
| WireGuard over IPv6 | 80 bytes (40 IP + 8 UDP + 32 WG) | 1420 | 1380 |
| WireGuard inside PPPoE | 68 bytes (PPPoE 8 + WG 60) | 1400 | 1360 |
| WireGuard inside another IPsec tunnel | 60 + IPsec overhead | Measure, don't guess | Measured minus 40 |
| OpenVPN UDP, default | Varies with cipher and options | Measure with `ping -M do` | `mssfix` to match |

The table gives starting points, not answers. The PPPoE row is the one that catches people: an 8-byte PPPoE header plus the WireGuard overhead takes you to a 1492-byte underlay, and the arithmetic changes. Measure. The binary search takes thirty seconds.

## Diagnosing the pitfalls

The failure modes cluster into a few patterns, and each has a tell.

**The clamp is on the wrong interface.** Traffic passes the clamp rule and the MSS is unchanged. Check with `tcpdump -i <iface> -vv 'tcp[tcpflags] & tcp-syn != 0'` and read the MSS value in the SYN. If it shows 1460 when you set 1360, the rule isn't matching. Confirm the chain, the interface, and the direction.

**The underlay MTU is smaller than you think.** A VLAN tag costs 4 bytes, PPPoE costs 8, another tunnel costs its own overhead. Run the binary search from the tunnel endpoint to the peer's underlay address. If the ceiling there is 1492, you're on PPPoE and the whole calculation shifts.

**ICMP is filtered and PMTUD can't work.** This is the black hole's cause, not a symptom. Check whether ICMP type 3 code 4 reaches the sender. On a firewall that drops all ICMP, you have disabled PMTUD for every protocol that relies on it. Allow at least the fragmentation-needed and packet-too-big messages, rate-limited.

**Path MTU changes mid-session.** A route change through a different provider with a smaller MTU, or a new tunnel hop, invalidates your measurement. The clamp and interface MTU are static; the path is not. Re-measure after any underlay change, and prefer conservative values if the path is variable.

**The tunnel MTU is set but the MSS isn't clamped.** The local kernel won't emit oversized packets, but a remote TCP endpoint that doesn't know the tunnel exists will advertise a 1460 MSS and send 1500-byte segments that the tunnel has to fragment or drop. The interface MTU alone fixes local origination; the clamp fixes remote origination.

**UDP or QUIC stalls and you assumed it was TCP.** MSS clamping is invisible to UDP. If your symptom is a QUIC-based service hanging while SSH works, the clamp is irrelevant and you need the interface MTU right plus working ICMP so DPLPMTUD can do its job.

## FAQ

**Why does SSH work but HTTPS hang on the same tunnel?**

SSH uses small packets for interactive traffic and can negotiate a small window, so it often stays under the path MTU. HTTPS transfers quickly grow to full-sized segments and hit the black hole. The protocol difference is a red herring; the packet size is the variable.

**Can I just set the tunnel MTU to 1280 and be done?**

1280 is the IPv6 minimum and will almost always pass, but it costs you throughput and it doesn't stop a remote TCP endpoint from advertising a larger MSS. You still need the clamp. Set the largest measured value that works, not the smallest that can't fail.

**Does `ping -M do` prove TCP of the same size will pass?**

No. It proves the path carries an ICMP packet of that size with DF set. Some networks handle ICMP and TCP differently. Treat the ping result as an upper bound and verify with a real TCP transfer, for example `curl` to a large file and watch for stalls.

**Why is the ICMP error message missing?**

Either a firewall drops ICMP wholesale, or a middlebox drops the oversized packet silently instead of returning the error. Both are common. The fix is to allow ICMP fragmentation-needed and packet-too-big through, and if you can't, to constrain MTU and clamp MSS so the error is never needed.

**Does WireGuard have a built-in MTU setting?**

`wg-quick` accepts `MTU =` in the interface section and applies it at bring-up. The bare `wg` tool does not manage interface MTU; that's `ip link set dev wg0 mtu`. Use `wg-quick`'s option for persistence, or a `PostUp` line if you're managing the interface manually.

**How do I know the clamp value is right?**

Add 40 to your intended MSS (TCP and IP headers) and confirm it is less than or equal to the inner interface MTU. Then verify on the wire that SYNs carry that MSS in both directions. If both hold, TCP endpoints cannot originate a segment larger than the tunnel can carry, which is the entire point.

## Sources

- [wireguard.com — quickstart](https://www.wireguard.com/quickstart/)
- [man7.org — ping.8](https://man7.org/linux/man-pages/man8/ping.8.html)
- [rfc-editor.org — rfc8899](https://www.rfc-editor.org/rfc/rfc8899)
