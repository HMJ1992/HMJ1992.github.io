---
title: "Nvidia App Overlay Rewrites Its Gallery Index and Hammers Your SSD"
date: 2026-12-24 09:24:50
updated: 2026-12-24 09:24:50
tags:
  - storage
categories:
  - Hardware
keywords: "NVIDIA, Windows, SSD, Storage, nvidia app overlay rewrites its gallery index and hammers your ssd"
description: "A GeForce forums report covered by Tom's Hardware says the NVIDIA Overlay rewrites a 5.3 MB gallery index about 30,000 times per launch, logging nearly 7 TB of application writes in seven weeks."
cover: /img/covers/f379006d.webp
abbrlink: "f379006d"
---
A single screenshot can leave a Windows machine writing roughly 157 GB at the application layer before it shuts down again, according to a GeForce forums report that Tom's Hardware covered on 23 December. The file at the centre of it is a 5.3 MB gallery index called UGCTracker.json, and the complaint is that the NVIDIA Overlay rewrites that whole file about 30,000 times in one launch instead of saving it once at the end.

The index exists so the gallery can open without walking every capture on disk. It keeps a cyclic redundancy check (CRC) over the gallery folder; when the overlay starts with Windows it recalculates that CRC and compares it with the stored value. A match means the index is current. A mismatch means the overlay assumes the gallery changed and rebuilds the index from scratch. On the poster's gallery of about 27,000 files, one rebuild took around 40 minutes.

A mismatch does not need a real change in the gallery. Take a screenshot and the overlay computes the CRC twice, roughly 0.4 seconds apart, and the application stores the first value. If that first value is already wrong, the next launch sees a difference that never existed. Deleting a file while the overlay is running produces the same state. In one session, 37 of 41 HDR screenshots ended with different checksums; the remaining four matched, which is why the behaviour is hard to pin down from a casual look.

## What the reported numbers cover

Every figure below comes from that one user report on the GeForce forums, which Tom's Hardware summarised on 23 December. Nvidia employees had not replied in the thread and no official fix was published at the time of writing, so treat the numbers as one machine's records rather than a benchmark.

| Measure | Reported value | Origin |
| --- | --- | --- |
| Gallery index size | 5.3 MB, UGCTracker.json | Poster's report via Tom's Hardware |
| Index rewrites per launch | about 30,000 | Same |
| Application-level writes per launch | about 157 GB | Same |
| Writes that reach the SSD | about 30 GB, roughly one fifth | Poster's estimate |
| Windows logged application writes | 6,971 GB from 28 October to 18 December | Windows usage records |
| Share of all application writes on that system | about 62% | Same |
| Rebuild time for 27,000 files | about 40 minutes | Same |
| Drive write counter during a rebuild | 16 GB in 26 minutes | Drive's own counter |

The arithmetic is worth doing because it separates the alarming number from the durable one. Multiplying 5.3 MB by 30,000 gives about 159 GB, which lines up with the 157 GB the poster measured, so the rewrite count and the byte count describe the same event. Spreading 6,971 GB over the 51 days between 28 October and 18 December gives about 137 GB per day at the application layer. Applying the poster's own 30-to-157 ratio to that total puts roughly 1.33 TB of actual [flash writes](/posts/0ba5afbd/) on the drive across those 51 days. Against a 1 TB drive rated at 600 terabytes written, that is about 0.22% of endurance. The 16 GB in 26 minutes from the drive counter works out to roughly 37 GB per hour during a rebuild, and 27,000 files in 40 minutes is about 11 files per second.

None of that kills an SSD. It does explain why a machine with a large capture folder feels busy at login, and why the write counter on a new drive moves faster than the owner expects.

## Why the rebuild hurts more than the byte count

The [write amplification](/posts/a5e25fde/) lands on a file that is small enough to fit in page cache, and the poster notes that only an estimated 30 GB of every 157 GB reaches the drive. That means the visible cost is processor time and latency, not flash wear. A second user in the same thread had more than 10,000 images on a mechanical hard drive and reported the overlay rescanning after every restart, with the drive audible for at least three minutes.

The problem also scales with the gallery. The poster's writes went from about 57 GB per launch in late October to about 158 GB in mid-December after adding around 3,000 screenshots. If the index is rebuilt once per file rather than once at the end, then the cost per launch tracks the number of files in the folder almost linearly. A machine with a few dozen screenshots can carry the same bug without noticing it, which is why the thread collected conflicting reports about what triggers the rescan.

One detail matters if a rebuild is already running. Closing the overlay in the middle of the process makes it start over the next time the overlay launches, so the work is repeated rather than skipped.

## Checking your own overlay log

The overlay writes a log at a known path, and the poster's test is a text comparison rather than a monitoring tool. Take a few screenshots about ten seconds apart, then read the last CRC entries:

```powershell
$log = "$env:LOCALAPPDATA\NVIDIA Corporation\NVIDIA Overlay\CxNative_NVIDIA Overlay.log"
Select-String -Path $log -Pattern 'CRC:' | Select-Object -Last 4
```

If the last two lines carrying a CRC value show different numbers, the overlay saved a checksum that the next comparison will reject, and the rebuild path is armed. Matching numbers on one attempt do not clear the machine, because the race is intermittent; repeating the screenshot test a few times is the honest way to check. The same log path is where the values were read for the 37-of-41 result.

## Watching writes from PowerShell instead of guessing

Windows exposes per-process I/O counters, so the write rate can be sampled while the overlay is idle and again right after a screenshot. The counter path below is the English name and works on an English installation:

```powershell
Get-Counter '\Process(*)\IO Write Bytes/sec' -SampleInterval 2 -MaxSamples 3 |
  ForEach-Object {
    $_.CounterSamples |
      Where-Object { $_.InstanceName -like '*NVIDIA*' } |
      Select-Object InstanceName, @{n='MBperSec';e={[math]::Round($_.CookedValue/1MB,2)}}
  }
```

On a non-English Windows the counter names are localised, so list the translated paths first with `Get-Counter -ListSet Process | Select-Object -ExpandProperty Paths` and substitute the write-bytes path from that list. The output is a rate, not a total, which is what makes it useful: a steady value after a screenshot is the rebuild in progress, while near-zero after a rebuild has finished is the normal state.

The index file itself can be located without hardcoding a folder name inside the NVIDIA directory tree:

```powershell
Get-ChildItem "$env:LOCALAPPDATA\NVIDIA Corporation" -Filter UGCTracker.json -Recurse -ErrorAction SilentlyContinue |
  Select-Object FullName, Length, LastWriteTime
```

A LastWriteTime that moves forward every time the overlay launches confirms a rebuild happened between sessions. A Length stuck near 5.3 MB simply confirms the file matches the size in the report; it says nothing about how many times it was rewritten.

## Workarounds that were reported to work

Recording a one-second video as the last capture before shutdown reportedly leaves a correct checksum behind, replacing the bad one a screenshot wrote. That is a procedural workaround, not a fix, and it depends on the video path not hitting the same race.

Turning the overlay off stops the writes immediately, at the cost of screenshots, recording and the on-screen statistics panel. If a rebuild has already started, letting it finish is cheaper than closing the overlay and triggering a second full pass at next launch. For a gallery with tens of thousands of captures, the 40-minute figure is the number to plan around rather than the 157 GB.

## Telling this apart from the earlier idle-write report

This is not the same bug as the November report in which the GeForce driver kept writing to a log file while the system sat idle. Nvidia fixed that one in the 621.40 driver, and checking the driver version installed on a machine is a quick way to rule it out. The overlay index problem is a user-application behaviour and was still unfixed in the thread.

Reports also differ on the trigger. One user saw rescans after every restart with 10,000 images on a hard drive, another disputed that a screenshot was the cause without offering further detail. The checksum test in the overlay log is the tie-breaker, because it shows whether a mismatch was recorded rather than whether a rebuild felt slow.

## What to do before the next shutdown

Take three screenshots ten seconds apart, run the Select-String command against CxNative_NVIDIA Overlay.log and compare the last two CRC values. If they differ, either record a one-second clip before shutting down or turn the overlay off until Nvidia ships a fix, and check the release notes of the installed driver for the 621.40 change so the idle-write bug is not mistaken for this one.

## Sources

- [Nvidia App reportedly rewrites one 5.3MB file about 30,000 times after a single screenshot](https://www.tomshardware.com/pc-components/gpu-drivers/nvidia-app-reportedly-rewrites-one-5-3mb-file-about-30-000-times-after-a-single-screenshot-windows-logged-nearly-7-terabytes-of-overlay-writes-in-seven-weeks)
- [NVIDIA App](https://www.nvidia.com/en-us/software/nvidia-app/)
- [Get-Counter](https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.diagnostics/get-counter)

## FAQ

**How much data does the Nvidia overlay write after a single screenshot?**

The reported figure is about 157 GB of application-level writes per launch, from rewriting a 5.3 MB gallery index roughly 30,000 times. The poster estimates only about 30 GB of that reaches the SSD, roughly one fifth. The rest is absorbed before it hits the drive.

**How long does the overlay take to rebuild the gallery index?**

On the poster's gallery of about 27,000 files, one rebuild took around 40 minutes. The drive's own counter showed 16 GB written in 26 minutes during a rebuild, roughly 37 GB per hour. That works out to about 11 files per second.

**How do I check whether my overlay is saving a bad checksum?**

Read the overlay log at CxNative_NVIDIA Overlay.log and compare the last CRC entries using Select-String. If the last two lines carrying a CRC value differ, the saved checksum will be rejected at the next comparison and a rebuild is armed. Repeat the screenshot test several times, because the race is intermittent and one match does not clear the machine.

**Does this damage my SSD or use up its endurance?**

The arithmetic in the report puts roughly 1.33 TB of actual flash writes on the drive across 51 days. Against a 1 TB drive rated at 600 terabytes written, that is about 0.22% of endurance. The visible cost is processor time and latency, not flash wear.

**What workarounds stop the overlay from rebuilding the index?**

Recording a one-second video as the last capture before shutdown reportedly leaves a correct checksum behind, replacing the bad one a screenshot wrote. Turning the overlay off stops the writes immediately, at the cost of screenshots, recording and the on-screen statistics panel. If a rebuild has already started, let it finish rather than closing the overlay and triggering a second full pass.
