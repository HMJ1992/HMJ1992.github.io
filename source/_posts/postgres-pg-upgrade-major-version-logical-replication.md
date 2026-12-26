---
title: Upgrading PostgreSQL Major Versions With pg_upgrade and Logical Replication
date: 2026-12-27 05:40:56
updated: 2026-12-27 05:40:56
tags:
  - software
  - self-hosting
  - docker
categories:
  - Software
  - Self-Hosted
keywords: software, self-hosted, docker, postgres pg upgrade major version logical replication
description: pg_upgrade in link mode is the fastest path between major versions when a maintenance window exists
cover: /img/covers/ec8780e3.webp
abbrlink: "ec8780e3"
---

`pg_upgrade` in link mode is the fastest path between major versions when a maintenance window exists; logical replication is the path when it does not, because the old and new clusters run side by side and the cutover is a measured decision rather than a leap.

The two techniques solve different problems. `pg_upgrade` rewrites system catalogs in a new cluster and reuses the old user data files, which is why it finishes in minutes instead of the hours a dump and restore of the same data takes. Logical replication copies rows over a publication/subscription channel and is explicitly documented as a supported way to replicate between different major versions, which makes it the only option when the application cannot tolerate a stop-the-world window. What follows is what the documentation specifies for each, the flags that matter, and the failure modes to check before touching production.

## What pg_upgrade actually does

`pg_upgrade` creates new system tables in the new cluster and reuses the old user data files rather than dumping and reloading them. The documentation is explicit that this works because major releases change system table layout but rarely change the internal data storage format, and that if a future release ever changes the storage format in a way that makes old data unreadable, `pg_upgrade` will not be usable for that upgrade. It supports upgrades from 9.2.X and later to the current major release, including snapshot and beta releases, and it is not required for minor version upgrades at all.

Two constraints follow from that design. First, the old and new clusters must be binary-compatible: `pg_upgrade` checks compile-time settings including 32/64-bit binaries, but it cannot check external modules, so any extension must be rebuilt against the new major before the upgrade runs. Second, the destination executes arbitrary code of the source superusers' choice during the upgrade, so source superusers must be trusted.

The file-transfer mode is the single biggest lever on runtime:

| Mode | Flag | Behaviour | Old cluster after upgrade |
|---|---|---|---|
| Copy | `--copy` (default) | Copies every file to the new cluster | Intact, usable |
| Link | `-k` / `--link` | Hard links files into the new cluster | Unusable, files shared |
| Clone | `--clone` | Reflink copy where the filesystem supports it | Intact, near-instant copy |
| Copy file range | `--copy-file-range` | Uses the `copy_file_range` syscall | Intact |

Link mode is what turns a multi-hour copy into minutes, because no file data moves. The trade-off is that the old cluster is destroyed as a rollback target the moment the new one starts writing. `--clone` gives the same speed advantage while leaving the old cluster untouched, but only on filesystems that support reflinks: Linux kernel 4.5 or later with Btrfs, or XFS created with reflink support, and macOS with APFS. If cloning is requested on an unsupported filesystem, the run errors out rather than silently falling back.

## Running the upgrade

The invocation is a single command with old and new binary and data directories, plus a job count for parallelism:

```bash
# 1. Check first. This changes nothing.
/usr/lib/postgresql/19/bin/pg_upgrade \
  -b /usr/lib/postgresql/17/bin \
  -B /usr/lib/postgresql/19/bin \
  -d /var/lib/postgresql/17/main \
  -D /var/lib/postgresql/19/main \
  -p 5432 -P 5433 \
  -U postgres \
  --check

# 2. Same command with -k for hard links and -j for parallel workers.
/usr/lib/postgresql/19/bin/pg_upgrade \
  -b /usr/lib/postgresql/17/bin \
  -B /usr/lib/postgresql/19/bin \
  -d /var/lib/postgresql/17/main \
  -D /var/lib/postgresql/19/main \
  -p 5432 -P 5433 \
  -U postgres \
  -k -j 8
```

Both clusters must be stopped for the real run; `--check` can run against a live old cluster. The `-j` flag sets the number of simultaneous connections and processes or threads, which matters most for the catalog rebuild and the statistics step. `-r` / `--retain` keeps the generated SQL and log files after success, which is useful when the upgrade script needs to be inspected or replayed. `-N` / `--no-sync` skips waiting for files to be written safely to disk; the documentation is blunt that this is faster but leaves the data directory corruptable by an OS crash, and that it is useful for testing but should not be used on a production installation.

After the upgrade completes, the new cluster needs its statistics rebuilt and its configuration reconciled. The generated `analyze_new_cluster` script handles the former; the latter is a manual diff of `postgresql.conf`, `pg_hba.conf`, and `pg_ident.conf` between the two data directories. Extensions must be reinstalled from source or packages built for the new major before `pg_upgrade` runs, since binary compatibility of external modules is not checked.

## Logical replication as a cutover mechanism

When the maintenance window is not available, logical replication lets the old and new majors coexist. The documentation lists "replicating between different major versions of PostgreSQL" as a typical use case, and the model is publish/subscribe: the old cluster publishes, the new cluster subscribes, and the subscriber applies changes in the same order as the publisher so transactional consistency is guaranteed for publications within a single subscription.

The sequence is:

1. Initialize the new cluster on the new major with the same role and schema definitions.
2. On the old cluster, set `wal_level = logical`. This is a server-start parameter, so it requires a restart, and it increases WAL volume — particularly with many tables configured for `REPLICA IDENTITY FULL` and many UPDATE or DELETE statements.
3. Create a publication on the old cluster covering the tables to migrate.
4. Create a subscription on the new cluster pointing at the old one. The initial table copy happens via a snapshot taken on the publisher, then changes since that snapshot stream continuously.
5. Watch replication lag until it is stable and small.
6. Stop writes to the old cluster, wait for the subscriber to catch up to zero lag, then repoint the application at the new cluster.

```sql
-- On the old cluster (publisher)
CREATE PUBLICATION upgrade_pub FOR ALL TABLES;

-- On the new cluster (subscriber)
CREATE SUBSCRIPTION upgrade_sub
  CONNECTION 'host=old-db port=5432 dbname=app user=repl password=...'
  PUBLICATION upgrade_pub;
```

Sequences are a separate concern. The documentation has a dedicated section on replicating sequences, including sequence definition mismatches and refreshing out-of-sync sequences, because sequence state is not carried by table replication in the same way row data is. Before cutover, sequence values on the new cluster must be advanced past the old cluster's values or the first inserts after the switch will collide.

Row filters and column lists are available on publications, which is useful when only a subset of tables or columns needs to move, but they add restrictions that must be checked against the schema. Generated columns have their own replication section and their own caveats.

## Choosing between them

| Criterion | pg_upgrade (link) | Logical replication cutover |
|---|---|---|
| Downtime | Minutes, but total | Seconds at cutover, plus catch-up wait |
| Old cluster after | Destroyed (link mode) | Intact until decommissioned |
| Rollback | Restore from backup | Repoint application back |
| Schema changes | None allowed during window | Must be applied to both clusters |
| Sequences | Handled by upgrade | Must be synced manually |
| Large objects | Handled | Not replicated by logical replication |
| DDL during migration | N/A | Not replicated; must be applied to both sides |
| Extensions | Rebuild before upgrade | Rebuild on new cluster before subscription |

The decision rule is straightforward: if a maintenance window of minutes is acceptable, `pg_upgrade` with `-k` is simpler and has fewer moving parts. If the application cannot be stopped for more than a few seconds, logical replication is the only option, and the cost is that every schema change during the migration window has to be applied twice.

## Pitfalls and how to diagnose them

**Binary-incompatible extensions.** `pg_upgrade` checks the clusters but not external modules. Symptom: the upgrade completes and the new cluster fails to load a shared library on first use. Diagnose by listing installed extensions on the old cluster and confirming each has a build for the new major before starting.

**`wal_level` not set to `logical`.** Symptom: `CREATE SUBSCRIPTION` fails or the slot cannot be created. Diagnose with `SHOW wal_level;` on the publisher. It is a server-start parameter, so a reload is not enough.

**Replication slot not cleaned up.** A subscription that is dropped without dropping its slot leaves a slot on the publisher that retains WAL indefinitely. Symptom: disk fills on the old cluster. Diagnose with `SELECT slot_name, active, pg_size_pretty(pg_wal_lsn_diff(pg_current_wal_lsn(), restart_lsn)) FROM pg_replication_slots;`.

**Sequence collisions after cutover.** Symptom: duplicate key errors on the first inserts against the new cluster. Diagnose by comparing `last_value` on every sequence between the two clusters before switching, and advance the new cluster's sequences past the old values.

**Long transactions blocking the initial snapshot.** The initial table copy takes a snapshot on the publisher; a long-running transaction on the old cluster can hold that snapshot and delay vacuum. Diagnose with `SELECT pid, state, xact_start FROM pg_stat_activity WHERE xact_start IS NOT NULL ORDER BY xact_start;`.

**`--no-sync` used in production.** Symptom: corruption after an OS crash following a "successful" upgrade. The documentation states plainly that this option should not be used on a production installation. Diagnose by checking the upgrade command line in the retained log files.

**Statistics not rebuilt.** Symptom: the new cluster plans poorly for days after cutover. Run the generated `analyze_new_cluster` script, or `ANALYZE` every database, before opening traffic.

## FAQ

**Is `pg_upgrade` safe to run without a backup?**

No. Link mode destroys the old cluster as a usable rollback target, and the documentation warns that the destination executes arbitrary code of the source superusers' choice. Take a base backup and verify it restores before starting.

**Can logical replication carry schema changes during the migration?**

No. DDL is not replicated. Any schema change made on the publisher during the migration window must be applied manually to the subscriber, and the order matters because the subscriber applies row changes in publisher order.

**Does logical replication handle large objects?**

No. Large objects are not replicated by logical replication. If the database uses them, they must be copied separately or the migration must use `pg_upgrade`.

**What is the difference between `--link` and `--clone`?**

`--link` hard-links files, which is fast but leaves the old cluster unusable because both clusters share the same inodes. `--clone` uses reflinks where the filesystem supports them, giving near-instant copying while leaving the old cluster untouched. Cloning requires Linux 4.5+ with Btrfs or reflink-enabled XFS, or macOS with APFS.

**Can the new cluster be used for reads before cutover?**

Yes, in the logical replication path. The subscriber behaves like any other PostgreSQL instance and can serve read-only queries, but any writes to replicated tables from another source will cause conflicts. Treat it as read-only until cutover.

**How is replication lag measured before switching?**

Query the subscriber's `pg_stat_subscription` view for `latest_end_lsn` and compare it against the publisher's current WAL position, or use `pg_wal_lsn_diff` between the two. Switch only when the lag is stable and the application's write pause is long enough to cover the final catch-up.

## Sources

- [pg_upgrade](https://www.postgresql.org/docs/current/pgupgrade.html)
- [Chapter 29. Logical Replication](https://www.postgresql.org/docs/current/logical-replication.html)
- [19.5. Write Ahead Log](https://www.postgresql.org/docs/current/runtime-config-wal.html)