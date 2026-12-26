---
title: "Audiobookshelf and Calibre-Web NextGen: Where Two Libraries Stop Agreeing"
date: 2026-12-12 10:30:40
updated: 2026-12-12 10:30:40
tags:
  - storage
categories:
  - Self-Hosted
keywords: "audiobookshelf, calibre, storage, audiobookshelf and calibre web nextgen where two libraries stop agreei"
description: "Audiobookshelf and Calibre-Web NextGen each do their half well and never share reading position, so plan the split before you invite the household"
cover: /img/covers/98d38ce6.webp
abbrlink: "98d38ce6"
---
*

Audiobookshelf and Calibre-Web NextGen cover listening and reading well, and they will never agree on where you are in a book. Two libraries, two progress trackers, one metadata problem. Set that expectation before you invite the family, or the first support ticket will be about a bookmark.

Noted.lol's 2027 stack recommendation makes the split explicit: Audiobookshelf for listening, Calibre-Web NextGen for reading, and Shelfmark only when requests become a chore. The reasoning is about the people you are serving, not the software. Kindle households keep using their Kindles, and only the audiobook listeners install anything new.

## Where the two systems genuinely diverge

| Task | Audiobookshelf | Calibre-Web NextGen | Shared? |
|---|---|---|---|
| Track position | Per user, per device, synced | Web reader position only | No |
| Kindle delivery | No | Send to Kindle by email | One way |
| Metadata source | Audio tags plus online match | Calibre library metadata | No |
| Mobile client | Official app, AudioBooth on iOS | Browser or OPDS app | No |
| Request workflow | None | None without Shelfmark | Separate queue |
| Library location | One folder tree | Calibre's own database | No |

The row that causes the trouble is the first one. Reading a chapter and then listening to the next one on the drive means two positions that neither system knows about. Everything else in the table is a configuration detail; that one is a product decision nobody has made for you.

## The metadata problem is an editions problem

Noted.lol flags metadata matching as the pain point raised in the r/selfhosted thread, specifically when several editions share a title. That is not a bug in either project. A Calibre library distinguishes editions by identifier, publisher and year; an audiobook folder distinguishes them by narrator and runtime. Import the same book into both and you have two records that a human can tell apart and neither system can.

The cheap fix is a naming convention you apply at import and never deviate from, with the narrator in the audiobook folder name and the edition in the ebook metadata. The expensive fix is a matching service, and it is not worth it for a household library of a few hundred titles.

```yaml
# Two services, one filesystem, no shared progress. Compose file, trimmed.
services:
  audiobookshelf:
    image: ghcr.io/advplyr/audiobookshelf:latest
    ports: ["13378:80"]
    volumes:
      - ./audiobooks:/audiobooks          # one folder per book, files inside
      - ./abs-config:/config
      - ./abs-metadata:/metadata

  calibre-web:
    image: crocodilestick/calibre-web-automated:latest
    ports: ["8083:8083"]
    environment:
      - PUID=1000
      - PGID=1000
    volumes:
      - ./calibre-library:/config          # Calibre's database lives here
      - ./ingest:/cwa-book-ingest          # drop EPUBs here
```

Two things about that layout are load-bearing. Audiobookshelf wants one directory per book with the audio files inside, because its scanner treats the folder as the book; flatten it and you get one book per track. Calibre wants its database directory untouched by anything except Calibre and the ingest folder, because a stray file inside the library breaks the metadata database in ways that are tedious to repair.

## The Kindle path is one-way by design

Calibre-Web NextGen can send a DRM-free EPUB to a Kindle by email, which requires configuring outgoing mail and having the reader approve that exact sender address in Amazon. What it cannot do is bring the Kindle's reading position back. Amazon does not expose that, so the position stays on the device and the server's web reader stays wherever you left it.

That is fine if everyone reads on one device. It is not fine if the same person reads on a phone and a Kindle, and no amount of self-hosting fixes it, because the missing piece is on Amazon's side.

## The test that tells you whether the setup works

Noted.lol's suggested test is better than any screenshot: download a title, put the phone in airplane mode, play it, then reconnect and check whether the position appears on a second device. That exercises authentication, offline storage, sync and the conflict resolution path in one go, and it fails loudly on the parts that only break when the network is bad.

Do the same for the reading side by sending one EPUB to a Kindle before importing anything else. If the email route fails, you find out with one book rather than after moving a library.

## Storage layout decides how much disk you need

Audiobooks are large and books are small, and mixing them on one volume is the mistake that fills a NAS. An unabridged audiobook at 64 kbps runs about 28 MB per hour, so a 12-hour title is roughly 340 MB and a library of 500 titles is 170 GB. The same 500 books as EPUBs are a few gigabytes at most.

| Content | Typical size | 500 titles |
|---|---|---|
| Audiobook, 64 kbps, 12 h | ~340 MB | ~170 GB |
| Audiobook, 128 kbps, 12 h | ~690 MB | ~345 GB |
| EPUB, text only | ~2 MB | ~1 GB |
| EPUB with images, technical | ~15 MB | ~7.5 GB |

The derived totals assume average title lengths; they are for sizing a volume, not for quoting a vendor. The point they make is that the audiobook side is the one that needs a real disk and [a backup policy](/posts/e23df6d3/), and the ebook side fits anywhere.

Put the ingest folder on the same filesystem as the Calibre library. A [bind mount across filesystems](/posts/044ff407/) makes the import a copy rather than a rename, and a copy that fails halfway leaves a partial file that the library scanner will happily index.

## The person who will not install anything

Every household library has one. They read on a Kindle they have had for six years, they listen in the car through a phone that is not theirs to reconfigure, and any instruction longer than a link is a failure. The stack that survives contact with them is the one that puts nothing new on their device.

That is the case for the Kindle email route and for the browser on the reading side: both are things that already exist on the device, and neither requires a login to a service the person has never heard of. Audiobookshelf's official app is a real install, so the listeners are the group you onboard deliberately, one at a time, with the offline test done before you hand over credentials.

Request services are the opposite of this principle and that is why the advice is to wait. Shelfmark's queue is useful when someone asks for a book twice a week; before that it is a second interface with its own password, and the person who has to learn it is the one least interested in the project.

## What to skip

Do not start a new installation on Readarr; it is retired. Do not add a request service on day one: Shelfmark's approval queue is worth having when somebody other than you is asking for books, and it is one more service to patch before then. And do not ask a Kindle household to switch readers because the self-hosted web reader is nicer, because the switching cost lands on the person who least wants to hear about it.

Invite the listeners first. They are the ones who get a new app, and they are the ones whose complaints will tell you whether the sync is actually working.

## FAQ

**Do Audiobookshelf and Calibre-Web NextGen sync reading position with each other?**

No. Audiobookshelf tracks position per user and per device with sync, while Calibre-Web NextGen tracks only the web reader position. Reading a chapter and then listening to the next one on a drive leaves two positions that neither system knows about. This is a product decision nobody has made for you, not a configuration detail.

**How much disk space do 500 audiobooks need compared with 500 EPUBs?**

At 64 kbps, a 12-hour audiobook is roughly 340 MB, so 500 titles come to about 170 GB. At 128 kbps the same library is about 345 GB. The same 500 books as EPUBs are a few gigabytes at most, so the audiobook side is the one that needs a real disk and a backup policy.

**Why can't a Kindle's reading position come back to Calibre-Web NextGen?**

Calibre-Web NextGen can send a DRM-free EPUB to a Kindle by email, but it cannot retrieve the Kindle's reading position. Amazon does not expose that, so the position stays on the device while the server's web reader stays wherever you left it. No amount of self-hosting fixes this because the missing piece is on Amazon's side.

**How should audiobook folders be named and laid out for Audiobookshelf?**

Use one directory per book with the audio files inside, because Audiobookshelf's scanner treats the folder as the book. Flatten the layout and you get one book per track. Keep the narrator in the audiobook folder name and the edition in the ebook metadata as a naming convention you apply at import and never deviate from.

**What test shows whether the Audiobookshelf setup actually works?**

Download a title, put the phone in airplane mode, play it, then reconnect and check whether the position appears on a second device. This exercises authentication, offline storage, sync and the conflict resolution path in one go, and it fails loudly on the parts that only break when the network is bad. Do the same for reading by sending one EPUB to a Kindle before importing anything else.

## Sources

- [Sync Audiobookshelf listening progress, completion status, and reading history i](https://github.com/dgahagan/shelf/issues/193)
- [Listen History | Audiobookshelf](https://audiobookshelf.org/docs/documentation/mobile-apps/listen-history/)
- [Audiobookshelf API Reference](https://api.audiobookshelf.org/)
