---
title: "Windows 11 Lockouts Traced to a 2006-Era Burning Driver: Finding It Before It Bites"
date: 2026-12-04 10:02:57
updated: 2026-12-04 10:02:57
tags:
  - hardware
categories:
  - Hardware
keywords: "windows, drivers, boot, windows 11 lockouts traced to a 2006 era burning driver finding it bef"
description: "A Sonic Solutions disc-burning filter driver still loads on every optical device, and updates since October are locking users out"
cover: /img/covers/449ef860.webp
abbrlink: 449ef860
---
*

Windows 11 machines are locking users out because a CD/DVD burning filter driver from the mid-2000s is still registered against the optical drive class. The fix takes ten minutes once you know to look at driver dates rather than at the update that triggered it.

Tom's Hardware reported on December 3 that Microsoft's Release Health pages now flag a clash between Windows 11 updates shipped since October and older software built on a Sonic Solutions CD/DVD burning driver. The affected programs are the ones you would expect from that vendor lineage: old Adobe disc-authoring tools, Roxio, Corel, and Sonic's own bundles. The symptom is not a crash dialog. It is a machine that will not let you log in.

A filter driver sits between the operating system and a device class. It loads early, it loads whether or not you have used an optical drive in five years, and if it faults during boot the failure lands in the session manager rather than in an application. That is why the visible symptom is a lockout and the visible cause, in the update history, is a cumulative update that has nothing to do with discs.

## How a burning driver ends up in the boot path

Disc-authoring suites install a driver stack to do things Windows does not do natively: raw SCSI passthrough for burn-proofing, custom cache flushing, and book-type manipulation. That stack registers as an upper filter on the CDROM device class, which means every optical device enumerated by the system loads it, including the virtual one Windows creates when no drive is present.

The registration lives in the registry, not in the driver package:

```
HKLM\SYSTEM\CurrentControlSet\Control\Class\{4d36e965-e325-11ce-bfc1-08002be10318}
    UpperFilters    REG_MULTI_SZ
```

That GUID is the CDROM class. If `UpperFilters` contains a vendor name rather than just the default, something is intercepting every optical device on the machine, and it has been doing so since the machine was set up. Uninstalling Roxio in 2011 frequently leaves the value in place because the uninstaller removes its files and not its class registration.

## Finding it on a machine that still boots

Two commands, run in an elevated PowerShell:

```powershell
Get-WindowsDriver -Online |
  Where-Object { $_.ClassName -eq 'CDROM' } |
  Select-Object Driver, ProviderName, Date, Version, ClassName |
  Format-Table -AutoSize
```

The output is the [driver store](/posts/2bd737dc/), not the loaded set, so it also catches packages staged by an OEM image. Look for `ProviderName` values along the Sonic/Roxio/Corel lineage and for dates in the 2005–2012 range. A CDROM-class driver dated 2007 on a 2026 machine is not a driver anyone is maintaining.

```powershell
Get-ItemProperty 'HKLM:\SYSTEM\CurrentControlSet\Control\Class\{4d36e965-e325-11ce-bfc1-08002be10318}' |
  Select-Object UpperFilters, LowerFilters
```

If `UpperFilters` names anything other than `cdrom`, that is your candidate. Note it exactly, including case, because you will need to restore it if removal causes a different problem.

| What you find | Meaning | Action |
|---|---|---|
| `UpperFilters = cdrom` | clean | nothing to do |
| `UpperFilters = cdrom, PxHelp20` | Sonic filter active | remove the vendor entry |
| driver dated 2005–2012, class CDROM | legacy package staged | delete from driver store |
| driver date recent, vendor unknown | investigate before touching | check signature first |
| no CDROM class key at all | optical stack absent | not the cause |

## Removing it without making things worse

Back up the value first. Export the class key:

```powershell
reg export 'HKLM\SYSTEM\CurrentControlSet\Control\Class\{4d36e965-e325-11ce-bfc1-08002be10318}' C:\cdrom-class.reg
```

Then remove the driver package, not just the registry entry:

```powershell
pnputil /enum-drivers
# find the oem##.inf whose provider is the vendor, then:
pnputil /delete-driver oem42.inf /uninstall /force
```

`/force` is doing real work there: it deletes the package even if a device is currently bound to it. That is what you want for a driver you are trying to get out of the [boot path](/posts/7be1c566/), and it is also why the registry export comes first. After the delete, clear the vendor name from `UpperFilters` by editing the multi-string value and leaving `cdrom` alone, then reboot.

If the machine will not boot at all, the sequence changes. Boot into Safe Mode, where the filter still loads but the failing path is bypassed, run the same two commands, and reboot. If Safe Mode also fails, use Windows Recovery Environment's command prompt and edit the registry offline by loading the SYSTEM hive:

```cmd
reg load HKLM\OFFLINE C:\Windows\System32\config\SYSTEM
reg query "HKLM\OFFLINE\ControlSet001\Control\Class\{4d36e965-e325-11ce-bfc1-08002be10318}" /v UpperFilters
```

## Ruling out the other causes first

A login that fails after an update has several plausible causes, and the optical filter driver is only worth chasing if the symptoms line up. The differential is short:

| Symptom | Likely cause | Test |
|---|---|---|
| Hangs after the spinner, before the desktop | filter driver or early-boot service | Safe Mode boots fine |
| Login screen appears, credentials rejected | profile service or domain trust | another account on the same box logs in |
| Desktop appears, then immediate sign-out | shell extension or logon script | `Event Viewer > System`, look for the session teardown time |
| Boot loop with a stop code | storage driver | WinRE, check `C:\Windows\Minidump` |
| Slow login, no failure | roaming profile or network drive mapping | disable mapped drives for one user |

The first row is the one this driver produces, and the confirming test is Safe Mode: if the machine logs in normally with the optical stack bypassed, you are looking at an early-load driver, and the CDROM class is the first place to look when the machine has ever had disc-authoring software on it.

The second row is worth checking because it is far more common and completely unrelated. A locked-out user with a corrupted profile does not care which driver caused it, and a support queue that assumes driver every time will spend hours on machines that needed a profile rebuild.

## Why this class of failure keeps recurring

Filter drivers are the one part of Windows where a 2006 binary can still be executing on a 2026 kernel, because the driver model has kept backward compatibility longer than any other surface. Every Windows release that changes power management, device enumeration or early-boot timing gets tested against the drivers Microsoft ships, not against a burning stack from a company that stopped existing as an independent entity years ago.

The practical consequence for anyone managing more than a handful of machines: driver inventory belongs in your baseline, not in your incident response. Pull `Get-WindowsDriver -Online` output monthly, flag anything in a device class whose vendor is not the hardware vendor, and treat a 15-year-old date as a defect. It costs one scheduled task and it turns a boot lockout into a maintenance item.

The registry value is also the cheapest thing to check on a machine that is still working, because it survives every uninstaller that never cleaned up after itself and it costs one command to read.

For a single machine, the ten-minute version is enough: check `UpperFilters` on the CDROM class, check the [driver dates](/posts/9924248d/) in that class, and remove anything from the burning-suite era whether or not you have hit the lockout yet. The update that triggers it is chosen by Microsoft's schedule, not yours.

## FAQ

**How do I check whether a Sonic or Roxio burning filter driver is registered on my Windows 11 machine?**

Run an elevated PowerShell and query `UpperFilters` under the CDROM class key `{4d36e965-e325-11ce-bfc1-08002be10318}`. If the value names anything other than `cdrom` — for example `cdrom, PxHelp20` — the Sonic filter is active. You can also run `Get-WindowsDriver -Online` filtered to the CDROM class and look for provider names in the Sonic, Roxio or Corel lineage.

**Why does a CD/DVD burning driver cause a login lockout instead of an error message?**

A filter driver loads early at boot and registers against the entire CDROM device class, so it runs whether or not an optical drive is present. If it faults during boot, the failure lands in the session manager rather than in an application. The visible symptom is a machine that will not let you log in, while update history shows only an unrelated cumulative update.

**How do I remove the legacy driver without breaking the machine?**

Export the CDROM class registry key first with `reg export`, because you will need to restore `UpperFilters` if removal causes a different problem. Then delete the driver package using `pnputil /delete-driver oem##.inf /uninstall /force`, where `/force` removes it even if a device is bound to it. Finally, edit `UpperFilters` to leave `cdrom` alone and reboot.

**What do I do if the machine will not boot at all?**

Boot into Safe Mode, where the filter still loads but the failing path is bypassed, and run the same driver and registry commands there. If Safe Mode also fails, use the Windows Recovery Environment command prompt and edit the registry offline by loading the SYSTEM hive, then query `UpperFilters` on the CDROM class key under the loaded control set.

**How can I tell whether a lockout is the filter driver or something else?**

The confirming test is Safe Mode: if the machine logs in normally with the optical stack bypassed, you are looking at an early-load driver, and the CDROM class is the first place to look if the machine ever had disc-authoring software. A login screen that rejects credentials points instead to the profile service or domain trust, which is far more common and unrelated.

## Sources

- [Tom's Hardware: For The Hardcore PC Enthusiast](https://www.tomshardware.com/)
- [Windows release health | Microsoft Learn](https://learn.microsoft.com/en-us/windows/release-health/)
