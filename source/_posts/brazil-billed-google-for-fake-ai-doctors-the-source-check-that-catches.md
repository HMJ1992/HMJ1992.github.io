---
title: "Brazil Billed Google for Fake AI Doctors: The Source Check That Catches Them"
date: 2026-12-06 09:34:37
updated: 2026-12-06 09:34:37
tags:
  - ai
  - verification
categories:
  - AI
keywords: "ai, health, verification, brazil billed google for fake ai doctors the source check that catches"
description: "Brazil is holding Google responsible for AI doctors on YouTube, and a DOI lookup plus a retraction check filters most medical video claims in two minutes"
cover: /img/covers/e082785a.webp
abbrlink: e082785a
---
*

A medical claim in a video is only worth what its paper is worth, and most AI-narrated health content has no paper at all. Resolve each claim to a DOI, check that DOI for a retraction, and you throw out most of the feed in under two minutes.

Brazil's consumer protection secretariat has moved to hold Google accountable for AI-generated doctors on YouTube, according to reporting from Latin American Post on December 5. The details of the bill matter less than [the shape of the problem](/posts/253e5ff8/): a synthetic presenter, a confident voice, a [citation-free script](/posts/dc7052ae/), and an audience that cannot tell the difference between a summary of a trial and a summary of a summary of a tweet about a trial. Platform enforcement arrives years after the harm and covers one jurisdiction at a time.

The check you can run yourself is boring and fast. Take the claim, not the video. Turn it into a search string, resolve the top hit to a persistent identifier, then ask a second database whether that identifier has been retracted, corrected, or superseded. [Three requests, two of which are free](/posts/5c1599ee/) and rate-limit friendly.

## What a claim has to produce before it counts

Most videos fail at the first column. The useful discipline is to demand a specific artifact for a specific claim type, and to refuse the substitutes that feel like evidence.

| Claim type | Artifact that settles it | What does not count |
|---|---|---|
| "This drug reduces X by 30%" | RCT with the endpoint named, DOI resolvable | A meta-analysis of a different population |
| "This food causes Y" | Cohort with adjusted hazard ratio and CI | An observational headline with no effect size |
| "Doctors don't want you to know" | Named guideline with a version and date | A screenshot of a slide |
| "Studies show" | At least one study, named | The plural |

A single video usually carries six to ten of these. The AI-narrated ones carry more, because a script generator produces claims faster than a human can check them, and because the format rewards volume.

## Resolving a claim to a DOI

Crossref indexes the metadata of most DOIs, including the title, journal, year, and the relation fields that record retractions. A query with the claim text and two or three keywords is enough to see whether anything real sits underneath it.

```python
import requests, json, sys

def candidates(claim, rows=5):
    r = requests.get(
        "https://api.crossref.org/works",
        params={"query.bibliographic": claim, "rows": rows,
                "select": "DOI,title,container-title,issued,type"},
        timeout=20,
        headers={"User-Agent": "claim-check/1.0 (mailto:you@example.com)"},
    )
    r.raise_for_status()
    for it in r.json()["message"]["items"]:
        yield {
            "doi": it["DOI"],
            "title": (it.get("title") or [""])[0][:90],
            "journal": (it.get("container-title") or [""])[0][:40],
            "year": (it.get("issued", {}).get("date-parts") or [[None]])[0][0],
        }

for c in candidates(sys.argv[1]):
    print(c["doi"], c["year"], c["journal"], "|", c["title"])
```

Two refinements worth making before you trust the list. Restrict the query to the last ten years unless the claim is historical, because an old hit will outrank a current one on title similarity alone. And read the abstract of the top hit before reading the title of the rest, since a paper about a mechanism is not a paper about an outcome, and video scripts blur that distinction constantly.

If the top five results are all reviews, editorials, or papers in journals you have never heard of and cannot find an impact factor for, the claim is unsupported. That is a result, not a failure of the search.

The query is deliberately loose. You are not trying to prove the claim false; you are trying to find out whether the video's author had anything specific in mind. A vague claim produces vague hits, which is itself diagnostic.

## Retraction is a second, separate lookup

A paper can exist, be indexed, be cited by a thousand videos, and still be withdrawn. Retraction notices live in the same Crossref record but in the relation fields, and they are easy to miss if you only read the title.

```bash
# 1. does the DOI exist and what is it attached to
curl -s "https://api.crossref.org/works/10.1016/S0140-6736(20)31180-6" \
  | jq '.message | {title: .title[0], type, "update-to": .["update-to"], relation}'

# 2. is it flagged in the retraction watch database export
curl -s "https://api.crossref.org/works?filter=relation.type:is-retraction-of&rows=1" \
  | jq '.message["total-results"]'
```

The first command is the one that matters. An entry with a populated `update-to` array pointing at a retraction, or a `relation` block naming `is-retracted-by`, is a dead source. Note the asymmetry: retractions propagate to Crossref over weeks, corrections over months, and predatory journals never. A clean record is not a guarantee, only the absence of a known problem.

PubMed adds a second signal that Crossref does not carry: the publication type field. A record typed as `Retracted Publication` or `Expression of Concern` is worth reading even when the DOI looks healthy.

| Signal | Where it appears | Latency after the event |
|---|---|---|
| Retraction notice | Crossref `update-to`, PubMed publication type | weeks |
| Expression of concern | Journal page, sometimes PubMed | months |
| Correction | Crossref `update-to` with type correction | months |
| Silent replacement | nowhere | never |

The last row is the reason you [keep a copy of the PDF](/posts/80b84253/). If the paper you cite today is not the paper that existed when the video was made, you want the version you actually read.

## Scoring a video instead of a claim

Checking one claim tells you whether one sentence is true. Checking a whole video tells you whether the channel is worth following, which is the decision you actually make. The cheap version is to count claims with a resolvable source against claims without one, and to look at the ratio rather than the absolute number.

```python
def score(claims):
    supported = [c for c in claims if c["doi"]]
    retracted = [c for c in supported if c["retracted"]]
    return {
        "claims": len(claims),
        "with_source": len(supported),
        "retracted": len(retracted),
        "support_rate": round(len(supported) / max(len(claims), 1), 2),
        "trustworthy": len(supported) >= 3 and not retracted,
    }
```

Two thresholds do most of the work. A support rate under 0.3 means the video is commentary dressed as evidence. Any retracted source at all, in a video under fifteen minutes, means nobody checked.

The scoring loop also gives you a way to compare channels without watching them. Ten videos, sixty claims, forty resolvable sources is a different publication from ten videos, sixty claims, four resolvable sources, even if both use the same voice and the same stock footage of a stethoscope. Numbers you can put in a spreadsheet beat impressions you cannot.

What you do with the output is the only part that is not mechanical. A channel with a 0.8 support rate and one retracted paper from 2019 is a channel that reads the literature and occasionally gets caught by a journal that changed its mind. A channel with a 0.1 rate and no retractions is a channel that never cited anything, which is worse.

The other thing worth extracting is the timestamp of the claim and the date of the source. A 2026 video citing a 2014 mouse study as current practice is not lying, exactly, but it is describing a different world. The gap is measurable and it is the cheapest filter available: sort by source age, newest first, and read the ones that survive.

Run the DOI resolver over the last five health videos in your saved list this week. Keep the ones where at least three claims resolve, and delete the rest from your queue. The rule is not that a video must be right, it is that it must be checkable, and a script with no citations has already told you the answer.

## FAQ

**What is the first step to check a medical claim in a video?**

Take the claim, not the video, and turn it into a search string. Resolve the top hit to a persistent identifier such as a DOI, then check a second database for retractions, corrections, or supersessions. Three requests, two of which are free and rate-limit friendly.

**How do I know if a study cited in a video has been retracted?**

Look at the Crossref record's relation fields, not just the title. A populated `update-to` array pointing at a retraction, or a `relation` block naming `is-retracted-by`, means the source is dead. PubMed also flags records typed as `Retracted Publication` or `Expression of Concern`.

**What support rate makes a health video worth following?**

A support rate under 0.3 means the video is commentary dressed as evidence. Any retracted source at all in a video under fifteen minutes means nobody checked. A channel with a 0.8 support rate and one retracted paper from 2019 reads the literature and occasionally gets caught.

**Why does source age matter when checking a video's claims?**

A 2026 video citing a 2014 mouse study as current practice describes a different world, even if it isn't lying. The gap between the claim's timestamp and the source's date is measurable and is the cheapest filter available. Sort by source age, newest first, and read the ones that survive.

**What should I do if the top search results are all reviews or editorials?**

If the top five results are all reviews, editorials, or papers in journals you cannot find an impact factor for, the claim is unsupported. That is a result, not a failure of the search. The query tests whether the video's author had anything specific in mind.

## Sources

- [Brazilian Court Orders Google to Pay for AI Fake Doctor Channels](https://www.yahoo.com/news/world/articles/brazilian-court-orders-google-pay-151430551.html)
- [Attorney General's Office investigation into Google over AI-generated fake docto](https://digitalpolicyalert.org/change/21396-attorney-generals-office-investigation-into-google-over-ai-generated-fake-doctor-videos-on-youtube)
- [Justice condemns Google to pay R $ 2 million for fake AI](https://jurinews.com.br/en/destaques-ultimas/justice-condemns-google-to-pay-r-2-million-for-channels-with-fake-doctors-on-youtube)
