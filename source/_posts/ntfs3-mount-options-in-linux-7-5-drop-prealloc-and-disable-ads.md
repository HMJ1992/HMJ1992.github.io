---
title: "NTFS3 Mount Options in Linux 7.5 Drop prealloc and Disable ads"
date: 2026-12-30 09:22:50
updated: 2026-12-30 09:22:50
tags:
  - linux
  - self-hosting
categories:
  - Self-Hosted
keywords: "linux, filesystem, ntfs, kernel, self-hosted, ntfs3 mount options in linux 7 5 drop prealloc and disable ads"
description: "The ntfs3 pull request for Linux 7.5 removes the prealloc mount option, makes alternate data streams opt-in, adds a permissions option for WSL volumes, and hardens $LogFile replay on damaged volumes."
cover: /img/covers/27619533.webp
abbrlink: "27619533"
---
An fstab line that has carried prealloc since the drive was first added will fail to mount once the kernel moves to 7.5. The ntfs3 pull request for 7.5-rc1, sent by Konstantin Komarov on 28 December 2026 and archived on lore.kernel.org, removes the prealloc mount option, turns alternate data streams off unless the ads option is given, and introduces a permissions option for trusted WSL volumes. Phoronix summarised the merge on 29 December.

The diffstat is 16 files changed, 1184 insertions and 707 deletions. Most of that sits in log replay validation, and the option changes occupy a few dozen lines in fs/ntfs3/super.c. Options are the part that can break an existing machine, because the failure happens at boot rather than at the next file operation.

A kernel that does not recognise an option does not skip it. ntfs_fs_parse_param passes each key to fs_parse and, for a key that is absent from ntfs_fs_parameters, prints `ntfs3: unknown option "prealloc"` with a help string and returns -ENOPARAM. The mount fails. An fstab entry without nofail takes the boot down with it.

The kernel documentation page for ntfs3 still described the pre-7.5 behaviour when this was checked: its mount options table lists prealloc and says alternate data streams are "Enabled by default". The pull request adds nine lines to Documentation/filesystems/ntfs3.rst, and docs.kernel.org had not picked them up yet. Where the page and the pull request disagree about 7.5, the pull request matches the merged tree.

## The three option changes in one table

| Option | 7.4 and earlier | 7.5 | Edit for an existing fstab line |
| --- | --- | --- | --- |
| prealloc | accepted, reserved space ahead of writes | removed, rejected as an unknown option | replace with delalloc |
| ads | on without asking | only when ads or ads=1 is given | add ads if colons are meant as streams |
| permissions | did not exist | pulls file types, device numbers and special mode bits from WSL metadata | add only on a volume you wrote yourself |
| delalloc | available, opt-in | unchanged | safe on both kernels |

prealloc is gone rather than deprecated. The parameter is no longer in ntfs_fs_parameters in the current tree, so there is no alias that keeps an old fstab line alive and no warning printed before the mount fails. delalloc is the replacement named in the pull request, and it already existed in 7.4, which makes the edit a single token change that boots on either kernel.

ads changes meaning rather than name. The option is still spelled ads, but the default flipped, so a volume mounted with no ads in the option string now treats a colon as an ordinary character in a file name. Server setups that read streams through the file:stream syntax need the option written out.

permissions is the only addition. It takes nothing on the command line; presence is the whole switch, and the pull request describes it as a way for trusted WSL volumes to supply file types, device numbers and special mode bits that ntfs3 now ignores by default.

## Replacing prealloc with delalloc

The documentation defines prealloc as an option that would "Preallocate space for files excessively when file size is increasing on writes", with the stated benefit of reduced fragmentation under parallel writes to different files. That meant clusters were reserved before the data arrived. delalloc is the same problem solved at the other end: "Delay block allocation for buffered writes until writeback, rather than allocating as each write is issued. This lets the driver allocate larger contiguous runs and reduces fragmentation."

The pull request states the migration in one line: "The 'prealloc' option has been removed. Use 'delalloc' to reduce fragmentation when growing files."

```
# on a kernel from before 7.5
UUID=0A4C8F12-9B77-4E3D-9A21-5C1F2D6E7A90 /mnt/data ntfs3 uid=1000,gid=1000,umask=022,prealloc,iocharset=utf8 0 0

# same volume after the edit, valid on 7.4 and 7.5
UUID=0A4C8F12-9B77-4E3D-9A21-5C1F2D6E7A90 /mnt/data ntfs3 uid=1000,gid=1000,umask=022,delalloc,iocharset=utf8 0 0
```

7.5 makes delalloc safer to run. The series carries "ntfs3: account for delayed reservations in the cluster allocator", and the pull request explains the failure it prevents: concurrent writers could reserve the same space twice, or another allocation could consume it before writeback, and either path left writeback failing with ENOSPC after write() had already returned success. On 7.4 the allocator did not count those reservations; on 7.5 it does.

## Colons in names and the ads default

Alternate data streams are named $DATA attributes reached by appending a colon and a stream name to a file name. The documentation keeps a short worked sequence for them, including a pseudo-stream named query_streams that prints the attached stream names one per line. With the option off by default in 7.5, that syntax stops resolving until ads is present on the mount, while the commit that flips the default says names containing a colon work again by default. The two statements describe the same switch from opposite sides: colon as stream separator when the option is on, colon as part of a name when it is off. The older post on [file name limits](/posts/f6e736ea/) covers what Windows volumes do with unusual names in the other direction.

```
# streams need the option on the mount
mount -t ntfs3 -o ro,ads /dev/sdb1 /mnt/win
cat /mnt/win/report.docx:query_streams
cat /mnt/win/report.docx:ads1
touch /mnt/win/report.docx:ads2
rm /mnt/win/report.docx:ads1

# what a running mount was actually given
findmnt -no OPTIONS /mnt/win | tr ',' '\n' | grep -x ads
```

Two limits survive from the documentation: creating a file together with a stream in a single call is not supported, and renaming a stream is not supported, so a stream has to be added to a file that already exists.

## The permissions option for WSL volumes

The pull request says that by default ntfs3 now takes only the uid, gid and rwx bits from WSL metadata, and that the new permissions option lets trusted WSL volumes supply file types, device numbers and special mode bits as well. A commit in the same series, "ntfs3: do not trust setuid and device nodes from WSL metadata" by Aljo Joby, is the change that narrowed the default.

The practical reading is a trust boundary. A volume whose metadata you wrote from a Windows install under your own control can carry permissions; a removable disk that has been mounted on other machines should not, since the mode bits and device nodes it declares would then be applied on Linux. There is no per-file switch here, only the mount option, so the decision is made once per mount point.

```
# opt in only where the metadata source is trusted
UUID=6B1D0E44-2F8A-4C19-B0E7-9D4A1C5F8E22 /mnt/wsl-data ntfs3 uid=1000,gid=1000,permissions 0 0
```

## Replay and writeback changes that matter on damaged volumes

The largest block of the series is $LogFile replay. The pull request says ntfs3 now checks restart table entries, bitmap ranges and directory index entries more carefully before applying updates, and that these checks "prevent out-of-bounds reads and writes when mounting a damaged volume". The commit list shows the shape of it: validate log replay bitmap buffer spans, reject overflowing replay bitmap ranges, bound the root-index replay offset by the used index area, require a FILE_NAME key before the UpdateFileName replay copy, and handle records where NTFS omits a zero-filled redo or undo buffer. A Windows disk that was not shut down cleanly is the case this is aimed at, and the driver is now less likely to walk off the end of a structure while replaying it.

Writeback gets two changes that a homelab user cannot see until something else goes wrong. The block mapping is now refreshed before I/O is submitted; the pull request notes that a concurrent truncate or hole punch could otherwise redirect a write to a cluster that had been reassigned to another file. After a failed direct write the driver restores the valid data length, so a subsequent read cannot return stale disk contents. Both are the class of bug that produces corruption long after the mount that caused it.

Closer to everyday use, FIEMAP now works on compressed files and marks compressed extents with FIEMAP_EXTENT_ENCODED. Tools that enumerate extents through that ioctl, filefrag among them, can describe where the data of a compressed file sits instead of failing on it, though the documentation for the flag has not changed and the extent list is still only a hint from the filesystem. The remaining fixes in the pull request touch INSERT_RANGE on resident data, permission checks for NTFS system attributes and the statx attributes mask, which now advertises nodump.

```
# extent listing on a compressed file, once the kernel is current
filefrag -v /mnt/win/archive/disk-image.wim | head -20
```

## What to run before the reboot

```
uname -r
grep -n ntfs3 /etc/fstab
findmnt -t ntfs3 -o TARGET,SOURCE,FSTYPE,OPTIONS
```

Testing the option against the kernel that is loaded is the only way to know which parser is in front of you, and it does not need a writable mount:

```
mkdir -p /mnt/ntfs-test
mount -t ntfs3 -o ro,prealloc /dev/sdb1 /mnt/ntfs-test
dmesg | tail -3
```

On 7.5 that returns a parser error and the message in dmesg is the literal string from super.c, help text included. The help text lists uid,gid,umask,dmask,fmask,sys_immutable,discard,force,sparse,nohidden,hide_dot_files,windows_names,showmeta,acl,iocharset,nocase,delalloc,ads,ugm and stops there, so permissions is missing from its own option list; do not read a truncated help string as the full set. A line that still contains prealloc is the thing to fix first, and `grep -n prealloc /etc/fstab` names every one of them before a reboot does.

## Sources

- [NTFS3 Driver Sees Fixes & New Improvements With Linux 7.5, Phoronix](https://www.phoronix.com/news/Linux-7.5-NTFS3)
- [[GIT PULL] ntfs3 changes for 7.5-rc1, lore.kernel.org](https://lore.kernel.org/lkml/20261228110629.11144-1-almaz.alexandrovich@paragon-software.com/)
- [NTFS3, The Linux Kernel documentation](https://docs.kernel.org/filesystems/ntfs3.html)
- [Paragon-Software-Group/linux-ntfs3, tag ntfs3_for_7.5](https://github.com/Paragon-Software-Group/linux-ntfs3/tree/ntfs3_for_7.5)
- [torvalds/linux, fs/ntfs3/super.c](https://github.com/torvalds/linux/blob/master/fs/ntfs3/super.c)

## FAQ

**Will my NTFS drive fail to mount after upgrading to Linux 7.5?**

Yes, if its fstab line contains the prealloc option. The kernel does not skip unrecognized options: ntfs_fs_parse_param passes each key to fs_parse, and a key absent from ntfs_fs_parameters prints `ntfs3: unknown option "prealloc"` and returns -ENOPARAM, so the mount fails. An fstab entry without nofail takes the boot down with it.

**What should I replace prealloc with in my fstab?**

Replace it with delalloc. The pull request states the migration directly: "The 'prealloc' option has been removed. Use 'delalloc' to reduce fragmentation when growing files." delalloc already existed in 7.4, so the single-token edit boots on either kernel. prealloc is gone rather than deprecated, with no alias and no warning before the mount fails.

**Why did my file:stream syntax stop working after the upgrade?**

The ads option still exists under the same name, but its default flipped in 7.5. A volume mounted without ads in the option string now treats a colon as an ordinary character in a file name, so the file:stream syntax stops resolving. Add ads to the mount options if colons are meant as stream separators.

**What does the new permissions mount option do?**

It lets trusted WSL volumes supply file types, device numbers and special mode bits, which ntfs3 now ignores by default. It takes nothing on the command line; presence is the whole switch. Add it only on a volume whose metadata you wrote yourself, since there is no per-file switch, only the mount option.

**How can I check what options a running ntfs3 mount was actually given?**

Use findmnt to print the mount options and filter for the one you want. For example, `findmnt -no OPTIONS /mnt/win | tr ',' '\n' | grep -x ads` shows whether ads is present. Running `findmnt -t ntfs3 -o TARGET,SOURCE,FSTYPE,OPTIONS` lists all ntfs3 mounts with their options before you reboot.
