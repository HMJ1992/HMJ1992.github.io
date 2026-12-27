---
title: "Bcachefs 1.40 Is All Rust Now and the Upgrade Still Runs Through DKMS"
date: 2026-12-17 09:34:08
updated: 2026-12-17 09:34:08
tags:
  - linux
categories:
  - Self-Hosted
keywords: "bcachefs, filesystem, linux, self-hosted storage, bcachefs 1 40 is all rust now and the upgrade still runs through dkms"
description: "The 1.40 release moved bcachefs to a pure Rust codebase and left it outside the kernel, which makes three versions matter before your pool will mount."
cover: /img/covers/16248f62.webp
abbrlink: "16248f62"
---
Bcachefs 1.40.2 finished its package builds this week, and Phoronix's benchmark of the release, published on 16 December, leads with something you rarely see attached to a filesystem: the code is now 100% Rust, with no C left in the codebase.

Read past the language-war framing. The part that affects a pool mounted on your own machine tonight is narrower. A [storage engine](/posts/1465a1ad/) changed implementation language, the kernel stopped shipping it, and the upgrade path is now a DKMS module plus a userspace tool that has to be at least as new as the filesystem's own [on-disk version](/posts/e23df6d3/). The language is the least of the three things that can stop a mount.

## What the release changes, and what it does not

Phoronix describes 1.40 as the significant out-of-tree update, and that word is doing real work. The project site states the status plainly: as of 6.18, bcachefs is no longer distributed with the kernel and ships as a DKMS module instead, supporting Linux 6.16 and later. Anyone who formatted an array expecting the module to arrive with a kernel upgrade is now maintaining it the way ZFS users always have.

The packaging consequence is bigger than the language change. A module built by DKMS is rebuilt for each kernel you install, so a routine kernel update is also a [storage-module update](/posts/04dc10d5/), and a failed rebuild means the module is simply absent for the running kernel rather than stale but working. The project's manual notes that mount.bcachefs attempts the modprobe itself and reports when that fails, which almost always means the module is not installed for the kernel you booted.

Distribution coverage is uneven on purpose. Arch and NixOS users get everything from the distro's bcachefs-tools package. Debian and Ubuntu users are pointed at apt.bcachefs.org, Fedora at a Copr repository, openSUSE at the build service.

A language migration does not change what a filesystem is judged on. Rust removes whole classes of memory bugs, which for a btree walking user-controlled metadata is a genuine improvement over C. It does not remove logic errors: a misplaced key ordering, a wrong generation number, an off-by-one in bucket accounting all compile cleanly in safe Rust. So the review that matters is behavioral, and the only behavior you can measure is the one on your hardware with your data.

## Three versions have to agree

A bcachefs mount is gated by three separate version numbers, and they are easy to confuse because two of them usually move together.

| Piece | Where it comes from | What happens when it lags |
| --- | --- | --- |
| Kernel module | DKMS build against your running kernel | The filesystem does not mount, because the module is missing |
| Userspace tools | Distro package or apt.bcachefs.org | Tools cannot open a filesystem whose on-disk version is newer |
| On-disk version fields | Written at format time, raised by version upgrades | An older kernel refuses the mount after an incompatible upgrade |

The manual documents the escape hatch for the second row. fsck can run entirely in userspace with -K, in the kernel at mount time with -k, or online against a mounted filesystem, and the same recovery passes execute in every case. That option exists precisely because an older bcachefs-tools binary may not be able to handle a newer filesystem version, which tells you how normal version skew is in practice.

There is a fourth thing that is not a version and still bites: the on-disk feature set written at format time. The manual's on-disk format chapter tags each feature with the release that introduced it, so a filesystem carries a history rather than a single number, and that history is what a mount has to understand.

## Read the versions before you upgrade

Four commands answer whether an upgrade will mount at all.

```bash
uname -r
dkms status bcachefs
bcachefs version
bcachefs show-super /dev/sdb
```

The first tells you which kernel the module has to match. The second lists the DKMS build state, and an entry for a kernel you no longer run is worse than no entry, because it looks healthy in a log. The third is the userspace tool version. The fourth dumps the superblock, including the filesystem's on-disk version and its version-upgrade policy, which is the number that decides whether a new mount will refuse.

Run all four against the array you actually care about rather than against a spare disk, because the on-disk version belongs to that filesystem, not to the machine. A box with three pools can have three different answers.

## Moving a Debian or Ubuntu box to 1.40

The project publishes an apt repository carrying the current tools and the DKMS package. The snippet below is the published one, trimmed to binary packages.

```bash
sudo wget -qO /usr/share/keyrings/bcachefs-archive-keyring.pgp \
  https://apt.bcachefs.org/bcachefs-archive-keyring.pgp

sudo tee /etc/apt/sources.list.d/apt.bcachefs.org.sources > /dev/null <<SOURCES
Types: deb
URIs: https://apt.bcachefs.org/$(. /etc/os-release && echo ${UBUNTU_CODENAME:-$VERSION_CODENAME})/
Suites: bcachefs-tools-release
Components: main
Architectures: $(dpkg --print-architecture)
Signed-By: /usr/share/keyrings/bcachefs-archive-keyring.pgp
SOURCES

sudo apt update
sudo apt install bcachefs-tools bcachefs-kernel-dkms
```

Two details on that page are worth keeping. The repository is built per distribution, so the URI must name your own release codename; pointing a stable box at unstable is how it ends up with dependencies it cannot install. And on Debian 13, bcachefs-kernel-dkms needs a 6.16 or later kernel, which trixie's own kernel is not, so the kernel and its headers come from backports.

There is a Rust-shaped detail in the packaging as well. The repository page notes that trixie builds the tools with its own rustc-web, which puts your distro's Rust packaging inside the build. A C compiler that is too old fails loudly and early. A Rust toolchain mismatch tends to surface as a failed build inside a dependency nobody has heard of, which is a slower thing to diagnose on a machine that will not boot its pool.

## What the benchmark covers, and what it does not

The comparison is 1.40.1 against 1.39.7, using the Debian packages from bcachefs.org, with each release formatted fresh by the matching bcachefs-tools version and mounted with default options, on a Framework Desktop with a Ryzen AI Max+ 395 and a 2TB WD_BLACK SN7100. The summary is faster random reads and slower results elsewhere.

That is a clean method and a narrow result, and the narrowness matters in one specific way. Because both sides were formatted fresh with their own tooling, the comparison folds together two different changes: the code rewrite, and anything that moved in what the tools write at format time. An in-place upgrade of an existing filesystem gets only the first half. If a default shifted between 1.39 and 1.40, the benchmark reports it as a performance difference even though nothing about an existing array changed.

What the test cannot tell you is how a four-disk array with device labels, background targets and snapshots behaves, because the machine has one NVMe and default mount options. Treat the direction of the result as a reason to re-run your own workload, not as a prediction of it. A bare fio pass takes a minute:

```bash
fio --name=randread --filename=/mnt/pool/fio-test.bin --size=8G \
  --rw=randread --bs=4k --iodepth=32 --numjobs=4 \
  --time_based --runtime=60 --group_reporting
```

Run that before and after the upgrade on the same pool, delete the test file, and you have a number from your own disks instead of someone else's.

## Format choices that outlive the upgrade

The defaults are documented in the man page, and every one of them is something an upgrade will not change retroactively.

| Flag | Documented default | What it fixes for the life of the filesystem |
| --- | --- | --- |
| --data_checksum | crc32c | Checksum type for file data extents |
| --metadata_checksum | crc32c | Checksum type for btree and superblock data |
| --compression | none | Whether new writes are compressed inline |
| --btree_node_size | 256k | Btree node size, which shapes metadata IO |

The compression row is the one people get wrong. Formatting without compression and enabling it later is not the same as formatting with zstd, because existing extents keep the layout they were written with until something rewrites them. On a new pool that decision costs nothing to make correctly and is expensive to revisit.

The version-upgrade policy is the other setting worth understanding. Mounting with version_upgrade=compatible is the default, and the manual is explicit about the trade: compatible metadata upgrades may be applied automatically, and an older kernel may downgrade those compatible version fields when it mounts the filesystem. The incompatible value exists for a deliberate one-way upgrade that may prevent mounting with older kernels. Nothing in a routine upgrade forces it, and on a pool you might need to roll back, it is the setting that removes the rollback.

## When the mount refuses

Order of operations matters more than any single flag. If a mount fails after an upgrade, the first question is which of the three versions is short, and the superblock dump answers it without writing a byte.

When a filesystem needs inspection rather than a mount, the recovery tools are built to be safe by default. The nochanges mount option disallows any write to the underlying devices, and fsck -n implies it, so a check tells you what would be repaired without repairing it. The other fsck flags map to the same intent: -p for automatic repair with no questions, -f to force a check on a filesystem marked clean, -K when the in-kernel fsck is not an option because the tools are ahead of the module.

Do the superblock dump first, confirm the DKMS entry matches the kernel you are about to boot, and take one check run against the array while it is unmounted. If the on-disk version is already ahead of the tools installed on the box, upgrade the tools and leave the mount alone until every number agrees.

## Sources

- [Bcachefs 1.40 Benchmarks Show Faster Random Reads But Slower Elsewhere](https://www.phoronix.com/review/bcachefs-140)
- [bcachefs project site](https://bcachefs.org/)
- [bcachefs: Principles of Operation (PDF)](https://bcachefs.org/bcachefs-principles-of-operation.pdf)
- [bcachefs-tools Debian and Ubuntu repository](https://apt.bcachefs.org/)
- [bcachefs.8 manual page](https://github.com/koverstreet/bcachefs-tools/blob/master/bcachefs.8)

## FAQ

**Does bcachefs 1.40 still ship with the Linux kernel?**

No. As of kernel 6.18, bcachefs is no longer distributed with the kernel and ships as a DKMS module instead, supporting Linux 6.16 and later. A DKMS module is rebuilt for each kernel you install, so a routine kernel update is also a storage-module update.

**Why won't my bcachefs filesystem mount after a kernel update?**

The DKMS module rebuild probably failed, leaving the module absent for the running kernel. mount.bcachefs attempts the modprobe itself and reports when that fails, which almost always means the module is not installed for the kernel you booted. Check the DKMS build state with `dkms status bcachefs`.

**What is the difference between compatible and incompatible version upgrades?**

Mounting with version_upgrade=compatible is the default: compatible metadata upgrades may be applied automatically, and an older kernel may downgrade those compatible version fields when it mounts the filesystem. The incompatible value exists for a deliberate one-way upgrade that may prevent mounting with older kernels.

**Can I use older bcachefs-tools with a newer filesystem?**

Not reliably. Tools cannot open a filesystem whose on-disk version is newer than the tools themselves. The manual documents fsck running entirely in userspace with -K as the escape hatch, which exists precisely because an older bcachefs-tools binary may not be able to handle a newer filesystem version.

**Does the 1.40 benchmark apply to an in-place upgrade of my existing pool?**

Only partly. Both releases in the comparison were formatted fresh with their own tooling, so the results fold together the code rewrite and anything that moved in what the tools write at format time. An in-place upgrade gets only the first half, and the test used a single NVMe with default mount options rather than a multi-disk array.
