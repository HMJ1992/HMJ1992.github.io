---
title: "What DRBD Back in the Linux 7.5 Kernel Means for Two-Node Replication"
date: 2026-12-15 09:28:52
updated: 2026-12-15 09:28:52
tags:
  - linux
  - storage
categories:
  - Self-Hosted
keywords: "drbd, linux, storage, replication, what drbd back in the linux 7 5 kernel means for two node replication"
description: "Linux 7.5 revives the mainline DRBD driver with DRBD 9.x compatibility and a TCP transport. Here is what the change means for a two-node replicated block device, from protocol choice to split-brain recovery."
cover: /img/covers/04dc10d5.webp
abbrlink: "04dc10d5"
---
The DRBD driver in the mainline Linux kernel is getting a long-overdue rebuild in Linux 7.5, according to a Phoronix report on December 14. The merge brings roughly fifteen years of changes from the out-of-tree code into the kernel tree, including DRBD 9.x compatibility, a TCP transport and DAX/PMEM metadata access.

For most homelab and small-production pairs, DRBD has meant one of two things: the in-tree module that ships with a distribution kernel but stopped tracking upstream DRBD over a decade ago, or LINBIT's out-of-tree module loaded [through DKMS or a vendor package](/posts/16248f62/). The 7.5 work narrows that gap. The size of the change is worth pausing over: 61,956 lines added and 14,956 removed in the driver, closer to importing a new subsystem than to a bug-fix series. If you run a two-node mirror today, the upgrade path is less about new features and more about which module actually loads after the kernel changes.

## What actually changed in Linux 7.5

DRBD has been in the mainline kernel since Linux 2.6.33 in 2009. While LINBIT kept developing DRBD 9 out of tree, the mainline copy stayed near the DRBD 8 era, which is why most DRBD 9 deployments load a module built against the running kernel rather than the one built into it. The Linux 7.5 block tree now carries DRBD 9.x compatibility, a TCP transport implementation, a transport abstraction layer and DAX/PMEM support for metadata access, as summarized in the Phoronix report.

That does not pull the whole product line into the kernel. LINSTOR, DRBD Reactor and DRBD Proxy remain separate projects and packages, and DRBD Proxy is sold under a commercial contract. What changes is the kernel side of basic replication: the block driver, its transport and its metadata handling. Userspace is still drbd-utils, and configuration still lives under `/etc/drbd.d`.

There is a practical trap in that arrangement. A distribution can ship both an in-tree module and an out-of-tree kmod package, and which one loads depends on package ordering, modprobe aliases and initramfs contents. Before the kernel change, `modinfo -F filename drbd` on each node tells you which file the kernel will load. After the upgrade, run it again; a different path means you are running different code than you planned for.

## The two-node model and what protocol C costs

[DRBD mirrors a block device between hosts over TCP](/posts/427794a0/). It is shared-nothing: each node keeps its own copy of the data and its own metadata, and writes are ordered by the DRBD state machine. A resource contains one or more volumes; each volume has a local [backing device](/posts/044ff407/), a device node such as `/dev/drbd0`, and a peer connection. One node holds the Primary role and serves reads and writes. The other holds Secondary and writes to its backing device only when the Primary tells it to.

Role and disk state are separate things. A node can be Primary with a Diskless disk state, for example after its local device fails, and a Secondary can be UpToDate. `drbdadm` reports the two separately, which matters when you decide whether a node is fit to promote.

The protocol setting decides when a write is acknowledged, and therefore what a failure costs.

| Protocol | Write is acknowledged after | What a link failure can lose | Where it fits |
|---|---|---|---|
| A | Local disk write completes and the packet is queued | Writes still in the send queue | Long-distance links where round-trip time dominates |
| B | The peer has received the write into memory | Acknowledged writes if both nodes lose power at once | Links where a small window is acceptable |
| C | Both nodes have written to disk | No acknowledged write is lost; writes stall while the peer is unreachable | LAN pairs and the usual HA default |

Protocol C is the DRBD default, which is why a fresh pair usually behaves synchronously without extra tuning. The cost is at least one network round trip per synchronous write. On a 1 ms RTT link that is roughly 1 ms of added latency per write, a figure derived from the protocol semantics rather than a benchmark; queue depth and batching change the effective number. For a two-node setup on the same switch, that is usually acceptable. For a stretched pair across a region, protocol A or B plus application-level replication is often the better trade.

## A minimal DRBD 9 resource file

DRBD 9 still accepts the older flat syntax, but the volume-block form is clearer once a resource has more than one volume. This example is a two-node, single-volume resource with internal metadata, matching the layout in the LINBIT 9 user guide:

```
# /etc/drbd.d/r0.res -- identical file on both nodes
resource r0 {
  protocol C;

  on node1 {
    node-id 0;
    address 10.1.1.31:7788;
    volume 0 {
      device /dev/drbd0;
      disk /dev/vg0/lv0;
      meta-disk internal;
    }
  }

  on node2 {
    node-id 1;
    address 10.1.1.32:7788;
    volume 0 {
      device /dev/drbd0;
      disk /dev/vg0/lv0;
      meta-disk internal;
    }
  }
}
```

The node-id values must be unique and start at zero. The replication port sits in the 7788 to 7799 range, and both directions must be open in the firewall. Internal metadata lives at the end of the backing device, so size the filesystem to the DRBD device rather than to the raw logical volume. The resource file must be identical on both nodes, and it is read by `drbdadm`, not by the kernel directly.

Bringing up a brand-new pair takes four commands, with the first two run on both nodes and the promotion run on one:

```
drbdadm create-md r0
drbdadm up r0

# node1 only, for the initial synchronization
drbdadm primary --force r0
drbdadm status r0
```

Run `create-md` once per resource, before the resource is up. The `--force` flag is for the very first promotion of an empty pair with no data to preserve; using it on a pair that already holds data is how people overwrite the copy they wanted to keep. Wait for the initial sync to finish, create the filesystem on `/dev/drbd0` on the Primary, mount it, and let DRBD replicate the block device underneath.

Since DRBD 9.3, `create-md` also fixes the quick-sync bitmap granularity, 4 KiB per bit by default. A coarser bitmap shrinks metadata and resync bookkeeping, at the price of a coarser resync:

```
drbdadm create-md --bitmap-block-size=64k r0
```

Use a non-default granularity only when every node runs DRBD 9.3 or later. An older peer assumes 4 KiB per bit and will warn in the kernel log, and a resync to it can repeat without finishing.

## Reading state without /proc/drbd

The DRBD 9 user guide marks `cat /proc/drbd` as deprecated for status information. Use `drbdadm status` and the state subcommands instead:

```
drbdadm status r0
drbdadm cstate r0
drbdadm dstate r0
drbdsetup status r0 --verbose --statistics
```

`drbdadm status` shows the connection state, the disk state and the replication state for each peer. A healthy connected pair reports `Established` for the connection and `UpToDate` for the local disk and the peer disk. During a resync, the replication field shows `SyncSource` or `SyncTarget`; a node that cannot reach its peer shows `StandAlone` or `WFConnection`, and a failed local device shows as `Diskless` or `Failed`. The verbose statistics view adds counters and timing that are more useful than the one-line state when a link is slow but not down.

Version reporting deserves its own check. `drbdadm --version` prints the userspace tool version and the kernel module version. After a kernel upgrade, compare that output with `modinfo drbd`. If the loaded module reports a version that does not match the packages you installed, find out why before promoting anything.

## Split brain, quorum and recovery

Split brain happens when both nodes believe they are Primary and both accept writes. The usual trigger is a failed replication link combined with an automatic promotion on the Secondary, or an operator promoting the wrong side during an outage. DRBD detects the divergence and leaves the resource in `StandAlone` on both sides rather than silently merging two histories.

Recovery starts with a decision, not a command. Pick the node whose data you want to keep. On the node whose changes you are discarding, disconnect the resource, demote it, and reconnect with `--discard-my-data`:

```
# on the node being discarded
drbdadm disconnect r0
drbdadm secondary r0
drbdadm connect --discard-my-data r0

# on the surviving Primary
drbdadm connect r0
```

The discarded side rolls back its local changes and then receives the surviving side's modifications; it is not forced through a full device resync. Do not skip the demotion step, and do not run `--discard-my-data` on the node you intend to keep.

Quorum is the other half of the failure story. DRBD 9 can require a majority of configured nodes to be visible before a Primary keeps serving writes; without quorum, a lone node may suspend IO instead of continuing as a writer. Whether a node can auto-promote after a reboot depends on the same settings. Do not assume the defaults match your intent: `drbdadm dump all` prints the effective configuration, including quorum and auto-promote values inherited from global config.

There is one more command that shows up in guides and should be treated with suspicion:

```
drbdadm new-current-uuid --clear-bitmap r0/0
```

It marks both sides as UpToDate and skips the initial resync. On empty devices that is a shortcut; on devices with data it is a fast way to corrupt them. The LINBIT guide says as much, and it is worth repeating because the command looks harmless in a copy-pasted runbook.

## What to check before moving a pair to the in-tree driver

Linux 7.5 is the kernel-side merge; your distribution still has to ship it, and your drbd-utils has to match. Before changing a working pair, capture the current state on both nodes:

```
uname -r
modinfo -F filename drbd
modinfo -F version drbd
drbdadm --version
grep CONFIG_BLK_DEV_DRBD /boot/config-$(uname -r)
drbdadm dump all > /root/drbd-effective-$(uname -r).conf
```

The first line tells you the running kernel, the next two tell you which module file is loaded and its version, and `drbdadm --version` ties the userspace tools to that module. The kernel config line confirms whether the in-tree driver is built as a module or built in; on a distribution kernel it is normally a module. Keep the dump file: it is the baseline for comparing effective settings after the upgrade.

Then test on a scratch pair, not on the pair that serves your data. Create a loopback-backed or small-LV resource on two test machines or VMs running the new kernel, run the four bring-up commands, promote and demote, and pull the cable or block port 7788 to watch the connection state. A pair that survives a link drop and a clean demote is ready for a planned failover. A pair that does not should stay on the old kernel until the distribution's module and drbd-utils catch up.

Run the capture block on both nodes now, before the kernel package arrives, and keep the output next to the upgrade plan. When the new kernel boots, run it again and diff the module path; if `modinfo -F filename drbd` changed, you are testing new kernel code, and the next step is a planned failover, not an unplanned one.

## Sources

- [Distributed Replicated Block Device "DRBD" Being Revived In Linux 7.5](https://www.phoronix.com/news/Linux-7.5-DRBD)
- [Distributed Replicated Block Device - DRBD, Linux kernel documentation](https://docs.kernel.org/admin-guide/blockdev/drbd/)
- [The DRBD 9 User Guide, LINBIT](https://linbit.com/drbd-user-guide/drbd-guide-9_0-en/)
- [LINBIT drbd-utils repository](https://github.com/LINBIT/drbd-utils)
- [CONFIG_BLK_DEV_DRBD in the Linux kernel Kconfig](https://github.com/torvalds/linux/blob/master/drivers/block/drbd/Kconfig)

## FAQ

**What is the main difference between the in-tree DRBD module and the out-of-tree module?**

The in-tree module ships with a distribution kernel but stopped tracking upstream DRBD over a decade ago, staying near the DRBD 8 era. LINBIT kept developing DRBD 9 out of tree, which is why most DRBD 9 deployments load a module built against the running kernel through DKMS or a vendor package. Linux 7.5 narrows that gap by bringing DRBD 9.x compatibility, a TCP transport and DAX/PMEM metadata access into the mainline block tree.

**How do I check which DRBD module the kernel is actually loading?**

Run `modinfo -F filename drbd` on each node before the kernel upgrade, then run it again after. A different file path means you are running different code than you planned for. This matters because a distribution can ship both an in-tree module and an out-of-tree kmod package, and which one loads depends on package ordering, modprobe aliases and initramfs contents.

**Which DRBD protocol should a two-node setup use?**

Protocol C is the DRBD default and fits LAN pairs and the usual HA default. Both nodes write to disk before a write is acknowledged, so no acknowledged write is lost, but writes stall while the peer is unreachable and each synchronous write costs at least one network round trip. On a 1 ms RTT link that is roughly 1 ms of added latency per write. Protocol A or B is often the better trade for stretched pairs.

**How do I recover from DRBD split brain?**

Pick the node whose data you want to keep. On the node whose changes you are discarding, run `drbdadm disconnect r0`, then `drbdadm secondary r0`, then `drbdadm connect --discard-my-data r0`; on the surviving Primary, run `drbdadm connect r0`. The discarded side rolls back its local changes and receives the surviving side's modifications rather than being forced through a full device resync. Do not skip the demotion step, and do not use `--discard-my-data` on the node you intend to keep.

**Why does `cat /proc/drbd` no longer show useful status?**

The DRBD 9 user guide marks `cat /proc/drbd` as deprecated for status information. Use `drbdadm status r0` and the state subcommands instead, which report connection state, disk state and replication state for each peer. A healthy connected pair reports `Established` for the connection and `UpToDate` for the local and peer disks.
