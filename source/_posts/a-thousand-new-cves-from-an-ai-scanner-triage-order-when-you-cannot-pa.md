---
title: "A Thousand New CVEs From an AI Scanner: Triage Order When You Cannot Patch Everything"
date: 2026-12-11 10:36:04
updated: 2026-12-11 10:36:04
tags:
  - cost
categories:
  - Self-Hosted
keywords: "vulnerabilities, triage, patching, a thousand new cves from an ai scanner triage order when you cannot pa"
description: "Red Hat and IBM report more than 1,000 novel vulnerabilities from an AI-driven audit, so triage has to filter for reachability before a human reads a ticket"
cover: /img/covers/2f50482d.webp
abbrlink: "2f50482d"
---
*

A thousand new vulnerabilities from one AI-assisted audit is not a thousand emergencies; it is a signal that your triage has to become a filter that scores reachability and exposure before any human opens a ticket.

Phoronix reported on December 10 that Red Hat and IBM, working through their AI-driven Lightwell open-source software supply chain initiative, have found more than 1,000 novel vulnerabilities. In October the same programme reported more than 400 new vulnerabilities with a focus on real-world Java code. The direction of travel is obvious: scanning capacity is now cheap enough that the number of findings will keep outrunning the number of people who can act on them.

That is a change in the shape of the problem. Five years ago a vulnerability scanner produced a few hundred findings against a mid-sized estate and the work was deciding which to fix. Now a single audit can produce a thousand new identifiers, and the work is deciding which to read.

## Novel is not the same as exploitable

| Term | What it means | What it implies for you |
|---|---|---|
| Novel vulnerability | Not previously assigned a CVE | No public exploit yet, and no vendor patch yet |
| CVE assigned | Identifier published in a registry | Tracking becomes possible, patch may not exist |
| Exploitable | Reachable and triggerable in your deployment | The only category that changes your risk today |
| Public exploit | Working code published | Time pressure, even without a patch |

The gap between row one and row three is where most of the thousand live. A vulnerability in a library you ship but never call with attacker-controlled input is real and also not urgent. A vulnerability in a service that faces the internet is urgent whether or not it has a name.

## The filter, in order

The scoring does not need to be clever, and it should be explainable to whoever asks why a ticket is still open. Four questions, answered in this order, sort a thousand findings into three buckets.

| Question | If yes | If no |
|---|---|---|
| Is the component reachable from an untrusted network? | tier 1 candidate | continue |
| Does the vulnerable path process attacker-controlled input? | tier 1 | tier 2 |
| Is the component in a container or binary you deploy? | tier 2 | tier 3 |
| Is there a public exploit or proof of concept? | promote one tier | keep tier |

The promotion rule at the bottom matters. A public exploit moves a tier 3 finding into tier 2 even if it is not reachable today, because reachability changes with the next deployment and exploits get weaponised faster than patch cycles.

## Running the scan yourself

The tooling is free and already installed in most images. The useful output is not the scanner's severity rating, which is often generous, but the dependency path and the fixed version.

```bash
# source dependencies, lockfile-aware
osv-scanner scan source -r /srv/app

# container images
grype registry:ghcr.io/example/app:latest -o json > grype.json

# keep only high and critical, with the fix version
jq -r '.matches[] |
  select(.vulnerability.severity | test("High|Critical")) |
  [.artifact.name, .vulnerability.id,
   (.vulnerability.fix.versions // [] | join(","))] | @tsv' grype.json
```

That jq filter is the whole trick. It drops the medium findings, keeps the identifier and the version you would upgrade to, and produces a table you can sort. A thousand findings becomes a list of maybe sixty lines, and the sixty lines become a conversation with the owner of each service.

## Patch windows by tier

| Tier | Example | Patch window | Compensating control until then |
|---|---|---|---|
| 1 | Internet-facing reverse proxy with a new CVE | 72 hours | WAF rule, disable the feature, restrict source ranges |
| 2 | Internal API used by one team | 30 days | Network policy, auth in front of the service |
| 3 | Build-time dependency, not deployed | next release train | Pin the version, track upstream |

The [72-hour window](/posts/b0f70441/) is only credible if the vendor has shipped a fix. For a novel vulnerability with no patch, the honest control is to remove the exposure: turn off the endpoint, put authentication in front of it, or block the code path. A ticket that says "waiting for vendor" for three weeks is not a patch window, it is a decision to [accept the risk](/posts/123e7830/) without writing it down.

## Why AI-found bugs cluster

The October tranche was Java-focused, and that is not an accident. Static analysis and model-assisted review both do better on code with clear dataflow, strong typing and a large corpus of known patterns. Java's ecosystem has all three. Expect the next thousand to skew toward languages and frameworks with similar properties, and expect the findings to concentrate in libraries rather than in the application code your team wrote.

That has a procurement consequence. The dependency you cannot patch is the one nobody owns, usually a transitive package four levels deep in a lockfile. An inventory that lists direct dependencies only will miss most of the thousand.

| Inventory question | Why it decides the tier |
|---|---|
| Which services import the package directly? | Direct import means a clear owner |
| Which images contain it transitively? | Transitive means the base image owner patches |
| Which version is pinned, and by what? | A floating range may already be fixed |

## The inventory is the real bottleneck

The October tranche was more than 400 findings, and December's is more than 1,000. That progression tells you the scanner is getting better faster than the average estate is getting an inventory. You cannot tier a component you cannot find, and most teams cannot list every image and lockfile in production without a week of work.

Start the inventory with the thing you already have: the deploy pipeline. Every image built in the last ninety days has a registry digest, and every digest has a dependency list. Pull that list into one table before you triage anything, or the thousand findings will be sorted by whichever service someone remembered first.

## Measure the backlog, not the alerts

The number that tells you whether triage is working is median time from CVE publication to a decision, not the count of open tickets. A queue that grows while the decision time falls is healthy, because it means you are closing duplicates and accepted risks faster than new findings arrive.

Track three numbers weekly: findings closed as not-reachable, findings patched, and findings accepted with a written reason. The first number is the one most teams never record, and it is the one that keeps the queue honest.

Run one scan against your largest service tonight with the two commands above, sort by severity and fix availability, and put the resulting count in your notes with the date. Next week, run the same scan and compare. The delta is the only vulnerability metric that reflects your work rather than the scanner's mood, and it is the number to put in front of anyone who asks why the patch backlog is not shrinking.

## FAQ

**Why is a thousand new CVEs not a thousand emergencies?**

Most of the thousand sit between "novel vulnerability" and "exploitable." A vulnerability in a library you ship but never call with attacker-controlled input is real and also not urgent. The filter scores reachability and exposure before any human opens a ticket, sorting findings into tiers so only reachable, triggerable issues get urgent patch windows.

**How do you triage a large batch of findings into tiers?**

Ask four questions in order: is the component reachable from an untrusted network, does the vulnerable path process attacker-controlled input, is the component in a container or binary you deploy, and is there a public exploit or proof of concept? A public exploit promotes a finding one tier, because reachability changes with the next deployment and exploits get weaponised faster than patch cycles.

**What patch windows apply to each tier?**

Tier 1, such as an internet-facing reverse proxy with a new CVE, gets a 72-hour window with a WAF rule, disabled feature or restricted source ranges as a compensating control. Tier 2, an internal API used by one team, gets 30 days with network policy or authentication in front of the service. Tier 3, a build-time dependency that is not deployed, waits for the next release train.

**What should you do when a novel vulnerability has no vendor patch?**

The 72-hour window is only credible if the vendor has shipped a fix. For a novel vulnerability with no patch, the honest control is to remove the exposure: turn off the endpoint, put authentication in front of it, or block the code path. A ticket saying "waiting for vendor" for three weeks is a decision to accept the risk without writing it down.

**Which metric shows whether triage is working?**

Median time from CVE publication to a decision, not the count of open tickets. A queue that grows while decision time falls is healthy, because you are closing duplicates and accepted risks faster than new findings arrive. Track three numbers weekly: findings closed as not-reachable, findings patched, and findings accepted with a written reason.

## Sources

- [Lightwell](https://www.redhat.com/en/blog/channel/lightwell)
- [Lightwell](https://www.redhat.com/en/lightwell)
