---
title: Migrating Vaultwarden From SQLite to PostgreSQL Without Losing Attachments
date: 2026-12-14 05:40:46
updated: 2026-12-14 05:40:46
tags:
  - software
  - self-hosting
  - docker
categories:
  - Software
  - Self-Hosted
keywords: software, self-hosted, docker, migrating vaultwarden sqlite to postgresql
description: Moving Vaultwarden from SQLite to PostgreSQL is a database dump, a restore, and a copy of the data directory — the schema converts cleanly
cover: /img/covers/25581af3.webp
abbrlink: "25581af3"
---



Moving Vaultwarden from SQLite to PostgreSQL is a database dump, a restore, and a copy of the data directory — the schema converts cleanly, but the attachment records hold relative paths that break if you move files, and the import leaves sequences behind the max IDs, so the first new user or cipher after cutover collides with a primary key.

On a small instance — a few dozen users, roughly 40 GB of data directory, almost all of it attachments — the dump takes seconds. The part that costs the time is the attachment table and the sequences. Here is the sequence of operations, and the checks that tell you it worked.

## Inventory the data directory before you touch anything

[Vaultwarden keeps the SQLite database](/posts/7c1f4a92/) and the filesystem blobs side by side under `DATA_FOLDER` (default `./data` next to the binary; `/data` in the container). The database holds the metadata for attachments and sends; the bytes live on disk. Both have to travel together or the vault is broken in a subtle way: entries appear, attachment downloads 404.

The layout you are moving:

```
data
├── attachments/          # one directory per <uuid>, random file inside
├── config.json           # admin page config, only if admin was enabled
├── db.sqlite3
├── db.sqlite3-shm
├── db.sqlite3-wal
├── icon_cache/           # favicons, disposable
├── rsa_key.der
├── rsa_key.pem
├── rsa_key.pub.der
└── sends/                # same structure as attachments
```

Three things matter here. The `rsa_key.*` files sign authentication tokens; if you regenerate them, every session and every client has to re-authenticate. Keep them. `icon_cache` is regenerable and can be skipped to save time, though on a large instance it can be a few hundred MB. And if `attachments/` or `sends/` do not exist, that simply means nothing was ever uploaded — an empty attachment table after migration is then correct, not a bug.

[Take a real backup first](/posts/044ff407/), not a `cp` of a live database:

```bash
sqlite3 data/db.sqlite3 ".backup '/srv/backups/db-$(date '+%Y%m%d-%H%M').sqlite3'"
tar -C /srv/vaultwarden -czf /srv/backups/vw-data-$(date '+%Y%m%d-%H%M').tar.gz data/
```

The `.backup` command uses SQLite's Online Backup API, which is the documented way to copy a database that may be in active use. If you know the service is stopped, `VACUUM INTO` also works and compacts the file. Recent Vaultwarden versions ship a built-in backup command (`docker exec -it vaultwarden /vaultwarden backup`) if you would rather not have `sqlite3` on the host — the Docker images do not include it.

## Dump, convert, restore

`pg_dump` only handles PostgreSQL; there is no SQLite equivalent in the Postgres toolchain, so the SQLite side is read directly. There is no supported Vaultwarden utility that rewrites the schema between engines, so the practical route is: dump SQLite as portable SQL, load it into Postgres, then fix what the load got wrong. `pg_dump` documentation is worth reading for the restore flags even though it is the wrong tool for the SQLite half — its archive format and `pg_restore` behaviour are what you will use if you ever [move *between* Postgres versions later](/posts/ec8780e3/).

Dumping SQLite in a form Postgres will accept:

```bash
sqlite3 data/db.sqlite3 .dump > /srv/backups/vw-dump.sql
```

That produces `CREATE TABLE`/`INSERT` statements with SQLite type affinities. Postgres is stricter about booleans, and Vaultwarden's tables are full of them (`users.enabled`, `ciphers.favorite`, `devices.verified`). In practice the load succeeds because Postgres coerces integer `0`/`1` into `boolean` only when the column was created as `boolean` — which it will not be from a SQLite dump. The reliable approach is to let Vaultwarden create the schema itself against an empty Postgres database, then insert rows with an explicit column list, converting the boolean columns in the `INSERT` or in a staging table.

The sequence that worked:

1. Point a fresh Vaultwarden at the empty Postgres database, let it start, let it migrate, stop it.
2. Use the schema Vaultwarden just created as the target — do not trust column types from the SQLite dump.
3. Load rows table by table from the SQLite file using `sqlite3 -csv` into `\copy`, with booleans cast (`favorite::int::boolean`).
4. Fix sequences (next section).
5. Copy the data directory, start the container with `DATABASE_URL` set, verify.

For step 3, a per-table export is easier to reason about than one big script:

```bash
sqlite3 -header -csv data/db.sqlite3 \
  "SELECT uuid, created_at, updated_at, name, user_uuid FROM ciphers;" \
  > /tmp/ciphers.csv
```

Then in `psql`:

```sql
\copy ciphers (uuid, created_at, updated_at, name, user_uuid) FROM '/tmp/ciphers.csv' WITH (FORMAT csv, HEADER true);
```

Repeat for each table. It is tedious; it is also auditable, and when a row fails you know exactly which table and why instead of staring at a 2,000-line error log from a bulk load.

## Reset the sequences or the first write after cutover fails

This is the failure that looks like data corruption and is not. Postgres assigns IDs from sequences. A plain `INSERT` of existing rows does not advance those sequences. So after import, `users` holds IDs up to, say, 47, but `users_id_seq` still sits at 1. The next signup tries to insert `id = 1`, hits the primary key, and the registration fails with a duplicate key error. Same for `ciphers`, `devices`, `attachments` — anything with a serial or identity column.

Reset every sequence to `max(id)` in one pass. This is the version I use, which covers all identity/serial columns in the current schema:

```sql
DO $$
DECLARE
  r record;
BEGIN
  FOR r IN
    SELECT
      quote_ident(n.nspname) || '.' || quote_ident(c.relname) AS tbl,
      quote_ident(a.attname) AS col
    FROM pg_class c
    JOIN pg_namespace n ON n.oid = c.relnamespace
    JOIN pg_attribute a ON a.attrelid = c.oid
    WHERE c.relkind = 'r'
      AND n.nspname = 'public'
      AND a.attnum > 0
      AND NOT a.attisdropped
      AND pg_get_serial_sequence(quote_ident(n.nspname) || '.' || quote_ident(c.relname), a.attname) IS NOT NULL
  LOOP
    EXECUTE format(
      'SELECT setval(pg_get_serial_sequence(%L, %L), COALESCE((SELECT MAX(%s) FROM %s), 1))',
      r.tbl, r.col, r.col, r.tbl
    );
  END LOOP;
END $$;
```

Then verify, do not assume:

```sql
SELECT last_value FROM users_id_seq;
SELECT MAX(id) FROM users;
```

If they match, you are safe to accept writes. If a table is empty, `setval(..., 1)` puts the next value at 1, which is correct for an empty table; for a table with rows, `setval` sets the *last used* value by default, so the next insert gets `max + 1`.

## Attachments: relative paths, not blobs

The `attachments` table does not store file contents. It stores a row with the owning cipher, a filename, a size, and — critically — a path. The bytes live under `data/attachments/<uuid>/<random_id>`. The path in the database is relative to the data directory, not absolute, which is why moving the *database* without the *directory* produces entries whose downloads fail with a 404 and a log line about a missing file.

Two things go wrong in migration.

First, people move the Postgres database and forget the directory. The attachment rows survive, the files do not, and nothing complains until someone opens an old entry with a receipt PDF in it. Fix: copy `attachments/` and `sends/` with the same relative layout, preserving the `<uuid>/<random_id>` nesting, and check permissions match the UID the container runs as. A `chown -R` to the wrong UID after the copy is the second most common cause of "attachment not found" — Vaultwarden can read the row and cannot open the file.

Second, people rewrite the paths. If your old data directory was mounted at `/data` and the new one at `/srv/vaultwarden/data`, do not update the database paths to absolute ones. Leave them relative. The application resolves them against `DATA_FOLDER` at runtime. Changing them to absolute paths that then move again on the next rebuild is how you get an attachment table full of stale references.

Sanity check before declaring victory:

```bash
docker exec vaultwarden ls -la /data/attachments | head
docker exec vaultwarden psql "$DATABASE_URL" -c "SELECT COUNT(*) FROM attachments;"
```

Count directories under `attachments/` (each is one attachment owner) and compare the order of magnitude with the table count. They will not be equal — a single attachment row is one file, but the directory count is per owning item — so compare against the number of distinct owning UUIDs instead:

```sql
SELECT COUNT(DISTINCT cipher_uuid) FROM attachments;
```

That should match the number of directories in `data/attachments/`. If it does not, you copied the wrong directory or missed files.

## SQLite and PostgreSQL side by side

| Concern | SQLite | PostgreSQL |
|---|---|---|
| Backup method | `.backup`, `VACUUM INTO`, built-in `backup` command | `pg_dump` / `pg_dumpall`, physical backups for clusters |
| Backup granularity | single file, easy to copy | per-database dump; roles and tablespaces need `pg_dumpall` |
| Concurrency during backup | file lock contention; Online Backup API avoids it | `pg_dump` does not block readers or writers |
| Attachments | files under `data/attachments` | identical — still files under `data/attachments` |
| Sequences / identity | implicit rowid, no reset needed | explicit sequences; must be reset after a raw import |
| Boolean storage | integer affinity, `0`/`1` | native `boolean`; strict about casts |
| Restore target | copy the file back | `psql` for script dumps, `pg_restore` for archive format |
| Operational weight | zero external service | a server process, a role, a password, a backup job of its own |

The table is the argument for and against the move. You trade one file for a service you now have to patch, back up, and monitor. What you gain is concurrent writes without SQLite's write lock — meaningful if you have multiple users syncing at once and see `database is locked` in the log during busy periods.

## Cutover checklist

Stop the old instance before the final dump so no writes land between dump and restore:

```bash
docker compose down
sqlite3 data/db.sqlite3 ".backup '/srv/backups/final.sqlite3'"
```

Load, reset sequences, copy the data directory, then bring up the new compose file with the database URL in the environment:

```yaml
services:
  vaultwarden:
    image: vaultwarden/server:latest
    container_name: vaultwarden
    restart: always
    environment:
      DOMAIN: "https://vaultwarden.example.com"
      SIGNUPS_ALLOWED: "false"
      DATABASE_URL: "postgresql://vaultwarden:${PGPASS}@db:5432/vaultwarden"
    volumes:
      - ./vw-data:/data
    depends_on:
      - db
  db:
    image: postgres:17
    restart: always
    environment:
      POSTGRES_DB: vaultwarden
      POSTGRES_USER: vaultwarden
      POSTGRES_PASSWORD: ${PGPASS}
    volumes:
      - ./pg-data:/var/lib/postgresql/data
```

Note `DOMAIN` — the compose template comment is explicit that attachments need it to know the instance is HTTPS. If you drop it during the move, attachment URLs are generated wrong and downloads fail for a reason that has nothing to do with the database.

Verify in this order: log in, list ciphers, download one old attachment, upload one new attachment, create a new user (this is what proves the sequence reset), then check the log for errors over the next hour of client syncs.

## Pitfalls and how to spot them

**Duplicate key on first signup.** Sequence not reset. Symptom: `duplicate key value violates unique constraint "users_pkey"`. Fix: rerun the `setval` block above.

**Attachment downloads 404.** Directory not copied, wrong nesting, or wrong ownership. Symptom: row exists, file does not. Diagnose with `SELECT COUNT(DISTINCT cipher_uuid) FROM attachments;` against `ls data/attachments`.

**Booleans rejected on import.** `invalid input syntax for type boolean: "0"`. You loaded a SQLite dump into a schema with native booleans. Cast in the export or stage as text and convert.

**Everyone logged out.** `rsa_key.*` not carried over, or the data directory was rebuilt from scratch. Symptom: clients demand the master password again and push re-registration. Not data loss, but noisy.

**Timestamps shifted.** SQLite stores datetimes as text or integer; Postgres `timestamptz` parses them in the session timezone. Set `SET TIME ZONE 'UTC'` before loading or every `created_at` drifts by your offset.

**`database is locked` gone but now `too many connections`.** You solved SQLite's write lock and inherited Postgres's connection limit. Vaultwarden opens a small pool, but if you run several instances against one database, size the pool deliberately.

**Empty vault after restore.** You pointed the new instance at the wrong database (a fresh empty one it created itself). Symptom: schema present, zero rows. Check `SELECT COUNT(*) FROM users;` before you start debugging anything else.

## FAQ

**Do I need to stop Vaultwarden to migrate?**

For the final dump, yes. `.backup` is safe against a live database, but anything written between your dump and the restore is lost, and attachment uploads during the window are the easiest thing to miss. Stop, dump, restore, start. For a rehearsal on a copy, you can dump live and not care.

**Can I keep SQLite and just back up more often?**

Yes, and for a handful of users it is the right call. SQLite is one file, and the built-in `backup` command plus a `tar` of the data directory is a complete backup. Move to Postgres when you actually hit lock contention or need to run the database on separate storage, not because it is newer.

**What happens to attachments if I only migrate the database?**

They stay behind as files. The `attachments` rows remain valid, but the paths resolve against the new data directory and find nothing. Downloads fail with a 404. Copy `attachments/` and `sends/` as part of the same operation and verify the counts match.

**Why do I need to reset sequences if I used a proper dump?**

Because a dump of rows is not a dump of sequence state unless you also export and restore it. `pg_dump` handles this for Postgres-to-Postgres moves; a hand-rolled SQLite-to-Postgres load does not. Any import path that inserts explicit IDs leaves sequences behind, and the reset is cheap insurance.

**Is `pg_dump` the right tool for backing up Vaultwarden on Postgres?**

For a small instance, yes — `pg_dump` is consistent and does not block readers. It is not the right tool for continuous backups of a large production database; the PostgreSQL documentation is explicit about that. For Vaultwarden's size, a nightly `pg_dump` plus the data directory tarball is sufficient.

**How do I roll back if the migration goes wrong?**

Keep the final SQLite backup and the old data directory untouched until you have run the new instance for a week. Rollback is stopping the Postgres-backed container, restoring the old `db.sqlite3` and directory, and starting the old compose file. Nothing in the migration is destructive to the source if you never write to it after the dump.

## Sources

- [github.com — Using Docker Compose](https://github.com/dani-garcia/vaultwarden/wiki/Using-Docker-Compose)
- [github.com — Backing up your vault](https://github.com/dani-garcia/vaultwarden/wiki/Backing-up-your-vault)
- [postgresql.org — app pgdump](https://www.postgresql.org/docs/current/app-pgdump.html)
