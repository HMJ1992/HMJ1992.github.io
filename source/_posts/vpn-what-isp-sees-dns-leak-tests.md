---
title: What a VPN Hides From Your ISP and What DNS Leaks Expose
date: 2027-01-01 05:40:23
updated: 2027-01-01 05:40:23
tags:
  - privacy
  - security
  - software
categories:
  - Software
  - Privacy
keywords: privacy, security, software, vpn what isp sees dns leak tests
description: A VPN changes the destination IP address your ISP sees on each packet, and encrypts the payload inside it.
cover: /img/covers/636a5269.webp
abbrlink: "636a5269"
---

A VPN changes the destination IP address your ISP sees on each packet, and encrypts the payload inside it. It does not hide the TLS SNI field, plaintext DNS queries, connection timing, or traffic volume, and each of those can be measured directly with standard tools rather than inferred from a leak-test page.

The useful mental model is that a VPN is a layer-3 tunnel with a specific set of visible and invisible fields. Inside the tunnel, everything is opaque. Outside it, the outer IP header, the transport ports, the packet sizes, and the timing remain observable to the ISP, and anything the client sends unencrypted to a resolver or in a TLS handshake remains observable too. A "leak test" web page typically checks one or two of these (usually whether DNS resolvers see your real address) and reports a green tick that says nothing about the rest. The sections below go through each leak channel, what the standards say about it, and the command that shows it on the wire.

## What the tunnel actually hides

The outer packet that leaves a client toward a VPN endpoint has a destination address of the VPN server. The ISP sees that address, the protocol (UDP 443 for WireGuard, UDP 1194 for OpenVPN by default, TCP 443 for some configurations), and the encrypted inner packet as an opaque blob. The inner IP header, containing the real destination, is inside the encrypted payload and is not visible.

What this means concretely:

| Field | Visible to ISP with VPN | Visible to ISP without VPN |
|---|---|---|
| Destination IP | VPN endpoint only | Every destination |
| Payload contents | Encrypted | Depends on app protocol |
| Source port | Randomised per connection | Randomised per connection |
| TLS SNI (ClientHello) | Visible if not encrypted by ECH | Visible |
| DNS query name (plaintext) | Visible if sent outside tunnel | Visible |
| DNS query name (DoT/DoH) | Not visible | Not visible |
| Connection timing | Visible | Visible |
| Traffic volume and direction | Visible | Visible |

The table is the whole argument. A VPN moves the destination IP out of view and leaves the rest. The rest is often enough to identify what a user is doing, which is why privacy engineering treats "I have a VPN" as a starting point rather than an answer.

## SNI: what TLS 1.3 leaves in the clear

RFC 8446 defines TLS 1.3 and, in Section 4.1.2, specifies the ClientHello message. The ClientHello carries the `server_name` extension (SNI) in plaintext, because the server needs it to select a certificate before the handshake is encrypted. TLS 1.3 encrypts the handshake after ServerHello, so the certificate and the rest of the negotiation are hidden, but the SNI in the first flight is not. A passive observer on the path sees the hostname the client is connecting to.

The consequence: a VPN hides the destination IP but a passive observer at the VPN endpoint, or at any point between the client and the VPN endpoint before the tunnel is established, can still read the SNI. Encrypted Client Hello (ECH) is the mechanism that closes this, and it is not universal. The practical check is to capture the ClientHello and look.

The following tcpdump invocation captures the first 200 bytes of each TCP packet on port 443 and writes it to a pcap for inspection. The `-s 200` snaplen is enough to cover the TLS record header and the start of the ClientHello, including the SNI extension in most cases.

```bash
sudo tcpdump -i eth0 -s 200 -w /tmp/tls.pcap 'tcp port 443 and tcp[tcpflags] & tcp-syn != 0 or (tcp port 443 and tcp[((tcp[12] & 0xf0) >> 2):1] = 0x16)'
```

The filter is doing two things: it matches SYN packets so the connection start is timestamped, and it matches TCP segments whose first payload byte is `0x16`, the TLS handshake content type. That second clause is what isolates ClientHello records from application data. Once the pcap exists, `tshark` (from Wireshark) can extract the SNI directly:

```bash
tshark -r /tmp/tls.pcap -Y 'tls.handshake.extensions_server_name' \
  -T fields -e frame.time -e ip.dst -e tls.handshake.extensions_server_name
```

If the output lists hostnames, the SNI is in the clear on that path. If it is empty, either the traffic is not TLS, the ClientHello was not captured (snaplen too small, or the handshake began before capture started), or ECH is in use. The distinction matters: an empty result is not proof of privacy, it is proof that the capture did not see the field.

## DNS: the leak that is easiest to fix and easiest to miss

RFC 7858 specifies DNS over TLS and states plainly in its introduction that nearly all DNS queries are sent unencrypted, which makes them vulnerable to eavesdropping by an attacker with access to the network channel. That is the leak. A VPN that routes IP traffic but leaves the system resolver pointing at the ISP's resolver, or at a resolver reachable only outside the tunnel, will send DNS queries in plaintext over UDP 53 outside the tunnel. The queries then reveal every hostname the user looks up, which is often more informative than the destination IPs the VPN was supposed to hide.

The check is to resolve a name and watch where the query goes. `dig` with `+trace` shows the full resolution path, and running it while capturing on the physical interface shows whether the query left the tunnel:

```bash
sudo tcpdump -i eth0 -n -s 0 'udp port 53 or tcp port 53' &
dig +short example.com
dig +trace example.com | head -20
```

If the tcpdump output shows a query to the ISP's resolver address on the physical interface, DNS is leaking. If it shows nothing, the query is going through the tunnel or over DoT/DoH. To confirm which resolver is actually in use, query the resolver directly and compare:

```bash
dig +short TXT whoami.akamai.net @1.1.1.1
dig +short TXT whoami.akamai.net
```

The first line asks Cloudflare's resolver what source address it sees; the second asks the system resolver the same question. If the answers differ, the system resolver is not the one being asked, or it is being reached from a different path. On a correctly configured tunnel both should return the VPN endpoint's address, because that is the source address the resolver sees.

RFC 7858 also defines two usage profiles for DoT: opportunistic privacy, where the client uses TLS if the server offers it but does not authenticate, and out-of-band key-pinned privacy, where the client pins the resolver's key. The distinction matters for leak analysis because opportunistic DoT can be downgraded by an on-path attacker, and a downgrade looks identical to a plaintext leak in a capture.

## Timing and volume: the metadata a VPN cannot remove

Even with SNI encrypted and DNS over TLS, the pattern of connections remains. The ISP sees when the tunnel is active, how many bytes go in each direction, and the inter-arrival times of packets. That is enough to fingerprint some applications and to correlate activity with known service behaviour. This is not a leak in the sense of a specific field being exposed; it is the residual metadata that any tunnel leaves behind, and no VPN configuration removes it.

A capture that shows only packet sizes and timestamps demonstrates the point:

```bash
sudo tcpdump -i eth0 -n -tttt -q 'udp port 51820' | head -40
```

The `-q` flag suppresses protocol detail and prints a one-line summary per packet. The output shows timestamps and lengths, nothing else, which is exactly what a passive observer at the ISP gets from a WireGuard tunnel. The `-tttt` flag gives a full timestamp so inter-arrival gaps are visible. If the gaps cluster at regular intervals, that is a keepalive or a polling client; if they burst, that is a page load or a sync.

## Pitfalls and how to diagnose them

The failures below account for most of the gap between "VPN is on" and "traffic is actually protected".

**DNS leaking outside the tunnel.** Symptom: `dig` returns a result but tcpdump on the physical interface shows a UDP 53 query to an address outside the tunnel. Diagnose with the capture above; fix by pointing the resolver at an in-tunnel address or enabling DoT/DoH to a resolver reachable only through the tunnel.

**IPv6 bypassing the tunnel.** Symptom: IPv4 traffic goes through the VPN but IPv6 destinations are reached directly because the tunnel only carries IPv4. Diagnose by capturing on the physical interface with `ip6` in the filter and checking whether any IPv6 packets leave outside the tunnel. Fix by disabling IPv6 on the client or by routing it through the tunnel.

**Split tunneling exposing specific destinations.** Symptom: most traffic is tunnelled but a specific subnet is routed directly by design. Diagnose with `ip route get <destination>` on Linux or `route get` on macOS; if the route points at the physical interface, that destination is not tunnelled.

**SNI visible despite the VPN.** Symptom: the tshark extraction above lists hostnames. Diagnose by checking whether ECH is negotiated; if not, the SNI is in the clear and the VPN is not hiding it.

**Capture on the wrong interface.** Symptom: tcpdump shows nothing at all. Diagnose with `ip link` or `tcpdump -D` to list interfaces; the tunnel interface (for example `wg0` or `tun0`) and the physical interface (`eth0`, `wlan0`) show different traffic, and a capture on the tunnel interface will never show the outer headers the ISP sees.

**Snaplen too small for the ClientHello.** Symptom: tshark reports no SNI even though the connection is TLS. Diagnose by increasing `-s` to 0 (full packet) and re-capturing; the SNI extension sits after the cipher suites and can be truncated by a small snaplen.

## FAQ

**Does a VPN hide DNS queries?**

Only if the resolver is reached through the tunnel or the queries are encrypted with DoT or DoH. A VPN that routes IP traffic but leaves the system resolver pointing at the ISP's resolver will send plaintext queries outside the tunnel, and those queries reveal every hostname looked up. RFC 7858 describes the encryption mechanism that closes this; the configuration has to actually use it.

**Is SNI encrypted in TLS 1.3?**

Not by default. RFC 8446 specifies the ClientHello with the `server_name` extension in plaintext so the server can select a certificate before the handshake is encrypted. Encrypted Client Hello is the extension that closes this, and it is not universal. A capture of the ClientHello will show the SNI unless ECH is in use.

**Why does tcpdump show nothing when I capture on the tunnel interface?**

Because the tunnel interface only sees the inner packets, after decryption. The outer headers that the ISP observes are on the physical interface. Capture on `eth0` or `wlan0` to see what leaves the machine toward the VPN endpoint, and on the tunnel interface to see what the applications are sending.

**Can an ISP tell which sites are visited through a VPN?**

Not from the destination IP, which is the VPN endpoint. It can still see SNI if ECH is not in use, DNS if queries are not encrypted, and the timing and volume of connections. The combination is often enough to fingerprint services even when no single field names them.

**What does a leak-test page actually check?**

Typically it checks the source IP address that a web server sees and the resolver that answers a DNS query. It does not check SNI visibility, IPv6 bypass, split-tunnel routes, or timing metadata. A green result means those two checks passed, not that the tunnel is comprehensive.

**Is DNS over TLS enough on its own?**

No. RFC 7858 defines an opportunistic profile that uses TLS if the server offers it but does not authenticate, which an on-path attacker can downgrade. The out-of-band key-pinned profile is stronger but requires configuration. DoT also does nothing about SNI or timing, so it addresses one leak channel, not the set.

## Sources

- [RFC 8446: The Transport Layer Security (TLS) Protocol Version 1.3](https://www.rfc-editor.org/rfc/rfc8446)
- [RFC 7858: Specification for DNS over Transport Layer Security (TLS)](https://www.rfc-editor.org/rfc/rfc7858)
- [tcpdump(1) man page](https://www.tcpdump.org/manpages/tcpdump.1.html)