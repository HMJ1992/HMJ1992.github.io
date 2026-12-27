---
title: "Proxmox Console Escape to Host Root Fixed in spiceterm 3.4.3 and vncterm 1.9.3"
date: 2026-12-27 09:23:45
updated: 2026-12-27 09:23:45
tags:
  - self-hosting
  - security
  - linux
categories:
  - Self-Hosted
keywords: "proxmox, self-hosting, security, linux, proxmox console escape to host root fixed in spiceterm 3 4 3 and vncte"
description: "A console-only Proxmox VE account could run commands as root on the host through spiceterm and vncterm; the fixed builds are spiceterm 3.4.3 and vncterm 1.9.3, and Proxmox VE 8 still has no fixed package in its repository as of 27 December 2026."
cover: /img/covers/f07c3b4e.webp
abbrlink: "f07c3b4e"
---
Two package versions stand between a console-only Proxmox VE account and root on the host. Proxmox published [security advisory PSA-2026-00144-1](/posts/1991ac58/) on its forum on 22 December 2026 for five memory-safety bugs in spiceterm and vncterm, the root-owned programs that serve SPICE and VNC consoles, and the fixed builds are spiceterm 3.4.3 and vncterm 1.9.3.

The researcher who reported the flaws, John Jean, showed a run that starts with an API account limited to VM.Console on one container and ends with a root shell on the host running `qm list --full`. No in-the-wild exploitation was reported as of the advisory date, and none of the five CVE records was in CISA's Known Exploited Vulnerabilities catalog then. The proof-of-concept code stays private.

The permission is what makes this worth an afternoon. VM.Console reads like a view-only ticket for watching a login prompt, and in the web interface it looks that way. Behind it, the API starts a root-owned console process on the host for each session, spiceterm for SPICE and vncterm for VNC. A memory bug in that process is a memory bug in host root; the container boundary only limits who is allowed to send the message that triggers it.

## Check the console packages before reading further

Two commands answer the question on the node itself. `pveversion -v` prints the Proxmox VE package versions, and `dpkg -l` shows whether the two console packages are old enough to matter.

```
pveversion -v | grep -Ei 'pve-manager|pve-container'
dpkg -l spiceterm vncterm
```

Do not settle for the top-line version. A host on Proxmox VE 9.3.1 can still carry spiceterm 3.4.2 and vncterm 1.9.2, which the researcher lists as the vulnerable baseline he tested. The fixed versions by branch, checked against the public package indexes on 27 December 2026:

| Branch | Vulnerable builds | Fixed builds |
|---|---|---|
| Proxmox VE 9 (Debian 13, trixie) | spiceterm ≤ 3.4.2, vncterm ≤ 1.9.2 | spiceterm 3.4.3+, vncterm 1.9.3+ |
| Proxmox VE 8 (Debian 12, bookworm) | spiceterm ≤ 3.3.1, vncterm ≤ 1.8.2 | none in pve-no-subscription as of 27 December 2026 |

## Where the overflow actually happens

All five bugs sit in the same stack, but they are not one bug. The advisory lists two packages and Proxmox scores nothing itself; the CVSS numbers below are the NVD base scores carried in the Proxmox CVE mirror.

| CVE | Component | CVSS 3.1 | Shape of the flaw |
|---|---|---|---|
| CVE-2026-157312 | spiceterm | 9.9 | Integer overflow on the console resize path |
| CVE-2026-157866 | vncterm's embedded LibVNCServer | 9.8 | Heap overflow in the Tight encoder |
| CVE-2026-157310 | vncterm | 9.1 | Out-of-bounds write from terminal escape parameters |
| CVE-2026-157311 | spiceterm | 9.1 | Same escape-parameter bug in the SPICE terminal |
| CVE-2026-157313 | spiceterm | 6.4 | Out-of-bounds heap read from a clipboard message |

The resize defect is the simplest to explain. `spice_screen_resize()` clamps the drawn screen to 2560 by 1440, but `init_spiceterm()` receives the raw values and multiplies them as 32-bit integers:

```
vt->width = width / 8;
vt->height = height / 16;
vt->total_height = vt->height * 20;
vt->cells = (TextCell *)calloc(sizeof(TextCell), vt->width * vt->total_height);
```

A `VD_AGENT_MONITORS_CONFIG` message with a width of 563714472 and a height of 1024 wraps the cell count to 2304 while the terminal keeps the huge width and height as bounds. Every later cell write indexes past the allocation. The second path sits in the LibVNCServer code that vncterm links statically: a client can declare 8 bits per pixel with a depth of 24, which makes the Tight encoder pack 24-bit pixels into a buffer sized for 8-bit ones. The same encoder code was present in LibVNCServer 0.9.9 through 0.9.15; upstream fixed it in two commits on 22 December and no release carried the fix when the advisory was published. The third path reads the counts in `ESC[nS` and `ESC[nT` escape sequences into signed integers, so 4294967295 becomes -1 and the bounds check passes. The clipboard bug is the smallest of the five: the message carries its own size field, a message that announces 500 bytes while carrying 100 makes spiceterm copy 500 bytes out of a 100-byte payload, and the extra 400 bytes are whatever followed it in the process memory. Only the 1024-byte input buffer limits how far that overshoot can reach.

The full write-up, including the API calls and the crashing screenshots, is in [John Jean's advisory](https://johnjean.io/advisories/proxmox-ve-hypervisor-takeover-from-console/).

## Why VM.Console is heavier than its name

On a container, a console request is an API call to a per-guest endpoint, either `POST /api2/json/nodes/<node>/lxc/<id>/spiceproxy` for SPICE or the matching `vncproxy` call for noVNC. The node then spawns spiceterm or vncterm as root and hands the caller a ticket or VNC password. On a node shell the same programs start under Sys.Console, and on a virtual machine with a serial display the console goes through vncterm as well.

Two details from the Proxmox documentation make the exposure easy to underestimate. Console endpoints cannot be reached with an API token; the user management chapter states that endpoints giving access to virtual machine or system consoles require user privileges and cannot be accessed via an API token, so any exposed path is a real user account. And the built-in PVEVMUser role includes VM.Console, which means an account meant to do little more than start and stop one container can already open its console.

From the API's point of view there is no difference between an administrator opening a console to fix a stuck boot and a tenant account doing the same thing thirty seconds later. Both get a root process with a socket attached.

## Who holds console rights on your node

The ACL list is the place to start. `pveum acl list` prints the cluster's access control entries, and `pveum user permissions` prints what a specific account effectively has after inheritance:

```
pveum acl list
pveum user permissions tenant@pve
```

Look for VM.Console on `/vms` or on individual guests, and Sys.Console on `/nodes`. Roles worth checking by name are PVEVMUser, which includes VM.Console, PVEVMAdmin, and any custom role copied from them. If a tenant account only needs to start, stop and back up containers, a role built from VM.PowerMgmt, VM.Audit and the storage rights it needs is enough; console access is a separate row and should be handed out deliberately.

Removing a right does not fix the bug. It removes the path to trigger it, which is still the right first move while packages are pending. One warning from the user management documentation applies here: disabling or deleting an account does not terminate terminal sessions that account already started, so an open console keeps running until its process ends on its own. Disable the account, then check the console tasks as well.

For the general triage order when a pile of advisories lands at once, [the CVE triage notes](/posts/2f50482d/) cover how to rank by reachability before patch order.

## Upgrade on Proxmox VE 9 and close old sessions

The normal repository update installs the fixed builds on a Proxmox VE 9 node:

```
apt update
apt-cache policy spiceterm vncterm
apt install spiceterm vncterm
```

The `apt-cache policy` line prints the installed version and the candidate from each configured repository, which catches a node whose sources still point at an old branch before the install goes ahead. Alternatively `apt update && apt full-upgrade` carries the same two packages along with the rest of the branch. Afterwards `dpkg -l spiceterm vncterm` should show 3.4.3 and 1.9.3 or newer. End any console sessions that were open before the upgrade and open a new one: a running spiceterm or vncterm process keeps the old binary loaded until its session ends. That last step comes from the reporter's write-up rather than the Proxmox advisory, and it is easy to skip because the package version already looks correct in the interface while an old tab is still holding the old process.

## Proxmox VE 8 and hosts that cannot patch today

Proxmox VE 8 has no fixed package in its pve-no-subscription repository as of 27 December 2026: the bookworm index still lists spiceterm 3.3.1 and vncterm 1.8.2, both below the fixed versions. The reporter's analysis lists 8.x and 9.x as affected, so an 8.x node is not safer just because the advisory names no branch. Until a fixed build appears for bookworm, the options are to restrict VM.Console and Sys.Console to accounts trusted with the host and plan the move to Proxmox VE 9.

For any node that cannot be patched this week, the reporter's interim mitigation is to keep console rights with host-trusted accounts only. Two extra reductions cost nothing: Proxmox's advisory says xterm.js-based consoles were not affected, so where the interface offers that viewer for a guest it avoids the affected programs; and the API on port 8006 should not face the internet anyway, which limits who can reach the console endpoints at all. Neither is a fix. A tenant account that still holds VM.Console on a vulnerable node can still start the chain.

The next command on this list should be `dpkg -l spiceterm vncterm`: if either version is under 3.4.3 or 1.9.3 on a Proxmox VE 9 node, update both packages now, then open one console and close it so the node spawns a fresh process from the fixed binary.

## Sources

- [Proxmox forum: PSA-2026-00144-1 spiceterm and vncterm code execution vulnerabilities](https://forum.proxmox.com/threads/proxmox-virtual-environment-security-advisories.149331/post-878896)
- [Proxmox CVE mirror: PSA-2026-00144-1](https://proxmoxcve.com/en/psa/PSA-2026-00144-1)
- [Proxmox VE pveum manual page](https://pve.proxmox.com/pve-docs/pveum.1.html)
- [Proxmox VE User Management documentation](https://pve.proxmox.com/pve-docs/chapter-pveum.html)
- [LibVNCServer advisory GHSA-h6cx-vwvv-2xf4](https://github.com/LibVNC/libvncserver/security/advisories/GHSA-h6cx-vwvv-2xf4)

## FAQ

**Which Proxmox versions fix the console escape bugs?**

The fixed builds are spiceterm 3.4.3 and vncterm 1.9.3, available on Proxmox VE 9 (Debian 13, trixie). Proxmox VE 8 (Debian 12, bookworm) had no fixed package in pve-no-subscription as of 27 December 2026, with the index still listing spiceterm 3.3.1 and vncterm 1.8.2.

**How do I check whether my node has the vulnerable console packages?**

Run `dpkg -l spiceterm vncterm` on the node to see the installed versions, and `pveversion -v` for the Proxmox VE package versions. Do not rely on the top-line version alone: a host on Proxmox VE 9.3.1 can still carry spiceterm 3.4.2 and vncterm 1.9.2, the vulnerable baseline the researcher tested.

**Why is VM.Console dangerous if it only looks like view-only access?**

Behind the permission, the API starts a root-owned console process on the host for each session, spiceterm for SPICE and vncterm for VNC. A memory bug in that process is a memory bug in host root, so the container boundary only limits who can send the triggering message. The built-in PVEVMUser role includes VM.Console.

**Do I need to restart console sessions after upgrading?**

Yes. A running spiceterm or vncterm process keeps the old binary loaded until its session ends, so end any console sessions opened before the upgrade and open a new one. This step comes from the reporter's write-up rather than the Proxmox advisory, and it is easy to skip because the package version already looks correct while an old tab still holds the old process.

**What can I do on Proxmox VE 8 or a host I cannot patch yet?**

Until a fixed bookworm build appears, restrict VM.Console and Sys.Console to accounts trusted with the host and plan the move to Proxmox VE 9. The reporter's interim mitigation is the same: keep console rights with host-trusted accounts only. Proxmox's advisory also notes xterm.js-based consoles were not affected, so that viewer avoids the affected programs where offered.
