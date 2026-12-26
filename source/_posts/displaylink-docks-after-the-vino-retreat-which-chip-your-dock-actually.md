---
title: "DisplayLink Docks After the Vino Retreat: Which Chip Your Dock Actually Uses"
date: 2026-12-06 10:09:37
updated: 2026-12-06 10:09:37
tags:
  - linux
categories:
  - Hardware
keywords: "displaylink, linux, docks, displaylink docks after the vino retreat which chip your dock actually"
description: "Synaptics pushed back on the open Vino driver and the source is now partly redacted, which makes the evdi module a dependency worth auditing by USB vendor ID"
cover: /img/covers/820077b8.webp
abbrlink: 820077b8
---
*

Synaptics has been sending legal threats over Vino, the reverse-engineered open-source Rust driver for modern DisplayLink hardware, and the driver's source is now partly redacted, per Phoronix. The practical consequence is small today and structural tomorrow: DisplayLink docks on Linux still run on the proprietary `evdi` module, and the only way to avoid that dependency is to stop buying docks that use it.

DisplayLink is easy to misunderstand because [the cable looks like every other cable](/posts/af2bdd88/). A DisplayLink dock carries a compressed, encoded video stream over plain USB data lines and decompresses it in a chip inside the dock. A USB-C dock with DisplayPort alt mode carries actual DisplayPort lanes over the same connector. They cost similar amounts, they look similar, and they behave very differently on a kernel upgrade.

The Vino story is a reminder that the difference is enforced by law as well as by silicon. It is also a good excuse to audit which of your docks is which.

## Three mechanisms wearing the same connector

| Dock class | What travels on the wire | Linux path | Latency and limits |
|---|---|---|---|
| DisplayPort alt mode | Native DP lanes, 2 or 4 | amdgpu/i915/xe, no extra module | Full rate, DSC optional, monitor behaves normally |
| Thunderbolt / USB4 | PCIe + DP tunnels | thunderbolt driver, then DP | Full rate, hotplug quirks, expensive |
| DisplayLink | Compressed frames over USB 3 | `evdi` + proprietary userspace | 5 Gbit/s link, CPU cost, tearing under load |
| USB-C "video" without alt mode | Usually DisplayLink inside | same as above | Marketing hides it |

The tell is the chip, and the chip has a vendor ID. DisplayLink devices enumerate as `17e9` and that ID is visible in one command.

```bash
# every DisplayLink chip on the bus
lsusb -d 17e9: -v 2>/dev/null | grep -E "idVendor|idProduct|iProduct"

# is the evdi module loaded, and from where
lsmod | grep evdi
modinfo evdi | grep -E "^filename|^version|^vermagic"

# what the kernel said when the dock was plugged in
dmesg | grep -iE "evdi|displaylink|usb .*new (high|super)" | tail -20
```

If `lsusb -d 17e9:` returns nothing and the monitor lights up, you have alt mode or Thunderbolt, and you can stop reading about DisplayLink entirely. If it returns a device, everything downstream depends on a module that is not in mainline and a user-space service that talks to it.

## Why evdi is the weak link

`evdi` is a virtual display kernel module maintained outside the kernel tree. It has to be rebuilt for every kernel version, which means it is rebuilt by DKMS on your machine, and every kernel upgrade is a chance for the rebuild to fail silently. The failure mode is friendly: the desktop comes up, the internal panel works, and the externals are simply absent, with a single line in the journal that says the module failed to build against headers.

| Failure | Symptom | Check |
|---|---|---|
| DKMS rebuild failed | Dock dark after kernel upgrade | `dkms status`, `journalctl -u dkms` |
| Module built, firmware mismatch | Flicker or wrong resolution | `dmesg`, `modinfo evdi` |
| Userspace service not running | Dock detected, no output | `systemctl status displaylink` |
| USB link trained at 2.0 | 1080p only, heavy CPU | `lsusb -t` shows 480M |

The 480M row is worth recognising. A DisplayLink dock plugged into a USB 2.0 port still works, at a fraction of the bandwidth, and it will look like the dock is broken rather than the port being wrong.

## The arithmetic that decides whether it is acceptable

USB 3.2 Gen 1 gives 5 Gbit/s on the wire and about 4 Gbit/s of usable payload after 8b/10b encoding. DisplayPort alt mode with four lanes at HBR3 gives 25.92 Gbit/s raw, enough for 4K60 8-bit RGB without compression. DisplayLink closes the gap with compression and frame differencing, which works well on a static spreadsheet and badly on a video.

The CPU cost lands on your cores, not the dock. A single 4K60 stream through DisplayLink typically shows up as a measurable share of one core in a top-level monitor, and two 4K streams will show up as more than one core. Measure it rather than trusting a number from a review:

```bash
# CPU time consumed by the displaylink service over 30 seconds of scrolling
pid=$(pgrep -f DisplayLinkManager | head -1)
a=$(awk '{print $14+$15}' /proc/$pid/stat)
sleep 30
b=$(awk '{print $14+$15}' /proc/$pid/stat)
echo "$(( (b-a) )) ticks over 30s, $(( (b-a)*100/30/$(getconf CLK_TCK) ))% of one core"
```

The bandwidth story also explains the artifacts people blame on drivers. A compressed stream that cannot keep up drops frames rather than slowing the cursor, so a busy DisplayLink link looks like [stutter, then like a tearing band](/posts/3a81017a/), then like a monitor that turned itself off for a second. None of those are the GPU. If the same panel is clean on a native port and stutters on the dock, the link is saturated and the fix is bandwidth, not a config file.

Under 3% is fine for an office monitor. Above 10% on an idle desktop, something is redrawing continuously and the dock is not the problem.

## What the Vino episode changes

Vino mattered because it was the first credible attempt to talk to modern DisplayLink chips [without the vendor's binary blob](/posts/b58acc25/), written in Rust and, notably, partly written with AI assistance. A working open driver would have meant a mainline-able path and no DKMS. Synaptics' position is that it holds rights over the interface, and the project has removed the parts that drew the letters.

For a buyer, the lesson is to treat DisplayLink as a compatibility tax and price it in. For someone already holding the hardware, the lesson is that the module is a dependency like any other: pin it, monitor it, and know the recovery path.

Recovery is three commands, and you want them in a note before you need them:

```bash
sudo dkms autoinstall
sudo modprobe -r evdi && sudo modprobe evdi
sudo systemctl restart displaylink
```

If `dkms autoinstall` fails against the running kernel, the fix is the kernel headers package for that exact version, not a reboot. Rebooting with a half-built module is how a working dock becomes a working dock that no longer works, and it is worth a two-minute check before you walk away from an upgrade.

## Buying the next dock

Sort the market by mechanism before price. A dock that advertises USB-C, HDMI, and "works with any laptop" and costs a third of the Thunderbolt equivalent is almost always DisplayLink inside. Check the spec sheet for the words "DisplayLink" or "DL" and a model number, and check whether the host port is labelled USB-C 3.2 or Thunderbolt. If the vendor will not say, the chip ID will tell you after it arrives.

One more check before buying: resolution and refresh are negotiated per monitor, and a dock that drives one 4K60 panel fine may cap a second at 30 Hz because the compressed link is shared. The spec sheet will list a maximum, and the maximum is for one display. Two displays halve the budget, three quarter it, and a laptop panel plus two externals is the configuration where cheap docks visibly fall apart.

For a desktop that stays on one kernel for months, DisplayLink is acceptable and cheap. For a laptop that takes rolling kernel updates, paying for alt mode or Thunderbolt removes a whole class of Monday morning failures, and it is the only version of this decision that does not depend on a module built by a stranger on your behalf.

## FAQ

**How can I tell if my dock uses DisplayLink?**

Run `lsusb -d 17e9:` — DisplayLink devices enumerate under vendor ID `17e9`. If the command returns nothing and your monitor still lights up, the dock uses DisplayPort alt mode or Thunderbolt instead. If it returns a device, the dock depends on the `evdi` module and proprietary userspace.

**Why does my dock stop working after a kernel upgrade?**

`evdi` is maintained outside the kernel tree and must be rebuilt against every kernel version, usually by DKMS. When that rebuild fails, the desktop still comes up and the internal panel works, but external monitors are simply absent. Check `dkms status` and `journalctl -u dkms` to confirm the rebuild failed.

**What does it mean if my DisplayLink monitor is limited to 1080p?**

The dock likely trained at USB 2.0, which caps the link at 480M. A DisplayLink dock in a USB 2.0 port still works, but at a fraction of the bandwidth, and it looks like a broken dock rather than a wrong port. `lsusb -t` showing 480M confirms it.

**Why does video stutter or tear on a DisplayLink dock but not on a native port?**

USB 3.2 Gen 1 gives 5 Gbit/s on the wire, far below the 25.92 Gbit/s raw of four-lane DisplayPort HBR3, so DisplayLink closes the gap with compression and frame differencing. When the compressed stream cannot keep up, it drops frames rather than slowing the cursor. If the same panel is clean on a native port, the link is saturated and the fix is bandwidth.

**How much CPU does a DisplayLink dock use?**

The CPU cost lands on your cores, not the dock. A single 4K60 stream typically shows a measurable share of one core, and two 4K streams more than one core. Under 3% is fine for an office monitor; above 10% on an idle desktop, something is redrawing continuously rather than the dock being at fault.

## Sources

- [GitHub - DisplayLink/evdi: Extensible Virtual Display Interface · GitHub](https://github.com/DisplayLink/evdi)
- [DisplayLink GPU Agnostic Display Solutions](https://www.synaptics.com/products/displaylink-graphics)
