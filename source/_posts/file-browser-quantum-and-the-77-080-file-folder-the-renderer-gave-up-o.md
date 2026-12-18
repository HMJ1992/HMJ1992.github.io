---
title: "File Browser Quantum and the 77,080 File Folder the Renderer Gave Up On"
date: 2026-12-18 09:30:41
updated: 2026-12-18 09:30:41
tags:
  - self-hosting
categories:
  - Self-Hosted
keywords: "self-hosted, filebrowser, performance, webdav, file browser quantum and the 77 080 file folder the renderer gave up o"
description: "A 77,080 file folder answered HTTP 200 in 1.1 seconds and still killed the tab. Separating server time from render time, with the number that decides which one to fix."
cover: /img/covers/3d176a37.webp
abbrlink: "3d176a37"
---
A folder with 77,080 files answered HTTP 200 in 1,147 milliseconds and still took the tab down with it. The test that produced that number was published by FOSSFEED on 17 December, run against FileBrowser Quantum v2.1.0-stable on a [Virtio-backed SSD](/posts/1465a1ad/) with Chromium capped at 1 GiB, and the split it exposes is worth more than the headline: the server finished the listing, the renderer never painted a row.

Most slow file manager reports get diagnosed as a disk problem or an index problem. Both are plausible until you time them separately. Once you do, the shape of the failure changes. Four hundred and eight milliseconds at 27,000 entries and 1,147 milliseconds at 77,080 is not a server that gave up, and 0.14 s for a three-file book folder is not a disk that cannot keep up.

## The six numbers worth keeping

| entries in the opened folder | server response | first row on screen |
| --- | --- | --- |
| 1,000 | not timed | 0.87 s, median of four runs |
| 7,000 | arrived before the first row | 3.71 s, median of four runs |
| 27,000 | HTTP 200 in 408 ms | none, Chromium reported Target crashed |
| 77,080 | HTTP 200 in 1,147 ms | none, crashed before a render time existed |
| 26,000, nested root of a library split into author folders | HTTP 200 in 482 ms | none, crashed |
| 3, one book folder opened directly | not timed | 0.14 s, median of four runs |

The render timings include loading and rendering the page, not just the listing request, so they are a ceiling on the cost of the listing itself. The fixtures were 1 KiB text files, which means nothing here measures thumbnail or cover generation for real ebooks, and nothing here compares the Virtio SSD against the spinning disks in the author's own [media server](/posts/044ff407/). The write-up also says the logs do not establish why the renderer died, only that the server had already answered.

## The endpoint returns the entire folder

The listing is one request. `GET /api/resources` takes `path` and `source`, and the handler fills the response with `Expand: true` before serialising it, so the body carries the folder's `folders` and `files` arrays in full. There is no `limit`, `page` or `offset` parameter on that route; the only offsets in the handler belong to resumable chunked uploads. Whatever sits in the directory arrives in one JSON document.

That is a design choice rather than an oversight, because the front end needs names and sizes for sorting, filtering and search within the folder, but it moves the whole cost of the folder into one request and one parse. Measure it instead of guessing:

```bash
TOKEN="paste-a-long-lived-api-token"
curl -s -o /tmp/listing.json \
  -w 'http=%{http_code} seconds=%{time_total} bytes=%{size_download}\n' \
  -H "Authorization: Bearer $TOKEN" \
  'https://files.example.com/api/resources?path=%2Fbooks&source=default'

jq '{files: (.files | length), folders: (.folders | length)}' /tmp/listing.json
```

Two lines of output settle the first argument. A small byte count with a multi-second total means the index or the disk is the problem. A large byte count with a sub-second total means the server is fine and the page is drowning in JSON. Adding `&skipExtendedAttrs=true` drops index-level fields such as `hasPreview` from each entry and shrinks the payload without changing the file list; `&content=true` and `&metadata=true` go the other way and pull file bodies or media probing into the response, so leave both off when you are timing a listing.

## Forty entries is where the front end changes strategy

A reasonable first guess is that 77,080 rows of DOM killed the tab. The front end has not worked that way for a while. `useListingVirtualization.ts` sets `DEFAULT_MIN_ITEMS = 40`: below forty entries the listing renders everything, above it the component renders only the rows on and near the screen and replaces the rest with empty space of the same height. The window is padded by `OVERSCAN_VIEWPORTS = 0.18` screens above and below, with nine percent of a viewport of slack before the window shifts, and an unmeasured list starts from `ESTIMATED_ROW_PITCH = 56` pixels per row.

So the DOM for a 77,080-file folder is a few dozen elements, not 77,080. Whatever failed in that test failed before the first row was painted, and before any DOM count could matter. The remaining candidates sit in front of the virtual list: parsing a multi-megabyte JSON body, turning every entry into a store object and index, running layout measurement up to `MAX_SETTLE_PASSES = 4` times as the column count settles, and any per-item work such as assembling preview URLs. That is inference from the code plus the fact that the crash preceded the first paint, not a measurement, and the test logs are not precise enough to choose between those candidates.

What the code does establish is where a fix will not help. More RAM on the server, the library moved to NVMe, or a rebuilt index cannot shorten a stall that begins after the response has arrived.

## Telling the two apart on your hardware

The project ships the harness its own developers use. The performance spec walks a mock listing at several scales and records load, scroll, resize and selection timings against committed baselines:

```bash
cd frontend
PERF_SCALES=100,1000,10000 PERF_REPEATS=3 \
  npx playwright test tests/playwright/performance/listing-performance.spec.ts --project=chromium
```

The mock route is `/files/mockData?numDirs=N&numFiles=N`, and the harness expects `scale * 2` items per run, so the 10,000 scale is a 20,000-entry folder. Local runs take three samples and keep the median; CI runs a single pass. If your library looks like the one in the test, the useful comparison is not the suite's absolute numbers but the same folder before and after a change, on the same machine, with the same browser memory cap.

One navigation with the network panel open answers the rest: the size of the `/api/resources` response, the time to first contentful paint, and whether the main thread is busy while the spinner is up. The spinner in the published screenshots is the tell, since a server that answered in 1.1 s is not what keeps it on screen.

## Splitting the library works, but only at the level you land on

The same test rebuilt the 77,080 files as 26,000 author folders and opened each level in turn. The nested root still crashed the browser, because it still held 26,000 entries in a single view. Navigating straight to a book folder with three files in it produced a first row in 0.14 s.

The rule that comes out of that concerns the landing view, not the total file count. A million files are fine if every folder a person opens holds a few hundred entries. A hundred thousand files break the first page if the first page is flat.

Find out which folders are flat before moving anything:

```bash
find /srv/books -mindepth 1 -maxdepth 1 -type d -print0 |
  xargs -0 -n1 sh -c 'printf "%7d %s\n" "$(find "$1" -mindepth 1 -maxdepth 1 | wc -l)" "$1"' _ |
  sort -rn | head -20
```

If the top of that list carries five digits, bucket the files into prefix folders and leave the originals in place until you have checked the result. A dry run that prints the destination instead of moving the file:

```bash
cd /srv/books
find . -maxdepth 1 -type f -name '*.epub' -print0 |
  while IFS= read -r -d '' f; do
    key=$(printf '%s' "${f#./}" | cut -c1-2 | tr 'A-Z' 'a-z')
    printf 'mkdir -p by-prefix/%s && mv -n %q by-prefix/%s/\n' "$key" "$f" "$key"
  done | head -20
```

Drop the `head` to get the full plan, confirm that the buckets look sane, then run the generated lines. Two-character buckets over 77,080 files give roughly 1,300 files per bucket before you split further by author, which keeps every landing view under the point where the listing starts to hurt.

## When the browser is the wrong tool

The search route takes a `sources` parameter and scopes paths with a `sourceName:` prefix, and the WebDAV endpoint lives under `/dav/`. For bulk work across tens of thousands of files, searching to the file you want, or mounting the share and using the operating system's own tools, is faster and more predictable than scrolling a listing. A paged viewer that shows one page of entries at a time, which is what the test's author built, is the other way out: it leaves the server API untouched and changes only what reaches the renderer.

Neither option is a workaround for a broken install. Both are acknowledgements that a web listing is a rendering job, and that its cost scales with what you ask the browser to draw rather than with how much storage you own.

## Do this tonight

Time one request against your worst folder. Write down three numbers, the byte count, the `time_total` and the entry count in the JSON, then open the same folder in the interface and note whether the tab survives. If the bytes are large and the server time is small, stop tuning the box and change what the folder contains, starting with the flattest one in the `find` output.

## Sources

- [What Happens When File Browser Quantum Opens 77,080 Files](https://fossfeed.com/noted/what-happens-when-file-browser-quantum-opens-77-080-files)
- [gtsteffaniak/filebrowser on GitHub](https://github.com/gtsteffaniak/filebrowser)
- [FileBrowser Quantum API reference](https://filebrowserquantum.com/en/docs/reference/api/)
- [useListingVirtualization.ts](https://github.com/gtsteffaniak/filebrowser/blob/main/frontend/src/composables/useListingVirtualization.ts)
- [listing-performance.spec.ts](https://github.com/gtsteffaniak/filebrowser/blob/main/frontend/tests/playwright/performance/listing-performance.spec.ts)

## FAQ

**Why does a folder with 77,080 files crash the browser when the server responds in 1,147 milliseconds?**

The server returns the entire folder listing in a single JSON response, so the renderer must parse a multi-megabyte body and build store objects for every entry before painting anything. In the published test the crash occurred before the first row was painted, meaning the failure happened ahead of the virtual list. Server-side fixes like more RAM or faster storage cannot shorten a stall that begins after the response has arrived.

**Does FileBrowser Quantum paginate large folder listings?**

No. The `GET /api/resources` endpoint takes only `path` and `source`, and the handler serialises the folder's `folders` and `files` arrays in full with no `limit`, `page` or `offset` parameter. The only offsets in the handler belong to resumable chunked uploads. Whatever sits in the directory arrives in one JSON document.

**At what folder size does the front end switch to virtualized rendering?**

`useListingVirtualization.ts` sets `DEFAULT_MIN_ITEMS = 40`. Below forty entries the listing renders everything; above it, only rows on and near the screen are rendered, padded by `OVERSCAN_VIEWPORTS = 0.18` screens and starting from an estimated 56 pixels per row. A 77,080-file folder therefore produces a few dozen DOM elements, not 77,080.

**Does splitting a large library into subfolders fix the crash?**

Only at the level you land on. In the test, a nested root of 26,000 author folders still crashed because that single view held 26,000 entries, while opening a book folder with three files produced a first row in 0.14 s. A million files are fine if every folder a person opens holds a few hundred entries; a hundred thousand break the first page if that page is flat.

**How can I tell whether my server or my browser is the bottleneck?**

Time one request with `curl` against `/api/resources` and record the HTTP code, `time_total` and byte count, then open the same folder in the interface. A small byte count with a multi-second total points to the index or disk; a large byte count with a sub-second total means the server is fine and the page is drowning in JSON. Adding `&skipExtendedAttrs=true` shrinks the payload without changing the file list.
