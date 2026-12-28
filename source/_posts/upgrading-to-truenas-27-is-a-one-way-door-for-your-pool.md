---
title: "Upgrading to TrueNAS 27 Is a One-Way Door for Your Pool"
date: 2026-12-09 10:29:40
updated: 2026-12-09 10:29:40
tags:
  - cost
categories:
  - Self-Hosted
keywords: "zfs, truenas, upgrades, upgrading to truenas 27 is a one way door for your pool"
description: "A TrueNAS upgrade is two upgrades and only one rolls back, because an upgraded pool refuses to import on the older release you kept"
cover: /img/covers/e23df6d3.webp
abbrlink: e23df6d3
---
*

Upgrading TrueNAS is two upgrades, and only one of them is reversible. The [boot environment](/posts/f644f327/) rolls back the operating system; the pool upgrade does not roll back, and once a feature flag is enabled an older ZFS cannot import the pool at all — so read the flag list before you click, not after.

Phoronix reported this week that TrueNAS 27 is out, built on Linux 6.18 LTS and OpenZFS 2.4. That is a bigger jump than the version number suggests, because OpenZFS 2.4 lands on top of feature work from 2.2 and 2.3 — block cloning, raidz expansion, fast dedup — and each of those is a pool-level change with a one-way latch.

## The two upgrades

| Layer | What changes | Reversible | Mechanism |
|---|---|---|---|
| OS | kernel, middleware, UI | yes | boot environment |
| Pool | feature flags, on-disk format | no | `zpool upgrade` |
| Dataset | properties, recordsize | mostly | `zfs set` |
| Boot pool | separate flags | no | usually left alone |

The UI upgrade handles the first row. It may also offer the second, and that offer is where people get into trouble, because it is presented as a checkbox in a wizard that just restarted a working system.

```bash
zpool status -v
zpool get all tank | grep -E "feature@|version"
zpool upgrade -v
```

The third command lists every feature the running ZFS supports and, critically, whether your pool has it enabled. The output is long; filter it.

```bash
zpool upgrade -v | awk '/POOL FEATURE FLAGS/ {f=1;next} f && /^[a-z]/ {print $1, $NF}' | head -40
```

Anything in that list not marked `ENABLED` is a feature you gain by upgrading, and a feature that pins your pool to this ZFS version or newer. On a pool created two releases ago, expect a handful of disabled flags. On one created this year, expect almost none, and the upgrade is a no-op.

TrueNAS keeps boot environments, and rolling back to the previous one restores the old kernel and middleware. It does not touch the pool. If the new release upgraded the pool on first import, the old release will refuse to import it, and the refusal looks like corruption to anyone reading the error at 2am.

```bash
# what an older ZFS says when the pool is newer than it understands
cannot import 'tank': pool is formatted using a newer ZFS version
```

That message is the entire failure mode. The data is fine; the software is too old to read it. The recovery is to boot the newer release again, which is possible only if you kept it, and impossible if the reason you rolled back was that the newer release would not boot.

## The procedure that survives a bad upgrade

```bash
# 1. record the pre-upgrade state
zpool get all tank > /root/tank-pre-upgrade.txt
zfs list -o name,used,referenced,compressratio > /root/zfs-pre.txt
zpool status -v >> /root/tank-pre-upgrade.txt

# 2. snapshot everything that matters
zfs snapshot -r tank@pre-truenas-27

# 3. verify the last replication is current
zfs list -t snapshot -o name,creation -s creation | tail -5

# 4. scrub, and wait for it
zpool scrub tank && zpool status -x
```

Then upgrade, then verify, then upgrade the pool as a separate deliberate step:

```bash
zpool upgrade tank
zpool status -x
zfs get all tank | grep feature@ | grep enabled
```

[The scrub before the upgrade](/posts/123e7830/) is not optional. If the upgrade surfaces a checksum error that existed beforehand, you want to know it was there, and you want it repaired on the old, known-good release rather than argued about on the new one.

## The features worth the one-way door

Block cloning lets a copy operation reference existing blocks instead of duplicating them, which makes VM clones and snapshot-heavy workflows cheaper. [Raidz expansion lets you add a drive](/posts/b5127c50/) to an existing raidz vdev, which was impossible for a decade and is the reason many pools were rebuilt from scratch. Fast dedup replaces the old dedup table with a more compact structure that does not demand gigabytes of RAM per terabyte of unique data.

| Feature | What it changes | Cost |
|---|---|---|
| Block cloning | copy semantics | none at rest, more metadata |
| Raidz expansion | vdev geometry | reflow writes, long operation |
| Fast dedup | DDT memory footprint | still nonzero, still workload-dependent |

The dedup row is the one that still bites. Fast dedup reduces the memory requirement by a large factor, not to zero, and dedup only pays when the duplication ratio is high enough that the saved writes exceed the table cost. On a media library it is a loss. On a fleet of near-identical VM images it can be a win.

## The kernel jump has its own traps

Linux 6.18 is a long way from whatever the previous TrueNAS shipped, and the storage stack is not the only thing that moved. Network drivers, the SMB server, and the [container runtime](/posts/044ff407/) all changed under the middleware.

| Area | What to verify | Command |
|---|---|---|
| NIC driver | link speed after reboot | `ethtool eth0 \| grep Speed` |
| SMB shares | auth and ACL inheritance | `smbclient -L localhost -U%` |
| NFS exports | client mounts still valid | `showmount -e localhost` |
| Jails and containers | images start, volumes mount | `docker ps -a` |
| SMART and temp | drives enumerated, no new alerts | `smartctl -a /dev/sda \| head` |

The most common post-upgrade surprise is a 10 GbE link that negotiates at 1 GbE because the driver changed its default firmware behaviour. That is not a data risk, but it silently doubles every restore and replication window, and you will notice it a week later during a backup that suddenly runs long.

Capture the pre-upgrade output of those five commands into a file and diff it after the reboot. A diff is faster to read than a memory of how things used to be.

## If you already upgraded the pool

Nothing is broken. You have committed to running TrueNAS 27 or newer, and the practical consequence is that your rollback plan now depends on keeping a working 27 boot environment rather than a 26 one.

Verify the current boot environment is healthy before you need it:

```bash
beadm list
midclt call boot.environment.query | jq '.[] | {name, active, activated}'
```

Keep at least two known-good environments on separate disks if the hardware allows. A boot pool on a single USB stick with one environment is not a rollback plan.

## Decide by what you gain, not by the version number

If you run a single pool of mirrors with no dedup and no raidz expansion plans, the upgrade buys you kernel and driver updates and nothing else. Do the OS upgrade, skip the pool upgrade, and revisit when a feature you actually want appears.

If you have been waiting to expand a raidz vdev or to clone VMs without doubling storage, the pool upgrade is the point of the release, and the right preparation is a verified replica plus a snapshot plus a scrub — in that order, with the replica tested by reading a file out of it. Do the read test. A replica that has never been mounted is a hope.

## FAQ

**Is the TrueNAS pool upgrade reversible?**

No. A boot environment can roll back the operating system, kernel, middleware, and UI, but it does not touch the pool. A pool upgrade enables feature flags and changes the on-disk format, and once a flag is enabled an older ZFS cannot import the pool. The boot environment is therefore not a rollback plan for the pool.

**How can I see which ZFS features a pool upgrade will enable?**

Run `zpool upgrade -v`. It lists every feature the running ZFS supports and whether your pool has it enabled; anything not marked `ENABLED` is a feature you gain. That feature pins the pool to this ZFS version or newer. Filter the long output before reading it.

**What happens if I roll back TrueNAS after upgrading the pool?**

The old release will refuse to import the pool. The error is `cannot import 'tank': pool is formatted using a newer ZFS version`. The data is fine; the software is too old to read it. Recovery means booting the newer release again, which is possible only if you kept it and impossible if the newer release would not boot.

**What should I do before upgrading a TrueNAS pool?**

Record the pre-upgrade state, snapshot everything that matters, verify the last replication is current, and run a scrub and wait for it. Then upgrade, verify, and upgrade the pool as a separate deliberate step. The scrub is not optional: if the upgrade surfaces a checksum error that existed beforehand, you want it repaired on the old, known-good release.

**What should I verify after upgrading to TrueNAS 27?**

Verify NIC link speed, SMB share auth and ACL inheritance, NFS client mounts, jails and containers starting with volumes mounted, and SMART and temperature output with drives enumerated. Capture the pre-upgrade output of those commands and diff it after reboot. A common surprise is a 10 GbE link negotiating at 1 GbE because

## Sources

- [TrueNAS Documentation Hub](https://www.truenas.com/docs/)
- [Releases · openzfs/zfs · GitHub](https://github.com/openzfs/zfs/releases)
