---
title: "BIG TCP Reaches IP Tunnels in Linux 7.5: Raising gso_max_size Without Breaking MTU"
date: 2026-12-08 10:31:10
updated: 2026-12-08 10:31:10
tags:
  - linux
categories:
  - Self-Hosted
keywords: "linux, networking, tunnels, big tcp reaches ip tunnels in linux 7 5 raising gso max size without b"
description: "BIG TCP for IP tunnels lands in Linux 7.5 with 20 to 39 percent more throughput, and it changes GSO sizes rather than the wire MTU"
cover: /img/covers/427794a0.webp
abbrlink: 427794a0
---
*

BIG TCP is a software segmentation trick rather than a bigger MTU, and on IP tunnels it buys 20 to 39 percent more throughput for the cost of two values and a careful test.

Phoronix reported on 7 December that BIG TCP support for IP tunnels is queued in net-next ahead of the Linux 7.5 merge window. The series, from Haishuang Yan at China Mobile, extends the existing BIG TCP work to ipip, gre, gretap, sit, ip6tnl, ip6gre and ip6gretap, including their FOU and GUE encapsulation. vxlan and geneve already had it.

The measured effect is not subtle. With iperf3 over veth inside a KVM guest, raising `gso_max_size` from 64 KB to 196,608 bytes produced 20 to 39 percent depending on the tunnel. Between two network namespaces on an Intel Core i7 host, IPIP went from 97.2 to 130.5 Gbit/s, GRE from 93.0 to 123.3, and the IPv6 tunnel path with IPv4 traffic from 83.3 to 112.8.

## What the patch changes

The mechanism is a per-driver change plus a device setting. Each tunnel driver now advertises `tso_max_size` equal to `GSO_MAX_SIZE` in its setup path, the way vxlan and geneve already did. The default `gso_max_size` and `gso_ipv4_max_size` stay at 64 KB, so nothing changes unless an administrator raises them.

| Tunnel | In the 7.5 series | Measured gain over veth |
|---|---|---|
| ipip | yes | 97.2 → 130.5 Gbit/s, +36% |
| gre | yes | 93.0 → 123.3 Gbit/s, +37% |
| ip6tnl | yes | 83.3 → 112.8 Gbit/s, +39% |
| gretap, ip6gre, ip6gretap, sit | yes | within the 20–39% band |
| vxlan, geneve | already supported | not part of this series |
| vti, erspan, ip6erspan | no | left alone |

Those numbers come from the patch series and its benchmark, not from a test on your hardware. They were measured between namespaces connected by a veth pair, which is the best case: no physical NIC, no switch, no loss.

## Why the wire MTU does not change

This is the part that gets misread. BIG TCP does not put a 64 KB packet on an Ethernet segment. It lets the kernel hand a much larger buffer to the network stack as a single GSO unit, and the stack segments it down to the path MTU before anything reaches the wire, in hardware if the NIC supports it and in software if it does not.

The receive side does the mirror image: the NIC or the driver aggregates incoming segments into a large GRO unit, and the stack processes one skb instead of forty-four. Fewer trips through the networking stack per byte is the entire performance gain.

What that means for you: [path MTU discovery](/posts/1991ac58/), MSS clamping and any middlebox that mangles fragments behave exactly as before. If you have a working tunnel today, enabling BIG TCP does not create a black hole. If you have a broken one, it will not fix it either.

## Turn it on and prove it

The device setting is what activates it. Values are per interface and do not survive a reboot unless you persist them.

```bash
# raise the GSO size on the tunnel device (example: an ipip tunnel)
sudo ip link set dev ipip0 gso_max_size 196608
sudo ip link set dev ipip0 gso_ipv4_max_size 196608   # only if the kernel exposes it

# confirm the driver advertised a large tso_max_size
ethtool -k ipip0 | grep -E 'tcp-segmentation-offload|generic-segmentation'
cat /sys/class/net/ipip0/gso_max_size

# measure, before and after, with the same command
iperf3 -c 10.10.0.2 -t 30 -P 4 --json | jq '.end.sum_received.bits_per_second'

# verify the stack is actually building big skbs
ss -ti dst 10.10.0.2 | grep -o 'mss:[0-9]*'
nstat -az | grep -iE 'TcpExtTCP.*(GSO|GRO)'
```

Persist it with a systemd unit or a networkd `.network` file, not with a line in `rc.local`, because the device may not exist when `rc.local` runs.

## Build the test in netns first

Do not try this on a production link. The patch series ships a script, `big_tcp_tunnels.sh`, that builds the whole topology in network namespaces, and you can reproduce the shape in five commands.

```bash
sudo ip netns add a && sudo ip netns add b
sudo ip link add va type veth peer name vb
sudo ip link set va netns a && sudo ip link set vb netns b
sudo ip -n a addr add 10.99.0.1/24 dev va && sudo ip -n b addr add 10.99.0.2/24 dev vb
sudo ip -n a link set va up && sudo ip -n b link set vb up

# tunnel inside the namespaces, then compare 64 KB against 196608
sudo ip -n a link add ipip0 type ipip local 10.99.0.1 remote 10.99.0.2
sudo ip -n a link set ipip0 up && sudo ip -n a addr add 10.98.0.1/24 dev ipip0
sudo ip netns exec a iperf3 -s -D && sudo ip netns exec b iperf3 -c 10.98.0.1 -t 10
```

Run the same test twice, once with the default `gso_max_size` and once with 196,608, and keep the JSON output. A veth pair will show you the shape of the gain; a physical link will show you the real number, which is usually smaller because the NIC and the switch get a vote.

## Where it will not help

[WireGuard is not in this series](/posts/8368f554/). It is a UDP-based virtual interface rather than an IP tunnel device, and its throughput is bounded by encryption cost rather than by per-packet stack overhead. If your site-to-site link is wg0, this patch does nothing for you, and the MTU advice in every WireGuard guide still applies unchanged.

Lossy paths are the second exception. Larger GSO units mean larger retransmission units, so a link with one percent loss can get slower rather than faster. Measure on the link you have, not on the one in the benchmark.

Small flows are the third. A single SSH session or a DNS query will not notice. The gain appears when a small number of long-lived TCP flows are moving bulk data, which is exactly the shape of a backup, a [replication stream](/posts/04dc10d5/), or a VM migration.

## What the receiver does with a 192 KB buffer

The sending side gets the attention, but the receiving side is where BIG TCP either works or quietly does nothing. A large GSO unit arrives as a burst of segments that the driver or the stack aggregates into a GRO unit, and the kernel processes that unit once. If the receive path cannot aggregate — because the driver lacks GRO cells, or because the packets arrive out of order across a bond — you get the segmentation cost back without the savings.

The patch notes make this explicit in one place: the sit tunnel is only tested with checksum offload, because it does not use GRO cells on receive. That is the kind of caveat worth reading before you enable the feature on a tunnel type nobody benchmarks.

Memory is the other side. A 192 KB skb is 192 KB of kernel memory per in-flight unit, and a busy receiver with a shallow socket buffer will drop rather than coalesce. If you see retransmits rise after enabling it, raise `net.core.rmem_max` before you conclude the feature is broken.


Set up the namespace pair, run iperf3 with and without the setting, and write both numbers into your notes with the kernel version attached. When 7.5 lands in your distribution, you will know within ten minutes whether the tunnel in front of you benefits, instead of reading a Phoronix comment thread and guessing.

Then enable it on one link, watch `nstat` for retransmits for a day, and only roll it out further if the retransmit rate did not move. The setting is two numbers; the discipline is the part that keeps the link up.

## FAQ

**What is the throughput gain from BIG TCP on IP tunnels?**

The article reports 20 to 39 percent depending on the tunnel. Between two network namespaces on an Intel Core i7 host, IPIP went from 97.2 to 130.5 Gbit/s, GRE from 93.0 to 123.3, and the IPv6 tunnel path with IPv4 traffic from 83.3 to 112.8. These are benchmark numbers from veth pairs, not your hardware.

**Does enabling BIG TCP change the MTU on the wire?**

No. BIG TCP does not put a 64 KB packet on an Ethernet segment. The kernel hands a larger buffer to the stack as a single GSO unit, and the stack segments it down to the path MTU before anything reaches the wire. Path MTU discovery, MSS clamping and fragment-handling middleboxes behave exactly as before.

**Which tunnel types are covered in the Linux 7.5 series?**

The series extends BIG TCP to ipip, gre, gretap, sit, ip6tnl, ip6gre and ip6gretap, including their FOU and GUE encapsulation. vxlan and geneve already had support, while vti, erspan and ip6erspan are left alone. WireGuard is not in this series at all.

**How do I enable BIG TCP on a tunnel interface?**

Raise the device setting with `ip link set dev <tunnel> gso_max_size 196608`, and set `gso_ipv4_max_size` too if the kernel exposes it. Defaults stay at 64 KB, so nothing changes until you raise them. Values are per interface and do not survive a reboot unless you persist them with a systemd unit or a networkd `.network` file.

**When can BIG TCP make a tunnel slower?**

Lossy paths are the main exception: larger GSO units mean larger retransmission units, so a link with one percent loss can get slower rather than faster. Small flows like a single SSH session or a DNS query will not notice. A receive path that cannot aggregate, such as a driver lacking GRO cells or out-of-order packets across a bond, returns the segmentation cost without the savings.

## Sources

- [BIG TCP for UDP tunnels [LWN.net]](https://lwn.net/Articles/1074873/)
- [Linux-Kernel Archive: Re: [PATCH net-next 0/6] ip tunnels: Enable BIG TCP packet](https://lkml.iu.edu/2611.3/00930.html)
- [BIG TCP Packets Coming To IP Tunnels In Linux 7.5 For...](https://daily.dev/posts/1pq6jwilm)
