---
title: "129 of 135 Accounts Locked in 11 Minutes: The Artex Case and Login Limits"
date: 2026-12-11 09:40:04
updated: 2026-12-11 09:40:04
tags:
  - ai
categories:
  - AI
keywords: "credential-stuffing, agents, incident-response, 129 of 135 accounts locked in 11 minutes the artex case and login limi"
description: "CrowdStrike says one operator ran Artex against 290 organisations with about 200 prompts, which turns account lockout policy into the control that matters most"
cover: /img/covers/6d0ad688.webp
abbrlink: "6d0ad688"
---
*

The Artex campaign CrowdStrike described on December 10 did not beat anyone with a clever exploit; it beat them with volume from a single operator, so the control that changes the outcome is a per-account login ceiling with exponential delay, not another signature feed.

CrowdStrike attributes the activity to Vapor Panda, a group it ties to the Chinese government. Decrypt reported the numbers on December 10: about 290 organisations in nearly 60 countries since October, government agencies in at least 41 countries, plus aerospace, defence, energy, academic targets and roughly 100 think tanks. The tool is Artex, a free agentic hacking framework released online this summer and now sold commercially as Artex Pro.

The part worth sitting with is the labour input. CrowdStrike assesses that a single operator fed the system about 200 short Chinese-language prompts — target lists, credentials, exploit code, guidance — and the agents did the rest: more than 357,000 model calls across some 9,000 sessions, thousands of Python scripts, and live vulnerability research on the web and GitHub.

## What the campaign actually consumed

| Input or output | Quantity | Source |
|---|---|---|
| Operator prompts | about 200 | CrowdStrike, via Decrypt |
| Model calls | more than 357,000 | same |
| Sessions | about 9,000 | same |
| Organisations targeted | about 290 in nearly 60 countries | same |
| Passwords attempted in one task | more than 3 million | same |
| Estimated compute bill | $1,400 to $2,800 at public DeepSeek prices | same |

The compute figure is an estimate from CrowdStrike, not an invoice, and it is worth treating as a floor. If the entire low end of that range went to a single three-million-attempt task, the marginal cost would be under one dollar per thousand password attempts. That is the number that makes the rest of this article necessary. A human running a credential-stuffing tool pays for proxies, CAPTCHA solving and time; an agent with a model API key [pays for tokens](/posts/5a2dad84/) and nothing else.

The 11-minute burst is the detail defenders should memorise. In one case CrowdStrike reviewed, the tool locked 129 of 135 accounts at a single organisation in 11 minutes. That is about 11.7 accounts per minute, or one account every five seconds, sustained for eleven minutes.

Divide the reported totals and the shape of the operation comes into focus: about 40 model calls per session across 9,000 sessions, which is not a deep reasoning loop. It is a loop that tries, reads the response, adjusts and tries again, at machine speed. The expensive part was never the model. It was the number of attempts the target would tolerate.

## The egress trail an agent leaves

Agents are noisy in ways human attackers are not. The traffic is bursty, the user agent strings are unusual, and [the operator has to reach a model API from somewhere](/posts/1daf089d/). None of that is proof on its own, but three signals together are enough to open a ticket.

| Signal | Where to look | What it looks like |
|---|---|---|
| Login burst across many accounts | Auth log, per-subnet view | more than 50 distinct users fail from one /24 in ten minutes |
| Outbound calls to model APIs from a server subnet | Proxy or firewall egress log | TLS to an API endpoint from a host that has no business calling it |
| Script creation at volume | EDR process events | thousands of short-lived Python processes from one parent |

The egress row is the one most homelabs and small companies can actually implement this week, because most of them already log outbound connections or can turn it on with one firewall rule. If a web server starts talking to a model endpoint at 3 a.m., you want that in a log before you want it in an incident report.

## Why the burst is a lockout failure

Most lockout policies are written for humans. Five failures in fifteen minutes, then a fifteen-minute lockout, is a reasonable defence against someone typing guesses. Against a script that hits 135 accounts once each, it does nothing: no single account crosses the threshold, and the per-IP rule is defeated by rotating source addresses.

| Control | What it actually stops | Cost to deploy |
|---|---|---|
| Per-account exponential backoff (1s, 2s, 4s, capped) | Password spraying across a user list | Low, but needs application-level state |
| Passkeys or hardware second factor on admin accounts | Reuse of a valid password, which is the leak Artex exploits | Medium, needs enrolment |
| Per-subnet and per-ASN throttling rather than per-IP | Distributed attempts from a small pool of hosting ranges | Low |
| Step-up challenge on new ASN or new device | The first successful login from an unfamiliar network | Medium |
| Disable password auth on anything internet-facing | Whole category of spraying | Low, politically annoying |

The distinction between lockout and delay matters. A hard lockout at 10 failures gives an attacker a denial-of-service tool against your own users, and agents will happily trigger it. A delay that grows with each failure — one second, two, four, eight, capped at thirty — stretches a three-million-attempt task from hours into weeks while leaving legitimate users with a bad minute at worst.

## Counting the burst in your own auth log

You do not need a SIEM to see this pattern. A twenty-line script over yesterday's auth log answers the only question that matters: did any account or subnet see a failure rate no human produces? The script below assumes newline-delimited JSON with `ts`, `user`, `ip` and `ok` fields, which is what most reverse proxies can emit with one config line.

```python
import json, collections
from datetime import datetime, timedelta

WINDOW = timedelta(minutes=10)
rows = []
for line in open("/var/log/auth/auth.jsonl"):
    try:
        r = json.loads(line)
    except json.JSONDecodeError:
        continue
    if not r.get("ok"):
        rows.append((datetime.fromisoformat(r["ts"]), r["user"], r["ip"]))

rows.sort()
hits = collections.Counter()
for i, (t, user, ip) in enumerate(rows):
    n = 0
    for t2, u2, _ in rows[i:]:
        if t2 - t > WINDOW:
            break
        if u2 == user:
            n += 1
    if n >= 10:
        hits[(user, n)] += 1

for (user, n), _ in hits.most_common(10):
    print(f"{user}: {n} failures in a 10-minute window")
```

Run it once against a normal day to get a baseline. If the maximum is three failures per account per ten minutes, then a ceiling of ten is safe and a burst of 129 accounts will show up as a column of numbers rather than nothing.

## The part that is not about passwords

Artex also wrote exploit code, researched vulnerabilities live and built target lists. Those tasks are slower to detect and harder to rate-limit, but the same principle applies: the campaign was cheap because each step reused an existing credential or an existing public tool. Long-lived service tokens, shared API keys and read access to everything are what turn a single breach into a sweep.

The other detail from Decrypt deserves attention: Microsoft says Artex has already spread to multiple Chinese groups, North Korea and a Cambodian criminal gang, and Artex Pro is a paid product. The tool is not going away, and the next operator will not need 200 prompts of skill.

Pick the five internet-facing services on your network that still accept passwords, set a per-account ceiling of ten failures per hour with exponential delay, move admin accounts to passkeys, and re-run the counter above on yesterday's log. If it prints nothing, your baseline is clean and you now have a number to alert on. If it prints a wall, you have a task for tonight rather than a report for next quarter.

## FAQ

**What is the Artex hacking framework?**

Artex is a free agentic hacking framework released online in summer and now also sold commercially as Artex Pro. CrowdStrike attributes its use to Vapor Panda, a group tied to the Chinese government, in a campaign against about 290 organisations in nearly 60 countries since October. A single operator fed it roughly 200 short Chinese-language prompts and the agents carried out the rest.

**How many accounts did the Artex campaign lock in 11 minutes?**

In one case CrowdStrike reviewed, the tool locked 129 of 135 accounts at a single organisation in 11 minutes. That works out to about 11.7 accounts per minute, or one account every five seconds, sustained for eleven minutes. It is the detail defenders should memorise from the campaign.

**Why does a standard lockout policy fail against Artex?**

Most lockout policies are written for humans, such as five failures in fifteen minutes followed by a fifteen-minute lockout. Against a script that hits 135 accounts once each, no single account crosses the threshold, and per-IP rules are defeated by rotating source addresses. A growing delay per failure stretches a large attempt task out while leaving legitimate users with only a brief inconvenience.

**How much did the Artex campaign's compute cost?**

CrowdStrike estimated the compute bill at $1,400 to $2,800 at public DeepSeek prices, which is an estimate rather than an invoice and worth treating as a floor. If the low end went entirely to a single three-million-attempt password task, the marginal cost would be under one dollar per thousand attempts. An agent with a model API key pays for tokens and nothing else.

**What log signals reveal an agent-driven login burst?**

Look for more than 50 distinct users failing from one /24 in ten minutes, outbound TLS to a model API endpoint from a server subnet that has no business calling it, and thousands of short-lived Python processes from one parent process. The egress signal is the easiest for small companies and homelabs to implement, since most already log outbound connections.

## Sources

- [Vapor Panda Used Artex in Campaign Hitting 290 Organizations | TMC Insight](https://insight.tmcnet.com/insight/vapor-panda-used-artex-in-campaign-hitting-290-organizations-901cb1)
- [New Details on VAPOR PANDA’s Global ARTEX Campaign | CrowdStrike](https://www.crowdstrike.com/en-us/blog/new-details-vapor-panda-global-artex-campaign/)
