---
title: Which CompTIA Certs Employers Actually Verify During Onboarding
date: 2026-12-18 05:40:39
updated: 2026-12-18 05:40:39
tags:
  - it
  - certification
  - career
categories:
  - IT
  - Certification
keywords: it, certification, career, which comptia certs employers actually verify
description: Employers verify the A+, Network+, and Security+ during onboarding, and almost nothing else in the CompTIA catalogue gets checked.
cover: /img/covers/9140c6b4.webp
abbrlink: "9140c6b4"
---

Employers verify the A+, Network+, and Security+ during onboarding, and almost nothing else in the CompTIA catalogue gets checked.

That is the practical shape of the credential record. The three entry-level certifications map to job roles that appear on background-check forms — help desk, network administrator, security analyst — and each one resolves to a verifiable record through CompTIA's certification lookup. The specialist stack above them (Server+, Cloud+, PenTest+, CySA+, Data+) is real, examinable, and useful for the people who hold it, but it rarely shows up in an onboarding verification workflow and it is rarely reimbursed outside a specific job family.

## What "verification" actually means during onboarding

There are two different things employers do with a certification claim, and conflating them causes most of the confusion.

The first is a background check. HR or a screening vendor takes the certification name and credential ID from the candidate, queries the issuing body's public verification service, and confirms that the record exists, is current, and belongs to that person. This is a binary pass/fail step. It happens before day one and it gates the offer.

The second is a [skills screen](/posts/2b5c1107/). A hiring manager reads "Security+" on a CV and treats it as a rough proxy for baseline knowledge. Nobody queries a database. Nobody checks the expiry date.

Only the first one is verification. The second is inference, and it is why people overestimate how much a [long certification list](/posts/6ef2549d/) matters. A recruiter confirming an A+ takes ninety seconds. A recruiter confirming a PenTest+ usually does not happen at all, because the job requisition never asked for it and the screening template has no field for it.

CompTIA's own certification pages organise the catalogue by job role, which is a useful tell. A+ is listed against Help Desk Support Specialist. Network+ against Network Administrator. Security+ against Security Analyst. Those are the roles that appear in volume hiring pipelines, which is exactly where standardized background checks get applied. The specialist certifications map to narrower roles — Cloud+ to Cloud Architect, PenTest+ to Penetration & Vulnerability Testers & Analyst, Server+ to Network Administrator — and narrow roles are hired individually, not through a screening vendor with a fixed checklist.

## The three that get checked

The entry triad is verified because it is cheap to verify and because the job families that require it hire in bulk.

| Certification | CompTIA job role mapping | Typical verification trigger | Commonly reimbursed |
|---|---|---|---|
| A+ | Help Desk Support Specialist | MSP and enterprise service desk onboarding | Yes, frequently |
| Network+ | Network Administrator | Network ops and NOC roles | Yes, commonly |
| Security+ | Security Analyst | DoD 8570 / 8140 baseline, SOC roles | Yes, commonly |
| Server+ | Network Administrator | Ad hoc, role-specific | Rarely |
| Cloud+ | Cloud Architect | Ad hoc, role-specific | Rarely |
| PenTest+ | Penetration & Vulnerability Testers & Analyst | Contract and consultancy screening | Rarely |
| CySA+ | Security Analyst | Sometimes, where the requisition names it | Sometimes |
| Data+ | Data Analyst | Almost never at onboarding | Rarely |

The Security+ row deserves attention because it is the one entry cert with a regulatory tail. Security+ appears on the approved baseline certification lists used for US Department of Defense information assurance workforce requirements, which is why it gets verified in a way that A+ and Network+ do not. When a certification is written into a compliance framework, the verification step stops being optional and becomes an audit finding if skipped. That is the single strongest predictor of whether an employer will check.

A+ and Network+ get checked for a duller reason: they are the qualifications named in the job posting, and the background check vendor verifies what the posting names. Nothing more sophisticated is happening.

## Querying the verification record

CompTIA exposes a public certification lookup. The workflow is a form submission, not a documented REST API, so automation means driving the form or scraping the result. The lookup requires the candidate's name and either the CompTIA certification ID or the registration number printed on the certificate.

A minimal check with curl against the public lookup endpoint looks like this. The exact endpoint and parameter names change, so confirm them against the live form before wiring anything into a pipeline:

```bash
# Confirm the lookup endpoint is reachable and see what it returns
curl -sS -o /dev/null -w '%{http_code}\n' \
  'https://www.certmetrics.com/comptia/public/verification.aspx'

# Submit a verification query with a credential ID.
# -L follows the redirect to the results page.
# --data-urlencode handles names with spaces and apostrophes safely.
curl -sS -L \
  --data-urlencode 'LastName=Example' \
  --data-urlencode 'CertificationID=COMP001234567' \
  --data-urlencode 'Submit=Verify' \
  'https://www.certmetrics.com/comptia/public/verification.aspx' \
  | grep -Ei 'certification|status|expir'
```

Two operational notes. First, the lookup is rate-limited and terms-of-service bound; a bulk verification run against it is a good way to get an IP blocked. Second, the response is HTML, so any parsing is brittle. For a one-off onboarding check, a human reading the page is more reliable than a regex.

If the goal is to check whether a certificate file on a filesystem is even plausibly a CompTIA PDF before spending a lookup on it, `pdfinfo` and `pdftotext` from poppler-utils are enough:

```bash
# Inspect PDF metadata and extract text for a sanity check
pdfinfo candidate-cert.pdf
pdftotext -layout candidate-cert.pdf - | head -40

# Batch-check a directory of submitted certificates for the issuing organisation string
for f in ./certs/*.pdf; do
  if pdftotext "$f" - 2>/dev/null | grep -qi 'Computing Technology Industry Association'; then
    printf 'MATCH  %s\n' "$f"
  else
    printf 'REVIEW %s\n' "$f"
  fi
done
```

This does not verify anything. It only filters obvious noise — a scanned diploma, a training-completion certificate from a bootcamp, a PDF that will not parse — before a human spends time on the portal. Treat the output as a triage list, never as proof.

## Why the specialist stack goes unverified

Three mechanisms keep Server+, Cloud+, PenTest+, and the rest out of the onboarding checklist.

The first is requisition mismatch. Verification templates are built from the job requisition. If the requisition says "Security+ required, Cloud+ preferred," the vendor verifies Security+ and ignores the rest. Preferred qualifications are not verified because verifying them adds cost with no compliance benefit.

The second is reimbursement policy. Tuition-assistance and certification-reimbursement programmes are usually scoped to a role's required credentials. An organization that pays for Security+ for its SOC analysts has a documented business reason: the credential is a job requirement. The same organization typically will not reimburse Cloud+ for a systems administrator, because the certification does not appear in any requisition and the training budget has no line for it. The pattern is consistent enough to plan around: reimbursement follows the requisition, and the requisition follows the job family.

The third is that specialist certifications are frequently held by people whose roles do not require certification at all. A cloud architect hired on portfolio and interview performance does not need Cloud+ to be hired, so nobody checks whether it exists. The credential has signalling value to the holder and near-zero value to the screening process.

None of this means the specialist certifications are worthless. It means their return comes from the knowledge and from specific employers who do name them, not from a verification step that will never run.

## Choosing a path against the verification reality

The decision rule that follows from the above is unglamorous.

If the objective is employability at the entry level — getting through a screening pipeline for a help desk, NOC, or SOC role — the three entry certifications are the ones that convert, because they are the ones the pipeline is built to confirm. A+ for service desk, Network+ for network operations, Security+ for anything touching security or regulated environments.

If the objective is depth in a current role, the specialist certification is worth it when the employer names it in a requisition or a development plan. Check the internal job postings before buying a voucher. If Cloud+ appears in zero requisitions across the organization, the reimbursement request will be declined and the verification step will never run.

If the objective is a role change into a specialist function, the certification is a supporting artefact, not the gate. Penetration testing roles screen on practical assessment and portfolio far more than on PenTest+, and the same is true of cloud architecture roles and Cloud+.

A useful sequencing check before committing budget: list the certifications named in ten real job postings for the target role at target employers, then count frequency. The entry triad will dominate for entry roles. The specialist stack will appear only where the employer has decided to make it a requirement, and those employers are a minority.

## Pitfalls and how to diagnose them

**Assuming a "preferred" certification gets verified.** It does not. Diagnose by asking the recruiter or screening vendor which fields are on the verification form. If the answer is vague, assume only "required" items are checked.

**Assuming an expired certification still counts.** Verification returns current status. An expired Security+ fails a compliance check even though the holder passed the exam. Diagnose by checking the expiry date on the credential record before submitting it, and renew through continuing education before the deadline rather than after.

**Confusing a training certificate with a certification.** Bootcamp completion certificates, course certificates of attendance, and vendor essentials badges are not CompTIA certifications and will not resolve in the lookup. Diagnose with the text-extraction check above: if the PDF does not name the issuing association and a credential ID, it is not a certification.

**Scraping the public lookup at scale.** The portal is rate-limited and its terms restrict automated querying. Diagnose a block by watching for HTTP 429 or a sudden redirect to an error page, and stop immediately rather than retrying with backoff — the correct fix is to verify individually or use a licensed screening vendor.

**Budgeting for reimbursement that policy does not cover.** Diagnose by reading the tuition-assistance policy and the current requisitions before enrolling. If the certification is not in either document, the reimbursement is unlikely.

**Treating a long certification list as a hiring advantage.** Screening pipelines verify what the requisition names and ignore the rest. Diagnose by counting how many of a candidate's certifications appear in the target role's requisition. That count, not the total, is what gets checked.

## FAQ

**Does CompTIA provide a public API for certification verification?**

No documented public REST API is published for third-party verification. The public lookup is a web form on the certification verification portal, and automated querying is restricted by the site's terms. Organizations that need volume verification typically go through a licensed background-screening vendor that has an arrangement with the certifying body.

**Which CompTIA certification is most likely to be verified during onboarding?**

Security+, because it appears on the approved baseline certification lists used for US Department of Defense information assurance workforce requirements. When a credential is written into a compliance framework, verification becomes an auditable step rather than an optional courtesy. A+ and Network+ are verified frequently too, but because the job posting names them, not because a regulator does.

**Is an expired certification still verifiable?**

The record still exists, but the lookup returns the current status, which will show expired. For any role where the certification is a compliance requirement, an expired credential fails the check in the same way as a missing one. Renewal through continuing education before the expiry date avoids the problem entirely.

**Why do employers reimburse Security+ but not Cloud+?**

Reimbursement policy is usually scoped to credentials named in job requisitions. Security+ appears in security analyst requisitions and in compliance baselines, so there is a documented business reason to pay for it. Cloud+ typically appears in no requisition at a given organization, so the training budget has no line for it. The pattern is consistent: reimbursement follows the requisition.

**Does holding more CompTIA certifications improve hiring outcomes?**

Only to the extent that the extra certifications appear in the target role's requisition. Screening pipelines verify named requirements and ignore preferred or unlisted credentials, so a long list of specialist certifications adds little at the verification stage. It can still matter in interviews and for internal role changes, where a human is assessing knowledge rather than checking a box.

**What is the correct order for someone starting from zero?**

A+ first if the target is service desk or general IT support, because it maps directly to Help Desk Support Specialist roles and is the most commonly reimbursed entry credential. Network+ next if the path leads toward network operations. Security+ before any role that touches regulated environments, since it is the one entry certification with a compliance tail that makes verification mandatory rather than optional.

## Sources

- [CompTIA Certifications](https://www.comptia.org/en-us/certifications/)