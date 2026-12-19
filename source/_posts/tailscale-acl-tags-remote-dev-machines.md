---
title: Tailscale ACL Tags for Remote Dev Machines Without Open Admin
date: 2026-12-16 05:41:10
updated: 2026-12-16 05:41:10
tags:
  - it
  - career
categories:
  - IT
  - Remote Work
keywords: it, remote-work, career, tailscale acl tags remote dev machines
description: Tags are the mechanism Tailscale provides for giving a non-user device its own identity, and once a fleet of remote development boxes is tagged by role
cover: /img/covers/9cf6f44b.webp
abbrlink: "9cf6f44b"
---

Tags are the mechanism Tailscale provides for giving a non-user device its own identity, and once a fleet of remote development boxes is tagged by role, the access policy stops being "admins can reach everything" and becomes a small number of explicit port grants.

The workflow is mechanical: define tags and their owners in the `tagOwners` section of the tailnet policy file, apply those tags at enrollment with an auth key or the `tailscale up --advertise-tags` flag, then write `acls` (or the newer `grants`) that reference the tags as sources and destinations. The awkward parts show up afterward, when a box that used to belong to a person becomes a service identity: user-based authentication disappears, [SSH rules change](/posts/3e03d385/), and some of the conveniences of owning every machine go with it.

## How tag identity actually works

Tags live in the tailnet policy file, and only their owners can apply them. There is no standalone "tags" section — tags are declared by listing them under `tagOwners`, where each tag maps to one or more owners. Owners can be users, groups, or other tags, which allows ownership hierarchies (a `tag:dev-lead` tag can own `tag:dev-box`).

Three properties drive everything else:

- **Applying a tag removes user-based authentication.** A device with a tag-based identity is not associated with any user account. This is the whole point for shared servers, and the reason not to tag laptops.
- **A device can have many tags.** Its identity is the combination of all its tags, and permissions can be written against each tag individually — a box running both a database and an internal web app can carry `tag:postgresql` and `tag:web-server`, and policy can treat each endpoint differently.
- **At least one tag must remain.** Tags cannot be removed entirely from a tagged device; you can swap which tags apply, but you cannot return it to a user identity in place.

Tags are available on all plans, and all plans include 50 tagged devices, with more purchasable from the admin console. Defining a tag in the policy file requires an Owner, Admin, or Network admin role; *applying* a tag to a device requires being one of that tag's owners (Owner/Admin/Network admin can apply any tag regardless of ownership).

## Policy skeleton for a remote-dev fleet

A typical remote setup is one developer laptop per person, a handful of persistent dev VMs or ephemeral cloud boxes, and possibly one box acting as a subnet router or exit node. The starting policy grants the admin group everything:

```json
{
	"tagOwners": {
		"tag:admin":   ["group:infra"],
		"tag:dev-box": ["group:infra"],
		"tag:exit":    ["group:infra"],
	},
	"acls": [
		// blanket admin access — replace this
		{"action": "accept", "src": ["group:infra"], "dst": ["*:*"]}
	],
}
```

The replacement is one rule per purpose, with the source narrowed and the port explicit. Note that the sources are user devices (users, groups) and the destinations are tags, because users are the humans and tags are the machines:

```json
{
	"tagOwners": {
		"tag:admin":   ["group:infra"],
		"tag:dev-box": ["group:infra"],
		"tag:exit":    ["group:infra"],
	},
	"acls": [
		// developers reach dev boxes over SSH and a local metrics port only
		{"action": "accept", "src": ["group:dev"], "dst": ["tag:dev-box:22", "tag:dev-box:9100"]},
		// infra can reach the same boxes on any port
		{"action": "accept", "src": ["group:infra"], "dst": ["tag:dev-box:*"]},
		// dev boxes do not reach each other, and nothing else is allowed
	],
	"tests": [
		{"src": "group:dev", "deny": ["tag:dev-box:3306"], "accept": ["tag:dev-box:22"]}
	],
}
```

Two things in that snippet are worth pointing out. First, there is no catch-all rule; ACLs are deny-by-default once an `acls` section exists, so anything not listed is dropped. Second, the `tests` array is the cheap way to keep this honest: policy tests run through the policy file and fail if a source can't reach what the test says it should, or can reach what it must not.

The newer `grants` syntax does everything `acls` does, and Tailscale recommends it for all new policy configuration. `acls` continues to work and will not be removed, but it receives no new features. For a small dev fleet, either works; for anything long-lived, write grants from the start. Device posture attributes (third-party, geolocation, custom) are also gated by plan, so check the availability table before designing access around posture conditions.

## Provisioning a tagged box

Two paths exist for getting a tag onto a device. With an interactive enrollment, the device is still joined under a user at first and then re-registers with the tag:

```bash
tailscale up --advertise-tags=tag:dev-box --ssh --accept-routes
```

`--advertise-tags` requires the operator to be an owner of the tag (any Owner/Admin/Network admin qualifies). Passing `--ssh` enables the Tailscale SSH server on that box; `--accept-routes` is only relevant if it consumes subnet routes from a router.

For unattended provisioning — ephemeral cloud instances, CI runners, a freshly imaged [homelab node](/posts/122b1095/) — use an auth key minted with the tags attached, and the device never gets a user identity at all:

```bash
# create a tagged, single-use, expiry-limited key via the admin console or API,
# then on the new instance:
curl -fsSL https://tailscale.com/install.sh | sh
sudo tailscale up --authkey="$TS_AUTHKEY" --hostname='dev-01' --ssh
```

With an auth key, the `--advertise-tags` flag cannot *remove* tags. To change the tag set on an auth-keyed device, generate a new auth key carrying the correct tags and re-authenticate; there is no in-place subtraction.

Applying a tag at enrollment has a consequence that surprises people: a tagged machine is no longer listed as belonging to whoever ran `tailscale up`. If it was previously a user device, re-tagging converts it, and the user association disappears permanently. Plan the conversion for machines that should be shared or service-like; leave a permanent owner on the laptop.

## What stops working once you aren't the owner

Seeding the policy file is only half the job. Two behaviours change immediately after a machine becomes a tagged device.

**SSH into user devices is blocked.** A device with a tag-based identity can only SSH into other tagged devices; it cannot SSH into a machine with a user-based identity. On a dev fleet where developers SSH from tagged boxes into their workstations, that flow needs an explicit `ssh` section in the policy file, and Tailscale's `ssh` rule support is tiered by plan (advanced features, such as on-premises identity providers and additional rule capabilities, sit on higher plans). For local-only SSH to one box, `--ssh` plus a `tag:dev-box:22` ACL entry is usually sufficient; for SSH from `tag:dev-box` to another `tag:dev-box`, add the destination tag to the `ssh` rules' `dst` list. The general restriction is that a tagged source cannot initiate Tailscale SSH to a user account, so any tag-to-tag SSH must be planned rather than assumed.

**Exit nodes and subnet routers need an explicit grant.** A box tagged `tag:exit` that advertises `0.0.0.0/0` or a subnet range will not serve traffic to anyone by default, because the clients that use it are users (laptops, phones) and the router is a tag — different identity types. The ACL must grant the user group to that tag on the advertised range, typically `tag:exit:0` (no port) for subnet routers, and the exit-node choice is then fed by the same policy. `--accept-routes` on the client side makes the client willing to use the router; the ACL decides whether it may.

There is also a structural limit: IP sets do not support tags. If the organization maintains an `ipsets` block of internal ranges that machines can reach, tagged devices must be granted that access by a rule that includes the tag, not assumed to inherit it.

## Tradeoffs in practice

| Approach | Identity of the box | Admin reach | SSH flexibility | Best fit |
|---|---|---|---|---|
| User-owned node | The enrolling user | Blanket — whatever the user's rules allow | Full user-to-user SSH | A developer's personal workstation |
| `tag:dev-box` (no admin tag) | Service tag | None; only listed ports | Tag-to-tag only | Shared dev VMs, ephemeral cloud boxes |
| `tag:dev-box` + `tag:admin` | Two tags, union of grants | All ports, per `tag:admin` rule | Tag-ish, admin ports | A box infra genuinely needs to SSH into |
| `tag:dev-box` + `tag:exit` | Two tags | Same as `dev-box` | Same, plus 0.0.0.0/0 routing | A dev box doubling as a exit node |

The middle two rows catch most fleet design. Adding `tag:admin` to a dev box buys back blanket admin on that machine but reintroduces the very grant the tag scheme was created to remove — worth doing only for boxes where operations genuinely require arbitrary port access, and never as a default.

The other tradeoff is ownership hygiene. Tag owners can be users, so one person can own a tag and apply it to machines they are responsible for; but tags are not meant for annotating personal devices. Using them on a laptop creates a service identity where a user identity is expected, and the laptop's access gets evaluated against service rules (including the SSH restriction above). Devices carrying tags should be machines whose value is the service they provide, not the person who sits at them.

## Pitfalls and how to diagnose them

- **New box unreachable despite the rule existing.** Check whether the device actually carries the tag in the admin console's machine list. A device enrolled with `tailscale up` without `--advertise-tags` (and without a tagged auth key) is still a user device, so a `src: ["group:dev"]` rule against a `tag:dev-box` destination only matches if the source is in `group:dev` and the destination carries the tag.
- **"You cannot remove tags" errors or surprise persistence.** Using `--advertise-tags` on an auth-keyed device will not strip tags; it can only add. Mint a new auth key with the intended tag set and re-enrol. For a user-connected device, `--advertise-tags` is the supported way to convert, but there is no going back to a user identity.
- **SSH failures that look like ACL failures.** If the target is a user's node and the source is a tagged box, SSH is denied by the tagged-device restriction, not by missing ports. Move the target into the tag scheme or invoke SSH from a user device.
- **Exit node connects but no traffic flows.** The client has `--accept-routes` and selected the exit node, but no policy grants the user group to `tag:exit:0`. Confirm the destination tag is the router's tag, not its address, and that the port is omitted.
- **Rules silently do nothing after a refactor.** Add policy tests. `tests` entries accept and deny specific src/dst/port, and the editor reports test failures before the file is saved.
- **IP-based access unexpectedly missing on tagged nodes.** IP sets do not support tags. Convert the access into a tag-based grant.

## FAQ

**Can a tagged device be given back to a user?**

No. Applying a tag removes user-based authentication, and the device then carries tag-based identity only. To retire it, remove it from the tailnet and re-enrol it under the intended user account.

**How many tags can one machine carry?**

As many as needed. The device's identity is the union of all its tags, so a single machine can carry `tag:web-server`, `tag:postgresql`, and `tag:internal-access` while the policy file targets each separately.

**Do all plans support tags and tag owners?**

Yes. Tags, `tagOwners`, ACL rules, ACL groups, and autogroups are available on every plan, though the maximum number of groups and hosts varies by plan. Every plan includes 50 tagged devices; more can be purchased.

**What is the difference between an ACL rule and a grant?**

Grants are a next-generation syntax that supersede ACLs for new configurations. ACLs continue to work and will not be removed, but they receive no new features, so new policies should be written as grants.

**Why did a dev box suddenly lose the ability to SSH into my laptop?**

Because a tagged device may only SSH into other tagged devices. Any tag-to-user SSH path is blocked by design, and the fix is a policy or identity change, not a port change.

**Is a tag a substitute for a user account?**

No. Tags authenticate non-human devices and are meant for comparing purposes against the same privileges. Applying tags to laptop and mobile devices makes those devices lose user-based authentication and their user-based access rules.

## Sources

- [Group devices with tags](https://tailscale.com/kb/1068/acl-tags)
- [Manage permissions using ACLs](https://tailscale.com/kb/1018/acls)
- [Best practices to secure your tailnet](https://tailscale.com/kb/1196/role-based-access-control)