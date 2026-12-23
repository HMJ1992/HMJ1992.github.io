---
title: "Checking for Working CXL Memory on a Linux Host"
date: 2026-12-16 09:28:01
updated: 2026-12-16 09:28:01
tags:
  - hardware
categories:
  - Hardware
keywords: "CXL, Linux kernel, server memory, PCIe, checking for working cxl memory on a linux host"
description: "A CXL-ready slot can still refuse to carry memory. Three firmware and sysfs checks that separate a working expander from a wasted purchase."
cover: /img/covers/3a7abb88.webp
abbrlink: "3a7abb88"
---
A sixteen-lane Gen5 slot can train, pass a burn-in suite, and still be unable to carry a single CXL.mem transaction. Phil Pokorny, CTO of Penguin Solutions, said on a panel at SC26 that many slots inside servers are "not actually CXL capable", because PCIe switch chips sitting between the processor and the slot block the protocol. Tom's Hardware reported that remark on 15 December in its survey of which CXL products are truly shipping, and it is the most useful sentence in the piece, because the only CXL platform you can test is the one in your own rack.

Before ordering an expander card, work out which of the three CXL modes your platform can even reach. Expansion adds memory to one server through an add-in card or a module and needs no coordination software. Pooling lets several servers draw slices from one box of memory, and needs a switch or a multi-port controller plus allocation software. Sharing lets several hosts read and write the same memory with coherence maintained across machines, and needs hardware that is not in volume production yet.

On the evidence collected by Tom's Hardware, only expansion is in production. Meta runs its own CXL 2.0 expander, an ASIC called Vistara, to pair DDR4 pulled from retired servers with DDR5-only machines; a node carries 768GB of DDR5-6400 in the DIMM slots plus 256GB of DDR4-2400 over CXL. Micron's CZ120 module and Marvell's Structera X expanders ship to hyperscalers, and Microsoft's Azure Mv4 with CXL has been in private preview since 16 November. Pooling has one confirmed deployment, Alibaba Cloud's PolarCXLMem behind PolarDB for MySQL, in limited release at 10TB pools; PNNL's Crete is a testbed, not a product. Sharing exists as a result from UT Arlington and Intel Labs shown at SC26, where four Xeon hosts sharing one pool through a switch spent 3 to 5 microseconds per lock, which the authors place roughly an order of magnitude above a local hardware spin lock.

## Firmware carves the window before Linux sees a device

Linux does not invent CXL address space; the firmware describes it and the kernel validates it. The [kernel documentation](/posts/a814cda8/) traces the chain: the CEDT, the CXL Early Discovery Table, carries CHBS records for host bridges and CFMWS records for fixed memory windows, SRAT gives those windows a proximity domain, and the ACPI0017 root object marks the CXL hierarchy. The window also appears in the EFI memory map with the EFI_MEMORY_SP attribute, which soft-reserves it so the page allocator does not claim it before the CXL driver has had a look. That path is built with CONFIG_EFI_SOFT_RESERVE and can be disabled at boot with the nosoftreserve parameter.

If the firmware skipped any of that, no amount of module loading will produce memory. Start at the top of the stack:

```bash
# CXL root object and host bridges as the firmware described them
ls /sys/bus/acpi/devices/ | grep -E 'ACPI001[67]'

# what the kernel made of them at boot
dmesg | grep -iE 'cxl|soft reserve'

# decode the CEDT, if acpica-tools is installed
acpidump -b -n CEDT && iasl -d cedt.dat
```

An empty first line is the answer to your question, and the answer is no. A root object with no host bridge beside it is nearly as bad: the firmware advertised CXL support but configured no window behind it, which is a BIOS setting problem rather than a driver problem. The decoded CEDT then shows the window base addresses and sizes the platform is willing to hand out, and whether any of them name more than one target host bridge.

## Reading the fabric through sysfs

Once the root exists, the driver builds a tree of ports, decoders, memory devices and regions under /sys/bus/cxl/devices/, and every object carries a devtype that says what it is. The kernel documentation walks through a single-socket example with four host bridges, two of them holding a memory device interleaved into one region, and the resulting listing is a fair picture of a working machine.

| sysfs object | devtype | what it proves |
| --- | --- | --- |
| root0 | cxl_port | the ACPI0017 root was found and probed |
| port1, endpoint5 | cxl_port | host bridge or switch ports were enumerated |
| decoder0.0 | cxl_decoder_root | a CFMWS window exists, with base, size and targets |
| decoder1.0 | cxl_decoder_switch | a switch or host bridge routes into that window |
| decoder5.0 | cxl_decoder_endpoint | the endpoint translates host addresses to device addresses |
| mem0 | memory device | a Type-3 device answered its mailbox |
| region0, dax_region0 | derived | address space was assigned to that device |

The quick version, which works on any kernel with the CXL drivers built in:

```bash
ls /sys/bus/cxl/devices/
for d in /sys/bus/cxl/devices/*; do
  printf '%-12s %s\n' "$(basename "$d")" "$(cat "$d/devtype" 2>/dev/null)"
done

# same hierarchy as JSON, from the ndctl package
cxl list -M
cxl list -M -m mem0
```

A memory device with no matching region is the case worth understanding. The device answers mailbox commands, reports firmware version, label storage size and NUMA node, and yet contributes no address space to the page allocator. Usually that means the decoders were never committed, either because the BIOS left them unprogrammed or because the window is smaller than the device. The kernel can commit them at runtime, but only inside the range the root decoder already owns, so a window sized for one module will not hold four.

## The slot check that saves the purchase

This is where the Penguin Solutions remark bites. A slot that sits behind a [PCIe switch chip](/posts/1af5b19e/) is advertised with the same connector and the same lane count as one wired straight to the processor, and the marketing sheet says CXL-ready either way. The difference is visible in the PCIe topology and in the device's extended capabilities:

```bash
# is the slot behind a switch, or straight off the root complex
lspci -t

# your device's BDF; look for a Designated Vendor-Specific capability
lspci -vv -s 0000:3b:00.0 | grep -iE 'designated vendor|physical slot'
```

A Designated Vendor-Specific Extended Capability is how a CXL device advertises itself on the link, and its absence in a slot you believed was CXL-capable settles the argument. The other half of the check is not a command at all: ask the vendor for the block diagram of the riser you intend to use, because the switch between the CPU and the slot is invisible to every tool that runs after boot. Early CXL hardware also has quirks tied to specific BIOS versions and settings, which is a support question rather than a diagnostic one.

## Turning a region into pages or into a file

A committed region is not yet memory. The DAX layer exposes it in one of two modes: as hotplug memory blocks handed to the page allocator, or as a character device you open and map as a file. The kernel documentation calls those paths kmem and hmem; the userspace tools call the second one devdax. For plain capacity expansion behind an inference job, you want the first.

```bash
daxctl list
daxctl reconfigure-device --mode=system-ram dax0.0
numactl -H
cat /sys/bus/cxl/devices/mem0/numa_node
```

After that the memory shows up as its own NUMA node with a distance value, which is how you steer work onto or away from it. Do not read those distance numbers as nanoseconds; they are relative weights. If you want a latency figure you can defend, measure it: pin a workload to the CPU node with numactl --cpunodebind and run it twice, once with --membind on the CXL node and once on node 0. Two runs on your own hardware beat any number quoted from a vendor slide.

The device side has one more wrinkle worth knowing before you size a purchase. A Type-3 device presents one flat device address space split into partitions in a fixed order, volatile first, then persistent, then dynamic capacity, and Linux supports exactly one dynamic partition today. So the usable capacity you get is set by how the device was partitioned at the factory, not only by how much DRAM is soldered onto the card.

## What the added memory costs in latency and bandwidth

Published claims split sharply by workload, and the split is the whole story.

| claim | who measured it | what it covers |
| --- | --- | --- |
| about one tenth the bandwidth, roughly 60% higher latency than local DDR5 | Meta, its own production testing | general-purpose memory behind CXL |
| plus 24% read-only bandwidth, up to plus 39% mixed read and write | Micron and Intel | eight CZ122 modules added to 12 channels of DDR5-6400 on a Xeon 6 6900P |
| within about 4% of an all-DRAM setup | Microsoft and Intel | SQL Server on a 10TB warehouse test, half the DRAM replaced, Flat Memory Mode |
| 3 to 5 microseconds per lock across four hosts | UT Arlington and Intel Labs, SC26 | software coherence in a shared pool |

Read the first row as the binding constraint for anything interactive and the third row as the reason data warehouses tolerate it. Both are vendor or researcher results on their own hardware; neither transfers to your rack without a measurement, and Meta's numbers in particular describe a configuration tuned for capacity, not for latency.

## The version on the datasheet is not the version in the tested list

The specification has run ahead of silicon by a wide margin. CXL 4.0 was released on 18 November 2025 and doubles the line rate to 128 GT/s, matching PCIe 7.0, while the CXL Consortium's Integrators List contained no product at CXL 3.x or above, and nothing faster than 32 GT/s, as of 12 December. Not one switch of any version appears on that tested list.

| version | released | line rate | PCIe parity |
| --- | --- | --- | --- |
| CXL 2.0 | 10 November 2020 | 32 GT/s | PCIe 5.0 |
| CXL 3.0 | 2 August 2022 | 64 GT/s | PCIe 6.0 |
| CXL 3.1 | 14 November 2023 | 64 GT/s | PCIe 6.0 |
| CXL 3.2 | 3 December 2024 | 64 GT/s | PCIe 6.0 |
| CXL 4.0 | 18 November 2025 | 128 GT/s | PCIe 7.0 |

The practical reading is that a CXL 2.0 module on a CXL 2.0 platform is what the ecosystem has actually validated, that CXL 3.1 hosts exist, with AMD's EPYC 9006 Venice generally available and Nvidia's Vera listing 3.1, without certified modules to match, and that the bandwidth doubling in 4.0 buys you nothing this year. At 32 GT/s across sixteen lanes the raw rate works out to 64 GB/s per direction, before encoding overhead, which is more than a single expander can feed from DDR4-2400 anyway.

## Run these three commands before you buy

On the machine that will host the card, capture the output of `ls /sys/bus/acpi/devices/ | grep ACPI0017`, `ls /sys/bus/cxl/devices/` and `cxl list -M`, then compare what came back against the three cases below. No ACPI0017 entry means the platform never exposed CXL and the card will idle in the slot. A root with decoders but no memdev means the slot is not carrying CXL, which is the PCIe switch case and belongs in a ticket with the block diagram attached. Memdevs with no region means the firmware left the decoders uncommitted and the window, if it exists at all, is sized for less memory than you plan to attach.

Paste those three outputs into the vendor ticket before you order anything. Their first question will be whether your slot sits behind a switch, and you will already have the answer.

## Sources

- [The CXL state of play in 2026 — DDR4 returns to servers, no certified switches yet, and memory pooling limited to one confirmed deployment](https://www.tomshardware.com/pc-components/dram/the-cxl-state-of-play-in-2026-ddr4-returns-to-servers-no-certified-switches-yet-and-memory-pooling-limited-to-one-confirmed-deployment)
- [CXL Driver Operation — The Linux Kernel documentation](https://docs.kernel.org/driver-api/cxl/linux/cxl-driver.html)
- [Overview — The Linux Kernel documentation](https://docs.kernel.org/driver-api/cxl/linux/overview.html)
- [CEDT - CXL Early Discovery Table — The Linux Kernel documentation](https://docs.kernel.org/driver-api/cxl/platform/acpi/cedt.html)
- [cxl-list — Documentation for Linux PMEM and CXL tools](https://pmem.io/ndctl/cxl/cxl-list.html)

## FAQ

**Does my server actually support CXL memory?**

A slot can train and pass burn-in yet still be unable to carry a CXL.mem transaction. Phil Pokorny of Penguin Solutions said many server slots are "not actually CXL capable" because PCIe switch chips between the processor and slot block the protocol. Check your own rack, since the only CXL platform you can test is the one you have.

**How do I check whether a slot is CXL-capable?**

Run lspci -t to see whether the slot sits behind a switch or straight off the root complex, then check the device's extended capabilities with lspci -vv. A Designated Vendor-Specific Extended Capability is how a CXL device advertises itself on the link, and its absence settles the argument. Also ask the vendor for the riser block diagram, since the switch is invisible to tools that run after boot.

**What firmware tables must exist before Linux sees a CXL device?**

The CEDT carries CHBS records for host bridges and CFMWS records for fixed memory windows, SRAT gives those windows a proximity domain, and the ACPI0017 root object marks the CXL hierarchy. The window also appears in the EFI memory map with the EFI_MEMORY_SP attribute, soft-reserving it so the page allocator does not claim it first. That path needs CONFIG_EFI_SOFT_RESERVE and can be disabled with nosoftreserve.

**Why does my CXL memory device show up but provide no usable memory?**

A memory device with no matching region answers mailbox commands and reports firmware version, label storage size and NUMA node, yet contributes no address space to the page allocator. Usually the decoders were never committed, either because the BIOS left them unprogrammed or because the window is smaller than the device. The kernel can commit them at runtime, but only inside the range the root decoder already owns.

**How do I turn a committed CXL region into system RAM?**

Use daxctl to reconfigure the device into system-ram mode, then confirm with numactl -H and read the device's numa_node. The memory then appears as its own NUMA node with a distance value, which is how you steer work onto or away from it. Do not read those distances as nanoseconds; they are relative weights, so measure latency on your own hardware.
