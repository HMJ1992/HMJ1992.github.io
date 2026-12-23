---
title: Idempotent cron jobs with flock and systemd timers
date: 2026-12-24 05:40:56
updated: 2026-12-24 05:40:56
tags:
  - automation
  - software
categories:
  - Software
  - Automation
keywords: automation, scripts, software, idempotent cron jobs flock systemd timers
description: flock prevents concurrent runs; it does nothing about a run that starts, half-finishes, and dies.
cover: /img/covers/9fa5243d.webp
abbrlink: "9fa5243d"
---

`flock` prevents concurrent runs; it does nothing about a run that starts, half-finishes, and dies. Idempotency on failure needs two more pieces: a scheduler that notices the missed run, and a [completion marker](/posts/f9f837e8/) the job itself checks before doing work.

A cron job wrapped in `flock` is protected against overlap and nothing else. If the process is killed mid-run — OOM, reboot, a deploy that restarts the box — the lock is released by the kernel, the next invocation acquires it immediately, and the job either re-applies work it already did or, worse, assumes the previous run finished and skips the remainder. The lock was never the problem. The problem is that "did this run complete?" is a question the job never asks. The pattern below answers it with a marker file written only after the work succeeds, a systemd timer with `Persistent=true` to catch runs missed while the machine was down, and `flock` retained for the one thing it does well: keeping two invocations from stepping on each other.

## What flock actually guarantees

`flock(1)` takes an exclusive lock on a file or directory and runs a command while holding it. By default it blocks until the lock is available; `-n` fails immediately, `-w` fails after a timeout, and `-E` sets the exit status used for lock-acquisition failure (default 1, range 0–255). When the wrapped command exits, the lock is dropped — and if the process is killed, the kernel closes the file descriptor and the lock is dropped too. That last property is the whole point and the whole limitation: the lock is a mutual-exclusion primitive tied to process lifetime, not a record of what the process accomplished.

Two operational details matter. First, `flock` does not detect deadlock, per the man page. Second, on NFS and CIFS, `flock(2)` support is limited and `flock` may always fail depending on mount options — so lock files belong on local filesystems. The `--fcntl` option switches to `fcntl(2)` open file description locks (kernel 3.15 or later), which are independent of `flock(2)` locks; mixing the two lock families on the same file gives no mutual exclusion at all.

A minimal wrapper looks like this:

```bash
flock -n -E 75 /run/myjob.lock /usr/local/bin/myjob.sh
```

Exit status 75 means "another instance holds the lock" — distinguishable from a real failure. But note what happens after a crash: the next run acquires the lock cleanly and starts from the top, with no knowledge that the previous run stopped halfway.

## Why a lock is not a completion record

Consider a job that copies a batch of files, updates an index, and prunes old entries. Kill it after the copy but before the index update. The lock vanishes with the process. The next invocation sees a free lock, re-copies everything (wasted work, possibly non-idempotent side effects like appended log lines or incremented counters), and then updates the index. Nothing is corrupted in this toy example, but the job is not idempotent: running it twice produces a different result than running it once, and the operator has no signal that the first run was incomplete.

The fix is to make completion explicit. The job writes a marker file — atomically, via write-to-temp and `rename` — only after every step succeeds. At startup it checks the marker against the current run's identity (a date stamp, an input checksum, a sequence number). If the marker matches, the job exits 0 without doing anything. If it does not match, the job runs, and the marker is written last. A crash mid-run leaves no marker, so the next invocation resumes from the top — which is why each step inside the job must itself be safe to repeat, or the job must track per-step progress. The marker answers "did the whole thing finish?"; per-step idempotency answers "is it safe to redo the parts that did?"

## Scheduling with systemd timers and Persistent=true

Cron has no concept of a missed run. If the machine is off at 03:00, the 03:00 job simply does not happen, and nothing records that. systemd timers with `Persistent=true` close that gap: when the timer elapses while the system is down, the service is triggered as soon as the timer can be activated after boot. The timer unit also gains implicit ordering — timer units automatically get `Before=` on the service they activate, and timers with at least one `OnCalendar=` directive acquire `After=` dependencies on `time-set.target` and `time-sync.target` so they do not fire before the clock is correct.

A pair of units for a nightly job:

```ini
# /etc/systemd/system/myjob.timer
[Unit]
Description=Nightly myjob

[Timer]
OnCalendar=*-*-* 03:00:00
Persistent=true
RandomizedDelaySec=120

[Install]
WantedBy=timers.target
```

```ini
# /etc/systemd/system/myjob.service
[Unit]
Description=myjob batch run
After=network-online.target
Wants=network-online.target

[Service]
Type=oneshot
ExecStart=/usr/bin/flock -n -E 75 /run/myjob.lock /usr/local/bin/myjob.sh
```

Enable with `systemctl enable --now myjob.timer` and inspect with `systemctl list-timers --all`. Two systemd behaviours from the timer documentation are worth internalizing. First, if the unit to activate is already active when the timer elapses, it is not restarted — it is left running, and there is no concept of spawning a second instance. So a long-running job and a short interval do not stack up; the timer simply skips. Second, services with `RemainAfterExit=yes` are unsuitable for repetitive timers: they stay active after the main process exits and are therefore only ever activated once. A `Type=oneshot` service without `RemainAfterExit` deactivates when the command finishes, which is what a periodic job wants.

## The full pattern

The three mechanisms cover three different failure modes, and the table makes the division of labour explicit:

| Failure mode | flock alone | flock + Persistent timer | flock + Persistent timer + marker |
|---|---|---|---|
| Two instances overlap | Prevented (second exits 75) | Prevented | Prevented |
| Machine off at scheduled time | Run silently skipped | Run triggered after boot | Run triggered after boot |
| Process killed mid-run | Next run redoes everything blindly | Next run redoes everything blindly | Next run detects missing marker and resumes |
| Job succeeds, marker stale | n/a | n/a | Marker rewritten, job exits 0 on next check |
| Clock wrong at boot | n/a | `OnCalendar=` timers wait for `time-sync.target` | Same |

The marker check belongs at the top of the script, before any work:

```bash
#!/usr/bin/env bash
set -euo pipefail

STATE_DIR=/var/lib/myjob
MARKER="$STATE_DIR/complete"
RUN_ID="$(date +%F)"   # one run per day; adjust to the job's cadence

mkdir -p "$STATE_DIR"

if [[ -f "$MARKER" ]] && [[ "$(cat "$MARKER")" == "$RUN_ID" ]]; then
    echo "run $RUN_ID already complete, nothing to do"
    exit 0
fi

# ... work happens here; every step must tolerate being repeated ...

printf '%s\n' "$RUN_ID" > "$MARKER.tmp"
mv "$MARKER.tmp" "$MARKER"
```

The `mv` is atomic on the same filesystem, so a crash during marker write leaves either the old marker or none — never a half-written one. The `flock` wrapper in the service unit handles concurrency; the marker handles completion; `Persistent=true` handles missed schedules. Remove any one and a specific failure mode returns.

## Pitfalls and how to diagnose them

**Lock file on NFS or CIFS.** `flock` may always fail there. Check with `flock -n /mnt/share/test.lock true; echo $?` — a persistent failure on a network mount points at the filesystem, not the script. Keep lock files under `/run` or `/var/lock`.

**Mixing `flock(2)` and `fcntl(2)` locks.** The `--fcntl` flag uses a different lock family. If one tool locks with `flock` and another with `--fcntl` on the same path, neither sees the other. Pick one and use it everywhere.

**Marker written before work completes.** If the marker write is not the last statement, a crash after the write but before the work finishes makes the next run skip. Verify ordering in the script; `set -e` helps but does not reorder anything.

**Marker never invalidated.** A marker keyed on a value that does not change (a static string, a filename that is reused) makes the job run exactly once, ever. Key it on something that advances per scheduled run — a date, an input checksum, a sequence number.

**`RemainAfterExit=yes` on the service.** The unit stays active, the timer never reactivates it, and the job silently stops running after the first trigger. Check with `systemctl status myjob.service` — an inactive (dead) oneshot after completion is correct.

**Timer fires but service is skipped because it is still active.** Per the timer documentation, an already-active unit is left running, not restarted. If runs take longer than the interval, either lengthen the interval or accept that the timer coalesces. `systemctl list-timers` shows the next elapse; `journalctl -u myjob.service` shows what actually ran.

**`Persistent=true` firing a burst after boot.** A machine down for three days triggers one catch-up run, not three — but if the job's marker is keyed per day, the catch-up run processes only the current day and the missed days are gone. If backfill matters, the job must enumerate missed periods itself; the timer only guarantees that *a* run happens.

**Exit 75 treated as failure by monitoring.** `flock -E 75` returns 75 on lock contention, which is expected when a previous run overruns. Alerting on any non-zero exit will page on a healthy system. Match on 75 explicitly.

## FAQ

**Does `flock` release the lock if the process is killed with SIGKILL?**

Yes. The lock is held on an open file descriptor, and the kernel closes all descriptors when the process dies, releasing the lock. That is why a crashed job does not leave a stale lock — and why the next run starts immediately with no indication that the previous one failed.

**Why not just use `flock -w` with a long timeout instead of `-n`?**

A blocking wait makes the second invocation queue behind the first, which is useful when runs must not be dropped. But under a timer, a queued run that starts late may overlap the next scheduled trigger, and systemd will not start a second instance of an active service anyway. Non-blocking with a distinct exit code (75) makes the skip visible in logs and monitoring.

**Does `Persistent=true` work with monotonic timers like `OnUnitActiveSec=`?**

No. Persistence applies to calendar timers — the documentation ties catch-up behaviour to `OnCalendar=` expressions. Monotonic timers are relative to boot, activation, or last run, and have no wall-clock schedule to catch up on.

**What happens if the marker file is deleted manually?**

The next run treats the job as incomplete and executes from the top. That is the intended recovery path after a partial failure that left no marker, and also the manual override for forcing a re-run.

**Can the marker live on the same filesystem as the lock file?**

It can, and keeping both under `/var/lib` or `/run` is fine, but the marker must survive reboots while the lock file need not. Putting the marker under `/run` (a tmpfs on most systems) means every reboot invalidates completion — which may be exactly what is wanted for a job that must run once per boot, and wrong for a nightly job.

**Is `Type=oneshot` required for this pattern?**

It is the natural fit: the service is considered active while the command runs and deactivates when it exits, so the timer can trigger it again on the next elapse. `Type=simple` also works, but `oneshot` makes the start-to-finish lifecycle explicit and avoids leaving a process group behind.

## Sources

- [systemd.timer(5)](https://www.freedesktop.org/software/systemd/man/latest/systemd.timer.html)
- [flock(1)](https://man7.org/linux/man-pages/man1/flock.1.html)
- [systemd.service(5)](https://www.freedesktop.org/software/systemd/man/latest/systemd.service.html)