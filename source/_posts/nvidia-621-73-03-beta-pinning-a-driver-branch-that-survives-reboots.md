---
title: "NVIDIA 621.73.03 Beta: Pinning a Driver Branch That Survives Reboots"
date: 2026-12-06 10:37:37
updated: 2026-12-06 10:37:37
tags:
  - homelab
categories:
  - Self-Hosted
keywords: "nvidia, drivers, homelab, nvidia 621 73 03 beta pinning a driver branch that survives reboots"
description: "NVIDIA's Vulkan beta landed while 620 is still the stable branch; pin the version, check the DKMS build after every kernel upgrade, keep a rollback command"
cover: /img/covers/a48effd4.webp
abbrlink: a48effd4
---
*

NVIDIA put 621.73.03 into its Vulkan beta channel while the current production branch is still 620, per Phoronix. A beta driver on a machine you reach over SSH is a bet you do not need to make: pin the branch you tested, hold it through kernel upgrades, and treat every version bump as a change with a rollback path.

The beta exists to test new Vulkan capabilities, which means it exists for people chasing a specific extension or a specific bug. If you are not one of those people, the correct response to a new number is to read the release notes, decide whether it fixes something you have, and otherwise stay where you are.

The failure mode that costs an afternoon is not the driver crashing. It is the driver installing cleanly, the kernel upgrading a week later, the DKMS module failing to build against the new kernel, and the machine coming back without a GPU after a reboot you did not attend.

## What actually breaks

There are four failure points in the lifecycle of an NVIDIA driver on a Linux box, and only one of them is the driver itself.

| Failure | Trigger | Symptom | Fix |
|---|---|---|---|
| DKMS build failure | Kernel upgrade | `nvidia-smi` not found, 640x480 console | rebuild module, or boot older kernel |
| Branch mismatch | Partial upgrade | `nvidia-smi` version differs from module | finish the upgrade or roll back both |
| Userspace/kernel split | Manual `.run` install | X fails, `dmesg` says version mismatch | never mix `.run` with packages |
| Initramfs without module | Driver moved to early load | black screen at boot | regenerate initramfs |

There is a fifth variable that the table hides: the [open kernel modules](/posts/387e1e46/). NVIDIA ships two builds of the kernel interface, the proprietary one and the open one, and mixing them across a userspace version is another way to get a stack that reports a version and renders nothing. Pick one and stay on it; on recent cards the open build is the default and the proprietary build is the fallback, not the other way round.

The third row catches people who install the `.run` file to get a newer version than the distro ships, then accept an `apt upgrade` that pulls the packaged userspace on top. The two halves then disagree and nothing renders even though both are installed.

## Pinning the branch

Debian and Ubuntu resolve driver packages through the `nvidia-driver-*` metapackages and a set of alternatives. Pinning with `apt` preferences is the piece that survives an unattended upgrade; `apt-mark hold` is the piece that survives a human running `apt upgrade`.

```bash
# list what is installed and from which branch
dpkg -l | grep -E "^ii\s+nvidia-(driver|dkms|utils)" | awk '{print $2, $3}'

# hold the userspace and the module together
sudo apt-mark hold nvidia-driver-620 nvidia-dkms-620 nvidia-utils-620 libnvidia-compute-620

# and make the preference explicit so a new branch does not win by version
sudo tee /etc/apt/preferences.d/nvidia-pin >/dev/null <<'PREF'
Package: nvidia-driver-* nvidia-dkms-* nvidia-utils-* libnvidia-*
Pin: version 620.*
Pin-Priority: 1001
PREF
```

Priority 1001 beats any version comparison, including a locally installed newer package. It is deliberately blunt: a 621 driver that appears in the repository will not be installed no matter how many times you run `apt upgrade`.

For unattended upgrades, exclude the packages rather than relying on holds alone, because holds are advisory to some tools and mandatory to others:

```bash
sudo tee /etc/apt/apt.conf.d/50-nvidia-blacklist >/dev/null <<'CONF'
Unattended-Upgrade::Package-Blacklist {
  "nvidia-";
  "libnvidia-";
};
CONF
```

## DKMS is the real dependency

The module is compiled against the running kernel's headers. Every [kernel upgrade](/posts/1465a1ad/) is a rebuild, and the rebuild can fail for reasons that have nothing to do with the driver: [missing headers](/posts/965693e8/), a compiler change, a kernel API change.

```bash
# is the module built for the kernel you are about to boot
uname -r
dkms status | grep nvidia
ls /lib/modules/$(uname -r)/updates/dkms/ | grep nvidia

# force a rebuild after installing new headers
sudo apt install -y linux-headers-$(uname -r)
sudo dkms autoinstall -k $(uname -r)
```

A module built for the wrong kernel is invisible until the reboot, and the reboot is usually the moment you are not in front of the machine. The check above takes two seconds and should be part of the same script that installs the kernel.

The rollback itself should be a command, not a procedure. Keep the last known-good driver packages in the apt cache, or download them once and keep the `.deb` files in a directory that [survives a reinstall](/posts/044ff407/). Rolling back from a working console takes one `dpkg -i`; rolling back from a black screen takes a rescue boot, and a rescue boot on a machine in another room takes an evening.

If the box is remote and you cannot afford a bad boot, keep the previous kernel installed and make GRUB show the menu. The cost is a few seconds of boot time and a menu you will never look at; the benefit is a way back that does not involve a serial console.

| Setting | Value | Why |
|---|---|---|
| `GRUB_TIMEOUT` | 5 | enough to interrupt, short enough to ignore |
| `GRUB_DEFAULT` | `saved` | remembers the last good entry |
| `GRUB_TIMEOUT_STYLE` | `menu` | no hidden menu on a headless box |
| Installed kernels | 2 or more | one working fallback |

## Verifying the version you think you are running

Three numbers decide whether the stack is coherent: the kernel module version, the userspace library version, and the Vulkan ICD version. All three should come from the same branch.

```bash
nvidia-smi --query-gpu=name,driver_version,memory.total --format=csv
cat /proc/driver/nvidia/version
vulkaninfo --summary 2>/dev/null | grep -E "driverVersion|driverInfo|apiVersion"
modinfo nvidia | grep -E "^version|^vermagic"
```

`vermagic` ending in the running kernel's string is the proof that the module matches. If `nvidia-smi` reports 620.90 and `/proc/driver/nvidia/version` reports something else, the userspace and the kernel module have diverged and a reboot will not fix it.

Put the four commands in a script and run it after every upgrade, including the unattended ones. The output is four lines and it distinguishes working, coherent but old, and about to fail at the next reboot, without any interpretation.

## Whether to take the beta at all

Take it if a release note names your bug, or if you need a Vulkan extension the 620 branch does not expose. Otherwise the beta's value is information, and information is cheaper to get from someone else's report than from your own outage.

The middle path is worth considering: run the beta on the machine you develop on, keep the production box on the stable branch, and compare. Two machines, one variable, and a clear answer about whether the new capability changes anything you do.

If you do take it, do it in a window where you can reboot twice and still be awake, with the previous kernel installed and the pinned package set written down. Then run the four-line check after the reboot, confirm the versions agree, and re-pin to 621 so the next 622 does not arrive by accident. A version is a decision, and the only way it stays a decision is if something holds it.

Write the version number on the machine itself, in a file next to the notes, along with the date you pinned it and the reason. Six months from now the reason will be gone and the pin will look arbitrary, and arbitrary pins get removed by whoever tidies up.

## FAQ

**Why does the NVIDIA driver fail after a kernel upgrade?**

The kernel module is compiled against the running kernel's headers through DKMS, so every kernel upgrade triggers a rebuild that can fail from missing headers, a compiler change, or a kernel API change. A module built for the wrong kernel is invisible until the reboot, which usually happens when you are not at the machine. Symptoms include `nvidia-smi` not being found and a 640x480 console.

**How do I keep a new NVIDIA driver branch from installing during apt upgrade?**

Use apt preferences with a pin priority of 1001 on the version you tested, since that beats any version comparison including a locally installed newer package. Also use `apt-mark hold` on the driver, DKMS, utils, and libnvidia packages together. For unattended upgrades, add the packages to `Unattended-Upgrade::Package-Blacklist` rather than relying on holds alone, because holds are advisory to some tools.

**How do I check that the NVIDIA kernel module matches the running kernel?**

Compare the kernel module version, the userspace library version, and the Vulkan ICD version and confirm all three come from the same branch. Running `modinfo nvidia` and checking that `vermagic` ends in the running kernel's string proves the module matches. If `nvidia-smi` and `/proc/driver/nvidia/version` report different versions, userspace and the kernel module have diverged and a reboot will not fix it.

**What should I do before rebooting a remote machine after a driver change?**

Keep the previous kernel installed and make GRUB show the menu, with `GRUB_TIMEOUT` set to 5, `GRUB_DEFAULT` set to `saved`, and `GRUB_TIMEOUT_STYLE` set to `menu`. Run the check that confirms the module is built for the kernel you are about to boot before rebooting. Also keep the last known-good driver packages in the apt cache so rollback is a `dpkg -i` from a working console rather than a rescue boot.

**Should I install the 621.73.03 beta driver?**

Take it only if a release note names your bug or you need a Vulkan extension the 620 branch does not expose. Otherwise the beta's value is information, which is cheaper to get from someone else's report than from your own outage. A middle path is running the beta on your development machine while keeping the production box on the stable branch and comparing the two.

## Sources

- [Vulkan Driver Support | NVIDIA Developer](https://developer.nvidia.com/vulkan-driver)
- [Unix Drivers | NVIDIA](https://www.nvidia.com/en-us/drivers/unix/)
