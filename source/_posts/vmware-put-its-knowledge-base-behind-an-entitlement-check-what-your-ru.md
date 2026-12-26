---
title: "VMware Put Its Knowledge Base Behind an Entitlement Check: What Your Runbooks Lose"
date: 2026-12-13 10:19:08
updated: 2026-12-13 10:19:08
tags:
  - homelab
categories:
  - Self-Hosted
keywords: "vmware, documentation, homelab, vmware put its knowledge base behind an entitlement check what your ru"
description: "Broadcom now requires entitlement-verified logins for VMware KB articles. If your runbooks cite them, every citation is a dependency with a renewal date"
cover: /img/covers/31413d27.webp
abbrlink: "31413d27"
---
*

If your runbook cites a knowledge base article you cannot open, the runbook is broken. Copy the facts you depend on into your own repository while you still hold the entitlement that lets you read them.

Ars Technica reported this week that Broadcom now requires authenticated, entitlement-verified logins to read VMware Knowledge Base articles. Users on r/vmware describe being able to see only articles matching their product entitlements and being unable to search the wider KB. Broadcom's statement to Ars frames it as security: the change is meant to prevent unrestricted access to sensitive technical documentation in what the spokesperson called the era of AI-accelerated security breaches.

The stated justification is worth taking seriously on its own terms. A KB article that names an [unpatched flaw](/posts/2f50482d/), a default credential or an internal endpoint is a reconnaissance document, and there is a real argument for gating it. The problem is what gets gated along with it.

## What you lose and what you keep

The practical effect is easier to see as a table than as an argument.

| Thing you did | Before | Now |
|---|---|---|
| Search the web for a VMware error string | Article, full text, no login | Paywall or no result, indexing degrades |
| Follow a link from a forum post | Read it | Login wall, entitlement check |
| Read about a product you do not own | Possible | Blocked |
| Read about a version you are migrating off | Possible | Only if still entitled |
| Ask an AI assistant about a VMware error | It had read the KB | It may not have the article to read |
| Search inside the KB | Full text | Entitlement-filtered results |

Two rows deserve attention. The migration row matters because the moment you most need documentation is often the moment you are leaving a product: you are running an old version, you do not have support on it any more, and the article explaining the failure mode is exactly the one behind the gate. The AI row matters because a large part of how people troubleshoot now is asking a model that was trained on, or retrieves from, the public web. Documentation that leaves the public web leaves that path too.

Broadcom's spokesperson points to IBM and SAP as precedent. That is true and it is not reassuring. Restricted documentation is a well-established enterprise pattern, and it is also a well-established source of support load, because every question that a document used to answer becomes a ticket.

## Your documentation is now a dependency you do not control

The pattern here is older than VMware. Any operational knowledge that lives in a vendor's system and is reachable only through an account tied to a contract is a dependency with a renewal date on it. When the contract lapses, the knowledge does not become wrong, it becomes unreadable.

That is the failure mode to plan for, and the fix is unglamorous: keep the parts you actually use in your own repository, with the source citation attached.

```bash
# a runbook repo that survives a KB gate
runbooks/
  vmware/
    kb-<number>-<slug>.md      # extracted facts, with the KB URL and date read
    _index.tsv                 # kb_number, title, date_read, still_reachable
  scripts/
    check-links.sh

# check-links.sh: weekly, reports which cited KB URLs now 401 or 403
while IFS=$'\t' read -r num title date url; do
  code=$(curl -s -o /dev/null -w '%{http_code}' -A "Mozilla/5.0" "$url")
  printf '%s\t%s\t%s\t%s\n' "$code" "$num" "$date" "$title"
done < _index.tsv | sort
```

Run that weekly and the output is a report on which of your citations has become unreadable. Anything returning 401 or 403 is a document you now hold only in your own copy, which is fine as long as the copy is accurate and dated. Anything returning 404 is a document that has been retired, and that is the case where you need to know why before you find out during an incident.

The extraction itself should be a paraphrase plus the exact error strings and version numbers, not a wholesale copy. Paraphrased facts you understand survive; pasted text you never read does not.

There is a second thing to capture while you have access, and it is the one people forget: the version matrix. A KB article usually carries a table of affected and fixed versions, and that table is the part that tells you whether the fix applies to your build. It is also the part that a paraphrase loses first, because it is boring to transcribe. Copy it verbatim into the note, with the build numbers, and mark the date you copied it.

## Why an AI assistant is not a substitute

VMware shipped an AI Assistant for Cloud Foundation 9.1.2 in late November, which uses an agentic model to help investigate and resolve infrastructure issues in natural language. Broadcom's timing invites the obvious reading: restrict the corpus, sell the assistant that can read it.

There is a technical objection that does not depend on motives. A retrieval system is only as good as the corpus it can reach, and the corpus just got narrower for everyone outside the entitlement boundary. If the assistant retrieves from the same gated KB, it answers well for entitled customers and not at all for everyone else. If it was trained on the public KB before the gate, its answers are frozen at the moment of the change, which is worse than a live document for anything that moves.

The second objection is the one that matters for incident response. During an outage you want the exact article for the exact build, and you want to be able to cite it. A generated paragraph that sounds right is not the same artifact as a KB number with [a version table](/posts/b0f70441/), and the difference shows up when you are explaining the fix to someone who will ask how you know.

There is also a simpler asymmetry. An assistant answers the question you asked. A knowledge base lets you read the neighbouring article, the one you did not know existed, and that is where most real troubleshooting value has always lived. Restricting the corpus removes the browsing path along with the lookup path, and browsing is the part no assistant has replaced.

## The export to do this week

Twenty articles. That is the number to work with, because it is roughly the number any single environment actually depends on: the ones linked from your build scripts, your monitoring alerts and the last five incident notes.

Pull your last twelve months of incident tickets, extract every KB number and every error string, and deduplicate. Then, while the entitlement still works, open each one and write a three-part note into your repository: what triggers it, what the fix is with the exact command or setting, and the version range it applies to. Put the KB URL and today's date at the top.

Two hours of work converts a vendor dependency into a document you own. The next time a support contract lapses, or a gate tightens further, your runbooks still open, and the only thing you have lost is the ability to check whether the vendor has updated the advice.

Then put the link checker on a weekly timer and let it tell you when a citation goes dark. A runbook that fails loudly is a working runbook; one that fails silently is a document that teaches you the wrong thing at the worst moment.

## FAQ

**Why can't I open VMware Knowledge Base articles anymore?**

Broadcom now requires authenticated, entitlement-verified logins to read VMware Knowledge Base articles, so you can only see articles matching your product entitlements and cannot search the wider KB. Ars Technica reported the change, and Broadcom frames it as security against unrestricted access to sensitive technical documentation. If a runbook cites an article you cannot open, the runbook is broken.

**What should I copy out of a KB article before I lose access?**

Write a three-part note into your own repository: what triggers the issue, the fix with the exact command or setting, and the version range it applies to. Put the KB URL and the date at the top. Paraphrase the facts you understand rather than pasting wholesale text, and copy the affected/fixed version table verbatim with build numbers.

**How many KB articles does one environment actually depend on?**

Roughly twenty. The article recommends pulling your last twelve months of incident tickets, extracting every KB number and error string, and deduplicating, then noting the articles linked from your build scripts, monitoring alerts and recent incident notes. The article estimates about two hours of work to convert that vendor dependency into documents you own.

**How do I find out when a cited KB article goes dark?**

Keep an index of your citations and run a weekly link checker that requests each URL and reports the HTTP status code. Anything returning 401 or 403 is a document you now hold only in your own copy; anything returning 404 has been retired, and you need to know why before you find out during an incident.

**Can VMware's AI Assistant replace the gated knowledge base?**

Not for incident response. A retrieval system is only as good as the corpus it can reach, and the corpus got narrower for everyone outside the entitlement boundary; if it was trained on the public KB before the gate, its answers are frozen at that moment. During an outage you want the exact article for the exact build and to be able to cite a KB number with a version table.

## Sources

- [VMware now requires “entitlement-verified logins” to ...](https://arstechnica.com/information-technology/2026/12/vmware-now-requires-entitlement-verified-logins-to-access-support-articles/)
- [Broadcom sharply restricts access to VMware knowledge ...](https://www.heise.de/en/news/Broadcom-sharply-restricts-access-to-VMware-knowledge-base-11561567.html)
- [kb.vmware.com](https://kb.vmware.com)
