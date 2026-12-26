---
title: "50,000 Photos Indexed in 7.7 Seconds, 28 Minutes Until the Queues Drained"
date: 2026-12-10 10:25:59
updated: 2026-12-10 10:25:59
tags:
  - cost
categories:
  - Self-Hosted
keywords: "immich, selfhosting, performance, 50 000 photos indexed in 7 7 seconds 28 minutes until the queues drain"
description: "The import counter and the job queue are different clocks, and the 220 to 1 ratio between them is the whole migration experience"
cover: /img/covers/d9156aab.webp
abbrlink: d9156aab
---
*

The photo counter and the job queue are two different clocks, and on Immich 3.4.2 the gap between them is the entire user experience — 50,000 files indexed in 7.7 seconds while the background queues ran another 28 minutes.

FOSSFEED published the test on December 9. The setup was a Proxmox container with eight cores, [8 GiB of RAM](/posts/d82423d5/) and 512 MiB of swap, running Immich 3.4.2 with face recognition and smart search switched off. The library was synthetic: a small set of NASA images, cropped, resized, re-exposed, and given fictional capture dates so every file hashed differently. From the first file generated at 09:27 Eastern to the last queue draining at 17:19, the clock ran seven hours and fifty-two minutes, of which one hour thirty-one minutes was pauses between checkpoints.

The headline number people quote from that test is the index time. The number that decides whether you can use the library is the queue drain time, and the ratio between them is roughly 220 to 1.

## The two clocks, measured batch by batch

| Library size | Time to index | Time until queues idle |
|---|---|---|
| 50,000 | 7.7 s | 28 min 28 s |
| 100,000 | 9.2 s | 28 min 08 s |
| 200,000 | 23.1 s | 57 min 59 s |
| 300,000 | 20.6 s | 59 min 13 s |
| 400,000 | 26.3 s | 58 min 59 s |
| 500,000 | 27.5 s | 59 min 59 s |

The queue clock includes the indexing time, so the two columns must not be added. What the table actually shows is that indexing is nearly flat — 7.7 seconds at fifty thousand, 27.5 seconds at five hundred thousand, a 3.6× increase for a 10× larger library — while the queue drain scales almost linearly with library size. Metadata and thumbnail generation are the real work, and they are proportional to the number of files.

That asymmetry is the thing to plan around. If you migrate a library and watch the count climb, you are watching the fast clock. The slow clock is four workers each on [metadata and thumbnails](/posts/e1594942/), at 192-pixel WebP thumbnails and 640-pixel previews, and it will still be running after the count looks done.

## What it costs in disk and memory

| Resource | At 50,000 (9 cores, 9.7 GiB) | At 500,000 (8 cores, 8 GiB) |
|---|---|---|
| Original JPEG data | 981 MiB | 9.59 GiB |
| Thumbnails and previews | 1.60 GiB | not reported separately |
| Total on disk including database | 3.21 GiB | free space fell 28.63 GiB |
| CPU | not reported | 73.5% average, 87.0% peak |
| Memory | not reported | 7.84 GiB average, 7.94 GiB peak |
| Swap | not reported | 504 MiB average, capped at 512 MiB |

The disk ratio is the useful derived figure. At fifty thousand photos, 3.21 GiB of total footprint against 981 MiB of originals means Immich generated roughly 2.3 bytes of derived data per byte of original. That is a derived ratio from the reported totals, not a measured per-file figure, and it will not hold for phone photos, which are far larger and produce proportionally smaller thumbnails.

The 500,000 run is a different story on disk: 9.59 GiB of originals against a 28.63 GiB drop in free space is roughly 3 bytes consumed per byte of original, and that includes database growth rather than only generated media. Both runs used compact synthetic JPEGs, so treat the ratio as a planning multiplier and then add headroom for a real camera roll.

Memory is the constraint that will surprise a homelab. The container averaged 7.84 GiB against an 8 GiB limit and hit 7.94 GiB at peak, with swap full at 504 of 512 MiB. No out-of-memory kills were logged and the final batch still finished in the same hour as the ones before it, which means the container was under pressure but not thrashing — the highest sampled one-minute memory stall was 1.10%. A machine with 4 GiB would not have finished this run.

## Where 500,000 photos actually hurts

The author drained the queues, disabled the browser cache, and opened two views in desktop Chrome over the local network.

| View | Time to first thumbnails | Verdict |
|---|---|---|
| Explore → View All, run 1 | 19.2 s | Painful — one 13 s long task froze the tab |
| Explore → View All, run 2 | 18.9 s | Painful — same pattern |
| Photos (main timeline) | ~1.2 s | Fine |
| Timeline scroll, Favorites, Archive | responsive | Fine |

The server-side request latency tells a different story than the browser. The median response for the same warm timeline request went from 26 ms at fifty thousand to 60 ms at three hundred thousand to 97 ms at five hundred thousand. That is a 3.7× regression across a 10× library, which is not catastrophic, and it is why the main timeline still feels usable.

The gap between 97 ms of server time and 19 seconds of wall time is the whole diagnosis. Nineteen seconds is not the server being slow; it is the browser waiting for a very large response and then doing layout work it cannot interrupt. Chrome logged a single long task of roughly 13 seconds in each run, which is a main-thread block, not a network stall. You can confirm that on your own instance without a profiler by watching whether the tab responds to a click during the load — if the UI freezes but the network tab shows the request completed, the bottleneck is client-side rendering.

The Explore view is slow for a client-side reason: it asks for a very large set at once, and the browser does the work.

So the failure is not "Immich breaks at 500,000". It is "one specific view becomes unusable after a bulk import". That distinction matters because it tells you where to look when your own instance feels slow.

## Measuring your own instance before you migrate

Do not extrapolate from someone else's container. Measure the queue, because the count in the UI is the fast clock and it will lie to you.

```bash
# Queue depth from the container. Run after the scan, not during.
docker compose exec -T database psql -U postgres -d immich -tAc "
  SELECT status, count(*) FROM asset_job_status GROUP BY status;"

# Resource pressure during a scan, sampled every 5 seconds.
docker stats --no-stream --format '{{.Name}} {{.CPUPerc}} {{.MemUsage}}' \
  | grep -i immich
```

The first command tells you whether the queues are actually empty. The second tells you whether the container is at its memory ceiling, which is the failure mode that produces a slow crawl rather than a clean error. Run the second one while importing, not after, because the peak is what kills the container.

The practical planning rule that comes out of this test: budget four to six times the original library size in free space, budget at least 8 GiB of RAM for a library in the hundreds of thousands, and expect the first scan of a large archive to occupy an afternoon rather than a coffee break. Then open Explore before you invite anyone to use the library, because that is the view that will disappoint them.

## FAQ

**How long does Immich actually take to process 50,000 photos?**

Indexing 50,000 files took 7.7 seconds, but the background queues ran another 28 minutes and 28 seconds before going idle. The queue drain time includes the indexing time, so the two figures are not added together. The queue clock is the one that determines when the library is actually usable.

**Why is there such a large gap between index time and queue drain time?**

Indexing stays nearly flat as the library grows, while queue drain scales almost linearly with library size. Metadata and thumbnail generation are the real work, and they are proportional to the number of files. Four workers handle metadata and thumbnails at 192-pixel WebP thumbnails and 640-pixel previews.

**How much RAM does Immich need for a large photo library?**

In the 500,000-photo run, the container averaged 7.84 GiB against an 8 GiB limit and peaked at 7.94 GiB, with swap full at 504 of 512 MiB. No out-of-memory kills were logged and the final batch finished in the same hour as earlier ones. The article states a machine with 4 GiB would not have finished this run.

**Why is the Explore view so slow after a bulk import?**

Explore → View All took 19.2 and 18.9 seconds to show first thumbnails, with a single long task of roughly 13 seconds freezing the tab each run. The server median response was only 97 ms at 500,000 photos, so the delay is client-side rendering, not server latency. The view asks for a very large set at once and the browser does the layout work.

**How much free disk space should I budget for a large Immich library?**

At 50,000 photos, 3.21 GiB of total footprint against 981 MiB of originals works out to roughly 2.3 bytes of derived data per byte of original. At 500,000, 9.59 GiB of originals coincided with a 28.63 GiB drop in free space, roughly 3 bytes per byte including database growth. The article's planning rule is to budget four to six times the original library size in free space.

## Sources

- [Immich current version, release history and CVE alerts | versionPing](https://versionping.app/products/immich)
- [v3.4.0-rc.2 · immich-app/immich · Discussion #32986 · GitHub](https://github.com/immich-app/immich/discussions/32986)
- [Immich Blog](https://immich.app/blog)
