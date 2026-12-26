---
title: "macOS 27.3 Renames the Accessibility Grant: Auditing Which Apps Can Drive Your Mac"
date: 2026-12-04 09:34:57
updated: 2026-12-04 09:34:57
tags:
  - automation
categories:
  - AI
keywords: "macos, accessibility, automation, macos 27 3 renames the accessibility grant auditing which apps can dri"
description: "macOS 27.3 renames the permission your GUI agent needs and fronts it with a warning screen; audit who holds it before you upgrade"
cover: /img/covers/2294380d.webp
abbrlink: 2294380d
---
*

macOS 27.3 renamed the permission your automation depends on and now fronts it with a warning screen that lists worst cases instead of capabilities. Audit which binaries hold it before your next OS bump, because the failure looks like a broken script, not a denied permission.

The permission has been renamed twice in three releases. It was Accessibility for years, became Device Control and Data Access in 27.0, and in 27.3 arrives as System & App Protection Override. Wojciech Kulik documented the new grant flow on December 4 and the reaction on Hacker News was immediate, mostly from people who ship window managers, launchers and text expanders.

The rename is not the problem. The problem is the screen. To grant it, a user now walks through several sections and clicks OK next to each one, and the sections describe possibilities rather than the thing being granted: reading current and future browsing history, acting on sites you are signed in to, including banking and medical accounts. The same screen appears for App Store apps, which are sandboxed and cannot read another app's UI content at all, and for notarized apps distributed outside the store. A user who reads it and declines is behaving rationally.

## What the permission actually controls

The grant loads the app into the accessibility API surface. In practice that means four capabilities, and they are the four your agent needs if it drives a GUI:

| Capability | Enabled by the grant | Still blocked |
|---|---|---|
| Synthesize key events | yes | secure input fields, password prompts |
| Synthesize mouse events and clicks | yes | clicks inside secure prompts |
| Read and modify window geometry | yes, non-sandboxed | nothing extra |
| Read and modify another app's UI tree | yes, non-sandboxed | sandboxed apps cannot |
| Screen capture | no | needs Screen Recording |
| Read protected files | no | needs Full Disk Access |
| Install software, change settings | no | needs admin authorization |

That last column is the part the dialog omits. The grant is powerful, it is not total, and it cannot be scoped. Apple gives developers no way to request "keyboard only" or "this one app only". It is one boolean per binary, which is why the warning reads like a nuclear launch confirmation and why [auditing it has to be binary too](/posts/5c1599ee/).

## Finding every binary that holds it

The grant lives in the TCC database, one per user plus a system-wide one. The system database is protected; reading it needs Full Disk Access for your terminal, so [run this from a shell that already has it](/posts/4fae3537/).

```bash
sudo sqlite3 "/Library/Application Support/com.apple.TCC/TCC.db" \
  "select client, auth_value, datetime(last_modified,'unixepoch') \
   from access where service='kTCCServiceAccessibility' order by last_modified desc;"

sqlite3 "$HOME/Library/Application Support/com.apple.TCC/TCC.db" \
  "select service, client, auth_value from access \
   where service like 'kTCCService%' and auth_value=2;"
```

`auth_value=2` is allowed, `0` is denied, `3` is limited. The service string is still `kTCCServiceAccessibility` even though the UI label changed twice, which is the one mercy in this release: your MDM payloads and your audit scripts keep working without edits.

On a laptop that has been through three major versions, expect the list to be longer than you remember. Every Electron app that ever asked, every helper bundle inside a launcher, every update that shipped a new binary under a new path. TCC keys on the code signature and the bundle path, so an app that moves from `/Applications/Foo.app` to `/Applications/Foo 2.app` is a different principal and gets asked again.

## Why the break is silent

When the grant is missing or revoked, `AXIsProcessTrusted()` returns false and any call that posts an event fails. What the user sees depends entirely on [how the agent handles that return value](/posts/129dd8e7/). The common pattern is a retry loop, then a timeout, then a log line about a selector that did not respond. Nothing in that chain says "permission".

```python
# the check that should run before any UI step
import subprocess, json
out = subprocess.run(["sqlite3",
    "/Library/Application Support/com.apple.TCC/TCC.db",
    "select count(*) from access where service='kTCCServiceAccessibility' "
    "and client='com.example.agent' and auth_value=2;"],
    capture_output=True, text=True)
if out.stdout.strip() != "1":
    raise SystemExit("accessibility grant missing for com.example.agent")
```

Better: call the API. A two-line Swift binary compiled at install time beats parsing a database whose schema Apple has changed before.

```swift
import ApplicationServices
print(AXIsProcessTrusted() ? "granted" : "denied")
```

Ship that check as a preflight in the agent's startup path and print the result into the first line of the log. One line of output converts a two-hour debugging session into a five-second fix.

## Notarization is not a permission

The dialog implies that granting it is equivalent to handing over the machine. It is not, and the distinction is the one piece of leverage you have when arguing with a user who just declined.

Notarization means Apple scanned the binary for known malware and tied it to a Developer ID, which is tied to a real identity and a paid account. It does not mean the app behaves. A notarized app can still post keystrokes into your browser. Conversely, a sandboxed App Store app that passes review cannot read another app's UI tree at all, yet it gets the identical warning screen, because Apple renders one template for both cases.

| Signal | What it proves | What it does not |
|---|---|---|
| Notarized | binary scanned, developer identified | app is well behaved |
| App Store | sandboxed, reviewed | can do UI automation |
| Signed with Developer ID | signature chain intact | grant is scoped |
| Held the Accessibility grant | can synthesize input | can read secure fields |

So [the audit question](/posts/e082785a/) is not "is this app safe". It is "does this binary need to synthesize input, and is it the only one that does". On a typical developer laptop the answer is no: a launcher, a window manager, a clipboard history tool and two agents all hold the same all-or-nothing boolean, and any one of them could type into a terminal.

## What to do before the upgrade lands

Pin the version on machines that run unattended automation. A macOS point release that renames a permission and changes its grant flow is not a security patch you want arriving on a Tuesday with no test window.

For fleets, push the grant through a configuration profile rather than clicking. The privacy preferences policy payload accepts `com.apple.TCC.configuration-profile-policy` with an Accessibility entry, and a profile-delivered grant is not revocable by the user through the warning screen, which is exactly what you want for a headless runner and exactly what you should document for anyone whose machine it is.

For single machines, the recovery path is:

```bash
# revoke, then re-grant through System Settings
sudo tccutil reset Accessibility com.example.agent
open "x-apple.systempreferences:com.apple.preference.security?Privacy_Accessibility"
```

`tccutil reset` with a bundle id is surgical. Without one it wipes every Accessibility grant on the machine, which will quietly break the window manager, the launcher and the clipboard tool, and the user will blame the last thing that changed rather than the reset.

Then check the thing the dialog never tells them: the grant is per binary, not per app name, and it survives updates only if the signature stays valid. After every agent upgrade, rerun the preflight. If you want a single number to watch, it is the count of rows with `auth_value=2` for `kTCCServiceAccessibility` on each managed Mac. It should be constant. A drop is a user who got scared by a warning screen, and the only way you find out before they file a ticket is to look.

## FAQ

**What is the Accessibility permission called in macOS 27.3?**

In macOS 27.3 the permission arrives as System & App Protection Override. It was Accessibility for years, became Device Control and Data Access in 27.0, and was renamed again in 27.3. The underlying TCC service string is still `kTCCServiceAccessibility`, so existing MDM payloads and audit scripts keep working without edits.

**Why does macOS 27.3 show a warning about browsing history and banking accounts?**

The grant screen describes possibilities rather than the thing being granted, including reading current and future browsing history and acting on sites you are signed in to, such as banking and medical accounts. The same screen appears for sandboxed App Store apps, which cannot read another app's UI content at all. A user who reads it and declines is behaving rationally.

**Does the Accessibility grant let an app do anything on my Mac?**

No. The grant loads the app into the accessibility API surface and enables synthesizing key and mouse events, reading and modifying window geometry, and reading and modifying another app's UI tree for non-sandboxed apps. It does not enable screen capture, which needs Screen Recording, or reading protected files, which needs Full Disk Access, or installing software, which needs admin authorization.

**Why does my automation script fail silently when the grant is missing?**

When the grant is missing or revoked, `AXIsProcessTrusted()` returns false and any call that posts an event fails. The common pattern is a retry loop, then a timeout, then a log line about a selector that did not respond, with nothing in that chain saying "permission". A preflight check at startup that prints the result into the first log line turns a two-hour debugging session into a five-second fix.

**How do I find which binaries hold the Accessibility grant?**

Query the TCC database for rows where `service='kTCCServiceAccessibility'` and `auth_value=2`, which means allowed. The system-wide database at `/Library/Application Support/com.apple.TCC/TCC.db` is protected, so reading it needs Full Disk Access for your terminal. TCC keys on code signature and bundle path, so an app that moves to a new path is a different principal and gets asked again.

## Sources

- [Find what you need with Spotlight on Mac - Apple Support](https://support.apple.com/guide/mac-help/control-access-to-your-privacy-mchlp1008/mac)
- [AXUIElement | Apple Developer Documentation](https://developer.apple.com/documentation/applicationservices/axuielement)
