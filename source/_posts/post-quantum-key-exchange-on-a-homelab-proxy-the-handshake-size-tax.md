---
title: "Post-Quantum Key Exchange on a Homelab Proxy: The Handshake Size Tax"
date: 2026-12-05 10:32:39
updated: 2026-12-05 10:32:39
tags:
  - cost
categories:
  - Self-Hosted
keywords: "tls, post-quantum, proxy, post quantum key exchange on a homelab proxy the handshake size tax"
description: "Hybrid X25519MLKEM768 adds about 1.2 KB per handshake, which is noise on a LAN and a real latency cost on mobile or behind a QUIC limit"
cover: /img/covers/8f8b8e94.webp
abbrlink: 8f8b8e94
---
*

Turning on post-quantum key exchange on a homelab reverse proxy costs you roughly 1.2 KB per handshake and about one extra packet. That is a rounding error on a LAN and a real latency number on a mobile link, so enable it, measure it, and keep the classical group as a fallback.

Ars Technica reported this week that the NSA is advising an immediate transition to quantum-safe cryptography, in language vague enough that the article's own conclusion was that something is afoot but the specifics are unclear. Vague advice from a signals agency is still a schedule. The concrete part you can act on today is the key exchange, and the cost is measurable in bytes.

## What actually changes in a TLS 1.3 handshake

Only the key share. Authentication, ciphers and record layer stay the same. The client sends a hybrid key share that combines X25519 with ML-KEM-768, and the server replies with its own.

| Group | Client key share | Server key share | Total added |
|---|---|---|---|
| x25519 | 32 B | 32 B | baseline |
| secp256r1 | 65 B | 65 B | +66 B |
| X25519MLKEM768 | 1216 B | 1120 B | +2272 B |
| MLKEM1024 hybrid | 1568 B | 1568 B | +3072 B |

The 1216 figure is 1184 bytes of ML-KEM-768 encapsulation key plus 32 bytes of X25519, which are public NIST and IETF sizes rather than measurements. The consequence is that the ClientHello grows from a few hundred bytes to well over a kilobyte, and that is the entire tax.

## Where the size actually bites

Most of the time it does not. A ClientHello under 1460 bytes fits one Ethernet frame, and TLS 1.3 completes in one round trip either way. The interesting cases are the ones where the packet no longer fits.

| Path | Limit | Effect of a 1.4 KB ClientHello |
|---|---|---|
| TLS over TCP, MTU 1500 | 1460 B payload | fits, one segment |
| TLS over TCP, MTU 1400 (VPN) | 1360 B payload | splits into two segments |
| QUIC Initial packet | 1200 B hard limit | needs multiple packets or a smaller share |
| HTTP/3 behind a tunnel | 1200 B | anti-amplification budget matters |
| Mobile link, 100 ms RTT | n/a | one extra RTT hurts |

The QUIC row is the one people miss. QUIC requires the client's Initial packet to fit 1200 bytes, and a hybrid key share eats most of that budget on its own, so clients either split the ClientHello across packets or fall back to a classical group. If you run [HTTP/3 on a proxy](/posts/a0e39a49/) [behind a WireGuard tunnel](/posts/8368f554/) with a reduced MTU, this is where handshakes start failing rather than slowing down.

## Enable it and read the negotiation

The group name is `X25519MLKEM768` in OpenSSL 3.5 and in Go 1.24's crypto/tls. Caddy picks it up automatically on a recent Go build; nginx needs an OpenSSL that knows the group.

```bash
# what your OpenSSL supports
openssl list -kem-algorithms 2>/dev/null | grep -i mlkem
openssl ciphers -groups X25519MLKEM768 -tls1_3 2>&1 | head -3

# nginx: prefer hybrid, keep classical as fallback
# ssl_ecdh_curve X25519MLKEM768:X25519;

# prove the server actually negotiated it
openssl s_client -connect nas.example.net:443 -tls1_3 \
  -groups X25519MLKEM768 -brief </dev/null 2>&1 | grep -Ei "group|protocol"

# and prove an old client still works
openssl s_client -connect nas.example.net:443 -tls1_3 \
  -groups X25519 -brief </dev/null 2>&1 | grep -Ei "group|error"
```

Run both. The first tells you the upgrade landed, the second tells you the fallback survived. A proxy that only accepts the hybrid group will lock out every client built before 2024, including some IoT devices that will never be updated.

## Measure the latency instead of assuming it

The right measurement is time to first byte on a cold connection, repeated, from a client with a realistic round trip.

```bash
for i in $(seq 1 20); do
  curl -s -o /dev/null -w "%{time_connect} %{time_appconnect} %{time_starttransfer}\n" \
    --http2 https://nas.example.net/health
done | awk '{c+=$1; a+=$2; t+=$3; n++} END {printf "connect %.3f appconnect %.3f ttfb %.3f\n", c/n, a/n, t/n}'
```

`time_appconnect` is the handshake. Compare it before and after the group change on the same client and network. On a LAN the delta should be under a millisecond. On a 100 ms mobile link, expect one to two extra round trips' worth of time on the first connection and nothing on resumption, because TLS 1.3 [session resumption](/posts/ec1b1897/) skips the key exchange entirely.

## What breaks, in order of likelihood

| Symptom | Cause | Fix |
|---|---|---|
| Old client cannot connect | server offers only hybrid | add classical group to the list |
| HTTP/3 handshake fails | ClientHello exceeds 1200 B budget | reduce other extensions, or disable h3 on that vhost |
| Handshake slower on mobile | extra segment plus RTT | enable 0-RTT resumption carefully |
| Certificate warnings unchanged | key exchange is not authentication | migrate the signature algorithm separately |
| Monitoring probes fail | old curl or openssl in the container | update the probe image |

The fourth row is the one that matters for the NSA's actual advice. Hybrid key exchange protects traffic captured today from being decrypted later by a quantum computer. It does nothing about the [signature on your certificate](/posts/f644f327/), which is a separate migration with a separate timeline. Doing the key exchange now is cheap; doing signatures now is not, because the CA ecosystem has to move first.

## The half that has to wait: signatures

Key exchange and authentication are two separate migrations, and only one of them is under your control this month. The NSA's CNSA 2.0 guidance sets a schedule of its own: support for the new algorithms in new national security systems by 2025, exclusive use by 2030, and full transition by 2033.

| Milestone | Year | What it means for a homelab |
|---|---|---|
| New systems support PQC | 2025 | what you can do now: key exchange |
| Preferred algorithm set | 2027 to 2030 | certificate chains start moving |
| Exclusive use | 2030 | classical-only TLS becomes a finding |
| Full transition | 2033 | old records are the problem by then |

The reason signatures lag is structural. Your certificate is signed by a CA, and the CA's root is embedded in every trust store on earth. Migrating that is a decade-long coordination problem, not a config change. Key exchange has no such dependency, which is exactly why it is the part you can ship today.

The practical consequence for anyone storing long-lived data: encrypted backups and archived traffic are the assets that a future quantum computer can decrypt. If your backup retention is ten years, the harvest-now-decrypt-later window is already open, and the key exchange change is the only thing that closes it.

## What to do this week

Add the hybrid group to your proxy's curve list ahead of the classical one, reload, and confirm with `openssl s_client -groups` that a modern client negotiates it while an old one still connects. Then run the twenty-iteration timing loop on your phone's network, not just on the LAN.

If the numbers are within noise, leave it on and forget it. If HTTP/3 broke, the tunnel MTU is the suspect, and dropping the hybrid group on that one vhost is a legitimate answer until the client stack catches up.

## FAQ

**How much does post-quantum key exchange add to a TLS handshake?**

Roughly 1.2 KB per handshake and about one extra packet. The hybrid X25519MLKEM768 group sends a 1216-byte client key share and a 1120-byte server key share, adding 2272 bytes total over the x25519 baseline. That is negligible on a LAN but measurable on a high-latency mobile link.

**Why does HTTP/3 fail when I enable the hybrid key share?**

QUIC requires the client's Initial packet to fit within a 1200-byte hard limit, and a hybrid key share consumes most of that budget. Clients either split the ClientHello across packets or fall back to a classical group. Behind a WireGuard tunnel with reduced MTU, handshakes start failing rather than just slowing down.

**Will enabling X25519MLKEM768 lock out older clients?**

Only if the server offers the hybrid group exclusively. A proxy that accepts only the hybrid group will lock out every client built before 2024, including IoT devices that will never be updated. Keep a classical group such as X25519 in the curve list as a fallback.

**Does post-quantum key exchange protect my certificate signature?**

No. Key exchange and authentication are separate migrations. Hybrid key exchange protects traffic captured today from later decryption by a quantum computer, but it does nothing for the signature on your certificate. That migration depends on the CA ecosystem moving first.

**How do I confirm the server actually negotiated the hybrid group?**

Use `openssl s_client -connect nas.example.net:443 -tls1_3 -groups X25519MLKEM768 -brief` and grep for the group and protocol lines. Then run the same command with `-groups X25519` to prove an old client still connects. Run both tests: one confirms the upgrade landed, the other confirms the fallback survived.

## Sources

- [datatracker.ietf.org](https://datatracker.ietf.org/doc/draft-ietf-tls-ecdhe-mlkem/)
- [RFC 10024: Post-Quantum Traditional (PQ/T) Hybrid Key ...](https://www.rfc-editor.org/info/rfc10024/)
- [www.rfc-editor.org](https://www.rfc-editor.org/rfc/rfc9000)
