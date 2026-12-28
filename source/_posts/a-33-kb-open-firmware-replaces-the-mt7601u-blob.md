---
title: "A 33 KB Open Firmware Replaces the MT7601U Blob"
date: 2026-12-07 10:07:05
updated: 2026-12-07 10:07:05
tags:
  - linux
categories:
  - Hardware
keywords: "firmware, wifi, linux, a 33 kb open firmware replaces the mt7601u blob"
description: "The MediaTek MT7601U now has a 32,808 byte open firmware build, buying AP mode, readable calibration logs and a rollback path on a cheap dongle"
cover: /img/covers/b58acc25.webp
abbrlink: b58acc25
---
*

The MT7601U's radio firmware can now be built from source at 32,808 bytes with LTO, which turns a six-dollar USB dongle from a closed black box into something you can patch, log, and run in access point mode. The catch is that it is a 1x1 2.4 GHz part, so this is a lab and IoT tool, not a router upgrade.

The repository appeared on Hacker News this week: open-mt7601u-fw, GPLv2, created November 21, three releases, one star. It builds a replacement RAM image for the MediaTek MT7601U, the chip inside an enormous number of cheap USB Wi-Fi adapters, and targets station operation with Linux's in-tree `mt7601u` driver.

What makes it interesting is not the chip. It is the split it exposes between what the driver does and what the firmware does, because that split is the same on almost every consumer Wi-Fi part you own, and it is usually invisible.

## Where the code actually lives

On a modern Linux Wi-Fi stack, association, key installation, channel selection and rate control are driver work. The MAC handles cipher processing in hardware. The firmware handles device startup, USB and DMA setup, eFuse reads and radio calibration. That last item is the one vendors never document.

| Function | Lives in | Why it matters |
|---|---|---|
| Association, roaming | driver | you can fix it yourself |
| WPA key install | driver and MAC | auditable in kernel source |
| Channel and rate control | driver | regulatory behaviour visible |
| Radio calibration | firmware | closed, per-board, undocumented |
| eFuse read | firmware | factory data, no spec |
| USB and DMA bring-up | firmware | bricking risk if wrong |

The calibration row is why open firmware for a Wi-Fi part is rare. Every board has slightly different RF characteristics, and the firmware reads per-unit values from eFuse and applies corrections nobody outside the vendor has documented. An open implementation has to reverse that behaviour well enough to be safe, which is a different kind of project from writing a driver.

## The size is the story

The image is small enough to reason about. That is unusual for firmware and it is the practical reason this project can be reviewed at all.

| Build | Size | Note |
|---|---|---|
| Previous layout | 52,968 bytes | baseline before the rewrite |
| No LTO | 35,360 bytes | `make LTOFLAGS=` |
| With LTO, `-Os` | 32,808 bytes | default build |

The core is an NDS32 N9, a Synopsys ARC-derived 32-bit core, and the image runs from instruction local memory. Fixed addresses exist for the vectors at 0x0, the entry at 0xa4, the IQ trace at 0xc000, packet diagnostics at 0xc900 and the log ring at 0xd000; everything else is packed contiguously, and zero-initialised state is not uploaded. A 32-byte header records the ELF link time so two builds can be told apart.

That layout is what makes the second image useful. `mt7601u.bin` carries binary calibration and runtime events; `mt7601u-verbose.bin` carries human-readable calibration records. If you have ever tried to work out why a cheap dongle associates at 1 Mbps and stays there, a readable calibration log is the difference between guessing and knowing.

## Loading it without bricking the adapter

The driver uploads the image to RAM on every cold boot, which means a bad build costs you an unplug, not a dead device. That is the whole safety argument for experimenting here.

```bash
# what filename does the kernel ask for
modinfo -F firmware mt7601u
dmesg | grep -i mt7601u | tail -5

# install as an override, keeping the original path untouched
sudo mkdir -p /lib/firmware/updates
sudo cp target_firmware/mt7601u.bin /lib/firmware/updates/mt7601u.bin

# reload: unplug, replug, then confirm the cold load
sudo dmesg -w | grep -iE "firmware|mt7601u"
```

The kernel confirms a cold load by polling mailbox register 0x0730 for 1 and emitting "Firmware running!" through dynamic debug. To roll back, delete the override in `/lib/firmware/updates/` and replug. Nothing is written to the device.

## What you get beyond the blob

Two features justify the build beyond curiosity. The companion driver patch adds a single 2.4 GHz hotspot interface using the existing firmware, and NetworkManager recognises the AP capability once the patched module is loaded. The firmware also handles WPA/RSN group rekey during wake-on-WLAN, with EAPOL group messages 1 and 2 processed on-chip.

Wake on WLAN is the more useful one for [a self-hosted box](/posts/122b1095/). The driver arms a magic packet match while the adapter is associated, and the firmware signals USB remote wake when a frame matches the station MAC. That is a [low-power always-on node](/posts/9924248d/) without a second Ethernet run.

The limits are honest and worth stating. One spatial stream, 2.4 GHz only, 150 Mbps PHY at 40 MHz with short guard interval, 72 Mbps at 20 MHz, USB 2.0 behind it. In practice you will see 40 to 70 Mbps of TCP throughput in a quiet band, and much less in a flat full of neighbours.

## Who should build it

If you have a drawer of these dongles and a use for a monitor-mode or AP-mode radio you can actually debug, build it. If you need reliable 5 GHz coverage, buy a different chip; there is no firmware project that adds a band to a radio that does not have one.

## What the closed blob costs in practice

A closed firmware image is not just unauditable. It freezes the device at whatever behaviour the vendor shipped, and for a part this cheap that behaviour was tuned for one thing: connecting a laptop to a router in 2013.

Regulatory domain handling is the clearest example. The driver can set a country code, but the actual power limits and channel masks are applied inside the firmware, and on many builds they are hard-coded to a permissive default. That is fine until you run the dongle as an access point and discover it is transmitting on channels your jurisdiction does not allow, with no way to change it.

The second cost is diagnostics. When a dongle associates and then drops every ninety seconds, the closed firmware gives you a driver log that says nothing about calibration, AGC or rate adaptation. You replace the dongle and hope. The verbose image here prints the calibration records that the vendor kept to itself.

The third is end of life. MediaTek stopped caring about this part years ago, and the kernel driver has been in maintenance mode for most of that time. A firmware you can rebuild is the difference between a device that keeps working on a new kernel and one that goes in the e-waste bin because nobody can reproduce its init sequence.

The build itself is the expensive part: it bootstraps GCC 16.2.1 and binutils 2.47 for `nds32be-elf` from local source trees, so budget an hour and a few gigabytes. Then `make -j`, `make check`, and a diff of the two images before you put anything in `/lib/firmware`. Start on a machine you can unplug, keep the original firmware path untouched, and treat the first successful "Firmware running!" as the milestone rather than the point where you deploy it to the box that matters.

## FAQ

**How big is the MT7601U firmware image built from source?**

The default build with LTO and `-Os` comes out at 32,808 bytes. Without LTO it is 35,360 bytes, and the previous layout was 52,968 bytes. The small size is what makes the project reviewable at all.

**Do I need to worry about bricking my dongle when testing a custom firmware build?**

No. The driver uploads the image to RAM on every cold boot, so a bad build costs you an unplug rather than a dead device. To roll back, delete the override in `/lib/firmware/updates/` and replug — nothing is written to the device.

**How do I install and confirm a custom MT7601U firmware load?**

Copy `mt7601u.bin` into `/lib/firmware/updates/`, keeping the original path untouched, then unplug and replug the adapter. The kernel confirms a cold load by polling mailbox register 0x0730 for 1 and emitting "Firmware running!" through dynamic debug. Run `modinfo -F firmware mt7601u` to see which filename the kernel requests.

**What throughput can I expect from an open-firmware MT7601U in access point mode?**

In practice you will see 40 to 70 Mbps of TCP throughput in a quiet band, and much less in a flat full of neighbours. The radio is one spatial stream, 2.4 GHz only, with a 150 Mbps PHY at 40 MHz and short guard interval, or 72 Mbps at 20 MHz, behind USB 2.0.

**What is the difference between mt7601u.bin and mt7601u-verbose.bin?**

`mt7601u.bin` carries binary calibration and runtime events, while `mt7601u-verbose.bin` carries human-readable calibration records. The verbose image prints the calibration records the vendor kept to itself, which helps when diagnosing a dongle that associates slowly and stays there. Diff the two images before installing either.

## Sources

- [GitHub - matu6968/open-mt7601u-fw: The firmware for MediaTek MT7601U USB NICs ·](https://github.com/matu6968/open-mt7601u-fw)
- [Open source firmware for MediaTek MT7601U USB WiFi cards | Hacker News](https://news.ycombinator.com/item?id=50788025)
- [matu6968/open-mt7601u-fw — GitHub trending stats & insights | Trendshift](https://trendshift.io/repositories/400186)
