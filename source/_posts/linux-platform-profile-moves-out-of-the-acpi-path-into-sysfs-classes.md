---
title: "Linux Platform Profile Moves Out of the ACPI Path Into Sysfs Classes"
date: 2026-12-23 09:37:08
updated: 2026-12-23 09:37:08
tags:
  - linux
  - hardware
categories:
  - Hardware
keywords: "linux, hardware, linux platform profile moves out of the acpi path into sysfs classes"
description: "Linux 7.5 makes the per-handler class device the real interface and gates /sys/firmware/acpi/platform_profile behind CONFIG_PLATFORM_PROFILE_LEGACY, with removal planned after the 2028 LTS kernel."
cover: /img/covers/2bd737dc.webp
abbrlink: "2bd737dc"
---
The file `/sys/firmware/acpi/platform_profile` still returns a profile on a 7.5 kernel, which is why most scripts written against it will keep working through the transition. It is no longer the interface the kernel treats as the primary one. Phoronix reported on 22 December 2026 that Linux 7.5 reworked Platform Profile handling to be [firmware-independent](/posts/b58acc25/), moved the interface underneath `/sys/class/platform-profile/`, and put the ACPI files behind a new kernel config option that is enabled by default for the time being.

Platform profiles are the firmware's own [power, thermal and fan modes](/posts/af2bdd88/), exposed so that userspace can pick one without knowing which vendor implements it. The kernel's userspace API document describes the purpose narrowly: an attribute for selecting a profile, not for monitoring what the selection achieves. Monitoring is left to device-specific tools such as `turbostat`, and the document is explicit that a high performance selection can still be limited by heat from other components, room temperature, or airflow under a laptop.

The ACPI tie was an implementation detail that leaked into the interface. Platform profiles are not inherently ACPI, and a machine can manage them through an embedded controller or another platform-specific mechanism. Until 7.5 this code lived under the ACPI part of the kernel and its sysfs files were named after that, so drivers outside ACPI had to be routed through it. The rework, credited to Qualcomm engineer Daniel Lezcano and merged into 7.5 through the ACPI pull request, drops those tie-ins and allows several handlers to be exposed at once.

Two details in the kernel tree matter more than the pull request text. The legacy files now require `CONFIG_PLATFORM_PROFILE_LEGACY` on active ACPI systems, and the ABI description says accessing either legacy attribute emits a one-time deprecation notice — so a script that reads the old path will still work while that option is built in, but it leaves a message behind. The same description states the removal is intended after the 2028 LTS kernel once userspace has migrated, and that the class devices remain available without the option. On the development tree the legacy ABI entry has already moved out of `Documentation/ABI/testing/` into `Documentation/ABI/obsolete/`.

Anyone whose automation reads or writes a profile has two things to reconcile. The class interface is per-handler rather than aggregated, so it carries less information than the single ACPI file it replaces. And distribution tooling is still on the old path: the power-profiles-daemon README, as published upstream, prints `/sys/firmware/acpi/platform_profile_choices` in its own diagnostic examples.

## The two paths and the attributes in each

| Path | Contents | Position in 7.5 |
| --- | --- | --- |
| `/sys/firmware/acpi/platform_profile` | currently selected profile, aggregated across handlers | legacy, needs `CONFIG_PLATFORM_PROFILE_LEGACY`, default on |
| `/sys/firmware/acpi/platform_profile_choices` | space-separated choices offered through the ACPI handler | legacy, same option |
| `/sys/class/platform-profile/platform-profile-X/profile` | selected profile for handler X, readable and writable | current interface |
| `/sys/class/platform-profile/platform-profile-X/choices` | space-separated choices that handler offers, read-only | current interface |
| `/sys/class/platform-profile/platform-profile-X/name` | the name the driver registered the handler with, read-only | current interface |

The class attributes are not new in 7.5. Their ABI file carries a kernel version of 6.14 and a date of March 2025, so a distribution kernel from this year already exposes them next to the legacy pair. What 7.5 changes is which of the two the kernel maintains, and that the aggregate path can now be dropped from a build without taking the class devices with it. `X` is a number assigned per handler, so a machine with one handler exposes one directory and a machine with both an embedded controller handler and an ACPI handler exposes two.

## The profile names are a fixed vocabulary

Drivers map their vendor-specific modes onto strings so that scripts can compare and match them. The class ABI lists these:

| Name | Meaning as documented |
| --- | --- |
| `low-power` | low power consumption |
| `cool` | cooler operation |
| `quiet` | quieter operation |
| `balanced` | balance between low power consumption and performance |
| `balanced-performance` | balance with a slight bias towards performance |
| `performance` | high performance operation |
| `max-power` | higher performance, may exceed internal battery draw limits on AC power |
| `custom` | driver-defined custom profile |

The obsolete ABI entry for the ACPI files lists only the first six; `max-power` and `custom` appear in the class ABI alone. Both files say drivers may offer more than one of the standard names, and neither list is a promise that a given machine accepts all of them. The authoritative answer at runtime is the `choices` file of the handler in question.

`custom` is reported, not requested. In the class ABI it means the driver is using a profile of its own; on the legacy aggregate it means several handlers are in use and holding different values. Writing it is not what the interface is for, and the choices file will not list it on most machines.

## Enumerating handlers without assuming a count

A loop over the class directory has to survive zero handlers, one handler and several, the same shape as reading any other class in sysfs.

```sh
#!/bin/sh
for d in /sys/class/platform-profile/platform-profile-*; do
    [ -d "$d" ] || continue
    printf '%s\tname=%s\n' "$(basename "$d")" "$(cat "$d/name")"
    printf '  choices: %s\n' "$(cat "$d/choices")"
    printf '  profile: %s\n' "$(cat "$d/profile")"
done

# The aggregate interface, present only while the legacy option is enabled.
if [ -r /sys/firmware/acpi/platform_profile ]; then
    printf 'acpi aggregate: %s\n' "$(cat /sys/firmware/acpi/platform_profile)"
    printf 'acpi choices: %s\n' "$(cat /sys/firmware/acpi/platform_profile_choices)"
fi
```

To change a selection, write one of the strings from that handler's own `choices` file to its `profile` attribute. The attributes are owned by root, so a desktop session needs a udev rule or a privileged helper; a plain redirect from a user shell will not do it.

```sh
# use a value that appears in the choices file printed above
echo quiet | sudo tee /sys/class/platform-profile/platform-profile-0/profile
```

## Change notification follows the same rule as before

Both ABI descriptions document the same notification behaviour: the profile attribute can be watched for `POLLPRI`, signalled on any change, whether that change came from a userspace write or from a source outside the kernel such as a hotkey handled by the embedded controller. A watcher therefore does not need to re-read the value on a timer, and it sees mode changes made by the firmware as well as its own writes.

```python
import select

path = "/sys/class/platform-profile/platform-profile-0/profile"
f = open(path)
poller = select.poll()
poller.register(f, select.POLLPRI)
while True:
    poller.poll()
    f.seek(0)
    print(f.read().strip(), flush=True)
```

Only the `POLLPRI` signal and the re-read after it are being relied on here; the string printed is whatever that handler reported.

## The desktop daemon owns the selection on most laptops

power-profiles-daemon exposes its own three modes and sets the kernel profile underneath. Its documented controls are `powerprofilesctl` for reading and setting, `powerprofilesctl set power-saver` for example, and `/var/lib/power-profiles-daemon/state.ini` for the configuration restored on boot.

When the daemon is running and something else writes sysfs directly, both are writing the same attribute. The daemon can be told to step aside through its documented configuration, read once at startup from `/etc/power-profiles-daemon.conf`:

```ini
[Daemon]
BlockDrivers=platform_profile
```

The same block can be applied for a single run with `--block-driver=platform_profile`, and the service needs `systemctl try-restart power-profiles-daemon.service` after the file changes. Blocking the driver makes the daemon skip it, which is the documented way to hand the choice to your own tooling instead of racing the daemon's writes.

## What the API does not report

The userspace API document is direct about the limits: this is a selection interface, not a measurement one. Reading back `performance` says the request was accepted, not that the machine reached a performance target. Heat from other components, ambient temperature and airflow under a laptop can cap what the firmware does with the selection, and the document states that reporting sub-optimal conditions is explicitly not a goal. For evidence of what a profile achieved, use vendor tools such as `turbostat` and compare runs.

This matters for a migration because it rules out checks of the form "profile is performance, therefore clocks are high". The attribute records a request the kernel passed to the firmware; the result lives in telemetry.

## The part to change before the 2028 LTS

Find the references to the legacy names and decide per site whether a fallback is needed or the class path alone will do.

```sh
grep -rn "firmware/acpi/platform_profile" /etc /usr/local/bin /usr/local/lib 2>/dev/null
```

Anything that reads a choice list should prefer `/sys/class/platform-profile/*/choices`. Anything that sets a mode should pick the handler by its `name` attribute rather than assuming `platform-profile-0` is the one controlling CPU power, then fall back to the ACPI file only while the legacy option is still built in. A packaged tool that hard-codes the ACPI path keeps working on 7.5 with defaults and stops the day that option flips or the files are removed after the 2028 LTS kernel. Check `/sys/class/platform-profile` on the machines you write to first, and let the presence of that directory decide which path the script uses.

## Sources

- [Platform Profile Selection, Linux kernel userspace API documentation](https://docs.kernel.org/userspace-api/sysfs-platform_profile.html)
- [sysfs-class-platform-profile ABI description, torvalds/linux](https://github.com/torvalds/linux/blob/master/Documentation/ABI/testing/sysfs-class-platform-profile)
- [sysfs-platform_profile ABI description, torvalds/linux](https://github.com/torvalds/linux/blob/master/Documentation/ABI/obsolete/sysfs-platform_profile)
- [Platform Profile Handling Overhauled In Linux 7.5, Phoronix](https://www.phoronix.com/news/Linux-7.5-Platform-Profile)
- [power-profiles-daemon README, upower](https://gitlab.freedesktop.org/upower/power-profiles-daemon)

## FAQ

**Will scripts that read `/sys/firmware/acpi/platform_profile` still work on Linux 7.5?**

Yes, as long as the kernel is built with `CONFIG_PLATFORM_PROFILE_LEGACY`, which is enabled by default for now. The old path still returns a profile, but accessing either legacy attribute emits a one-time deprecation notice. The legacy files are intended for removal after the 2028 LTS kernel.

**What kernel config option keeps the old ACPI platform profile files available?**

`CONFIG_PLATFORM_PROFILE_LEGACY`. On active ACPI systems the legacy files require this option, which is enabled by default for the time being. The class devices under `/sys/class/platform-profile/` remain available without it, so a build can drop the aggregate path without losing the class interface.

**Where is the new platform profile interface in sysfs?**

Under `/sys/class/platform-profile/platform-profile-X/`, where `X` is a number assigned per handler. Each directory has `profile` (readable and writable), `choices` (read-only), and `name` (read-only). A machine with one handler exposes one directory; a machine with both an embedded controller handler and an ACPI handler exposes two.

**Why does the class interface show multiple platform-profile directories?**

The class interface is per-handler rather than aggregated, and the rework allows several handlers to be exposed at once. `X` is assigned per handler, so a machine with an embedded controller handler and an ACPI handler exposes two directories. This also means the class interface carries less information than the single ACPI file it replaces.

**How do I stop power-profiles-daemon from overwriting my platform profile selection?**

Add `BlockDrivers=platform_profile` under `[Daemon]` in `/etc/power-profiles-daemon.conf`, then run `systemctl try-restart power-profiles-daemon.service`. The same block can be applied for a single run with `--block-driver=platform_profile`. Blocking the driver makes the daemon skip it, handing the choice to your own tooling.
