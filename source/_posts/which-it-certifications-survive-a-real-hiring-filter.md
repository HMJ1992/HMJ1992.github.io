---
title: Which IT Certifications Survive a Real Hiring Filter
date: 2026-12-14 05:41:43
updated: 2026-12-14 05:41:43
tags:
  - it
  - certification
  - career
categories:
  - IT
  - Certification
keywords: it, certification, career, which it certifications survive a real hiring filter
description: Vendor certifications earn their keep only when the exam blueprint maps to a task the hiring manager already has open — AWS and RHCSA usually do
cover: /img/covers/6ef2549d.webp
abbrlink: "6ef2549d"
---



Vendor certifications earn their keep only when the exam blueprint maps to a task the hiring manager already has open — AWS and RHCSA usually do, CKA does at platform-heavy shops, and [Security+](/posts/636a5269/) mostly clears a compliance checkbox.

The filter is not "does this person hold a cert." It is "does this cert close a gap in the job description I am trying to fill." A hiring manager with an open Linux admin req will read RHCSA as evidence of [hands-on system administration](/posts/1d01a761/) because the exam is performance-based: you fix a broken system in a live environment or you fail. A hiring manager with a generic sysadmin req will read an AWS Cloud Practitioner badge as "this person looked at the console once." Same category of credential on paper, wildly different signal at the desk. The rest of this post is how I triage which exams to sit and which to skip, using lab cost, renewal burden and how the credential actually shows up in postings.

## Read the exam blueprint before you read the price

Every certification page publishes a domain breakdown. That breakdown is the only honest statement of what the credential proves. Compare it to the tasks in your target job posting line by line.

The CKA page is a good model because it publishes percentages per domain. Storage is 10% of the exam, and under it sit concrete tasks: implement storage classes and dynamic volume provisioning, configure volume types and access modes and reclaim policies, manage persistent volumes. That is not trivia. That is the work of a platform engineer on a Tuesday. If your target posting says "manage persistent storage for stateful workloads on Kubernetes," the CKA blueprint is a direct match and the exam is worth the fee.

Now do the same read for AWS. The certification tree is explicitly split by role: Foundational (Cloud Practitioner, AI Practitioner), Associate (Solutions Architect, Developer, Data Engineer, CloudOps Engineer, Machine Learning Engineer), Professional, and Specialty (Security, Advanced Networking). A CloudOps Engineer - Associate maps to "deploy, manage, and operate workloads on AWS." That is an operations posting. A Cloud Practitioner maps to "foundational knowledge of AWS cloud services and cloud computing" with no prior experience needed — which is exactly why it rarely appears as a [hard requirement for an engineering role](/posts/2b5c1107/). It appears as a preference, and preferences get skipped when the stack of resumes is tall.

The practical test: copy the responsibilities block from a real posting into a text file, open the exam's domain list side by side, and highlight overlaps. If fewer than half the responsibilities have a corresponding domain, the exam is not the bottleneck — your project history is, and no badge fixes that.

## Lab cost is the real cost, not the exam fee

Exam fees are the visible number. Lab time is the number that decides whether you actually pass and whether the credential stays credible. Performance-based exams punish people who only read documentation.

CKA is the clearest case. The purchase options list the exam alone at $445, exam plus an annual e-learning subscription at $625, and exam plus the Kubernetes Fundamentals (LFS258) course at $645. That $445 includes 12 months to schedule and take the exam, access to two exam simulation attempts, and two exam attempts. Budget the simulations into your study plan — they are the closest thing to the real environment and they come bundled. A cluster you can break costs nothing beyond the machine you already own: kind, minikube, or k3s on a spare box will get you through the storage and troubleshooting domains.

RHCSA is the opposite trade. The exam is hands-on RHEL administration, so the lab is the study. Two VMs with a snapshot you can roll back, a deliberately broken fstab, a busted SELinux context, a service that will not start under a non-default target — that is the curriculum. You do not need paid labs; you need a hypervisor and the discipline to break things on purpose. The failure mode is people who watch videos and never type `systemctl` into a shell that is refusing to boot.

AWS sits in between. Console clicking teaches you nothing durable; the exam rewards knowing which service solves which problem and where the limits are. A free-tier account plus a Terraform or CloudFormation workflow you tear down nightly gets you the hands-on reps at near-zero cost. Watch the bill — the classic mistake is leaving a NAT gateway running for a month and paying more for the lab than for the exam.

## How each credential behaves in a hiring filter

| Credential | Exam style | Rough lab cost | Renewal burden | Shows up as a hard requirement? | Signal strength |
|---|---|---|---|---|---|
| AWS (Associate level) | Multiple choice / scenario | Low — free tier plus teardown discipline | Recertify before expiry; AWS also hands out a 50% discount voucher for a future exam after you pass | Sometimes, on cloud-specific postings; Cloud Practitioner rarely | Moderate at Associate, weak at Foundational |
| RHCSA | Performance-based, live RHEL system | Low — two VMs, no paid lab needed | Time-limited; re-sit the hands-on exam | Often, on Linux admin and infrastructure postings | High — hard to fake |
| CKA | Performance-based, live cluster | Moderate — $445 exam only, $625 with e-learning, $645 with LFS258 | 12 months to schedule and take; two attempts included | Increasingly, on platform/SRE postings | High where Kubernetes is core, neutral elsewhere |
| Security+ | Multiple choice | Low — flashcards and a home lab | Periodic renewal via CEUs or re-exam | Frequently, where a compliance or DoD-style baseline applies | Low as a technical signal, high as a gate |

Two things fall out of that table. First, the performance-based exams (RHCSA, CKA) carry more signal per dollar because passing them is expensive in effort and cheap to verify. Second, Security+ occupies a strange slot: it is a hard requirement in regulated environments because someone wrote it into a contract or a baseline, not because it proves you can secure anything. If you are applying into those environments, it is a toll. If you are not, it is resume padding and hiring managers know it.

AWS is the most nuanced. The programme is large — as of January 2025 there were more than 1.42 million active AWS Certifications held by 1.05 million unique individuals. That volume means the badge alone does not differentiate. What differentiates is *which* badge: an Associate or Specialty exam aligned to the open role reads as competence, while a Foundational badge reads as orientation. AWS is also layering microcredentials on top — real-time assessment in a live AWS environment covering serverless, agentic AI, application networking and incident response. Those are closer to the RHCSA/CKA model of proof-by-doing and are worth watching if your employer values demonstrable implementation over multiple choice.

## Commands to verify your lab actually matches the exam

Do not trust that your practice environment resembles the real one. Check it.

For CKA prep, confirm you have a working cluster with the storage primitives the blueprint names:

```bash
# Confirm cluster and node health
kubectl get nodes -o wide
kubectl get --raw='/readyz?verbose'

# Check which storage classes exist and their reclaim policy
kubectl get storageclass
kubectl get storageclass -o custom-columns=NAME:.metadata.name,PROVISIONER:.provisioner,RECLAIM:.reclaimPolicy

# Exercise dynamic provisioning end to end
kubectl create deployment probe --image=nginx
kubectl get pvc -A
kubectl describe pvc -n default
```

If `kubectl get storageclass` returns nothing, your lab cannot teach the 10% storage domain and you will discover that on exam day.

For RHCSA prep, verify you can actually administer a RHEL system under stress, not just install one:

```bash
# Confirm SELinux is enforcing — the exam assumes it
getenforce
sestatus

# Practice the recovery skills the exam tests
systemctl list-units --failed
journalctl -xb --no-pager | tail -n 50
lsblk -f
findmnt --verify

# Confirm you can set a persistent context and survive a relabel
semanage fcontext -a -t httpd_sys_content_t "/web(/.*)?"
restorecon -Rv /web
```

For AWS, prove your teardown works before you build anything expensive:

```bash
# Inventory what is running and costing money
aws ec2 describe-instances \
  --query 'Reservations[].Instances[].[InstanceId,State.Name,InstanceType]' \
  --output table

aws ec2 describe-nat-gateways \
  --query 'NatGateways[].[NatGatewayId,State]' \
  --output table
```

Run that inventory every evening. The engineer who knows what their lab costs is the engineer who can justify the next exam fee.

## Pitfalls and how to diagnose them

**You studied the objectives but not the format.** Symptom: you can explain every domain and still fail a practice run. Diagnosis: take a timed simulation before you feel ready. CKA bundles two simulation attempts — use one early to expose the gap between knowing and doing. For RHCSA, book a two-hour window and rebuild a broken system from a snapshot with no notes.

**You picked the credential by brand, not by posting.** Symptom: you hold a badge that never appears in the postings you want. Diagnosis: search your target job board for the exact credential string and count hard requirements versus nice-to-haves. If it only ever shows up under "preferred," it will not move your application past a filter that ranks on required skills.

**You let the credential lapse.** Symptom: a recruiter asks for proof and your badge is expired. Diagnosis: check the validity window the day you pass. CKA gives 12 months to schedule and take the exam; AWS requires recertification before expiry and offers a 50% discount voucher for a future exam once you pass. Put the expiry date in your calendar with a 90-day warning.

**You treated Security+ as a technical credential.** Symptom: you lead with it in an interview for an engineering role and get polite nods. Diagnosis: read your own resume — if the security cert is the first line, reorder. Lead with the performance-based credential and the project that proves it.

**You built a lab you never broke.** Symptom: high practice scores, low recall under pressure. Diagnosis: if your lab has never failed to boot, it has not taught you recovery. Snapshot, break it deliberately, fix it, repeat.

**You assumed volume equals value.** Symptom: you collect Foundational badges because they are cheap and quick. Diagnosis: 1.42 million active AWS Certifications means the base tier is table stakes. Spend the next fee on a role-aligned Associate or a performance-based exam instead.

## FAQ

**Does a Cloud Practitioner badge help me get an engineering job?**

Rarely on its own. The exam validates foundational knowledge of AWS cloud services with no prior experience needed, which is exactly the level hiring managers assume for an engineer. It is a reasonable first step if you are new to cloud, but it will not clear a filter that asks for operational experience. Pair it with an Associate-level exam aligned to the role.

**Is CKA worth $445 if my employer does not require it?**

It depends on whether Kubernetes is core to the posting. The fee includes 12 months to schedule and take the exam, two exam simulation attempts and two exam attempts, and the exam is performance-based, so it proves you can operate a cluster rather than describe one. At a platform or SRE shop, that is cheap evidence. At a shop that runs three VMs, it is an expensive hobby.

**How hard is the RHCSA renewal compared with a multiple-choice recertification?**

Harder in effort, easier in honesty. RHCSA is performance-based, so renewal means sitting a hands-on exam again — there is no shortcut through a question bank. Multiple-choice recertification is cheaper in time but proves less. If your job is Linux administration, the renewal cost is the price of a credential that actually means something.

**Should I chase AWS Specialty certifications?**

Only when the posting names the specialty. AWS publishes Security - Specialty and Advanced Networking - Specialty, and the latter retires on December 31, 2026 — do not start a path that is being wound down. Specialty exams are deep and role-specific. If the open req is general cloud operations, a CloudOps Engineer - Associate is the better match.

**Do microcredentials replace certifications?**

No, they complement them. AWS describes certifications as validating broad technical knowledge and microcredentials as verifying your ability to identify, troubleshoot and implement solutions in live AWS environments. Together they cover both breadth and hands-on proof. If you already hold the cert and your employer values implementation, a microcredential in incident response or serverless is a sensible add.

**How do I decide between RHCSA and CKA when I do both Linux and containers?**

Look at the posting's first responsibility. If it leads with host-level administration — patching, storage, services, SELinux — sit RHCSA. If it leads with workload orchestration and cluster operations, sit CKA. If it genuinely splits, take the performance-based exam that matches the team you would join, then add the other within the year. Both are hands-on, so neither will waste your time the way a padded multiple-choice badge will.

## Sources

- [aws.amazon.com — certification](https://aws.amazon.com/certification/)
- [redhat.com — rhcsa](https://www.redhat.com/en/services/certification/rhcsa)
- [training.linuxfoundation.org — certified kubernetes administrator cka](https://training.linuxfoundation.org/certification/certified-kubernetes-administrator-cka/)
