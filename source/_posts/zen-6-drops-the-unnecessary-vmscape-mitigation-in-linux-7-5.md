---
title: "Zen 6 Drops the Unnecessary VMSCAPE Mitigation in Linux 7.5"
date: 2026-12-22 09:28:55
updated: 2026-12-22 09:28:55
tags:
  - linux
  - security
  - hardware
categories:
  - Hardware
keywords: "linux, security, amd, hardware, zen 6 drops the unnecessary vmscape mitigation in linux 7 5"
description: "Linux 7.5 marks AMD Zen 6 as not affected by VMSCAPE because its branch target buffer is tagged by context, changing what the per-CPU vulnerability file reads and whether a boot parameter still does work."
cover: /img/covers/a814cda8.webp
abbrlink: "a814cda8"
---
A Zen 6 EPYC running an [upstream 7.5 kernel](/posts/b58acc25/) answers `Not affected` when you read `/sys/devices/system/cpu/vulnerabilities/vmscape`, a change Phoronix reported on 21 December 2026 as four added lines and one deleted line in `arch/x86/kernel/cpu/common.c`. Nothing was rebuilt to produce that string. The processor is simply sent down a different detection path.

The reporting traces to the x86/bugs pull request Borislav Petkov sent for v7.5-rc1. That tag, `x86_bugs_for_v7.5_rc1`, carries one commit, "x86/cpu: Mark CPUs with BTB context tagging as not affected by VMSCAPE", dated 6 December and ending at `e4e26d3aaf03`. The reason given is that Zen 6 tags branch target buffer entries with the context a branch came from, keeping user and kernel, and guest and host, apart, so a guest can no longer steer the predictor that a host userspace process will consume. Phoronix frames the same point from the other side: the mitigation had been getting applied unnecessarily to the new EPYC 9006 chips, and the fix lifts that from them before the Ryzen Zen 6 parts arrive.

VMSCAPE is not a new class of bug. The kernel's [hardware-vulnerability documentation](/posts/2bd737dc/) describes it as a branch target injection problem that lets a guest influence branch prediction in host userspace, with hypervisors such as QEMU as the case it cares about. The same paragraph adds a second scenario, a guest's user space attacking the guest kernel through the hypervisor as a confused deputy, which holds even when the hypervisor stores nothing worth stealing. That second scenario is what makes this a hypervisor problem rather than another round of Spectre-v2 tuning.

## Why the mitigation sits at VM-exit

Spectre-v2 protections for userspace already existed and were not sufficient, because they run at context-switch time while a userspace VMM can resume straight after a VM-exit without a context switch occurring. The kernel therefore does something narrower: it records whether a CPU has run a potentially malicious guest, and issues an IBPB before the first exit to userspace after that VM-exit. If userspace did not run between the exit and the next entry, no IBPB is issued. Enumeration and mitigation are skipped inside a guest, on the assumption that nested hypervisors are already isolating themselves from nested guests.

The practical consequence is that one machine can be covered by two separate mechanisms at once. Spectre-v2 protection still governs what happens on a context switch, and VMSCAPE adds a check tied specifically to the transition out of a guest. Reading the vmscape file tells you only about the second one, which is why the string can look reassuring while the spectre_v2 string next to it still shows penalties, and the reverse.

## The four states the file can report

- `Not affected`: the processor is not vulnerable.
- `Mitigation: IBPB before exit to userspace`: conditional IBPB, the default when `CONFIG_MITIGATION_VMSCAPE=y`.
- `Mitigation: IBPB on VMEXIT`: IBPB goes out on every VM-exit, which happens where RETBLEED or SRSO already issue it there.
- `Vulnerable`: the processor is affected and no mitigation has been applied.

On the box I checked, an Alder Lake i5-12400 running a 7.0 kernel, the state was the conditional one:

```
$ grep . /sys/devices/system/cpu/vulnerabilities/vmscape
/sys/devices/system/cpu/vulnerabilities/vmscape:Mitigation: IBPB before exit to userspace
$ grep -m1 'model name' /proc/cpuinfo
model name	: 12th Gen Intel(R) Core(TM) i5-12400
$ uname -r
7.0.0-48-generic
```

Alder Lake lands on the affected list through its BHI exposure, so the conditional string is what the documentation predicts. An AMD Zen 3 or Zen 4 host that also enables the SRSO mitigation will usually read `Mitigation: IBPB on VMEXIT` instead, and that is one IBPB covering two bugs rather than extra work.

## Which processors the kernel lists

The documentation splits the affected list by vendor, and the split matters if you are sorting a fleet by upgrade urgency rather than by kernel version. Another 7.5 change of the same size, [the RAID5 stripe hash table growth](/posts/1465a1ad/), was covered separately for the same reason: one line in a merge summary, a different consequence per machine.

| Processor | Status in the kernel documentation |
| --- | --- |
| Intel Skylake without eIBRS | Affected |
| Intel Cascade Lake | Affected, for parts exposing a guest/host separation problem under ITS |
| Intel Alder Lake and newer | Affected where the part is BHI-affected |
| Intel Ice Lake-class BHI parts using BHB clearing as the software mitigation | Not vulnerable |
| AMD Zen, families 0x17, 0x19 and 0x1a | Affected |
| Hygon family 0x18 | Affected |
| AMD Zen 6 | Not affected from Linux 7.5, through BTB context tagging |

The Zen 6 row is the only one that comes from this month's commit rather than from the documentation, and the groundwork for it was laid earlier. The 7.4 merge enabled the BTB context isolation itself, and the accompanying patch adapted the SRSO mitigation for it, noting in its commit message that context isolation makes SafeRET unnecessary on Zen 6 and leaves the user-to-user path to the Spectre-v2 IBPB setting. This is a two-kernel story: capability in 7.4, consequence for VMSCAPE in 7.5.

Three abbreviations carry the Intel rows. BHI is branch history injection, the branch predictor history an attacker can prime from another context. ITS is indirect target selection, the guest and host separation problem the Cascade Lake row refers to. eIBRS is the enhanced indirect branch restricted speculation mode, and the Skylake row applies only to parts that lack it, which is why the same generation can appear on both sides of this table depending on the SKU.

On AMD hosts the family printed by `/proc/cpuinfo` is decimal while the documentation writes hex, so the three rows above arrive as 23, 25 and 26. Those numbers cover the Zen generations that shipped before this month. A part whose family falls outside them is where the kernel's own detection, not a lookup table in a blog post, decides the answer, and that detection is the part the 7.5 commit changed.

## The boot switch and its limits

`vmscape=` on the kernel command line takes three values: `off` disables the mitigation, `ibpb` selects conditional IBPB, and `force` enables detection and mitigation even on processors not known to be affected. Since a distribution may ship a default inside a boot loader snippet you have forgotten about, reading what the running kernel actually received is more useful than reading the config file:

```
$ tr ' ' '\n' < /proc/cmdline | grep '^vmscape='
$ cat /sys/devices/system/cpu/vulnerabilities/vmscape
```

On a Zen 6 host with a 7.5 kernel, the first command printing nothing and the second printing `Not affected` is the correct pair. On an affected Zen 4 host, `vmscape=off` should leave the second command at `Vulnerable`, because the documentation defines that value as affected with no mitigation applied. That outcome is derived from the documented value list and not from a reboot I ran. The same caveat applies in reverse to `force`: on Zen 6 it would bring back the mitigation the 7.5 commit removed, which is the reason to decide the setting deliberately instead of copying an older host's command line into a new image.

## SMT is the other half of the story

One condition is not visible in the vmscape file at all. With SMT enabled, the documentation says hypervisors can be exposed to cross-thread attacks, and complete protection needs STIBP. The kernel warns when SMT is on without adequate STIBP, and stays quiet when SMT is off, when STIBP is enabled system-wide, or when Intel eIBRS is on, since eIBRS implies STIBP. Both inputs can be read directly:

```
$ cat /sys/devices/system/cpu/smt/active
1
$ grep -m1 '^flags' /proc/cpuinfo | tr ' ' '\n' | grep -E '^(stibp|ibrs_enhanced)$'
stibp
ibrs_enhanced
```

On the same Alder Lake machine, SMT is active and both flags are set, which is the combination the documentation says produces no warning.

## What this write-up does not measure

There is no number here for what conditional IBPB costs on your host, and attaching one would be inventing it: the cost moves with microcode revision, VM-exit rate, and how much userspace runs between an exit and the next entry. The Phoronix item covering the merge reports the change, not a benchmark of it, so the measurement is still owed. The comparison worth running is one fixed VM-exit-heavy workload on a single Zen 5 host, booted once with `vmscape=force` and once with `vmscape=off`, with the sysfs string checked after each reboot so you compare only runs where the state actually differs.

Counting the exits for that comparison does not need a custom harness. On a kernel with KVM tracing built in, `/sys/kernel/tracing/events/kvm/kvm_exit` exists alongside `kvm_entry`, and enabling that event turns the ratio between the two into the only number that decides whether the mitigation is worth switching off on that host.

## Order of operations for a Zen 6 machine

The patch changes less than it looks: not what a Zen 6 box already runs, but what its vulnerability file is expected to print. A per-host sweep takes one loop and no agent:

```
for h in node01 node02 node03; do
  printf '%s ' "$h"
  ssh "$h" "uname -r; cat /sys/devices/system/cpu/vulnerabilities/vmscape"
done
```

Run it after a 7.5 upgrade, and treat any Zen 6 host whose string still names a mitigation as either a kernel older than the detection or microcode reporting the feature differently, in which case `vmscape=force` on a test node settles which. Once a node reports `Not affected` on 7.5 or newer, drop any `vmscape=` override from its boot loader, then do the same for the image the next fleet is built from before the setting gets inherited by machines that have no reason to carry it.

## Sources

- [VMSCAPE — The Linux Kernel documentation](https://docs.kernel.org/admin-guide/hw-vuln/vmscape.html)
- [[GIT PULL] x86/bugs for v7.5-rc1](https://lore.kernel.org/lkml/20261219042513.GAayYHKUD7GUb5SG2x@fat_crate.local/)
- [Linux 7.5 Merges Change So AMD Zen 6 CPUs Don't Apply VMScape Mitigation](https://www.phoronix.com/news/Linux-7.5-No-Zen-6-VMScape)
- [Linux 7.4 To Land New BTB CTX Isolation Feature Of AMD Zen 6](https://www.phoronix.com/news/AMD-Zen-6-BTB-CTX-Linux-7.4)

## FAQ

**Why does a Zen 6 EPYC show "Not affected" for vmscape on Linux 7.5?**

Zen 6 tags branch target buffer entries with the context a branch came from, keeping user and kernel, and guest and host, apart. Because a guest can no longer steer the predictor a host userspace process will consume, the kernel marks these CPUs as not affected. The change is four added lines and one deleted line in `arch/x86/kernel/cpu/common.c`.

**Which commit added the Zen 6 VMSCAPE change?**

The commit is "x86/cpu: Mark CPUs with BTB context tagging as not affected by VMSCAPE", dated 6 December and ending at `e4e26d3aaf03`. It arrived in the x86/bugs pull request Borislav Petkov sent for v7.5-rc1, under the tag `x86_bugs_for_v7.5_rc1`, which carries that single commit.

**What does "Mitigation: IBPB before exit to userspace" mean?**

It is conditional IBPB, the default when `CONFIG_MITIGATION_VMSCAPE=y`. The kernel records whether a CPU has run a potentially malicious guest and issues an IBPB before the first exit to userspace after that VM-exit. If userspace did not run between the exit and the next entry, no IBPB is issued.

**What values does the vmscape= boot parameter accept?**

It takes three values: `off` disables the mitigation, `ibpb` selects conditional IBPB, and `force` enables detection and mitigation even on processors not known to be affected. On Zen 6, `force` would bring back the mitigation the 7.5 commit removed. Reading `/proc/cmdline` shows what the running kernel actually received.

**Does the vmscape file tell me everything about VMSCAPE protection?**

No. One machine can be covered by two separate mechanisms at once: Spectre-v2 protection governs context switches, and VMSCAPE adds a check tied to the transition out of a guest. The vmscape string can look reassuring while the spectre_v2 string still shows penalties. With SMT enabled, complete protection also needs STIBP, which the vmscape file does not show.
