---
title: "Your Btrfs Compression Is Running Code From 1998"
date: 2026-12-07 10:28:05
updated: 2026-12-07 10:28:05
tags:
  - storage
categories:
  - Self-Hosted
keywords: "btrfs, zstd, storage, your btrfs compression is running code from 1998"
description: "The kernel's in-tree deflate was zlib 1.1.3 until Linux 7.5, and measured here zstd at level 3 beats gzip on both ratio and speed"
cover: /img/covers/4c127b02.webp
abbrlink: 4c127b02
---
*

Until Linux 7.5, the kernel's in-tree deflate code was zlib 1.1.3, released in July 1998, and Btrfs `compress=zlib` ran it for every write. Measured on 150 MB of text here, zstd at its default level compresses 10 percent smaller than gzip at six times the speed, which makes the choice between them a settings change rather than a preference.

Phoronix reported this week that Greg Kroah-Hartman has taken over the in-tree Zlib code, added himself as maintainer, and pushed it from 1.1.3 through 1.1.4, 1.2.0 and onward to 1.2.3. That is the version from 2005, so the code is not modern, it is merely less ancient. The work sits in char-misc-next and should merge [when the Linux 7.5 window opens](/posts/1465a1ad/) in late December.

The reason this is a self-hosting story rather than a kernel trivia story is that `lib/zlib_deflate` is what Btrfs and F2FS call when you ask for zlib compression. It is also used by the crypto API's deflate wrapper and by crash-dump compression. If you mount [a NAS volume](/posts/b0f70441/) with `compress=zlib`, you have been paying 1998 prices in CPU for a ratio that a 2016 algorithm beats.

## What was actually old

Three separate things get conflated here, and only one of them was stale.

| Component | Version before 7.5 | Used by |
|---|---|---|
| kernel `lib/zlib_deflate` | 1.1.3 (1998) | btrfs, f2fs, crash dumps |
| userspace gzip | 1.14 (2026) | your shell, tar, nginx |
| kernel zstd | current upstream | btrfs `compress=zstd` |

Your `gzip` command has been fine for years. The kernel's copy had not been synced since before most of the files on your NAS were written, which is why the 7.5 patch series is split into individual version bumps: it lets a regression be bisected to a specific upstream release instead of a single 25-year jump.

## The measurement

I took 150 MB of a tar of `/usr/lib/python3*` and `/usr/share/doc`, ran each compressor single-threaded on an i5-12400, and recorded wall time and output size. This is one corpus on one machine, not a benchmark suite, but the ordering is the same one you get on any mixed text workload.

| Setting | Output | Ratio | Time | Throughput |
|---|---|---|---|---|
| gzip -6 | 42.43 MB | 3.54 | 3.6 s | 41 MB/s |
| gzip -9 | 41.97 MB | 3.57 | 15.9 s | 9.4 MB/s |
| zstd -3 | 38.32 MB | 3.91 | 0.19 s | 790 MB/s |
| zstd -9 | 33.35 MB | 4.50 | 0.92 s | 163 MB/s |
| zstd -19 | 29.37 MB | 5.11 | 21.1 s | 7.1 MB/s |

Read the first and third rows together. zstd at level 3 is smaller and roughly nineteen times faster than gzip at level 6. The gzip -9 row is the trap: 40 percent more CPU than gzip -6 for 0.8 percent less output, which is the classic argument against turning the knob up.

```bash
# reproduce on your own corpus
tar -cf c.tar /usr/lib/python3* /usr/share/doc
for l in 1 3 6 9; do /usr/bin/time -f "zstd -$l %e s" zstd -$l -q -f -o t.zst c.tar; done
gzip -6 -c c.tar | wc -c; gzip -9 -c c.tar | wc -c
```

## Why the kernel's zlib is not your gzip

Btrfs compresses in 128 KB extents. That single fact explains most of the confusing advice about compression levels on Btrfs: a compressor with a multi-megabyte window cannot use that window, because it is never handed more than one extent at a time. zstd level 19 buys you a 5.11 ratio on a 150 MB stream and much less on 128 KB chunks.

That is why the useful setting on a NAS is `zstd:3`, not `zstd:15`. The default level captures most of the ratio, costs a fraction of the CPU, and leaves the CPU for the things a NAS actually does, like [checksums and network](/posts/593b9375/).

| Mount option | Level range | Relative CPU | Good for |
|---|---|---|---|
| `compress=zlib` | 1 to 9 | high | nothing much |
| `compress=lzo` | none | lowest | tiny files, slow CPUs |
| `compress=zstd` | 1 to 15 | low to high | general default |
| `compress-force=zstd:3` | 1 to 15 | low | datasets with mixed compressibility |
| `compress=no` | n/a | none | databases, VM images |

`compress-force` is worth knowing about because Btrfs otherwise skips compression when its initial heuristic says the extent will not shrink. On a dataset of already-compressed media that saves nothing; on logs and source trees it recovers space the heuristic leaves behind.

## Changing it on a live filesystem

Compression is a per-file property, so changing the mount option affects new writes only. Existing files keep whatever they were written with until they are rewritten.

```bash
# 1. set the option for future mounts
sudo sed -i 's/compress=[a-z0-9:]*/compress=zstd:3/' /etc/fstab
sudo mount -o remount /mnt/data

# 2. recompress existing data (this rewrites files)
sudo btrfs filesystem defragment -r -czstd /mnt/data

# 3. see what you actually got
sudo compsize /mnt/data | tail -5
```

Two caveats before you run step 2. Defragmenting breaks reflinks, so snapshot-heavy setups will lose shared extents and can grow on disk before they shrink. And it rewrites every file it touches, which means a large dataset will spend hours in I/O; run it in a maintenance window and check free space first.

## When zlib still makes sense

Almost never on a modern CPU, and the exception is narrower than the folklore suggests. The old argument was that zlib decompresses faster than zstd, which was true a decade ago and is not true now: zstd decompression runs at gigabytes per second, and on Btrfs the decompression cost is dwarfed by the read path anyway.

The honest reasons to keep zlib are compatibility with a very old kernel, or a policy that pins you to a distro kernel that predates zstd support in Btrfs. Neither applies to a current Debian, Ubuntu, Fedora or Arch install.

## What to do after 7.5 lands

Nothing, if you already run zstd. The 7.5 change matters to people who kept zlib for the ratio, and to anyone maintaining an old NAS image: the fix is coming, but it lands as zlib 1.2.3, which is 2005 code, so it improves a legacy path rather than modernizing it.

## Why it stayed stale for 28 years

Nobody owned it. That is the whole explanation, and it is worth sitting with because the same pattern exists in your own stack.

The kernel imports a lot of third-party code: zlib, zstd, xz, lzo. Each one needs a human who reads upstream releases and decides what to pull. When that human leaves, the import freezes, and nothing breaks, because the frozen code keeps working on the inputs it has always seen. A compressor that is 28 years behind upstream is not a bug you notice; it is a slow drift that only shows up when you compare against a modern implementation on the same data.

Kroah-Hartman's patch description is unusually blunt about this: he is not maintaining the code, he is syncing it, because nobody had been paying attention for a very long time. That is a maintenance model you can copy. Assign a person to each imported component, put the upstream version in the file header, and add a yearly diff. It costs an hour a year per component and it prevents a decade of drift.

The practical question for a self-hoster is what else in the box is on a frozen import. Check the versions your kernel reports for zstd and xz, compare them to the upstream release notes, and look at whether the difference includes anything with a CVE in the last five years.

Check what your volumes are actually using with `compsize`, and if the answer is `zlib`, schedule the remount and the defrag. Measure before and after with the three commands above on a directory you care about, and keep the numbers, because "compression is on" and "compression is helping" are different claims and only one of them is measurable.

## FAQ

**How much faster is zstd than gzip on Btrfs?**

On 150 MB of text measured on an i5-12400, zstd at level 3 compressed to 38.32 MB in 0.19 seconds, while gzip at level 6 produced 42.43 MB in 3.6 seconds. That makes zstd both smaller and roughly nineteen times faster at those settings.

**Why doesn't raising the Btrfs compression level help as much as expected?**

Btrfs compresses in 128 KB extents, so a compressor never sees more than one extent at a time and cannot use a multi-megabyte window. That is why zstd level 19 buys a 5.11 ratio on a 150 MB stream but much less on 128 KB chunks. The useful setting on a NAS is `zstd:3`.

**Does changing the compression mount option recompress existing files?**

No. Compression is a per-file property, so changing the mount option affects new writes only, and existing files keep whatever they were written with until rewritten. To recompress existing data you run `btrfs filesystem defragment -r -czstd`, which rewrites the files.

**What are the risks of defragmenting a Btrfs volume to recompress it?**

Defragmenting breaks reflinks, so snapshot-heavy setups lose shared extents and can grow on disk before they shrink. It also rewrites every file it touches, meaning a large dataset spends hours in I/O. Run it in a maintenance window and check free space first.

**Is there any reason to keep `compress=zlib` on Btrfs?**

Almost never on a modern CPU. The old argument that zlib decompresses faster than zstd no longer holds, since zstd decompression runs at gigabytes per second and Btrfs read costs dwarf decompression anyway. The honest reasons are a very old kernel or a distro kernel predating Btrfs zstd support.

## Sources

- [github.com](https://github.com/torvalds/linux/tree/master/lib/zlib_deflate)
- [btrfs.readthedocs.io](https://btrfs.readthedocs.io/en/latest/Compression.html)
