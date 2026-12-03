---
title: "UPS Integration With NUT: Shutdown Before the Battery Dies"
date: 2026-12-04 04:48:03
updated: 2026-12-04 04:48:03
tags:
  - ups
  - nut
  - graceful
categories:
  - Self-Hosted
keywords: "ups, nut, graceful, ups integration with nut shutdown before the battery dies"
description: "A UPS buys time to shut down cleanly, and without NUT the machine runs until the battery collapses and the filesystem takes the hit. NUT watches the…"
cover: /img/covers/6793bd06.webp
abbrlink: 6793bd06
---
**Bottom line:** A UPS buys time to shut down cleanly, and without NUT the machine runs until the battery collapses and the filesystem takes the hit. NUT watches the UPS, triggers a shutdown at a set charge, and turns the machine back on when mains returns if the BIOS allows it.

## Components

- `nut-server` with the UPS driver matched to the model
- `upsmon` on every host that must shut down
- BIOS: "restore on AC power loss" enabled

## Driver

```ini
# /etc/nut/ups.conf
[main]
driver = usbhid-ups
port = auto
```

`nut-scanner -U` finds the VID/PID; then `upsdrvctl start` and confirm with `upsc main`.

## Watch state and act

```ini
# /etc/nut/upsmon.conf
MONITOR main@localhost 1 admin secret master
MINSUPPLIES 1
SHUTDOWNCMD "/sbin/shutdown -h +0"
POLLFREQ 5
POLLFREQALERT 2
HOSTSYNC 15
FINALDELAY 5
```

Trigger on `LB` (low battery) by default. If the expected runtime exceeds the shutdown time, use `ONBATT` with a timer instead:

```ini
NOTIFYCMD /usr/local/bin/ups-handler.sh
NOTIFYFLAG ONBATT SYSLOG+EXEC
```

The handler shuts down after a configurable 180 s of `ONBATT`, giving short outages no downtime and long ones a clean exit.

## Auto-restart

BIOS "AC restore → power on", plus `systemctl enable nut-monitor`. After an outage the host comes back unattended; without the BIOS setting it waits for someone to press a button at 3 a.m.

## Testing

The only acceptable test pulls mains at the wall, on purpose, with work open. Confirm: notification fires, shutdown starts on schedule, machine powers off before the battery empties, and it returns when mains returns. A UPS that has never been tested is a heavy box.

## Battery care

Sealed lead acid degrades in about 3–5 years. Log `battery.runtime` monthly; a runtime that has halved means the battery is due, and the UPS buys less time than the configuration assumes.

## Operating notes

A UPS buys time to shut down; without NUT the machine runs until the battery collapses and the filesystem takes it.

```ini
MONITOR main@localhost 1 admin secret master
SHUTDOWNCMD "/sbin/shutdown -h +0"
POLLFREQALERT 2
```

## Trigger on a timer, not just LB

If expected runtime exceeds the shutdown time, act on `ONBATT` after 180 s rather than waiting for low battery.

## Auto-restart

BIOS "AC restore → power on" plus `systemctl enable nut-monitor`. Without the BIOS setting the host waits for a button at 3 a.m.

## Test at the wall

Pull mains on purpose, with work open: notification fires, shutdown starts on schedule, power-off completes before the battery empties, host returns when mains returns.

## Battery care

Log `battery.runtime` monthly; a halved runtime means the battery is due and the configuration is assuming time the UPS no longer has.
