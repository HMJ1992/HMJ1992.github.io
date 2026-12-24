---
title: "AMD HDMI 2.1 Is On by Default in Linux 7.4 and How to Verify It"
date: 2026-12-21 09:35:16
updated: 2026-12-21 09:35:16
tags:
  - linux
  - gpu
  - hardware
categories:
  - Hardware
keywords: "linux, gpu, hardware, amd hdmi 2 1 is on by default in linux 7 4 and how to verify it"
description: "Linux 7.4 ships with Fixed Rate Link, VRR and ALLM over HDMI 2.1 on for amdgpu, which changes what a Radeon card trains a 4K panel to and leaves no module parameter to turn it back off."
cover: /img/covers/da1a166f.webp
abbrlink: "da1a166f"
---
AMD's HDMI 2.1 support stopped sitting behind a disabled-by-default flag on December 20, when Linux 7.4 was tagged with Fixed Rate Link, variable refresh rate and auto low latency mode enabled by default in [the amdgpu driver](/posts/2bd737dc/). Phoronix covered the release the same day and called it the final kernel of 2026; the long-term branch for the year had not been named, and Greg Kroah-Hartman had previously suggested 7.3 would be the one.

The short version for anyone driving a 4K or 1440p high-refresh panel over HDMI from a Radeon card or an AMD APU: the driver now picks the faster link when the display and the cable support it, instead of starting from the older signalling rates. Phoronix reported that HDMI 2.1 Fixed Rate Link support reached amdgpu in Linux 7.2 but shipped disabled, held back until the variable refresh work was finished. The 7.4 merge brought FreeSync, VRR and auto low latency mode over HDMI 2.1 and flipped the default.

## What turning it on by default actually changes

Nothing in the boot command line. The amdgpu module-parameter documentation lists settings for VRAM limits, display core, power features and RAS, but nothing for HDMI 2.1 or FRL, and the enablement is compiled into the driver as the default rather than exposed as a switch. That matters for support: if a panel behaves badly after an upgrade, there is no amdgpu.hdmi21=0 line to add. Reverting means booting [the previous kernel](/posts/b58acc25/).

At the electrical level the difference is the lane encoding. An HDMI 2.0 link runs TMDS at 18 Gbps raw and encodes 8 bits into 10, leaving 14.4 Gbps for video. HDMI 2.1 adds Fixed Rate Link, four lanes at 3, 6, 8, 10 or 12 Gbps each for a maximum of 48 Gbps raw, encoded 16 bits into 18. The useful payload at the top rate is 42.67 Gbps, and the lane rate can be stepped down to whatever the cable and display negotiate.

## How much bandwidth each mode needs

The table below is arithmetic on active pixels (horizontal × vertical × refresh × bits per pixel), with the 16b/18b overhead added where FRL applies. Blanking intervals add a few percent on top of each number, so treat the link requirement as a floor rather than an exact figure. Every value in the right-hand columns is derived, not a measurement from a specific monitor.

| Mode (4:4:4 unless noted) | Bits per pixel | Active pixel rate | Link payload at 16b/18b | Fits TMDS at 14.4 Gbps | Fits FRL |
| --- | --- | --- | --- | --- | --- |
| 3840 × 2160 at 60 Hz, 8-bit | 24 | 11.94 Gbps | 13.43 Gbps | yes | yes |
| 3840 × 2160 at 60 Hz, 10-bit | 30 | 14.93 Gbps | 16.80 Gbps | no | yes |
| 3840 × 2160 at 120 Hz, 10-bit | 30 | 29.86 Gbps | 33.59 Gbps | no | yes |
| 3840 × 2160 at 120 Hz, 8-bit 4:2:0 | 12 | 11.94 Gbps | 13.43 Gbps | yes | yes |

The third row is the case the feature exists for. 4K at 120 Hz in 10-bit RGB needs about 33.6 Gbps of payload, which no TMDS link can carry. The 4K60 10-bit 4:4:4 mode needed 16.8 Gbps, also over the 14.4 Gbps ceiling, which is why 10-bit 4K usually arrived at 60 Hz with 4:2:2 or 4:2:0 subsampling. Dropping the 120 Hz case to 4:2:0 falls back under the TMDS limit, which is why those screens often worked before 7.4 with visibly softer text.

## Read the connector before assuming you have it

The kernel exposes enough to tell what a link actually negotiated, and it is faster to look than to guess from the box the monitor came in.

```
ls /sys/class/drm/
cat /sys/class/drm/card*-HDMI-A-*/status
cat /sys/class/drm/card*-HDMI-A-*/enabled
sudo modetest -M amdgpu -c | grep -i -A 40 hdmi
sudo edid-decode /sys/class/drm/card*-HDMI-A-1/edid | grep -iE "HDMI|FRL|Rate"
```

The status file reads connected or disconnected, and enabled says whether the output is in use. modetest, part of libdrm, prints each connector's modelines; a 3840x2160 line at a refresh above 60 is the sign the modes survived the link. edid-decode reads the display's extended data blocks and reports the HDMI Forum block, including the maximum FRL rate the display advertises. If there is no HDMI Forum block, no kernel change will give you FRL on that panel, and an Ultra High Speed cable rated for 48 Gbps is the other half of the requirement.

One caveat on modetest and drm_info: they report what the kernel offers and what is current, not the electrical training result. A mode listed at 4K120 means the driver believes it can drive it; the test is putting pixels through it for an hour.

## The tag exists before the tarball does

On the morning of December 21, the v7.4 tag in Linus Torvalds's tree is dated December 20, while the kernel.org releases feed still lists 7.4-rc7 as mainline and 7.3.10 as the latest stable release, and the 7.4 ChangeLog under cdn.kernel.org returns 404. That gap is normal for the hours between a tag and the archive copies, and it decides who can install the kernel today.

Distribution packages and the mainline build services have to wait for the tarball. If you are on a distribution kernel, the HDMI change arrives when that distribution rebases onto 7.4, not from a package version bump inside 7.3. A mainline build is the fast path, with two costs: it is unsigned, so Secure Boot machines need the key enrolled or Secure Boot off, and any out-of-tree module needs rebuilding against the new headers.

```
uname -r
apt-cache policy linux-image-generic
dnf list --showduplicates kernel
pacman -Si linux
```

Run the appropriate line first and read the version. Building a kernel to get a feature your distribution has not released yet is only worth it if the panel is the reason you are upgrading. If it is, the source path is the same on every distribution:

```
curl -O https://cdn.kernel.org/pub/linux/kernel/v7.x/linux-7.4.tar.xz
tar xf linux-7.4.tar.xz && cd linux-7.4
make olddefconfig
make -j"$(nproc)"
sudo make modules_install
sudo make install
```

That needs a compiler, bison, flex, bc, libssl-dev and libelf-dev on the build machine, and it needs a way back in if the new kernel does not boot: a serial console, a second machine on the network, or a live USB. make olddefconfig keeps the running kernel's configuration as the starting point, which is what you want on a desktop that already boots.

## What else 7.4 changed, and the long-term branch question

The display work is one item on a longer list for this release. Phoronix's overview also lists the AMD IOMMU PerfOpt fast path for APUs, further Btrfs performance work, initial support for Apple M4 and A18 Pro that only boots to a console, a device tree for Valve's Steam Frame headset, more Snapdragon X2 laptop device trees, driver support for Switch 2 controllers and more Zen 6 client enablement. The release is close to 42 million lines, and Phoronix's comparison of long-term kernels put 7.4 at a 24 percent geometric mean improvement over 5.10 at 83 percent of the CPU power; those are the site's benchmark numbers on its own workload, not a figure to expect on yours.

The branch question matters more than the feature list. The Phoronix release report says the 2026 long-term kernel had still not been declared, with Greg Kroah-Hartman having suggested 7.3 would take that role. If that holds, 7.4 is a short-lived branch, and new enablement of this size is not the kind of change stable trees backport. A machine that follows one kernel for a year gets HDMI 2.1 when its distribution moves to 7.4 or later, or not at all on a 7.3-based kernel.

## When the link fails after the upgrade

A panel that drops to 1920x1080, flashes to black, or refuses to wake after an upgrade is showing you the new default failing over. Start with the kernel log for the boot that has the problem, then force a lower mode through the boot command line while you diagnose, using the video parameter that the kernel command-line documentation describes as connector:resolution@refresh plus flags.

```
dmesg -T --level=err,warn | grep -iE "amdgpu|drm|hdmi"
journalctl -k -b 0 | grep -i amdgpu
cat /proc/cmdline
```

To pin the output to a conservative mode for the next boot, add `video=HDMI-A-1:3840x2160@60` to the kernel arguments in your bootloader. That leaves the driver in place and tests whether the failure is in the high-rate link rather than anywhere else in the display stack. If the panel is happy at 60 Hz and unhappy at 120, the cable and the display's FRL support are the next two things to check, with edid-decode and a known Ultra High Speed cable.

Boot the previous kernel to recover, and make that the default until the issue is understood:

```
rpm -q kernel
ls -1 /boot/vmlinuz-*
sudo grubby --default-kernel
```

On Fedora or RHEL, grubby --set-default with the older vmlinuz path selects that entry; on Debian and Ubuntu, pick the older kernel under Advanced options in the GRUB menu. Save the kernel log from the failing boot: the connector's link training messages and the edid-decode output are what an amdgpu report needs, and without them the only available fix is to keep booting the older kernel.

## Sources

- [Linux v7.4 tag](https://git.kernel.org/pub/scm/linux/kernel/git/torvalds/linux.git/refs/tags/v7.4)
- [The Linux Kernel Archives](https://www.kernel.org/)
- [amdgpu module parameters](https://docs.kernel.org/gpu/amdgpu/module-parameters.html)
- [Linux kernel command-line parameters](https://docs.kernel.org/admin-guide/kernel-parameters.html)
- [HDMI specification overview](https://www.hdmi.org/spec/index)
- [edid-decode](https://git.linuxtv.org/edid-decode.git/about/)

## FAQ

**Does AMD HDMI 2.1 work by default in Linux 7.4?**

Yes. Linux 7.4 was tagged on December 20 with Fixed Rate Link, variable refresh rate and auto low latency mode enabled by default in the amdgpu driver. The driver now picks the faster link when the display and cable support it instead of starting from older signalling rates.

**Can I disable HDMI 2.1 with an amdgpu module parameter?**

No. The amdgpu module-parameter documentation lists settings for VRAM limits, display core, power features and RAS, but nothing for HDMI 2.1 or FRL. The enablement is compiled into the driver as the default, so reverting means booting the previous kernel.

**How do I check whether my HDMI link negotiated FRL?**

Read the connector in sysfs and decode the display's EDID. The status file reads connected or disconnected, and edid-decode reports the HDMI Forum block including the maximum FRL rate the display advertises. If there is no HDMI Forum block, no kernel change will give you FRL on that panel.

**Why did my display drop to 1920x1080 or go black after upgrading?**

The new default is failing over on your link. Pin the output to a conservative mode by adding `video=HDMI-A-1:3840x2160@60` to the kernel arguments, which tests whether the failure is in the high-rate link. If the panel is happy at 60 Hz and unhappy at 120, check the cable and the display's FRL support next.

**Do I need to build the kernel myself to get this?**

Only if your distribution has not rebased onto 7.4 yet. Distribution packages and mainline build services have to wait for the tarball, and the change arrives when your distribution rebases onto 7.4, not from a package version bump inside 7.3. A mainline build is the fast path, but it is unsigned and out-of-tree modules need rebuilding.
