---
title: "Where Nouveau and NVK Still Trail the NVIDIA Driver in 2026"
date: 2026-12-31 09:23:27
updated: 2026-12-31 09:23:27
tags:
  - linux
  - gpu
categories:
  - Hardware
keywords: "NVK, NVIDIA, Mesa, linux, gpu, where nouveau and nvk still trail the nvidia driver in 2026"
description: "Nouveau and Mesa NVK reach 59 to 61 percent of NVIDIA's R620 driver in Phoronix's year-end comparison, with the gap in power management and ray tracing rather than Vulkan conformance."
cover: /img/covers/6a9a04ab.webp
abbrlink: "6a9a04ab"
---
Phoronix closed out 2026 with a two-card comparison that puts the upstream Nouveau kernel driver plus Mesa's NVK Vulkan driver at 61 percent of NVIDIA's R620 stack on a GeForce RTX 4080 and 59 percent on an RTX 5080. The review, published 30 December by Michael Larabel, ran Linux 7.4 with Mesa 26.3.2 stable against NVIDIA 620.73.04.

Those percentages are geometric means across the review's gaming and graphics benchmarks rather than a single score. One test in the set, GPUScore Breaking Limit, would not start on the open stack at all, whether ray tracing was on or off. That detail describes the result better than the average does: a driver that scores in the high fifties on the tests it runs and refuses to launch one of them is not uniformly slower, it has holes.

NVK is also no longer the experimental corner of Mesa. Mesa's documentation calls it a conformant Vulkan 1.4 implementation for every officially supported GPU, spanning Kepler through Ada and the consumer Blackwell parts. Since Mesa 25.1, Turing and newer cards get NVK with Zink as their OpenGL implementation by default instead of the old Nouveau GL driver, and that pairing is conformant OpenGL 4.6. Whatever separates the two stacks in the benchmark charts, conformance is no longer part of it.

## What the year-end comparison actually measured

| Card | Open stack tested | NVIDIA stack tested | Geometric mean |
| --- | --- | --- | --- |
| GeForce RTX 4080 | Nouveau on Linux 7.4 + Mesa 26.3.2 | NVIDIA 620.73.04 | 61% of the NVIDIA result |
| GeForce RTX 5080 | Nouveau on Linux 7.4 + Mesa 26.3.2 | NVIDIA 620.73.04 | 59% of the NVIDIA result |

The kernel side was Linux 7.4, so the numbers include whatever Nouveau gained across the 7.x series, and the Mesa side was 26.3.2, a bug-fix release dated 9 December 2026. On the proprietary side, 620.73.04 is named in the review as the latest driver release at test time. The same review notes that the Rust-based Nova kernel driver is still being brought up and is not usable for end users, so none of these figures involve it, and the out-of-tree NVDRIVER was left out because display support was not working.

One more caveat sits in the last page of the review: the closing paragraph expects Vulkan ray tracing support in NVK to come together in 2027, which is a polite way of saying it is not there for these tests. That lines up with Breaking Limit failing to launch even with ray tracing disabled.

## The kernel and Mesa floor before NVK enumerates your card

Mesa's own documentation gives the kernel floor as Linux 6.6. ArchWiki, which tracks packaging rather than source requirements, asks for kernel 6.7 or newer and Mesa 24.1 or newer. On a rolling distribution the one-version difference rarely binds, but on an LTS kernel it decides whether the card is visible at all.

| Requirement | Value | Where it comes from |
| --- | --- | --- |
| Linux kernel | 6.6 minimum | Mesa NVK documentation |
| Linux kernel | 6.7 or newer | ArchWiki Nouveau page |
| Mesa | 24.1 or newer | ArchWiki Nouveau page |
| Vulkan API | 1.4, conformant | Mesa NVK documentation |
| OpenGL | 4.6 through NVK plus Zink | Mesa NVK documentation |
| Hardware range | Kepler through Ada, plus consumer Blackwell | Mesa NVK documentation |

The packaging side is where most failed switches actually go wrong. ArchWiki's checklist starts by removing the proprietary userspace before NVK will take over: nvidia-open, nvidia-open-lts, nvidia-beta, nvidia-settings, nvidia-utils and egl-wayland, plus their lib32 and DKMS variants. It also warns that GPU switching tools of the kind that blacklist modules will interfere, and that a hybrid laptop needs to have no nouveau blacklist entry sitting in /etc/modprobe.d.

On Arch and its derivatives the sequence looks like this, dropping any package that is not installed:

```bash
sudo pacman -Rns nvidia-open nvidia-utils nvidia-settings egl-wayland
sudo pacman -Rns lib32-nvidia-utils lib32-nvidia-settings
sudo pacman -S vulkan-nouveau
sudo reboot
```

ArchWiki attaches its own warning to that paragraph, and it is worth taking at face value: NVK is still a work in progress, regressions should be expected, and anything that ran on the proprietary driver may run worse or not at all. If games are the main workload, the wiki's advice is to stay on NVIDIA's driver.

## Checking which driver is actually answering

Three commands settle most arguments about whether NVK is in use, and each answers a different layer of the stack.

```bash
lspci -k -d ::03xx
lsmod | grep -E '^(nouveau|nvidia)'
vulkaninfo --summary | grep -iE 'deviceName|driverName|driverInfo'
cat /sys/module/nvidia_drm/parameters/modeset
```

| What the output shows | What it means |
| --- | --- |
| Kernel driver in use: nouveau | the kernel side is bound to Nouveau; the Vulkan layer is where NVK would appear |
| Kernel driver in use: nvidia | the proprietary module holds the card, so the Vulkan device comes from NVIDIA's driver |
| A GPU name with (NVK GA107) or similar in parentheses | the form ArchWiki's example output uses for an NVK device |
| modeset prints N | DRM kernel mode setting is off, which breaks Wayland compositors; ArchWiki notes nvidia-utils 560.35.03-5 and later ship it enabled by default |
| modeset prints Y | KMS is on and the value is what the wiki expects |

The lspci call needs the PCI class filter to avoid listing every other device on the bus, and `lspci -k -d ::03xx` is the exact invocation ArchWiki uses for identifying the card family. If the kernel driver line still says nvidia after installing vulkan-nouveau, the module is being loaded earlier than userspace can stop it, which is what the modprobe blacklist check and the xorg configuration section of the wiki are for.

## Where the missing clocks come from

ArchWiki is blunt about the single largest cause of slow Nouveau numbers: the lack of proper [power management](/posts/3a81017a/) means most cards sit in a lower power state with [lower clocks](/posts/a75160f1/) while in use. That is a design gap, not a configuration mistake on the user's side, and it explains why the gap in the benchmark charts is not spread evenly across workloads.

GPU reclocking support exists in an experimental form for some cards and is exposed through a debugfs interface. It is not available on the cards that matter most for these comparisons:

| GPU generation | pstate debugfs interface | Manual clock control |
| --- | --- | --- |
| Kepler and earlier | Present at /sys/kernel/debug/dri/N/pstate | Experimental, writable |
| Turing and newer | Not available | No interface exposed |

```bash
sudo cat /sys/kernel/debug/dri/0/pstate
```

The wiki notes that the last line of that file is the current setting and that writing to it forces a state, then warns that doing so may hang the system, corrupt data or overheat the card. On a Turing or newer card the file simply will not exist, and that is expected rather than a sign of a broken installation.

## Debug switches worth knowing before you file a bug

Mesa documents four environment variables specific to NVK. They are diagnostic switches, not performance flags, but they change what the driver prints and how it allocates, which is useful when a benchmark refuses to start.

| Variable | Documented values | Effect |
| --- | --- | --- |
| NVK_DEBUG | push, push_sync, zero_memory, trash_memory, vm, no_cbuf, edb_bview, gart, coherent, no_compression | gart forces all memory into system RAM, no_compression disables image compression, push dumps every push buffer on submit and needs push_sync to also be set |
| NAK_DEBUG | print, serial, spill, annotate | NVK's shader compiler backend: print shader stages, force serial instruction execution, force a minimal general purpose register file, add annotation instructions |
| NVK_EXPERIMENTAL | dlss, dlss_backwards_compat, video | enables DLSS when precompiled support exists for the GPU, allows older DLSS bytecode, enables video support |
| NVK_I_WANT_A_BROKEN_VULKAN_DRIVER | 1 or true | enumerates every Kepler and later GPU, including ones with poorly tested or broken support; the documentation marks it for developer use only |

```bash
NVK_DEBUG=gart vulkaninfo --summary
NAK_DEBUG=serial,print ./your-vulkan-app 2> nvk-shader-log.txt
```

The gart flag is the one that answers a specific class of question: if a crash disappears when everything is allocated from system RAM, the problem is in video memory handling rather than in the shader compiler. The last variable is the one to keep away from a working desktop, since it exists to make the driver claim hardware it does not support.

## What would close the rest of the gap

Two things in the review's own text point at where the remaining forty percent sits. The first is the absent ray tracing path in NVK, which the review treats as a 2027 item and which already costs a whole benchmark. The second is Nova, the Rust kernel driver, which is being brought up but is not ready for users.

Mesa's 26.3.2 release notes from 9 December show a different kind of work, the slow kind: the NVIDIA-related fixes in that release include an NVK bug where copying a buffer to an R8 image was broken on Kepler, and a Nouveau fix for a push buffer dump that segfaulted after ENODEV. Kepler, a generation NVIDIA itself stopped supporting, still receives patches, which is a fair proxy for how much scaffolding the open stack is carrying.

NVIDIA's own open-source work in the same week went somewhere else entirely. The company quietly open-sourced vk_video_vapi, a VA-API implementation built on top of Vulkan Video, with the code under the nvpro-samples vk_video_samples repository. It supports FFmpeg and Chromium through libva, needs a Vulkan driver exposing the video queue and decode queue extensions, and targets decode, encode and video processing rather than 3D. Video acceleration has been the proprietary stack's least contested area, so this does not move the 59 to 61 percent figures, but it does mean the driver situation on Linux is being worked from both ends.

## Five minutes of checking before you remove a package

Uninstalling nvidia-utils is the one step in this article that is awkward to undo in the middle of an evening, and the numbers above only transfer to a machine that matches the test setup. Record three things first, because once the proprietary userspace is gone the comparison cannot be rerun on that box without reinstalling it:

```bash
lspci -k -d ::03xx | grep -E 'VGA|3D|Kernel driver'
vulkaninfo --summary | grep -iE 'driverName|deviceName|apiVersion'
uname -r; vulkaninfo --summary | grep -m1 apiVersion
```

Then decide against a threshold rather than a feeling. A Turing or newer card on kernel 6.7 or later with Mesa 24.1 or later that still shows NVK in vulkaninfo is inside the band Phoronix measured, and the 59 to 61 percent figure is the one to plan around. A card that never appears in vulkaninfo at all, or appears only with NVK_I_WANT_A_BROKEN_VULKAN_DRIVER set, is outside the tested range, and Mesa's own supported list is the place to check why before blaming the kernel version.

If the answer is that the card qualifies and the workload is a browser and a terminal, the switch costs one reboot and the commands above are the verification. If the workload includes ray tracing or a game that failed to launch, the same commands will show a working driver sitting at the same numbers, and ArchWiki's advice to wait for it to mature is the honest resolution until the 2027 items land.

## Sources

- [Open-Source Nouveau + NVK Around 60% The Performance Of NVIDIA's Driver For 2026](https://www.phoronix.com/review/nvidia-nouveau-eoy2026)
- [NVK - The Mesa 3D Graphics Library documentation](https://docs.mesa3d.org/drivers/nvk.html)
- [Nouveau - ArchWiki](https://wiki.archlinux.org/title/Nouveau)
- [Mesa 26.3.2 Release Notes](https://docs.mesa3d.org/relnotes/26.3.2.html)
- [NVIDIA Develops Open-Source VA-API Driver Built Atop Vulkan Video](https://www.phoronix.com/news/NVIDIA-VA-API-On-Vulkan)
- [VA-API on Vulkan Video driver - nvpro-samples/vk_video_samples](https://github.com/nvpro-samples/vk_video_samples/tree/vaapi-vulkan_drv_video/vk_video_vaapi)

## FAQ

**What percentage of NVIDIA's driver performance does NVK reach on an RTX 4080 and RTX 5080?**

Phoronix's year-end 2026 comparison put Nouveau with NVK at 61 percent of NVIDIA's R620 stack on a GeForce RTX 4080 and 59 percent on an RTX 5080. Those figures are geometric means across the review's gaming and graphics benchmarks, not a single score. The open stack was tested on Linux 7.4 with Mesa 26.3.2 against NVIDIA 620.73.04.

**Why did GPUScore Breaking Limit fail to launch on NVK?**

Breaking Limit would not start on the open stack at all, whether ray tracing was enabled or disabled. The review expects Vulkan ray tracing support in NVK to come together in 2027, which lines up with the launch failure occurring even with ray tracing off. The article treats this as evidence that the driver has holes rather than being uniformly slower.

**What kernel and Mesa versions do I need for NVK?**

Mesa's NVK documentation gives the kernel floor as Linux 6.6, while ArchWiki asks for kernel 6.7 or newer and Mesa 24.1 or newer. On a rolling distribution the one-version difference rarely binds, but on an LTS kernel it decides whether the card is visible at all. NVK is documented as a conformant Vulkan 1.4 implementation.

**Why is Nouveau slower than the NVIDIA driver on Turing and newer cards?**

ArchWiki names the lack of proper power management as the single largest cause: most cards sit in a lower power state with lower clocks while in use. That is a design gap, not a configuration mistake. GPU reclocking exists in experimental form for some cards via a debugfs pstate interface, but Turing and newer cards expose no such interface at all.

**How do I check whether NVK is actually being used?**

Run `lspci -k -d ::03xx` and check the "Kernel driver in use" line: nouveau means the kernel side is bound to Nouveau, while nvidia means the proprietary module holds the card. Then run `vulkaninfo --summary` and look for a GPU name with "(NVK GA107)" or similar in parentheses. If the kernel driver line still says nvidia after installing vulkan-nouveau, the module is loading earlier than userspace can stop it.
