---
title: "Wine 12.0-RC1 on a Headless Box: Xvfb, Prefixes and DLL Overrides"
date: 2026-12-06 10:30:37
updated: 2026-12-06 10:30:37
tags:
  - docker
  - linux
categories:
  - Self-Hosted
keywords: "wine, containers, linux, wine 12 0 rc1 on a headless box xvfb prefixes and dll overrides"
description: "Wine 12.0-RC1 needs no desktop, only an Xvfb display and a saved prefix; the verbs and overrides that fix the common failures are a short list"
cover: /img/covers/13a744ff.webp
abbrlink: 13a744ff
---
*

Wine 12.0-RC1 and its Staging counterpart landed this week, with the Staging build adding a DualSense controller fix, per Phoronix. If you run a Windows-only app [on a Linux server](/posts/4d173d72/), the release candidate is not the interesting part: the interesting part is that the modern Wine build no longer needs a desktop, and a headless Xvfb display is enough to keep it running as a service.

The pattern is common in homelabs. There is one program that only exists for Windows, it is used twice a week, and it needs a machine that stays on. Running a full desktop for it is wasteful; running it in a container without a display fails at the first window. The middle path is a 640 by 480 virtual display that nobody ever sees.

Wine 12.0-RC1 is a good moment to set that up, because the release candidate freezes the features and the bugs that remain are the ones 12.0 will ship with. Installing an RC on a server is a decision about stability, not novelty, and it is defensible when the alternative is an older branch with [a known problem](/posts/e082785a/).

## What the headless stack looks like

Wine still expects an X server for anything with a window. `Xvfb` provides one in memory, so the app believes it has a display and draws into a framebuffer nobody looks at. The rest is Wine's prefix: a directory that holds a fake `C:\`, the registry, and the installed program.

| Component | Role | Failure without it |
|---|---|---|
| `xvfb` | Virtual X display | "cannot open display" at startup |
| `wine` / `wine64` | Windows API translation | nothing runs |
| prefix (`WINEPREFIX`) | Isolated `C:\` and registry | installs collide, app state mixes |
| `winetricks` | Runtime components | missing `d3dx9`, `mscorefonts`, `.NET` |
| `wineserver` | Background process manager | zombie processes, hangs on exit |

Prefix size is the number nobody plans for. A bare 64-bit prefix is a few hundred megabytes; add `dotnet48`, a browser engine, or a large application and it passes two gigabytes quickly. On a small VPS that is the difference between a container that fits and one that [fills the disk during an install](/posts/f6e736ea/), and Wine does not fail gracefully when it runs out of space, it leaves a half-written prefix that refuses to boot.

The prefix is the unit of state. [Back it up before an upgrade](/posts/044ff407/) and the app survives anything; lose it and you reinstall.

## Building the container

A Docker image keeps the Wine version fixed, which is the only way to avoid a distro upgrade silently changing the runtime under a working app. Debian's `wine` metapackage pulls both the 64-bit and 32-bit builds; the new WoW64 mode in recent Wine makes 32-bit programs work with a single 64-bit build, but plenty of installers still want the old path, so install both.

```dockerfile
FROM debian:trixie-slim

ENV DEBIAN_FRONTEND=noninteractive WINEARCH=win64 WINEPREFIX=/wine
RUN dpkg --add-architecture i386 && apt-get update && apt-get install -y --no-install-recommends \
    wine wine64 wine32 xvfb winetricks cabextract xauth x11-utils procps \
    && rm -rf /var/lib/apt/lists/*

COPY entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh
ENTRYPOINT ["/entrypoint.sh"]
```

The entrypoint does three things in order: start Xvfb, initialise the prefix if it does not exist, then launch the app in the foreground so the container's lifecycle is the app's lifecycle.

```bash
#!/bin/sh
set -eu
Xvfb :99 -screen 0 1280x800x24 -nolisten tcp &
export DISPLAY=:99
for i in $(seq 1 20); do xdpyinfo -display :99 >/dev/null 2>&1 && break; sleep 0.3; done

if [ ! -d "$WINEPREFIX/drive_c" ]; then
  wineboot -i
  winetricks -q corefonts vcrun2019
  wine /app/installer.exe /S
fi
exec wine /app/program.exe
```

`-nolisten tcp` matters on a machine with a public interface: an X server without access control will accept connections from anywhere. `xdpyinfo` in a loop is a cheap readiness check; a fixed `sleep 2` works until the machine is loaded.

## The verbs that fix the usual failures

Most "it installs but crashes" reports resolve to a missing runtime. The verb names are stable and worth memorising.

| Verb | Fixes | Typical app |
|---|---|---|
| `corefonts` | Missing Arial/Times, garbled UI | anything with a text box |
| `vcrun2019` | `MSVCP140.dll` not found | modern installers |
| `dotnet48` | .NET Framework apps | line-of-business tools |
| `d3dx9` | DirectX 9 games | older games |
| `riched20` | Rich edit controls | editors, report viewers |
| `gdiplus` | Drawing and image decode | printing, PDF preview |

Order matters with verbs. Install the runtime before the application, because a verb that runs after an install often fails to register the components the installer already looked for. `vcrun2019` after the program is installed will not repair a missing DLL that the installer skipped; it will just add a runtime nobody uses. Create the prefix, run the verbs, then install.

32-bit prefixes still need `WINEARCH=win32` at creation time, and switching later means starting over. Decide before the first `wineboot`, because the prefix records its architecture and refuses to change it.

DLL overrides are the second lever. `winecfg` writes them to the registry, but for a container the environment variable is easier and reproducible:

```bash
# use the builtin for these, native for that one
WINEDLLOVERRIDES="mscoree=d;mshtml=d;wininet=n" wine /app/program.exe
```

`d` means disabled, `b` builtin, `n` native. Disabling `mscoree` is the standard trick for installers that insist on .NET when the app does not actually need it.

## Proving it ran, not just that it started

A [headless app that exits immediately](/posts/593b9375/) looks identical to one that is running, from the outside. The cheapest evidence is a screenshot of the virtual display.

```bash
# is the window there, and what does it say
xwininfo -display :99 -root -tree | grep -i "app\|dialog"

# capture what the app is drawing
import -display :99 -window root /tmp/app.png 2>/dev/null || \
  xwd -display :99 -root -silent | convert xwd:- /tmp/app.png

# what Wine logged on the way up
WINEDEBUG=+err,+warn wine /app/program.exe 2>&1 | tail -50
```

Keep `WINEDEBUG` off in production. `+all` on a busy app produces hundreds of megabytes a minute and will fill a disk faster than any other mistake in this setup.

For a service, the unit should restart on failure and depend on nothing graphical:

```ini
[Unit]
Description=wine app
After=network-online.target

[Service]
Environment=DISPLAY=:99 WINEPREFIX=/wine WINEARCH=win64
ExecStartPre=/usr/bin/Xvfb :99 -screen 0 1280x800x24 -nolisten tcp
ExecStart=/usr/bin/wine /app/program.exe
Restart=on-failure
RestartSec=5

[Install]
WantedBy=multi-user.target
```

`ExecStartPre` with a background process is a systemd anti-pattern in the strict sense: the service is considered started when Xvfb forks, and systemd does not track the child. In practice it works, the X server dies with the unit, and the alternative is a second unit with `PartOf`. Use the second unit if you care about clean shutdown ordering.

## The upgrade decision

Wine releases break things. A new RC can fix keyboard handling and break printing in the same build. The discipline that makes this survivable is a prefix snapshot before every version bump, and a version pin in the image tag rather than `debian:trixie-slim` floating.

```bash
# snapshot before the bump, restore in one command if it goes wrong
tar -C / -czf /backup/wine-prefix-$(date +%F).tgz wine
zcat /backup/wine-prefix-2026-12-04.tgz | tar -C / -xzf -
```

Test the new RC on a copy, run the screenshot check, compare the window tree with the one from the old build, and only then move the service. The comparison takes a minute and it catches the class of regression where the app starts, draws nothing, and reports success to whatever is watching it.

## FAQ

**Does Wine need a desktop environment to run on a headless server?**

No. Wine expects an X server for anything with a window, and Xvfb provides one in memory, so the app believes it has a display and draws into a framebuffer nobody looks at. A 640 by 480 virtual display is enough to keep a Windows-only app running as a service.

**Why does the Wine prefix size matter on a small VPS?**

A bare 64-bit prefix is a few hundred megabytes, but adding dotnet48, a browser engine, or a large application pushes it past two gigabytes quickly. Wine does not fail gracefully when it runs out of space, it leaves a half-written prefix that refuses to boot, so a container can fill the disk during an install.

**Should the winetricks verbs run before or after installing the application?**

Install the runtime before the application. A verb that runs after an install often fails to register the components the installer already looked for, and vcrun2019 added afterward will not repair a missing DLL the installer skipped. Create the prefix, run the verbs, then install.

**What do the WINEDLLOVERRIDES values d, b and n mean?**

`d` means disabled, `b` builtin, and `n` native. The environment variable is easier and more reproducible than winecfg for a container. Disabling mscoree is the standard trick for installers that insist on .NET when the app does not actually need it.

**How do you confirm a headless Wine app is actually running and not just starting?**

A headless app that exits immediately looks identical to one that is running from the outside, so capture a screenshot of the virtual display. Use xwininfo to check the window tree and import or xwd to capture what the app is drawing. Keep WINEDEBUG off in production, since `+all` produces hundreds of megabytes a minute.

## Sources

- [www.winehq.org](https://www.winehq.org/)
- [gitlab.winehq.org](https://gitlab.winehq.org/wine/wine)
