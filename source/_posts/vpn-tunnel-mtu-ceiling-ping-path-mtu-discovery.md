---
title: Finding the Real MTU Ceiling Inside a VPN Tunnel With ping and Path MTU Discovery
date: 2026-12-15 05:41:01
updated: 2026-12-15 05:41:01
tags:
  - wireguard
categories:
  - Servers & Network
  - Networking
keywords: networking, dns, vpn, vpn tunnel mtu ceiling ping path mtu discovery
description: A VPN tunnel that stalls on large transfers is usually not losing packets at random
cover: /img/covers/f81fd1b7.webp
abbrlink: "f81fd1b7"
---

A VPN tunnel that stalls on large transfers is usually not losing packets at random; it is carrying packets larger than one link inside the tunnel can forward, and the ICMP message that would explain this never reaches the sender.

Path MTU discovery (PMTUD) is supposed to prevent that. An endpoint sets the Don't Fragment (DF) bit, a router that cannot forward the datagram without fragmenting it returns an ICMP "fragmentation needed" message, and the sender lowers its datagram size. When that ICMP message is dropped by a firewall in the middle, [PMTUD blackholes](/posts/f0718bb9/): the sender keeps assuming the large size, the packet keeps being discarded, small packets go through fine, and the symptom looks exactly like bad-loss congestion. The fix is mechanical. Sweep payload sizes with DF set to find the real ceiling, then pin it permanently on the interface so every flow — not just the one that recovered — uses a size that fits.

## Why tunnels expose MTU mismatches

RFC 1191 defines the Path MTU as the minimum of the MTUs of each hop in the path. Because it is a minimum, one link that was never intended to carry a large frame sets the ceiling for everything behind it. That one link is common inside a VPN tunnel.

A tunnel endpoint takes an inner packet and wraps it in outer headers. Those outer headers — an outer IP header, a UDP header, and the tunnel encapsulation — are overhead the inner flow has already sized its packets to ignore. For example, a WireGuard interface is created with `ip link add dev wg0 type wireguard`: that is an ordinary interface in the routing table, so the kernel applies an MTU to it, and the tunnel then adds encapsulation around it.

The IPv4 minimum reassembly buffer size is 576 bytes. Setting the tunnel MTU above the real usable value does not make the tunnel faster; it makes the tunnel drop packets that the inner endpoint believes are valid, and it makes the inner endpoint believe its own path MTU is fine. RFC 4821 describes the inverse problem: in the absence of ICMP messages, the correct size cannot be discovered by the usual mechanism at all, which is precisely the blackhole state.

## Establish the baseline with ping -M do

The probe is a ping with the DF bit set and an explicit payload size. On Linux:

```bash
# Sanity check: a tiny payload always gets through if the tunnel is up
ping -M do -s 64 -c 2 10.8.0.1

# Test the tunnel's own reported MTU: 1500-byte IP datagram = 1472 payload
ping -M do -s 1472 -c 2 10.8.0.1
```

`-M do` sets DF, so the packet is never fragmented; `-s` sets the payload size after the headers. With 1472 bytes of payload plus a 20-byte IPv4 header there is no room for anything else, so if the tunnel MTU is 1500 the probe succeeds. If the tunnel MTU is smaller, the probe fails with "message too long" (or local error "packet too big") rather than fragmented delivery. That failure is the useful result: it is the first confirmation that the tunnel's usable size is below the nominal value.

Do not stop at the tunnel. The inner endpoint's path out through the tunnel may cross a physical link with a smaller MTU than the tunnel itself. Probe from inside the tunnel to a destination beyond it, so the full post-encapsulation path is what is being measured.

## Sweep the payload size to find the ceiling

There is no need to test every value. Use a binary search over the payload range between a known-good and a known-bad size:

```bash
lo=64; hi=1472
while [ $((hi-lo)) -gt 1 ]; do
  mid=$(( (lo+hi)/2 ))
  if ping -M do -s $mid -c 1 -W 2 10.8.0.1 >/dev/null 2>&1; then
    lo=$mid
  else
    hi=$mid
  fi
done
echo "largest working payload: $lo (IP datagram $((lo+28)))"
```

This converges in about eleven probes across the usual 1400-byte range. Note the 28: 20 bytes of IPv4 header plus 8 bytes of ICMP header. Repeat with `-6` on an IPv6 path, where the IP header is 40 bytes and the ICMPv6 header is 8, so the datagram size is the payload plus 48.

For the usual short-payload links, the working values are the ones already standardized: RFC 1191 discards old defaults and by RFC 4821 the conventional pair is 1500 for Ethernet and 576 for the IPv4 minimum. Table 7-1 of RFC 1191 contains a compact summary of common MTUs, which is what the two-number check above is effectively reproducing. Setting an MTU of 1500 over a link whose true minus-encapsulation size is 1420 is the [classic mismatch](/posts/dea153d1/). Setting 1420 when 1420 works leaves throughput on the table.

A table makes the relationships explicit. Pick the row that matches what the tunnel probe found:

| Scenario | Inner payload tested | IP datagram | Tunnel MTU to set | Notes |
|---|---|---|---|---|
| Ethernet, no tunnel | 1472 | 1500 | 1500 | Baseline; DF probe at 1472 succeeds |
| Whole 1500-byte inner packet fits, outer path has headroom | 1372 | 1400 | 1420 | Leaves ~20 bytes for outer IP header |
| Outer path is 1500 and encaps overhead is ~80 | 1372 | 1400 | 1420 | Same arithmetic; measure, do not assume |
| Outer path is 1500 and encaps overhead is 120 | 1332 | 1360 | 1380 | Assumes IPv4 + UDP + tunnel header |
| IPv4 minimum reassembly | 548 | 576 | 576 | Lower bound from RFC 1191 |
| IPv6 path, minimum | 1232 | 1280 | 1280 | 48 bytes of header burned per probe |

The arithmetic is always the same: find the largest payload that returns a reply with DF set, add the IP and ICMP headers to get the datagram size, then add the tunnel encapsulation overhead to get the MTU the interface should carry.

## Make the ceiling permanent per interface

Pinning the size is separate from discovering it. If the MTU is only changed for one flow or one socket, every other flow still takes the path that drops. Set it on the tunnel interface so the kernel applies it to all traffic routed through the tunnel:

```bash
# Persist on the tunnel interface over the current MTU
ip link set dev wg0 mtu 1420

# Verify the kernel accepted it
ip link show dev wg0

# And confirm the inner path with the datagram math already done
ping -M do -s 1372 -c 2 10.8.0.1
```

`ip link set dev wg0 mtu 1420` sets the MTU the tunnel presents to the stack; the encapsulation overhead is then subtracted by the tunnel layer. For WireGuard this is the correct place: the interface is created with `ip link add dev wg0 type wireguard` and addressed with `ip address add dev wg0 192.168.2.1/24`, and those are the same interface-object operations that carry the MTU. Persist in `wg0.conf` or the distro's `systemd-networkd`/`netplan` unit; the MTU must survive reboots or the next reboot reintroduces the stall.

If the MTU is being managed by DHCP or a NetworkManager profile, set it in the profile rather than with a one-shot `ip link` call, because the profile will overwrite the runtime value.

## The TCP MSS must agree with the MTU

An MTU change only affects packets the kernel itself fragments or refuses to fragment. TCP hands each segment a size it learned from the peer's MSS option at handshake. If the MSS was advertised as the default and the path now has a smaller ceiling, the sender keeps emitting segments that the DF bit prevents the tunnel from forwarding.

The MSS is the MTU minus 40 (IPv4) or minus 60 (IPv6). If the tunnel runs at 1420, the largest segment that fits is 1380. Clamp it on the interface:

```bash
# iPhone-style syntax: MSS clamp to MTU-40
iptables -t mangle -A FORWARD -o wg0 -p tcp --tcp-flags SYN,RST SYN \
  -j TCPMSS --clamp-mss-to-pmtu

# Or pin a number explicitly
iptables -t mangle -A FORWARD -o wg0 -p tcp --tcp-flags SYN,RST SYN \
  -j TCPMSS --set-mss 1380
```

The clamp option reads the interface MTU, which is why the MTU has to be right first. On the tunnel peer, the same clamp is needed on the reverse direction if its inner MTU differs. Without it, the handshake advertises a segment size that the tunnel will silently refuse to carry, and the connection hangs after the handshake — the symptom that usually gets misdiagnosed as loss.

## Where PMTUD blackholing is created and how to see it

The blackhole is created by ICMP filtering. Any device that drops inbound ICMP "fragmentation needed" — a stateful firewall, a cloud security group, a router refusing ICMPv4 type 3 code 4 — breaks the feedback loop. The sender never learns, and because ICMP is also used for path discovery, the failure looks irregular.

Diagnosing it:

- **Small requests succeed, large transfers hang.** A `curl` of a few kilobytes works; the same URL at megabytes stalls or resets. That is the shape of an MTU blackhole, not congestion.
- **`ping -M do -s 1472` reports "message too long" locally**, while `ping -s 1400` succeeds. The local refusal means the kernel already knows the interface MTU is below 1500 — the interface was set too high or too low relative to the path.
- **`ping -c 1 -s 1400 -M do` returns no reply while `ping -c 1 -s 1400` (no DF) succeeds.** Fragmentation is working, DF-tagged packets are dying in transit. That is a classic path element with a smaller MTU and no working PMTUD.
- **`traceroute -M do -s 1400`** pins DF on the probes and shows the hop where the size stops advancing. A probe `traceroute` at each size brackets the offending link.
- **Check whether ICMP is arriving at all.** The router should send type 3 code 4 with the next-hop MTU in the low 16 bits; if it is sent but filtered, only counters on the intermediate firewall show it. If filtering cannot be fixed, lowering the MTU permanently, as above, is the documented workaround.

## Pitfalls and how to diagnose each

**Setting the MTU on the inner interface instead of the tunnel.** The tunnel's interface carries a different MTU from the physical NIC behind it. `ip link show` must show the value on the `wg0`-style device, not the uplink. Symptom: the change appears to apply but large transfers still stall.

**Assuming the nominal MTU is the usable one.** A tunnel configured at 1500 does not mean 1500-byte inner packets fit: encapsulation adds headers. Always derive the usable value from the sweep, not from the configuration.

**Forgetting per-direction.** MTU and tunneling are often asymmetric. An outbound ceiling does not fix the return path; an inbound tunnel on another peer needs its own clamp and its own MTU.

**Leaving the sweep unbounded.** Probing with `ping -s 2000 -M do` on an Ethernet path triggers a local error, not a silent drop; that means the failure is local and nothing is learned about the path. Bound the range at the interface MTU minus headers.

**Confusing "too large" with "filtered".** An ICMP block produces the same symptom as an MTU block. `traceroute -M do` distinguishes them: if replies return at the same size all the way to the end, ICMP is flowing and the blackhole is a size problem; if the path terminates mid-way, it may be filtering.

**IPv6 does not fragment in transit.** On an IPv6 path, DF semantics are effectively always on, and the minimum reassembly size is 1280. If the tunnel MTU is set below that, or the path is tighter, queries and pings fail outright rather than silently fragmenting — which makes the sweep step mandatory, not optional.

## FAQ

**Why does a small request succeed while a file download stalls?**

The small request fits under the real path ceiling, so every router can forward it. The download produces datagrams above that ceiling, and if the ICMP "fragmentation needed" messages are filtered, the sender never lowers its size. That is a blackhole, not congestion: what is being discarded is a specific size range, not random volume.

**Does setting the MTU below nominal cost throughput?**

It limits how much data each packet can carry, so yes, some throughput is spent on more packets with the same headers. The measurable costs are per-packet headers and per-packet processing, which are the same reasons RFC 1191 gives for avoiding tiny datagrams rather than for using a size that drops. A working MTU slightly below the ceiling is far cheaper than stalled connections.

**Why is the MSS option needed if the MTU is already correct?**

They operate at different layers. MTU is what the link can carry; MSS is what TCP is told the peer can receive. A wrong MSS makes the TCP sender emit segments that the interface refuses, so the clamp has to match the MTU that actually works. RFC 1191 section 3.1 notes the identical relationship in the original design.

**Can a firewall that drops ICMP still be made to work without changing it?**

Yes, by capping the MTU and the MSS on the tunnel interface so no packet is ever large enough to trigger the blackhole. That is the standard workaround when the ICMP path cannot be opened. It trades a little efficiency for reliability, and every flow inherits the cap.

**How does this differ for IPv6?**

IPv6 routers do not fragment in transit; the sender must do all packetization to fit. The DF semantics are implicit, the IP header is 40 bytes rather than 20, and the minimum is 1280. The sweep method is unchanged, the header arithmetic and the lower bound are not.

**Why not just leave PMTUD enabled and rely on it?**

It depends on the middle of the path returning ICMP with useful next-hop MTU values, as RFC 1191 specifies, and on those messages being delivered to the endpoints. RFC 4821 was written precisely because that assumption fails when ICMP is filtered. Connection-level probing can recover on its own, but it recovers per connection; the interface-level ceiling fixes every flow at once, which is what the sweep and the permanent MTU set accomplish.

## Sources

- [RFC 1191: Path MTU Discovery](https://www.rfc-editor.org/rfc/rfc1191)
- [RFC 4821: Packetization Layer Path MTU Discovery](https://www.rfc-editor.org/rfc/rfc4821)
- [WireGuard Quick Start](https://www.wireguard.com/quickstart/)