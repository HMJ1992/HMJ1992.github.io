---
title: "FastFlowLM on Linux Fails at XRT Before It Fails at the NPU"
date: 2026-12-14 09:32:57
updated: 2026-12-14 09:32:57
tags:
  - cost
categories:
  - Self-Hosted
keywords: "ryzen-ai, npu, local-llm, fastflowlm on linux fails at xrt before it fails at the npu"
description: "A Ryzen AI NPU can probe cleanly and still refuse to run a model, because flm validate reads the kernel node while flm run goes through XRT, and the two fail differently"
cover: /img/covers/15ea7f46.webp
abbrlink: "15ea7f46"
---
The message that stops most Linux NPU setups is not about the model, the memory, or the silicon. It is a device index that the userspace runtime cannot open, on a machine where the kernel has already found the NPU.

Phoronix reported on 13 December that FastFlowLM 1.0.16 brings the OGA-HIPEP backend to Linux, so the runtime that Ryzen AI owners have been driving through the NPU can now also use the integrated GPU. The same project is now part of ROCm, and its NPU engine sources, kernels and weight converter went public in the flm-dev-kit directory at the start of December. That matters for troubleshooting more than for benchmarks: when the stack is closed, a failure is a support ticket, and when it is open, a failure is a diff.

The rest of this note is about the plumbing between a working kernel driver and a model that answers.

## The device has two doors and they are not the same door

The kernel presents the NPU as [a DRM accelerator device](/posts/ec1b1897/). The module is amdxdna, the node is /dev/accel/accel0, and firmware is loaded when the device probes. That path is what `flm validate` reads, and it is the path the kernel documentation describes under the accel subsystem.

`flm run` does not go through that node. It goes through XRT, which is a separate userspace stack with its own plugin for the amdxdna driver. The project's Linux guide states the consequence plainly: validation uses the kernel DRM device directly, while running a model uses XRT, so a passing validation does not guarantee that XRT can open device index 0. That single sentence explains the most common report on the issue tracker, which is a model that lists correctly and then dies with no such device with index 0.

| Layer | What lives there | How to test it | How it fails |
|---|---|---|---|
| Kernel driver | amdxdna module, firmware at probe | ls /dev/accel/, flm validate | no node, or firmware version below the supported floor |
| Userspace runtime | libxrt-npu2, xrt-plugin-amdxdna | xrt-smi examine | device table empty, or index 0 missing |
| Locked memory | RLIMIT_MEMLOCK for command buffers | ulimit -l | allocation refused, NPU init aborts |
| Firmware protocol | in-tree driver vs DKMS driver | modinfo -F filename amdxdna | NPU disappears after a reboot that changed nothing |

Read the table top to bottom when something fails, because the layers fail in that order and each one hides the next.

## Ubuntu takes four commands and one forgotten limit

The supported path on Ubuntu 24.04 and 25.10 is the AMD XRT PPA plus the DKMS driver, then the package from the release page. The order matters, because the driver has to be present before the runtime looks for a device.

```bash
sudo add-apt-repository ppa:lemonade-team/stable
sudo apt update
sudo apt install libxrt-npu2 amdxdna-dkms
sudo reboot

sudo apt install ./fastflowlm*.deb
ulimit -l
```

If `ulimit -l` prints a number instead of unlimited, the NPU can still probe and still refuse to run, because the runtime pins memory for command buffers. The fix is two lines in /etc/security/limits.conf and another reboot, which is the part people skip because the first reboot already felt like enough.

```bash
*    soft    memlock    unlimited
*    hard    memlock    unlimited
```

The prerequisite list is short and worth reading before you buy anything: amdxdna in kernel 7.0 or later, or the DKMS package on older kernels, NPU firmware 1.1.0.0 or later, Python 3.8 or later, and the XRT stack. The hardware side is XDNA2 only, which the project lists as Strix Point and Kraken Point in the 300 series, Strix Halo in the Max 300 series, Gorgon Point in the 400 series, and the Z2 Extreme handhelds. An older Ryzen with a first-generation NPU is not a supported target, and no amount of driver work changes that.

## On Arch the question is which module you actually loaded

Arch ships an in-tree amdxdna, and the project needs the DKMS build instead, because the in-tree driver in current kernels speaks an older firmware protocol. Both can be installed at once, and only one gets loaded, so the check is not whether the package is installed but which file the kernel resolves.

```bash
sudo pacman -S linux-headers linux-firmware-other xrt xrt-plugin-amdxdna
sudo dkms autoinstall -k "$(uname -r)"
sudo depmod -a
sudo reboot

modinfo -F filename amdxdna
xrt-smi examine
```

The path printed by modinfo should contain updates/dkms. If it points under kernel/drivers/accel/amdxdna, the stock module won, and the usual cause is a header package that does not match the running kernel, which on Arch means the headers for linux-zen rather than linux when you boot linux-zen.

## The firmware version is a protocol, not a number

Firmware numbering invites the assumption that newer is better, and on a stock 6.19 kernel that assumption breaks the device. Some linux-firmware-other packages ship both npu.sbin.1.0.0.63 and npu.sbin.1.1.2.64 for the same PCI ID. Forcing the npu.sbin symlink to the 1.1 file on the in-tree driver can make the NPU vanish entirely, because that driver expects the older protocol. The DKMS driver can talk protocol 7 through npu_7.sbin.

The practical rule from the guide is to stop forcing the symlink and instead make the driver match the firmware: use the DKMS module or a kernel with the newer amdxdna, then confirm that `flm validate` reports a 1.1.x firmware version. A validation output with a kernel line, an NPU node, a firmware version and a memlock line is the whole handshake, and all four lines have to be right.

## What 1.0.16 changes for Linux users

The release notes are specific enough to plan around. Everything below is the vendor's own published figure, not a measurement I ran, and the hardware named is a Ryzen AI MAX+ PRO 395.

| Change | Published detail | What it means in practice |
|---|---|---|
| qwen4-lowmem:35b-a3b | pins 4.0 GB for the NPU instead of 22.2 GB | a 35B mixture-of-experts model on a 16 GB machine |
| qwen4-dflash2:35b-a3b | decodes 2.7x faster than qwen4:35b-a3b on average | speculative decoding with a 7-token draft |
| qwen4:35b-a3b | prefill 11 to 20 percent faster | shorter wait before the first token |
| oga-hipep on Linux | new backend, 14 GPU model files updated | the integrated GPU becomes a second target |
| gemma4-mtp:e4b | decode 1.7 to 2.2x faster on math, code, tool calls | cheaper agent loops |

The low-memory variant is the interesting one, because of how it gets there. The routed experts run on the CPU and are read from disk through the file cache, while everything else stays on the NPU. The vendor publishes 15.3 tokens per second decoding at a 2k context and 14.3 at 32k on that chip, with prefill at 373 and 344 tokens per second respectively, and notes that the first answer after a cold start is slower while the experts come off disk. It also needs AVX-512 VNNI, which every Ryzen AI 300 series and Ryzen AI MAX part has. A 38.4 GB download is the price of admission, against 45 GB for the full variant.

## When the integrated GPU is the better target

An NPU has a fixed amount of memory it can pin, and the pinning is the constraint, not the arithmetic. That is exactly why a 35B model needed a special packaging to fit, and why the low-memory build trades prefill speed for a 4 GB footprint. A model that does not fit the pin budget does not run slowly on the NPU, it does not run.

The integrated GPU shares system memory, so the budget question changes shape: capacity stops being the wall and bandwidth becomes the wall. That is the trade the new backend is offering, and it is a preview, which the release notes say twice. Fourteen existing GPU model files were updated in this release and installed copies do not refresh themselves, so a model pulled last month needs `flm pull` before the new backend touches it.

Both paths coexist. Nothing in the Linux guide makes you choose at install time, and the model tag decides which backend serves the request, which is why the tag string now carries a suffix like oga-hipep.

## Five minutes of checks before you blame the model

Run these in order and read the outputs rather than the exit codes, because three of the four can succeed while the setup is still broken.

```bash
ls -l /dev/accel/
modinfo -F filename amdxdna
ulimit -l
xrt-smi examine
flm validate
```

If the node is missing, the driver or the firmware is the problem. If the node is present and xrt-smi shows no device, the XRT plugin is the problem. If both are healthy and the run still fails, pull the tag again, since a model fetched under an older release can be marked outdated in `flm list`.

Then run the smallest model on the list rather than the one you actually wanted, because a 1B model that fails tells you the stack is broken, and a 35B model that fails tells you nothing. `flm validate` printing a firmware version, an accel node and an unlimited memlock is the state you want before you touch a single tuning flag.

## Sources

- [accel/amdxdna NPU driver, Linux kernel documentation](https://docs.kernel.org/accel/amdxdna/index.html)
- [FastFlowLM Linux getting started guide](https://github.com/ROCm/FastFlowLM/blob/main/docs/linux-getting-started.md)
- [ROCm/FastFlowLM repository](https://github.com/ROCm/FastFlowLM)
- [FastFlowLM v1.0.16 release notes](https://github.com/ROCm/FastFlowLM/releases/tag/v1.0.16)
- [XRT documentation](https://xilinx.github.io/XRT/master/html/index.html)

## FAQ

**Why does FastFlowLM fail with "no such device with index 0" when the NPU is detected?**

`flm run` goes through XRT, not the kernel DRM node that `flm validate` reads. The amdxdna driver can present /dev/accel/accel0 and pass validation while XRT's amdxdna plugin still cannot open device index 0. A passing validation therefore does not guarantee the model will run.

**What is the difference between `flm validate` and `flm run` on Linux?**

Validation reads the kernel DRM device directly, while running a model uses the XRT userspace stack. They are two separate paths to the same NPU. This is why a validation output can look correct and a model can still die at startup.

**What packages do I need to install for FastFlowLM on Ubuntu 24.04?**

Add the AMD XRT PPA, then install libxrt-npu2 and amdxdna-dkms, reboot, and install the FastFlowLM .deb from the release page. The order matters because the driver must be present before the runtime looks for a device.

**Why does the NPU probe correctly but refuse to run models?**

The runtime pins memory for command buffers, so RLIMIT_MEMLOCK must be unlimited. If `ulimit -l` prints a number instead of unlimited, add soft and hard memlock unlimited lines to /etc/security/limits.conf and reboot. The NPU can probe and still refuse to run without this.

**Which AMD hardware does FastFlowLM's NPU backend support?**

It is XDNA2 only: Strix Point and Kraken Point in the 300 series, Strix Halo in the Max 300 series, Gorgon Point in the 400 series, and the Z2 Extreme handhelds. An older Ryzen with a first-generation NPU is not a supported target, and driver work does not change that.
