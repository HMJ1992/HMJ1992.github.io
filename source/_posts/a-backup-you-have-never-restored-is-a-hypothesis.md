---
title: "A Backup You Have Never Restored Is a Hypothesis"
date: 2026-12-09 10:36:40
updated: 2026-12-09 10:36:40
tags:
  - cost
categories:
  - Self-Hosted
keywords: "backups, restore, monitoring, a backup you have never restored is a hypothesis"
description: "A backup job that reports success proves only that bytes were written, and an untested restore is a hypothesis rather than a recovery plan"
cover: /img/covers/123e7830.webp
abbrlink: 123e7830
---
*

A backup job that reports success proves only that bytes were written somewhere. The only claim that survives contact with an outage is a restore you have performed and timed, on a machine that did not host the original — and if that drill is not scheduled, it will not happen.

Noted.lol published a review of Arkeep this week, a self-hosted backup tool, and the review did the thing most reviews skip: it ran a local restore, forced a deliberate failure, and checked the tool's Prometheus metrics. That combination is the right test. A backup product that cannot tell you it failed is [a log file](/posts/965693e8/) with optimistic wording.

## Four levels of proof

Restores are not binary. Each level costs more and proves more, and most homelabs stop at level one.

| Level | Action | Proves | Cost |
|---|---|---|---|
| 1 | archive exists, size plausible | the job ran | seconds |
| 2 | extract one file, compare hash | bytes are intact | minutes |
| 3 | restore the whole dataset, diff trees | permissions, links, xattrs | hours |
| 4 | start the service on restored data | the app can use it | hours + a spare host |

Level two catches the most common silent failure: a snapshot that was truncated when the disk filled, or an encrypted archive whose key you no longer have. Level three catches the failures that only appear in a full tree — hardlinks materialised as copies, sparse files inflated, ownership flattened to root. Level four catches what nobody tests until an incident, which is whether the [database files were consistent](/posts/2e140964/) when they were copied.

## The drill, as a script

```bash
#!/usr/bin/env bash
set -euo pipefail
SNAP="$1"          # e.g. latest
DEST=/var/tmp/restore-drill
rm -rf "$DEST"; mkdir -p "$DEST"

start=$(date +%s)
restic restore "$SNAP" --target "$DEST"      # or: arkeep restore ...
end=$(date +%s)
echo "restore_seconds $((end-start))"

# compare a sample of files against the live tree
find "$DEST/srv/app" -type f -print0 \
  | xargs -0 -n1 -P4 sha256sum > "$DEST/.hashes"
diff <(sort "$DEST/.hashes") <(cd /srv/app && sha256sum -c "$DEST/.hashes" 2>/dev/null | grep OK | sort) \
  && echo "checksums match"
```

The timing lines matter as much as the checksums. A restore that works in nine hours is a different asset from one that works in forty minutes, and only the drill tells you which you own.

## RPO and RTO are the numbers to publish

Recovery point objective is how much data you can lose; recovery time objective is how long you can be down. Both are decisions, and both should be written down before the incident rather than negotiated during it.

| Dataset | Size | Backup interval | RPO | Measured RTO |
|---|---|---|---|---|
| Photos | 2 TB | daily | 24 h | drill result |
| Documents | 200 GB | hourly | 1 h | drill result |
| VM images | 800 GB | daily | 24 h | drill result |
| Databases | 40 GB | 15 min log shipping | 15 min | drill result |

The RTO column stays empty until you run the drill, and that empty cell is the honest state of most homelabs. Fill it with a number from a real restore, including the time to find the repository password and the time to provision the target disk.

A rough planning figure: restore throughput is usually a third to a half of backup throughput, because the target disk is cold and the repository is being read sequentially while being decompressed and decrypted. At 200 MB/s effective, 2 TB takes about 2.8 hours. That arithmetic is the reason to [keep a copy on local disk](/posts/f5fee6c6/) rather than only in object storage across a 100 Mbit link, where the same restore takes 44 hours.

## Failures a restore finds and a backup log never will

Hardlinks become separate files, and a 500 GB mail store becomes 2 TB. Sparse files are written out in full, and a 40 GB VM disk that used 6 GB fills the target. POSIX ACLs and extended attributes vanish if the archive format does not carry them, and a restored Samba share silently loses its permissions. Database files copied while the engine was running are torn, and the restore succeeds until the application tries to open them.

```bash
# check the restored tree for the things archives usually drop
getfattr -R -d "$DEST/srv/share" 2>/dev/null | head
find "$DEST" -type f -links +1 | wc -l
du -sh --apparent-size "$DEST" ; du -sh "$DEST"
```

If the apparent size and the disk usage differ by a lot on the original but not on the restore, your sparse files were expanded.

## Make the drill unskippable

A drill that depends on someone remembering is a drill that runs once. Wire it to [the scheduler](/posts/ec1b1897/) and to [the monitoring you already have](/posts/593b9375/).

```bash
# weekly, Sunday 03:00, restore the newest snapshot and verify
0 3 * * 0 /usr/local/bin/restore-drill latest >> /var/log/restore-drill.log 2>&1
```

Then expose the result as a metric, which is what makes Arkeep's Prometheus endpoint worth having. Push a timestamp and a status:

```bash
echo "restore_drill_last_success $(date +%s)" > /var/lib/node_exporter/textfile/restore.prom
echo "restore_drill_duration_seconds $SECONDS" >> /var/lib/node_exporter/textfile/restore.prom
```

Alert when the timestamp is older than eight days. That single alert covers the case where the drill silently stopped running because the repository password changed, the target disk filled, or the tool's CLI changed its flags after an update.

A backup tool's exit code collapses several distinct failures into one bit, and most schedulers throw that bit away. The metrics Arkeep exposes are more useful because they separate the failure modes.

| Metric | What it catches | Alert condition |
|---|---|---|
| last successful snapshot age | job stopped running | > 2 × interval |
| bytes added per run | a full instead of an incremental | > 20% of dataset |
| repository size growth | retention not pruning | slope > data growth |
| verify errors | bit rot in the repository | any nonzero |
| restore duration | target disk degraded | > 1.5 × 7-day median |

The second row is the one people miss. A backup that suddenly writes the whole dataset every night looks healthy in every dashboard, doubles the repository growth, and is usually caused by a file timestamp change or a container volume that gets a new inode on restart. You find it from a metric, not from a restore.

## Start with the smallest dataset that would hurt

Do not begin with the 4 TB media library. Pick the dataset whose loss would actually disrupt you next week — documents, photos, the password database, the VM that runs your reverse proxy — and drill that one tonight. It will take under an hour, it will probably fail the first time, and the failure will be a permission or a path rather than a catastrophe.

Write the restore command into the same repository as the backup command, with the repository password stored somewhere the drill can read and a human can find during an incident. A backup system whose recovery instructions live in someone's memory has an RTO measured in days.

Schedule the drill before you change anything else about your backup setup. The configuration you have now is either verified or unverified, and after tonight you will know which.

## FAQ

**What is the difference between a backup and a restore?**

A backup job reporting success only proves that bytes were written somewhere. The only claim that survives an outage is a restore you have performed and timed, on a machine that did not host the original. Until you run that drill, your backup is a hypothesis rather than a verified asset.

**What are the four levels of restore proof?**

Level one confirms an archive exists with a plausible size, proving only that the job ran. Level two extracts one file and compares a hash, catching truncated snapshots and lost encryption keys. Level three restores the whole dataset and diffs trees, catching hardlink, sparse file, and ownership failures. Level four starts the service on restored data.

**Why does restore take longer than backup?**

Restore throughput is usually a third to a half of backup throughput, because the target disk is cold and the repository is read sequentially while being decompressed and decrypted. At 200 MB/s effective, a 2 TB dataset takes about 2.8 hours to restore.

**Which failures does a restore find that a backup log never will?**

Hardlinks become separate files, so a 500 GB mail store becomes 2 TB. Sparse files are written out in full, so a 40 GB VM disk that used 6 GB fills the target. POSIX ACLs and extended attributes vanish if the archive format does not carry them, and database files copied while the engine was running come back torn.

**How do I make sure the restore drill actually runs?**

Wire the drill to the scheduler, then expose the result as a metric by pushing a timestamp and status to node_exporter's textfile collector. Alert when the timestamp is older than eight days. That single alert covers the drill silently stopping because the repository password changed, the target disk filled, or the tool's CLI changed its flags after an update.

## Sources

- [restic-restore(1) — Arch manual pages](https://man.archlinux.org/man/restic-restore.1.en)
- [Manually Restore a Cloud Backup with Restic - Local](https://localwp.com/help-docs/troubleshooting/manually-restore-a-cloud-backup-with-restic/)
- [GitHub - restic/restic: Fast, secure, efficient backup program · GitHub](https://github.com/restic/restic)
