---
title: Why Your systemd Timer Fires Twice and How to Fix OnCalendar
date: 2027-01-02 05:40:19
updated: 2027-01-02 05:40:19
tags:
  - it
  - sysadmin
categories:
  - IT
  - Sysadmin
keywords: it, sysadmin, operations, systemd timer oncalendar boot random delay
description: A timer that combines Persistent=true, a boot-relative trigger, and RandomizedDelaySec can run its service twice after an unplanned reboot
cover: /img/covers/d0329b04.webp
abbrlink: "d0329b04"
---

A timer that combines `Persistent=true`, a boot-relative trigger, and `RandomizedDelaySec` can run its service twice after an unplanned reboot, because two independent activation paths both fire and systemd does not deduplicate them.

The calendar expression catches up on the missed window, the boot expression fires on its own schedule, and the random delay staggers them far enough apart that the service is no longer considered active when the second trigger arrives. The fix is to pick one activation path per timer and let the other go.

## How the three directives actually interact

`OnCalendar=` with `Persistent=true` stores the last trigger time on disk (in `/var/lib/systemd/timers/`) and, on the next activation of the timer unit, immediately fires the service if a scheduled point was missed. This is the documented behaviour: the timer "catches up" on the elapsed window.

`OnBootSec=` is a monotonic timer relative to boot. Per `systemd.timer(5)`, if a timer configured with `OnBootSec=` is already in the past when the timer unit is activated, it fires immediately. It does not know or care that the calendar trigger already ran the service two seconds ago.

`RandomizedDelaySec=` adds a random offset to every trigger, including the catch-up. It is applied per-trigger, not per-timer, so the calendar catch-up and the boot trigger each get their own delay. That is exactly what turns a near-simultaneous double-fire (which systemd would suppress because the service is still active) into two well-separated runs.

The suppression rule is the one that matters. From `systemd.timer(5)`: "in case the unit to activate is already active at the time the timer elapses it is not restarted, but simply left running." If the service exits in under a second, it is not active when the second trigger lands, and the second run happens.

## A minimal reproduction

Two unit files, one service that logs a timestamp and exits immediately.

```ini
# /etc/systemd/system/nightly-report.service
[Unit]
Description=Nightly report job

[Service]
Type=oneshot
ExecStart=/usr/local/bin/nightly-report.sh
```

```ini
# /etc/systemd/system/nightly-report.timer
[Unit]
Description=Run nightly report at 02:00 and 5min after boot

[Timer]
OnCalendar=*-*-* 02:00:00
OnBootSec=5min
Persistent=true
RandomizedDelaySec=10min
Unit=nightly-report.service

[Install]
WantedBy=timers.target
```

Enable and start it, then simulate an outage by stopping the timer, waiting past 02:00, and starting it again. The service fires once for the calendar catch-up. Reboot, and it fires again for `OnBootSec=5min`. Two runs for one logical job.

The harness to prove it:

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now nightly-report.timer

# Confirm both triggers are registered
systemctl list-timers nightly-report.timer --all

# Watch the journal across a simulated catch-up
journalctl -u nightly-report.service -f &

# Stop the timer, wait past the calendar point, restart
sudo systemctl stop nightly-report.timer
sleep 120
sudo systemctl start nightly-report.timer

# The catch-up run appears immediately
journalctl -u nightly-report.service --since "5 min ago"
```

`systemctl list-timers` shows the next elapse and the last trigger for each timer. After a catch-up, the `LAST` column shows the catch-up time, and the `NEXT` column shows the next scheduled calendar point. If both `OnCalendar=` and `OnBootSec=` are present, both appear as separate next-elapse candidates in the output.

## What the timer state looks like

The following table compares the three directives across the dimensions that matter for the double-fire:

| Directive | Clock source | Survives reboot | Catches up missed windows | Fires on every boot | Deduplicates against other triggers |
|---|---|---|---|---|---|
| `OnCalendar=` | Wall clock | Yes, if `Persistent=true` | Yes, if `Persistent=true` | Only if a window was missed | No |
| `OnBootSec=` | Monotonic since boot | No (resets each boot) | No | Yes, always | No |
| `OnStartupSec=` | Monotonic since service manager start | No | No | Yes, always | No |
| `OnUnitActiveSec=` | Monotonic since last service activation | No | No | No | No |
| `RandomizedDelaySec=` | Adds jitter to any of the above | N/A | N/A | N/A | No |

The last column is the one to internalise: systemd does not deduplicate across trigger types. Each directive in `[Timer]` is an independent elapse condition, and the timer fires the service whenever any of them elapses and the service is not currently active.

## The unit-file changes that make it run once

Pick one scheduling model. Do not stack a catch-up calendar with a boot trigger.

**Model A — calendar with catch-up, no boot trigger.** Use this when the job must run once per day regardless of reboots, and the exact time is not critical.

```ini
[Timer]
OnCalendar=*-*-* 02:00:00
Persistent=true
RandomizedDelaySec=10min
```

If the machine was down at 02:00, the catch-up fires on the next timer activation. If the machine was up, it fires at 02:00 plus jitter. One run per day, always.

**Model B — boot-relative only, no persistence.** Use this when the job must run once per boot and missed windows do not matter.

```ini
[Timer]
OnBootSec=5min
RandomizedDelaySec=2min
```

No `Persistent=`, no `OnCalendar=`. One run per boot, always.

**Model C — calendar plus a separate boot-only timer for a different unit.** If both behaviours are genuinely needed, split them into two timer units pointing at two different services, so the run count is explicit in the unit graph rather than emergent from directive interaction.

```ini
# nightly-report.timer -> nightly-report.service (calendar, persistent)
# boot-check.timer    -> boot-check.service    (boot-relative, no persistence)
```

The rule: one timer unit, one activation model. `Persistent=true` belongs with `OnCalendar=`. `OnBootSec=` belongs on its own timer. Mixing them is what produces the double-fire.

## Verifying the fix without waiting for a reboot

`systemd-analyze` can dry-run the calendar expression and confirm the next elapse, which is the fastest way to catch a misconfigured timer before it ships.

```bash
# Validate the calendar expression and show the next elapse
systemd-analyze calendar "*-*-* 02:00:00"

# Show the next elapse with the timer's randomized delay applied
systemd-analyze calendar --iterations=3 "*-*-* 02:00:00"

# Confirm the timer's resolved properties, including any boot trigger
systemctl show nightly-report.timer -p OnCalendar -p OnBootUSec -p Persistent -p RandomizedDelayUSec
```

`systemctl show` reports the resolved properties as the manager sees them. If `OnBootUSec` is non-zero alongside a populated `OnCalendar`, the timer has two activation paths and will double-fire whenever both elapse within the same window and the service is not active at the second elapse.

`systemd-analyze calendar` also normalises the expression and reports the timezone it resolved against, which catches the other common footgun: a `OnCalendar=` written in local time on a host whose timezone drifts after a change-control window.

## Pitfalls and how to diagnose them

**Pitfall 1 — `Persistent=true` on a timer with no `OnCalendar=`.** Persistence is meaningless without a calendar expression; it is silently ignored. Diagnose with `systemctl show <timer> -p Persistent -p OnCalendar`. If `Persistent=yes` and `OnCalendar` is empty, remove the directive.

**Pitfall 2 — `OnBootSec=` shorter than the service's expected runtime.** If the service is still active when the boot trigger elapses, systemd suppresses the second activation. That is correct behaviour, but it means the run count depends on service duration, which is fragile. Diagnose with `systemctl show <service> -p ActiveEnterTimestamp -p InactiveEnterTimestamp` after a run.

**Pitfall 3 — `RandomizedDelaySec=` large enough to cross a calendar boundary.** A 10-minute jitter on a 02:00 trigger is fine. A 10-minute jitter on a `*-*-* *:00:00` hourly trigger means the run can land at 00:09 or 01:09 depending on the draw, which breaks any downstream job that assumes the top of the hour. Diagnose by checking `systemctl list-timers` after a few runs and looking at the spread of `LAST` timestamps.

**Pitfall 4 — `RemainAfterExit=yes` on the service.** Per `systemd.timer(5)`, services with `RemainAfterExit=yes` stay active after the main process exits, so a repetitive timer will only ever activate them once. This is the opposite failure mode to the double-fire and is worth checking when a timer appears to stop firing. Diagnose with `systemctl show <service> -p RemainAfterExit`.

**Pitfall 5 — the timer is enabled but the service is masked.** `systemctl list-timers` shows the timer, but the activation fails silently. Diagnose with `systemctl status <service>` and `journalctl -u <service> -b`.

**Pitfall 6 — `OnCalendar=` in local time on a host with an unstable timezone.** The timer resolves the expression against the current timezone at activation. If the timezone changes, the next elapse moves. Diagnose with `timedatectl` and `systemd-analyze calendar <expr>` to see the resolved timezone.

## FAQ

**Why does my timer run twice after a reboot?**

Because the timer has both a calendar trigger with `Persistent=true` and a boot-relative trigger such as `OnBootSec=`. The calendar trigger catches up on the missed window at timer activation, and the boot trigger fires independently on its own schedule. `RandomizedDelaySec=` spreads them apart so the service is no longer active when the second trigger lands, and systemd's active-unit suppression does not apply.

**Does `Persistent=true` work without `OnCalendar=`?**

No. Persistence records the last trigger of a calendar expression and fires a catch-up if a scheduled point was missed. Without `OnCalendar=`, there is no schedule to catch up on, and the directive has no effect. `systemctl show <timer> -p Persistent -p OnCalendar` will show `Persistent=yes` with an empty `OnCalendar`, which is the signature of this misconfiguration.

**What is the difference between `OnBootSec=` and `OnStartupSec=`?**

`OnBootSec=` is relative to when the machine booted. `OnStartupSec=` is relative to when the service manager started. For system timers these are nearly identical because the system manager starts early in boot. For user timers they differ substantially: the user manager starts at first login, not at boot, so `OnStartupSec=` is the correct choice for per-user timers that should not fire before the user logs in.

**Can I keep both triggers but suppress the double-fire?**

Not reliably with unit-file directives alone. The active-unit suppression only applies while the service is running, so a fast oneshot service will not be protected. The robust fix is to split the two activation models into separate timer units pointing at separate services, so each run is explicit in the unit graph. A wrapper script with a lockfile also works but moves the logic out of systemd where `systemctl list-timers` cannot see it.

**How do I check which triggers a timer actually has?**

Run `systemctl show <timer> -p OnCalendar -p OnBootUSec -p OnStartupUSec -p OnUnitActiveUSec -p OnUnitInactiveUSec -p Persistent -p RandomizedDelayUSec`. Any non-empty monotonic field alongside a populated `OnCalendar` indicates two activation paths. `systemctl list-timers <timer> --all` shows the next elapse and the last trigger for each registered timer.

**Does `RandomizedDelaySec=` apply to the catch-up run?**

Yes. The random delay is applied per-trigger, including the persistent catch-up. That is why the two runs land far enough apart for the service to have exited in between. A small `RandomizedDelaySec=` (under a second) would let the active-unit suppression do its job for slow services, but it is not a reliable fix for fast oneshot jobs, which is the common case for report and sync timers.

## Sources

- [systemd.timer(5) — Timer unit configuration](https://www.freedesktop.org/software/systemd/man/latest/systemd.timer.html)
- [systemd.time(5) — Time and date specifications](https://www.freedesktop.org/software/systemd/man/latest/systemd.time.html)
- [systemd.exec(5) — Execution environment configuration](https://www.freedesktop.org/software/systemd/man/latest/systemd.exec.html)