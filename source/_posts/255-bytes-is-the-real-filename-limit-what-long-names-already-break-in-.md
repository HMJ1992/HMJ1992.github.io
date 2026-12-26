---
title: "255 Bytes Is the Real Filename Limit: What Long Names Already Break in Backups"
date: 2026-12-12 10:37:40
updated: 2026-12-12 10:37:40
tags:
  - linux
categories:
  - Self-Hosted
keywords: "linux, filesystem, backups, 255 bytes is the real filename limit what long names already break in "
description: "NAME_MAX has said 255 bytes for decades without the kernel enforcing it, and 255 bytes is 85 Chinese characters, which is where restores start losing files"
cover: /img/covers/f6e736ea.webp
abbrlink: "f6e736ea"
---
*

The kernel has had `NAME_MAX` at 255 bytes for decades without enforcing it at the virtual filesystem layer. Linus Torvalds now wants a real limit, likely 1 kB, and the interesting part is that 255 bytes is not 255 characters — a Chinese filename hits the wall at 85, an emoji at 63, and your backup tool hits it before your editor does.

Phoronix reported this week that FUSE fixes merged for Linux 7.4, dealing with directory listings containing very long filenames, prompted Torvalds to call for an enforced limit on path component length. His argument is that no real filesystem supports these names anyway, and that the VFS should stop accepting garbage rather than bending over backwards for a bad user.

The subtlety in his message is the reason the suggested limit is 1 kB rather than 255. Windows caps a component at 255 UCS-2 characters; translated to UTF-8 that can be 765 bytes. Since 765 is an awkward number, he proposes 1 kB including the terminating zero.

## The table nobody reads until a restore fails

| Filesystem or format | Per-component limit | ASCII chars | CJK chars | Emoji |
|---|---|---|---|---|
| ext4, XFS, btrfs | 255 bytes | 255 | ~85 | ~63 |
| NTFS | 255 UTF-16 units | 255 | 255 | 127 |
| eCryptfs | ~143 bytes | 143 | ~47 | ~35 |
| APFS (NFD names) | 255 UTF-8 bytes after normalisation | fewer | fewer | fewer |
| Proposed VFS limit | 1 kB including NUL | 1023 | ~341 | ~255 |

The CJK and emoji columns are derived from UTF-8 encoding lengths — three bytes per common Han character, four per emoji — and they are the reason a library of Chinese media files behaves differently from a library of English ones. A title that looks like 90 characters is over the limit, and the tool that notices is usually not the one that created the file.

## Where it breaks first

Not in the editor and not in the shell. It breaks in the layer that has to represent the name in a different container: tar archives, zip files, rsync to an SMB share, a restic snapshot restored onto eCryptfs, [a Docker volume on an overlay filesystem](/posts/044ff407/), a Git checkout on a machine with a different encoding assumption.

The failure modes are all quiet. `tar` truncates and warns. `rsync` copies the file and then fails to delete the old name. A restore completes and one directory silently contains fewer files than the backup did. Nobody notices until they need the file.

```bash
# Find components that are legal on ext4 but dangerous for anything downstream.
find . -mindepth 1 -print0 | python3 -c '
import sys, os
for raw in sys.stdin.buffer.read().split(b"\0"):
    if not raw:
        continue
    name = os.path.basename(raw)
    n = len(name)
    if n > 200:
        print(f"{n:4d} bytes  {raw.decode(\"utf-8\", \"replace\")[:80]}")
' | sort -rn | head -20
```

Run that against a media library and the output explains a class of backup failures that otherwise look random. A 200-byte threshold catches names that are legal today and will collide with the proposed limit, with eCryptfs, or with a Windows destination.

## Why this is a backup problem before it is a kernel problem

A homelab's exposure is not the local filesystem, which is consistent. It is the second and third copies: [the external drive formatted differently](/posts/e23df6d3/), the cloud bucket with its own key constraints, the encrypted container that halves the usable name length. Each hop re-encodes the name and each hop can fail.

The practical rule is to keep the longest component in any tree under 140 bytes, which survives eCryptfs and every UTF-8 filesystem in common use. That is a naming policy, not a kernel patch, and it is enforceable today with a pre-commit check or a cron job that runs the script above and mails you the offenders.

## What changes when the limit is enforced

If the VFS starts rejecting components over the limit, the change is felt at creation time rather than at restore time, which is the point: a program that tries to create a 300-byte name gets an error immediately instead of a file that cannot be backed up. The cost is compatibility with any existing tree that already contains such names, because they become unopenable rather than merely awkward.

That is why the number matters. A 255-byte enforcement would break trees that work today on filesystems with larger limits; 1 kB only breaks the genuinely absurd. Torvalds' argument is essentially that the absurd case is not worth supporting, and the 1 kB figure is chosen to be safely above anything a real filesystem or a Windows-origin tree can produce.

## The Windows corner and the 765-byte case

Torvalds' arithmetic is the part most people skip. Windows limits a path component to 255 UTF-16 code units, and a UTF-8 encoding of 255 code units can reach 765 bytes when the text is dense with characters outside the basic plane. A tree that was legal on Windows for twenty years can therefore exceed 255 bytes the moment it is stored as UTF-8 on Linux.

That is why the proposal is 1 kB rather than 255. Enforcing 255 would make existing Windows-origin trees unreadable on Linux, which is a regression dressed as a cleanup. Enforcing 1 kB only rejects names that no filesystem in common use would have accepted in the first place.

There is a second corner worth knowing: macOS normalises filenames to a decomposed form, so an accented character that is one code point on Linux becomes two on a Mac, and the byte count grows when the file travels. A 120-byte name with heavy diacritics can arrive on the other side of a sync at 180 bytes.

The same applies to backup tools that build their own path representation. A restic snapshot stores paths as strings and will happily record something the target filesystem cannot recreate, and the restore failure appears at the worst possible time: after the source is gone. Testing a restore of one long-named file, rather than trusting the backup log, is the only way to know.

## Destinations are stricter than sources

The filesystem you write to is rarely the strictest thing in the path. SMB shares, cloud object stores used as backup targets, and encrypted containers each impose their own limit, and each of them fails differently: SMB truncates, some object stores accept the key and reject the restore, eCryptfs refuses the write.

Check the destination before the tree grows. A quick way is to create a file with a 240-byte name in the backup target and see whether it lands, then try to restore it. If either step fails, your policy needs to be shorter than 240 bytes, and the 140-byte rule above gives margin for the encrypted case.

## What to do this week

Run the scan above on your two most important trees — photos and documents — and fix anything over 140 bytes by shortening the name and keeping the full title in metadata. Then check your backup tool's behaviour with one deliberately long name in a scratch directory: create it, back it up, restore it, and diff the file count. A restore that completes with fewer files than it started with is the failure this whole discussion is about, and it is better to find it on a test directory than on the night you need the archive.

## FAQ

**Why is the filename limit 255 bytes instead of 255 characters?**

The 255 limit is measured in bytes, not characters. A Chinese filename reaches the wall at about 85 characters and an emoji at about 63, because UTF-8 uses three bytes per common Han character and four per emoji. A title that looks like 90 characters can therefore exceed the limit.

**Why does Linus Torvalds propose 1 kB instead of 255 bytes?**

Windows caps a component at 255 UTF-16 units, and translated to UTF-8 that can reach 765 bytes. Since 765 is an awkward number, Torvalds proposes 1 kB including the terminating zero. Enforcing 255 would make existing Windows-origin trees unreadable on Linux.

**Where do long filenames break first in a backup setup?**

They break in the layer that must represent the name in a different container: tar archives, zip files, rsync to an SMB share, a restic snapshot restored onto eCryptfs, or a Git checkout with a different encoding assumption. The failure modes are quiet — tar truncates and warns, and a restore can complete with fewer files than the backup had.

**What filename length should I keep my files under?**

Keep the longest component in any tree under 140 bytes, which survives eCryptfs and every UTF-8 filesystem in common use. That is a naming policy you can enforce today with a pre-commit check or a cron job. If a test file with a 240-byte name fails to land or restore on your backup target, your policy needs to be shorter than 240 bytes.

**How do I find filenames that are risky for backups?**

Run a scan that lists every path component over 200 bytes, which catches names that are legal today but will collide with the proposed limit, with eCryptfs, or with a Windows destination. Run it against your photos and documents trees and shorten anything over 140 bytes, keeping the full title in metadata. Then test one deliberately long name through a full backup and restore.

## Sources

- [Linus Torvalds Slams Linux's "Garbage Naming Practices" & Proposes 1KB File Name](https://eu.36kr.com/en/p/4114073363433217)
- [Proposal to Increase Long Filename Limit Support · Issue #928 · kdave/btrfs-prog](https://github.com/kdave/btrfs-progs/issues/928)
