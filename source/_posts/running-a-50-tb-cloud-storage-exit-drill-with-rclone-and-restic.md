---
title: "Running a 50 TB Cloud Storage Exit Drill With rclone and restic"
date: 2026-12-20 09:30:03
updated: 2026-12-20 09:30:03
tags:
  - cost
categories:
  - Self-Hosted
keywords: "backup, restic, rclone, running a 50 tb cloud storage exit drill with rclone and restic"
description: "A PBS affiliate got 50 TB back through a court order rather than a restore, which is why the exit drill belongs on a calendar before any provider stops answering."
cover: /img/covers/63d3c41a.webp
abbrlink: "63d3c41a"
---
Fifty terabytes of St. Louis television history came back to Nine PBS on December 18, and it travelled by court order rather than by download link. Ars Technica reported that the station's storage provider, Open Source Storage, had stopped operating and stopped answering, and that the disks sat in an Iron Mountain data center which said it could not hand them over because the hardware stored in its facilities belongs to its customers. A judge ordered the devices released, a third party did the retrieval so that other clients' data would not be corrupted, and the archive, more than 11,000 files, some of it 70 years old and including coverage of the Great Flood of 1993, is now back with the station.

Notice what is missing from that story. [Nobody restored from a backup](/posts/123e7830/). The bytes sat on disks the whole time; what the station did not have was a way to read them. Authorization, custody and readability failed as three separate things, and only the last of them is something an operator can test before an invoice or a lawsuit arrives.

An exit drill answers one question: if the provider stops answering tomorrow, how many days and how many dollars separate you from a [working copy](/posts/e23df6d3/)? The commands below are documented rclone and restic flags. The prices come from a vendor page read on December 20, 2026, and every number marked derived is arithmetic on published figures rather than a benchmark someone ran in a lab.

## Three things that fail together when a provider vanishes

Read the Nine PBS case as a failure chain. Each link breaks on its own schedule, and each is testable in advance.

The provider is a company. When it becomes delinquent with a state registry and stops operating, the console that issued your keys stops existing, and nobody is left to sign a renewal or answer a support ticket. The hardware belongs to somebody, usually under a lease: a healthy data center can own the racks, owe nothing to the dying provider's customers, and still refuse to release disks, because handing them over is a legal act rather than a technical one. And the archive is a pile of files that only means something with a working catalog and [readable media](/posts/b0f70441/) attached; in St. Louis that took a third party who could image the drives without touching other tenants' data.

| Layer | What it looked like at Nine PBS | What you can test before it fails |
|---|---|---|
| Authorization | provider defunct, no one able to renew a contract or reissue keys | whether the credentials in your password manager still open a read path without the provider's dashboard |
| Custody | data center said the disks belonged to its customers, release needed a court order | whether the contract names a custodian and a return procedure that survives insolvency |
| Readability | more than 11,000 files, some 70 years old, recovered by a third party | whether a restore run by someone who is not the provider produces files that open |

## Count before you test anything

A pass or fail means nothing without a baseline. If you cannot state the object count, the byte count and the number of providers involved, you cannot recognise a complete exit.

```
rclone size b2:archive --json
restic -r b2:restic snapshots
restic -r b2:restic stats --mode raw-data
```

The first command returns count and bytes as JSON. The second lists every snapshot the repository believes it holds. The third reports the size of the blobs actually stored rather than the size of the files they reconstruct, which is the quantity a bill is calculated on.

Append the dated output to a file kept off the provider, because a manifest that lives only in the account you might lose is not a manifest. Count matters as much as total: 50 TB in 11,000 large files lists in seconds, while the same 50 TB in millions of small objects has to be enumerated before the first byte moves, and rclone's --max-backlog defaults to 10,000 objects, so a huge listing spills to disk rather than staying in memory. A repository with a small object count is cheap to audit; one with millions is a project.

## A hash comparison is a promise, a read-back is a test

`rclone check` compares sizes and MD5 or SHA1 hashes as the two backends report them, then logs what disagrees. It downloads nothing unless --download is passed, at which point it reads both sides and hashes on the fly. The default is 8 parallel checkers, and the --combined report is scriptable: identical files are marked with =, files only in the source with +, files only in the destination with -, differing files with *, read errors with !. With --one-way, extra files at the destination are ignored, which is what you want when comparing a restored tree against the original.

Both sides of that check are trusting a hash the provider stored, and a provider that has lost a pack file can still return a hash record that looks fine. If you want a test that does not depend on the provider's bookkeeping, build the manifest yourself before the data leaves, with a hash the provider has no say in.

```
cd /srv/archive
find . -type f -print0 | sort -z | xargs -0 sha256sum > /root/archive-manifest.sha256
```

Verifying a restored tree later is one command, and --quiet keeps the output to failures only, so a silent run means every file matched:

```
cd /mnt/verify/archive
sha256sum -c /root/archive-manifest.sha256 --quiet
```

Keep that file in a second place. It is a few kilobytes of text and it is the only thing that can prove the restore is byte-identical.

| Command | What it reads | What it catches | Cost on a 50 TB set |
|---|---|---|---|
| rclone check src: dst: | listing plus backend-reported hashes | missing files, size drift, hash disagreement | listing only, minutes |
| rclone check --download --one-way | downloads both sides, hashes streamed | a backend reporting hashes it can no longer serve | one full read of both sides |
| restic check | repository structure: packs, trees, snapshots | broken index, missing pack files | metadata only |
| restic check --read-data-subset=1/12 | one twelfth of the pack files | rot in the sampled packs | one twelfth of a full read |

## Sample a twelfth of the repository each month

`restic check` alone verifies structure: indexes load, trees resolve, every pack a snapshot needs exists. The documentation is explicit that it does not verify the pack files on disk are unmodified, because that requires reading all of them. --read-data does exactly that, which is a full download and the reason the docs warn about bandwidth costs.

The middle ground is --read-data-subset. Passing n/t divides the pack files into t roughly equal groups and reads only group n. Passing a percentage picks a random subset by size, and nS selects by absolute size. Rotating through twelve groups covers the repository roughly once a year:

```
restic -r b2:restic check --read-data-subset=3/12
```

On a 50 TB repository each run reads about 4.17 TB. At 1 Gbps that is 9.3 hours at line rate, and at a 200 Mbps uplink it is 46 hours (derived). That is a weekend job, not a maintenance window, which is a good argument for running it against the copy on faster media instead of the copy in the cloud.

A monthly wrapper avoids remembering the month number, and note that restic creates a temporary cache directory for the check unless --with-cache is passed:

```
m=$(date +%-m)
restic -r b2:restic check --read-data-subset="${m}/12" --with-cache >> /var/log/restic-check.log 2>&1
```

The percentage form is easier to squeeze into a busy month but does not guarantee coverage: it samples randomly, so some packs can go unread for longer than a year. The n/t form guarantees that if the job runs twelve times you have read everything once.

## Price the exit and time it

Backblaze's B2 pricing page, read on December 20, 2026, lists $6.95 per TB per month, free egress up to three times average monthly stored data, $0.01 per GB after that, the first 10 GB free and no minimum storage duration. Run the arithmetic rather than trusting a memory of last year's pricing. Fifty terabytes stored is $347.50 a month. On a steady 50 TB the free egress allowance is 150 TB a month, so pulling the entire archive back costs nothing in fees; if a move really did exceed the allowance, 50 TB at $0.01 per GB is $500. Both figures are derived from the published rates and ignore taxes and volume discounts.

Time is the part that does not scale down with a credit card. Fifty terabytes, counted in decimal as providers count it, is 400 terabits: 400,000 seconds at 1 Gbps, which is 111 hours or 4.6 days at perfect line rate. A 10 Gbps port makes it 11 hours. A 200 Mbps uplink makes it 23 days, and every request retry, every small-object listing round trip and every provider-side throttle adds to that. rclone's --transfers default of 4 parallel streams is the first thing to raise on a long, fat link, and --checkers defaults to 8 for the hash pass.

So the honest summary of an exit cost is two numbers, not one: a fee you can look up, and a clock you have to measure.

## Write the exit into the contract while someone still answers email

The St. Louis case turned on paper, not on engineering. The contract had expired, the provider could not be reached to renew it, and the data center's position was that the hardware belonged to its customers, so releasing the disks needed a court order. A station that had negotiated five lines at signing would have had an argument that did not cost months.

The lines worth having are operational rather than legal boilerplate: who is the named custodian of the media, what notice period applies before deletion, how a bulk export is delivered and in what format, who may authorise a release if the provider becomes insolvent, and whether you may bring a third party to perform the retrieval. Add a checksum manifest handed over with the data and a deletion certificate when the copy is finally removed. The right to bring your own recovery engineer is the specific right Nine PBS had to ask a judge for.

## Put the drill on a calendar and log the result

Three cadences cover it. Every month, one subset check, logged with the date and the group number. Every quarter, the count and the price estimate, so that a bill changing by 40% is noticed before the renewal. Once a year, a real restore of a sample directory to a machine that is not the provider, then open three of the files and confirm they decode: a file that hashes correctly and still will not play is its own kind of failure.

Log the elapsed time next to the manifest. After two or three drills you have a measured restore rate for your own link, which turns the 4.6-day figure above from arithmetic into your number.

The drill fits in one afternoon. Pick last month's snapshot, restore a directory you can actually open, run the sha256sum line against the manifest, and write the date and the duration into a text file beside it. Until that file exists, a copy in the cloud is a hypothesis about the future; after it exists, it is an exit.

## Sources

- [rclone check](https://rclone.org/commands/rclone_check/)
- [rclone global flags](https://rclone.org/flags/)
- [restic: Working with repositories, checking integrity](https://restic.readthedocs.io/en/stable/045_working_with_repos.html)
- [restic manual: stats and counting modes](https://restic.readthedocs.io/en/stable/manual_rest.html)
- [Backblaze B2 Cloud Storage pricing](https://www.backblaze.com/cloud-storage/pricing)

## FAQ

**Can you restore your data if your cloud storage provider shuts down and stops answering?**

Yes, but only if you have a direct read path that does not depend on the provider's console. In the Nine PBS case, the disks were still intact, but the station had no way to reach them until a court order released the hardware and a third party did the retrieval. Authorization, custody and readability fail as separate things, and only readability is something you can test in advance.

**What does `rclone check` actually verify compared with a SHA-256 manifest?**

`rclone check` compares sizes and MD5 or SHA1 hashes as the two backends report them, and it downloads nothing unless `--download` is passed. Both sides of that check trust a hash the provider stored, so a backend that lost a pack file can still return a hash record that looks fine. A SHA-256 manifest you build yourself before the data leaves gives you a test the provider has no say in.

**How much of a 50 TB restic repository does `--read-data-subset=3/12` read each month?**

Passing `n/t` divides the pack files into t roughly equal groups and reads only group n. On a 50 TB repository each run reads about 4.17 TB, which at 1 Gbps is 9.3 hours at line rate and at a 200 Mbps uplink is 46 hours. The `n/t` form guarantees that if the job runs twelve times you have read everything once.

**What does it cost to pull 50 TB out of Backblaze B2?**

At the published rate and a steady 50 TB stored, the free egress allowance is 150 TB a month, so pulling the entire archive back costs nothing in fees. If a move exceeded the allowance, 50 TB at $0.01 per GB is $500. Storing 50 TB is $347.50 a month, and both figures are derived from published rates, ignoring taxes and volume discounts.

**How long does it take to download 50 TB?**

Fifty terabytes, counted in decimal as providers count it, is 400 terabits: about 111 hours, or 4.6 days, at 1 Gbps and perfect line rate. A 10 Gbps port makes it 11 hours, while a 200 Mbps uplink makes it 23 days. Retries, small-object listing round trips and provider-side throttles add to that, so raise rclone's `--transfers` default of 4 on a long, fat link.
