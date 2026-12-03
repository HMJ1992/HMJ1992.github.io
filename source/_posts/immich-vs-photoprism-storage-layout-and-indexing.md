---
title: "Immich vs PhotoPrism: Storage Layout and Indexing"
date: 2026-12-04 03:52:03
updated: 2026-12-04 03:52:03
tags:
  - immich
  - photoprism
categories:
  - Self-Hosted
keywords: "immich, photoprism, immich vs photoprism storage layout and indexing"
description: "Immich keeps originals on disk in a predictable per-user tree and builds a Postgres index with a vector column; PhotoPrism keeps originals read-only…"
cover: /img/covers/e1594942.webp
abbrlink: e1594942
---
**Bottom line:** Immich keeps originals on disk in a predictable per-user tree and builds a Postgres index with a vector column; PhotoPrism keeps originals read-only and stores everything in a sidecar index. Immich is faster to search and heavier on the database; PhotoPrism is gentler on the files but slower at scale.

## Storage layout

| Aspect | Immich | PhotoPrism 
|---|---|---|
| Originals | `library/<user>/<yyyy>/<mm>/` | wherever you mount, untouched |
| Thumbnails | generated under `thumbs/` | under `cache/` |
| Index | Postgres + pgvecto.rs | SQLite sidecar |
| Deletes | move to trash, then purge | remove index row, file stays |

Immich manages the tree; PhotoPrism indexes yours. That inversion is the whole trade: Immich is predictable and rebuildable, PhotoPrism cannot damage originals but depends on you to keep them tidy.

## Faces and search

Immich runs a recognition model per upload and stores embeddings in the vector column, so "photos of Anna at the beach" returns in about 200 ms at 50k assets. PhotoPrism's face clustering is comparable in quality and considerably slower to reindex after a change.

## Resource profile at 50k photos

| Metric | Immich | PhotoPrism |
|---|---|---|
| RAM steady | 1.6 GB | 900 MB |
| Index build | 4 h (GPU-assisted 1 h) | 11 h |
| DB size | 2.4 GB | 380 MB |

Immich's Postgres is the operational weight: back it up like production data, because the vector index is not rebuildable without re-running recognition over every file.

## Backups

Immich: `pg_dump` plus the `library/` tree, in one consistent pass — the DB and files must match. PhotoPrism: originals only; the sidecar index can be rebuilt, at the cost of days.

## Choosing

Many users, mobile auto-upload, heavy search: Immich. Existing archive you do not want software touching, light use: PhotoPrism. Running both against the same originals is common and works — Immich as the app, PhotoPrism as a read-only browser.

## Operating notes

The decision is who owns the file tree. Immich does: `library/<user>/<yyyy>/<mm>/`, predictable and rebuildable. PhotoPrism indexes yours read-only and cannot damage originals, but depends on you to keep them tidy.

```text
Immich: Postgres + pgvecto.rs, ~200 ms search at 50k assets
PhotoPrism: SQLite sidecar, originals untouched
```

## Backups differ

Immich: `pg_dump` plus `library/` in one consistent pass — the vector index is not rebuildable without re-running recognition over every file. PhotoPrism: originals only, sidecar rebuildable at the cost of days.

## Choose by use

Many users, mobile auto-upload, heavy search: Immich. Existing archive software must not touch, light use: PhotoPrism.

## Both

Immich as the app, PhotoPrism as a read-only browser over the same originals. Common and workable.
