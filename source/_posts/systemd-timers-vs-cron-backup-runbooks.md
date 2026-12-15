---
title: Why systemd timers beat cron for backup runbooks
date: 2026-12-13 22:17:37
updated: 2026-12-13 22:17:37
tags:
  - it
  - sysadmin
categories:
  - IT
  - Sysadmin
keywords: it, sysadmin, operations, systemd timers vs cron backup runbooks
description: systemd timers with Persistent=true, RandomizedDelaySec, and OnFailure= give backup jobs catch-up execution after downtime and failure tracking you can…
cover: /img/covers/1d2a3425.webp
abbrlink: "1d2a3425"
---



systemd timers with `Persistent=true`, `RandomizedDelaySec`, and `OnFailure=` give backup jobs catch-up execution after downtime and failure tracking you can query, which a crontab entry cannot do without a wrapper script.

Cron schedules a command for a wall-clock time and forgets it. If the host is down at 02:00, the rsync never runs, and nothing records that it didn't. On systemd, the timer tracks the last trigger in `/var/lib/systemd/timers/` and fires a missed job on the next boot. That difference matters on call: you want a job that either ran or left a [failure unit in the journal](/posts/44f68aec/), not one that silently skipped a night.

## What cron actually guarantees

Read `crontab(5)` closely and the daemon is simple by design: "run this command at this time on this date." Each user has a crontab, commands run as the crontab owner, `SHELL` is `/bin/sh`, `LOGNAME` and `HOME` come from `/etc/passwd`, and `MAILTO` decides where output goes. There is `RANDOM_DELAY` for staggering startups and `CRON_TZ` for timezone, but nothing for "did last night's run succeed," nothing for "run this if we missed it," and nothing that starts a different unit when the job fails.

In practice you end up writing a wrapper: flock, timestamp file, mail on nonzero exit, exit-code logging. That wrapper is exactly the thing you should not be hand-rolling in 2026 when the init system already has a scheduler with dependency ordering and failure propagation.

## The migration: one rsync job

This was a nightly pull of a media/archive tree from a NAS to a local host, plus a write to a backup volume. The old crontab entry, run as root:

```
# /etc/cron.d/nas-backup
SHELL=/bin/sh
MAILTO=ops@example.org
30 2 * * * root /usr/local/sbin/nas-backup.sh >> /var/log/nas-backup.log 2>&1
```

Three problems, all predictable. A reboot at 01:50 meant no backup. If rsync hung on a dead NFS mount, nothing timed out. Failures went to mail that nobody read after the first week.

The replacement is two files. The service does the work:

```ini
# /etc/systemd/system/nas-backup.service
[Unit]
Description=Nightly rsync of NAS archive
Wants=network-online.target
After=network-online.target
OnFailure=nas-backup-failed.service

[Service]
Type=oneshot
User=backup
Group=backup
ExecStart=/usr/bin/rsync -aHAX --delete --numeric-ids \
    --partial --timeout=300 \
    /mnt/nas/archive/ /srv/backup/archive/
Nice=10
IOSchedulingClass=best-effort
IOSchedulingPriority=7
```

And the timer schedules it:

```ini
# /etc/systemd/system/nas-backup.timer
[Unit]
Description=Daily NAS archive backup

[Timer]
OnCalendar=*-*-* 02:30:00
Persistent=true
RandomizedDelaySec=20m
AccuracySec=1min
Unit=nas-backup.service

[Install]
WantedBy=timers.target
```

Install and enable with `systemctl daemon-reload && systemctl enable --now nas-backup.timer`. The `Unit=` line is optional when the timer and service share a name, but I write it out because future-me reads unit files faster than he remembers defaults.

`Persistent=true` is the whole point. systemd stores the last trigger time under `/var/lib/systemd/timers/`. If the host was down at 02:30 and comes up at 09:00, the timer fires once shortly after boot rather than waiting for the next day. Combined with `AccuracySec=1min`, it doesn't fire the instant the network stack is half-up.

`RandomizedDelaySec=20m` spreads jobs across a fleet. If you run thirty hosts all backing up to the same target, that 20-minute window keeps them from landing on the same second. Cron's `RANDOM_DELAY` does something similar but the scaling factor is fixed at daemon startup; systemd re-rolls per trigger.

## Failure tracking with OnFailure

`OnFailure=nas-backup-failed.service` starts another unit when the backup [exits nonzero or times out](/posts/7d141026/). That unit can be a simple alert:

```ini
# /etc/systemd/system/nas-backup-failed.service
[Unit]
Description=Alert on failed NAS backup

[Service]
Type=oneshot
ExecStart=/usr/local/sbin/alert.sh "nas-backup failed on %H"
```

Then, when the backup fails, `systemctl list-units --failed` shows it, `systemctl status nas-backup.service` shows the last run and exit status, and `journalctl -u nas-backup.service` has stdout/stderr with timestamps that survive reboots. That last part is what changes on-call behaviour: a failed run at 02:30 leaves evidence in the journal for days, not a mail in a mailbox.

For runbook purposes, the trigger is the same command either way — `systemctl start nas-backup.service` — and you can watch it with `journalctl -fu nas-backup.service`. No more grepping a text log to work out whether the last run finished.

## Comparison

| Concern | cron | systemd timer |
|---|---|---|
| Missed run while host down | Lost, no record | Catch-up on next boot with `Persistent=true` |
| Staggering across hosts | `RANDOM_DELAY`, fixed at daemon start | `RandomizedDelaySec`, re-rolled per trigger |
| Failure handling | Exit code to `MAILTO`, nothing else | `OnFailure=` unit, `--failed` state |
| Output retention | Whatever the command redirects | journald, with rotation and `journalctl -u` |
| Timeout on hung job | None; job can run forever | `RuntimeMaxSec=` on the service |
| Ordering vs. network/mount | Shell retries | `After=`, `Wants=`, dependency graph |
| Inspect last run | Parse log file | `systemctl status`, `systemctl list-timers` |
| Per-job resource limits | Not available | `Nice=`, `IOSchedulingClass=`, cgroups |

## Verifying the timer and reading the evidence

After enabling, check the schedule and the next fire time:

```
systemctl list-timers --all 'nas-backup*'
```

You get `NEXT`, `LEFT`, `LAST`, `PASSED`, `UNIT`, `ACTIVATES`. If `NEXT` is in the past, something is wrong with the calendar expression or the unit isn't loaded.

Test the catch-up behaviour deliberately. Stop the timer, note the time, disable the service temporarily, reboot or `systemctl restart systemd-timers`, then re-enable. With `Persistent=true` you should see a trigger within the accuracy window. Do this in staging, not on the host holding the only copy of your archive.

Read the run:

```
journalctl -u nas-backup.service --since "2 days ago" -o short-precise
systemctl show nas-backup.service -p Result -p ExecMainStatus -p ActiveEnterTimestamp
```

`Result=success` or `Result=exit-code` tells you how the unit ended without parsing anything. That is the value you put in a monitoring check or an on-call runbook step: "if `Result` is not `success`, check `/srv/backup/archive` free space, then check the NAS mount."

## Pitfalls and how to diagnose them

**Timer fires but service doesn't start.** Run `systemctl status nas-backup.timer` and look for `TriggeredBy` or a failed unit. Usually the `.service` has a `ConditionPathIsMountPoint=` or `ExecStart` path that doesn't exist yet. Diagnose with `systemd-analyze verify nas-backup.service`.

**Catch-up fires at boot before the mount is ready.** `Persistent=true` triggers early. Add `After=mnt-nas.mount` and `Requires=mnt-nas.mount` to the service so the backup waits for the mount unit rather than rsync'ing an empty directory over a good one.

**RandomizedDelaySec pushes the job past the maintenance window.** If the window is tight, cap the delay. `systemd-analyze calendar '*-*-* 02:30:00'` confirms the expression, and `systemctl list-timers` shows the actual next fire time after randomization.

**Two runs overlap.** A timer won't start a service that's already active, but a manual `systemctl start` will queue behind it. Check `systemctl show nas-backup.service -p ActiveState -p SubState` before starting by hand.

**OnFailure unit itself fails.** That's a silent gap. `systemctl list-units --failed` will show both. Add the failed-state check to your monitoring rather than relying on the alert script alone.

**Journald rotation eats the evidence.** Default retention can be short on busy hosts. `journalctl --disk-usage` shows the footprint; set `SystemMaxUse=` in `/etc/systemd/journald.conf` if you need a week of backup history.

**Unit not found after editing.** You edited the file but didn't run `systemctl daemon-reload`. This is the most common one. `systemctl cat nas-backup.service` shows what systemd actually loaded, which is often not what you just saved.

## FAQ

**Why not just add a catch-up check at the top of the cron script?**

You can, and plenty of setups do. The script checks a timestamp file, runs if the last success is older than 24 hours, and writes a new timestamp. The problem is the timestamp file itself: it lives on the same disk, needs the same locking, and if the script is killed mid-run you can't tell whether the backup completed or just started. systemd's persistent timestamp is maintained by the manager and tied to the unit's actual trigger, not a marker your script wrote.

**Does Persistent=true re-run a job that already ran successfully?**

No. It tracks the last time the timer triggered. If the trigger happened, the job is considered handled, regardless of whether the service succeeded. That's why `OnFailure=` exists as a separate mechanism: catch-up handles missed triggers, `OnFailure` handles failed runs.

**What happens if the host is down for three days?**

The timer fires once on boot, not three times. systemd does not replay every missed interval. If you need per-day runs, that's a design decision to make explicitly, usually by having the backup script check for gaps in the archive's own date-stamped output.

**Can I run this as a user unit instead of a system unit?**

Yes. Put the files in `~/.config/systemd/user/` and use `systemctl --user enable --now nas-backup.timer`. You'll need `loginctl enable-linger <user>` so the user manager keeps running after logout, otherwise the timer stops when the session ends. Search paths for user units are documented in `systemd.unit(5)`.

**How do I stagger jobs without a random delay?**

Use `OnCalendar=` with a calendar expression that spreads them, or keep `RandomizedDelaySec` and accept the window. If you need deterministic ordering across hosts, use `After=` between units on the same host and a queue or lock file across hosts — the timer won't coordinate between machines.

**What's the minimum version of systemd I need?**

`Persistent=` and `OnFailure=` have been in systemd since the early versions; `RandomizedDelaySec=` and `AccuracySec=` are also long-standing. The directives referenced here are all in systemd 262 per the current `systemd.unit(5)` documentation. If you're on a distribution with systemd older than 240 or so, check `systemctl --version` and test in a VM before migrating production jobs.

## Sources

- [freedesktop.org — systemd.timer](https://www.freedesktop.org/software/systemd/man/latest/systemd.timer.html)
- [freedesktop.org — systemd.unit](https://www.freedesktop.org/software/systemd/man/latest/systemd.unit.html)
- [man7.org — crontab.5](https://man7.org/linux/man-pages/man5/crontab.5.html)
