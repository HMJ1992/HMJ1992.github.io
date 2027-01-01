---
title: "NVIDIA's Ultra Direct VA-API Driver Drops CUDA and Talks to the Kernel"
date: 2027-01-01 09:22:25
updated: 2027-01-01 09:22:25
tags:
  - linux
  - self-hosting
categories:
  - Self-Hosted
keywords: "nvidia, vaapi, linux, video-decode, self-hosted, nvidia s ultra direct va api driver drops cuda and talks to the kernel"
description: "The nvidia-vaapi-driver ultra-direct alpha talks to the NVIDIA kernel driver directly, dropping CUDA, frame copies and the Firefox sandbox workaround."
cover: /img/covers/387e1e46.webp
abbrlink: "387e1e46"
---
On 30 December the nvidia-vaapi-driver project published a prerelease tagged UD-v0.0.1.alpha on a branch named ultra-direct, and Phoronix covered it the following day. The release is a from-scratch VA-API implementation that submits decode work directly to the NVIDIA kernel driver, without CUDA, CUVID or VDPAU in the path. The interesting part is less a speed claim, since the announcement makes none, than the list of things the old driver needed that are now gone.

The master branch, which distributions still package, translates VA-API calls into NVDEC calls through NVIDIA's user-space libraries. That works, but NVDEC and VA-API describe surfaces and buffer ownership differently, so the project spent years working around DMA-BUF import and export instead of owning the buffers. The new branch removes that translation layer. The release notes describe reverse engineering the VDPAU and NVDEC libraries with heavy AI assistance and reimplementing the interface on top of the kernel modules' unstable API. That last detail cuts both ways: direct access buys control over buffer allocation, and ties the driver to internals NVIDIA can change in any driver release.

The author's own caveats matter as much as the feature list. This is an early alpha, the tested hardware is a sample rather than a matrix, and the notes recommend keeping a copy of the previous driver if you rely on hardware decoding day to day. Driver branches 470, 580 and 620 were tested, and the notes say differences between them were surprisingly small. Among the gaps named are Fermi and Maxwell, which is where most of the quiet failures on older cards would land.

## What the ultra-direct branch changes

The release notes list four changes relative to the NVDEC-based implementation. The table below maps them to what a user actually has to configure.

| Area | master, NVDEC backend | ultra-direct |
|---|---|---|
| Path to hardware | VA-API to NVDEC to NVIDIA user-space libraries | VA-API to the NVIDIA kernel driver |
| Frame copies | two copies per frame in the old path, per the release notes | zero-copy where hardware and client allow DMA-BUF |
| CUDA | CUDA initialised and video libraries loaded | no CUDA initialisation or library dependency |
| Firefox sandbox | RDD sandbox worked around with MOZ_DISABLE_RDD_SANDBOX=1 | driver runs inside the RDD sandbox |
| Multi-GPU and Optimus | decode and display tied to the same GPU | decode on NVIDIA, present on Intel or another NVIDIA card |
| Maturity | long-lived branch, packaged by distributions | UD-v0.0.1.alpha prerelease |

Zero-copy is the change with the clearest mechanical consequence. In the old design, a decoded frame had to pass through surfaces that NVDEC could hand to VA-API, and the release notes put that cost at two copies per frame. The new code decodes into DMA-BUF compatible memory directly. The notes also mention lower memory use, which matters for clients that allocate surfaces up front, such as 4K playback with a pool of 32 surfaces. There are no published throughput or power numbers for the alpha, so treat the efficiency gain as an expected property of the design rather than a measured result.

Multi-GPU support is the second practical change. Until now the NVIDIA card doing the decode generally had to be the card driving the display. The alpha can decode on an NVIDIA card and present on an Intel integrated GPU, or another NVIDIA card. AMD is expected to work as well, per the release notes, but the author does not have AMD hardware to test it on.

The sandbox change removes a long-standing Firefox workaround. The old README instructed users to set MOZ_DISABLE_RDD_SANDBOX=1 so the decoder process could open the driver. The new driver runs inside the sandbox, so that variable is no longer required, though the module has to be placed where the sandboxed process can read it.

## Requirements before building

The branch targets x86-64 Linux with glibc, a GNU C23 compiler, Meson 1.3 or newer, and libva 2.23 or newer, which corresponds to VA-API 1.23 or newer. The README calls out that older headers lack VAProfileH264High422, which is why the newer libva is not optional. It also notes Debian 13 ships libva 2.22. Check the installed version first instead of assuming a recent distribution is enough.

```sh
pkg-config --modversion libva
# 2.23 or newer is required by the ultra-direct branch

# Ubuntu 26.04 or Debian with libva 2.23+
sudo apt install git build-essential meson ninja-build python3 pkg-config libdrm-dev libva-dev

# Fedora 44 alternative
# sudo dnf install git gcc meson ninja-build python3 pkgconf-pkg-config kernel-headers libdrm-devel libva-devel
```

Two runtime prerequisites come from the driver's long-standing design rather than the rewrite. The nvidia_drm module has to be loaded with modeset enabled, which normally means nvidia-drm.modeset=1 on the kernel command line or in a modprobe configuration. The user running the decode also needs access to the NVIDIA device nodes and to the DRM render node, usually renderD128 or renderD129 depending on how many GPUs are present.

## Build and smoke test without replacing your driver

The safe sequence builds into a local directory and points libva at it, leaving the distribution's copy of nvidia_drv_video.so untouched. The repository has a fetch-nvidia.sh script that pulls the header files the direct backend needs from the open-gpu-kernel-modules tree.

```sh
git clone --branch ultra-direct https://github.com/elFarto/nvidia-vaapi-driver.git
cd nvidia-vaapi-driver
./fetch-nvidia.sh
meson setup build
meson compile -C build
meson test -C build --print-errorlogs
LIBVA_DRIVER_NAME=nvidia LIBVA_DRIVERS_PATH="$PWD/build" \
  vainfo --display drm --device /dev/dri/renderD128
```

The expected smoke test result is a driver and profile list that includes the line VA-API NVDEC driver [ultra-direct backend]. Substitute the suffix of your own render node if it is not 128. With LIBVA_DRIVERS_PATH pointing at the build directory, only processes launched with those two variables use the new module, so a failed test does not affect the rest of the system.

The test suite is worth running because it prepares eight short clips automatically, including a checksum-verified VC-1 download, and reports which profiles were skipped. Whether MPEG-2 or EGL pixel comparisons pass is more informative than whether vainfo lists codecs, since the latter only shows what the driver advertises. For a single file, the repository's test.sh runs mpv with the right environment variables.

The installer should be treated as a separate decision. Running ./install.sh builds, backs up any existing nvidia_drv_video.so, installs the new module and checks it; the script also prints a rollback command. Nothing about a test in the build directory requires that step.

## Environment variables that change behaviour

The ultra-direct README documents fewer knobs than the master one, and several of them are new or have changed meaning.

| Variable | Effect |
|---|---|
| LIBVA_DRIVER_NAME=nvidia | selects this VA-API module |
| LIBVA_DRIVERS_PATH | directory libva loads the module from; needed to test a local build |
| NVD_GPU | decimal NVIDIA minor or hexadecimal RM GPU ID to pick the decoder GPU; the render node still selects presentation |
| NVD_SPLIT_PLANES=1 | single-DMA-BUF export is the default; enable only for clients needing the Vulkan plane-offset workaround, and leave it unset for Chrome |
| NVD_WAIT_ON_END_PICTURE=1 | makes vaEndPicture wait for completion when a client reads an exported DMA-BUF without vaSyncSurface; can reduce throughput |
| NVD_LOG | off, error, warn (default), info or debug; a value with a slash, such as ./nvidia-vaapi.log, appends debug output to that file |

Two of these deserve a warning before you paste them into a wrapper script. NVD_SPLIT_PLANES is documented as a workaround for a specific Vulkan import case and the README links a Chrome X11 GPU process crash when it is set. NVD_WAIT_ON_END_PICTURE trades throughput for synchronisation and is intended for clients that skip vaSyncSurface, so enabling it globally can make high-bitrate playback stutter. Keep both local to the application that needs them.

## Browser setup

Firefox needs one about:config change: media.hardware-video-decoding.force-enabled set to true. The README no longer asks for the older list of RDD and EGL switches that the master README carried for the NVDEC path. Install the module into its own directory so the sandboxed decoder can read it without overwriting the system driver, then launch Firefox with the two libva variables.

```sh
driverdir="$(pkg-config --variable=driverdir libva)/ultra-direct"
sudo install -Dm755 build/nvidia_drv_video.so "$driverdir/nvidia_drv_video.so"
LIBVA_DRIVER_NAME=nvidia LIBVA_DRIVERS_PATH="$driverdir" NVD_LOG=debug firefox
```

On X11, add MOZ_X11_EGL=1 if Firefox is not already using EGL. To confirm decode is active, play a video and watch the terminal for vaEndPicture lines ending in -> 0; that output comes from the debug logging the command above enables.

Chrome and Chromium require the direct backend and a set of feature flags rather than an environment-only setup. The ultra-direct README gives separate flag sets for X11 and Wayland. On X11 the list includes Vulkan, DefaultANGLEVulkan, VulkanFromANGLE, AcceleratedVideoDecodeLinuxGL, AcceleratedVideoDecodeLinuxZeroCopyGL, VaapiOnNvidiaGPUs and VaapiIgnoreDriverChecks. The Wayland command swaps the Vulkan flags for --ozone-platform=wayland, --use-gl=angle, --use-angle=gl and --disable-features=Vulkan. Some Wayland builds also need --disable-gpu-sandbox, which the README explicitly restricts to trusted local playback tests because it reduces process isolation.

## What the alpha does not cover

Hardware support is the largest unknown. The release notes name a GTX 760, GTX 1060, RTX 5070 and an Intel HD 4600 as the author's test machines, plus traces submitted by three other users. That is enough to show the approach works across several generations and not enough to promise it works on your card. Fermi and Maxwell are called out as significant gaps, and the README points to its own tested-GPU document and codec coverage document rather than inheriting the old codec table.

The dependency on unstable kernel interfaces is the second risk. The driver now issues commands the kernel module does not expose as a stable ABI, so a new NVIDIA driver release can change behaviour without a corresponding change in VA-API. The author tested against 470, 580 and 620 series drivers and found small differences, which is reassuring but is one tester's sample. Logs from NVD_LOG=debug are the expected first step when something breaks.

If a card is unsupported, the project ships a tracer that records NVIDIA's own decoder submissions and a compatibility report template. Building it produces an archive that may contain local paths, memory addresses and video fragments, so the README asks users to read report.txt and capture.txt before attaching it to an issue. That is also the quickest path to getting a GPU added to the supported list.

For a machine that has to keep decoding video today, the practical sequence is to build the branch in a scratch directory, run vainfo against the local build, and leave the packaged master driver in place until the test passes on your GPU. To report a result, run `meson compile -C build trace-compat` from the repository root, inspect the printed archive, and attach it to the project's compatibility issue template with your distribution and test output.

## Sources

- [NVIDIA VA-API Driver Ultra Direct Edition Brings Zero-Copy Decoding, No CUDA](https://www.phoronix.com/news/NVIDIA-VA-API-Ultra-Direct)
- [nvidia-vaapi-driver release UD-v0.0.1.alpha](https://github.com/elFarto/nvidia-vaapi-driver/releases/tag/UD-v0.0.1.alpha)
- [nvidia-vaapi-driver ultra-direct branch README](https://github.com/elFarto/nvidia-vaapi-driver/blob/ultra-direct/README.md)
- [libva 2.23.0 release](https://github.com/intel/libva/releases/tag/2.23.0)
- [NVIDIA open-gpu-kernel-modules](https://github.com/NVIDIA/open-gpu-kernel-modules)

## FAQ

**Does the ultra-direct branch still require CUDA?**

No. The ultra-direct branch submits decode work directly to the NVIDIA kernel driver, with no CUDA initialisation or library dependency. The old master branch translated VA-API calls into NVDEC calls through NVIDIA's user-space libraries, but that translation layer is removed in the new design.

**What is the minimum libva version needed to build the ultra-direct branch?**

The branch requires libva 2.23 or newer, which corresponds to VA-API 1.23 or newer. Older headers lack VAProfileH264High422, so the newer libva is not optional. Debian 13 ships libva 2.22, so check the installed version with pkg-config before assuming a recent distribution is sufficient.

**Does the ultra-direct driver work with Firefox's RDD sandbox enabled?**

Yes. The new driver runs inside the RDD sandbox, so the old MOZ_DISABLE_RDD_SANDBOX=1 workaround is no longer required. The module has to be placed where the sandboxed process can read it, which is why the README suggests installing it into its own directory rather than overwriting the system driver.

**Can I decode on an NVIDIA GPU and display on a different GPU with this driver?**

Yes. The alpha can decode on an NVIDIA card and present on an Intel integrated GPU or another NVIDIA card. AMD is expected to work as well per the release notes, but the author does not have AMD hardware to test it on. The old design generally tied decode and display to the same GPU.

**Which NVIDIA driver branches were tested with the ultra-direct alpha?**

Driver branches 470, 580 and 620 were tested, and the release notes say differences between them were surprisingly small. The tested hardware is a sample rather than a matrix, and the notes recommend keeping a copy of the previous driver if you rely on hardware decoding day to day.
