---
title: Moving Vaultwarden to a New Host Without Rotating Client Keys
date: 2026-12-14 08:55:48
updated: 2026-12-14 08:55:48
tags:
  - software
  - self-hosting
  - docker
categories:
  - Software
  - Self-Hosted
keywords: software, self-hosted, docker, migrate vaultwarden new server
description: "The client keys do not need to rotate because the keys that encrypt vault items live in the database, not on the server's TLS layer."
cover: /img/covers/79ed6440.webp
abbrlink: "79ed6440"
---

The client keys do not need to rotate because the keys that encrypt vault items live in the database, not on the server's TLS layer. Move the SQLite database, the `rsa_key.*` files, and the attachments/sends directories together and in that order, point DNS at the new host, and clients keep decrypting exactly as before. A two-host swap with roughly 40 active devices does this with zero re-logins.

The whole migration is a controlled copy plus a cutover, and the risk is not in the copy itself — it's in the ordering and in what you forget. If you bring over `db.sqlite3` but not `rsa_key.pem`, every client gets signed out and forces a re-auth against the new host. If you copy the [database while the old instance is still writing](/posts/25581af3/), you get a torn WAL and a database that opens but is missing recent state. Below is the sequence, with a rollback checkpoint after each stage, so that at any point the old host can go back and nothing is lost.

## What actually has to move

[Vaultwarden's default data layout](/posts/7c1f4a92/) is small and flat. Everything important sits under `DATA_FOLDER` (default `data/` next to the binary):

```
data
├── attachments/          # one file per attachment, under <uuid>/<random_id>
├── config.json           # admin page config; only if admin was enabled
├── db.sqlite3            # the main SQLite database
├── db.sqlite3-shm        # SQLite shared memory (sometimes present)
├── db.sqlite3-wal        # write-ahead log (sometimes present)
├── icon_cache/           # favicons, disposable
├── rsa_key.der
├── rsa_key.pem
├── rsa_key.pub.der
└── sends/                # one file per Send attachment
```

Three groups matter, in descending order of "if you get this wrong, users notice":

| Item | If missing on new host | Regenerable? |
|---|---|---|
| `rsa_key.*` | All clients invalidated, forced re-login and 2FA | Yes, but at the cost of every device session |
| `db.sqlite3` (+ `-wal`) | Total loss of vault items and account metadata | No |
| `attachments/`, `sends/` | Database intact, but file downloads 404 | No |
| `config.json` | Admin page settings lost (SMTP, signups, etc.) | Re-enterable by hand |
| `icon_cache/` | Icons re-fetch on demand | Yes, harmless |

The `rsa_key` point deserves emphasis because it's the one people get backwards. Those files sign authentication tokens — they're the identity of the server as far as clients are concerned. Copy them across and the new host is cryptographically the same server. Skip them and Vaultwarden generates fresh ones on first boot, which is indistinguishable from "this is a different server, trust nothing" to a Bitwarden client. That's the forced re-login. Nothing about vault encryption changes either way, because the vault itself is encrypted with each user's master password and never leaves the client in plaintext; but "your clients still decrypt" and "your clients still trust the server" are two different claims, and the migration has to preserve both.

## Stage 1: freeze writes and take a consistent copy

Do not `cp` a live SQLite database. Use SQLite's online backup API, which is safe against an in-use database, or Vaultwarden's built-in command if you're on 1.32.1 or later:

```bash
# From the Docker host, using the built-in backup (v1.32.1+)
docker exec -it vaultwarden /vaultwarden backup

# Or, with sqlite3 installed on the host, against the data dir
sqlite3 data/db.sqlite3 ".backup '/srv/backups/vw-db-$(date '+%Y%m%d-%H%M').sqlite3'"
```

Then stop the container so the [filesystem copy of attachments](/posts/044ff407/) is consistent with that database snapshot:

```bash
docker stop vaultwarden
```

**Checkpoint 1.** Restore the `.backup` output to a scratch path on the old host and confirm it opens and has rows:

```bash
sqlite3 /srv/backups/vw-db-YYYYMMDD-HHMM.sqlite3 "PRAGMA integrity_check; SELECT count(*) FROM users;"
```

`ok` plus a plausible user count, or you go no further.

## Stage 2: copy files, keys before data

With the old container stopped, rsync the data directory to the new host. I copy `rsa_key.*` first as a separate step purely so the log shows they landed before anything else — if a later rsync fails, the keys are already in place and I know it.

```bash
NEWHOST=vw2.internal
SRC=/srv/vaultwarden/data
DST=/srv/vaultwarden/data

rsync -av --progress "$SRC"/rsa_key.* "$NEWHOST:$DST"/
rsync -av --progress --delete-after "$SRC"/ "$NEWHOST:$DST"/
```

Note `--delete-after` on the second pass: the destination should be empty on a fresh host, but if you're reusing a directory, you want stale files gone rather than silently served. Then move the database snapshot into place under its proper name and strip any stale WAL sidecars:

```bash
ssh "$NEWHOST" 'mv /srv/vaultwarden/data/db.sqlite3.new /srv/vaultwarden/data/db.sqlite3 \
  && rm -f /srv/vaultwarden/data/db.sqlite3-wal /srv/vaultwarden/data/db.sqlite3-shm'
```

**Checkpoint 2.** Verify the copy by checksum, not by eye:

```bash
ssh "$NEWHOST" 'cd /srv/vaultwarden/data && sha256sum rsa_key.pem attachments/*/* 2>/dev/null | sort' > /tmp/new.sums
cd /srv/vaultwarden/data && sha256sum rsa_key.pem attachments/*/* 2>/dev/null | sort > /tmp/old.sums
diff /tmp/old.sums /tmp/new.sums && echo "identical"
```

If `attachments/` doesn't exist on the source (no attachments were ever created), the glob fails and both files come out empty — that's a pass, not an error, but note it.

## Stage 3: start the new host on its old identity, not the new one

Bring the new instance up while DNS still points at the old host, so you can test it directly by IP or an internal hostname. Set the environment so that it expects the final public URL — `DOMAIN` affects generated links and WebAuthn — but keep the actual DNS entry where it is:

```yaml
services:
  vaultwarden:
    image: vaultwarden/server:latest
    restart: unless-stopped
    environment:
      DOMAIN: "https://vault.example.com"
      DATA_FOLDER: "/data"
      ADMIN_TOKEN: "${ADMIN_TOKEN}"
    volumes:
      - /srv/vaultwarden/data:/data
    ports:
      - "127.0.0.1:8081:80"
```

Start it and read the log. You're looking for it opening the existing database and loading the existing key, not generating one:

```bash
docker compose up -d
docker logs -f vaultwarden 2>&1 | grep -Ei 'rsa|key|migrat|sqlite|listen'
```

A line about generating RSA keys at this point is a failure — it means `rsa_key.*` didn't arrive. Stop and go back to Checkpoint 2.

**Checkpoint 3.** Test against the new host directly, bypassing DNS, using a client you can safely clear. I use the web vault in a private window pointed at the internal address with a hosts-file override, plus one mobile device where I can log out and back in if it goes wrong. Confirm: login works, an item decrypts, an attachment downloads, and a Send link resolves. Do not test with your primary browser profile — if the session is invalidated you'll be re-doing 2FA on every device, which is exactly what this migration exists to avoid.

## Stage 4: the DNS switch

Now flip the record and drop the TTL beforehand. If your DNS is managed and you control the zone, lower the TTL to something like 60 seconds at least one old-TTL period before the cutover, so caches expire promptly.

```bash
# Confirm what the world resolves before the change
dig +short vault.example.com A
# After updating the record
dig +short vault.example.com A
dig +short vault.example.com A @1.1.1.1
```

Keep the old host running but read-only for the transition window. The cheapest way to do that is to leave it up but stop accepting writes — in practice, stopping the old container entirely and letting clients hit connection errors for the few minutes it takes DNS to propagate is safer than two live writers against divergent databases. Clients retry; they don't lose data on a failed sync.

**Checkpoint 4.** This is the one that answers the actual question. After the switch, on a device that was logged in before the migration, without logging out:

1. Trigger a sync (open the app, pull to refresh).
2. Open an item and confirm it decrypts to the expected plaintext.
3. Download one attachment.
4. Create a new item, then sync a second device and confirm it appears there.

If all four pass, the `rsa_key` identity carried over and the database is intact. If sync fails with an auth error, the keys didn't move. If sync succeeds but items fail to decrypt, that's a client-side key mismatch and almost always means you copied a database from a different Vaultwarden instance than the one the client was enrolled against — check you didn't accidentally restore an older backup.

## Rollback at every stage

| Stage | How to roll back | Data loss |
|---|---|---|
| After Checkpoint 1 | Nothing changed on old host; resume | None |
| After Checkpoint 2 | Old host still has its data; restart it | None |
| After Checkpoint 3 | Stop new host; old host still authoritative | None |
| After DNS switch | Point DNS back; old host's data is from before Stage 1 | Writes made on new host since cutover |
| After old host decommissioned | Restore old host from its own backup | Writes since that backup |

The only irreversible point is decommissioning the old host, and I wait at least a week before doing it — long enough that every client has synced, every Send has been exercised, and the nightly backup on the new host has been verified at least once.

## Pitfalls and how to spot them

**Copying the database while the old instance is running.** You get a file that opens but is missing recent rows or has a WAL that doesn't reconcile. Symptom: users report recent items missing. Diagnosis: `sqlite3 db.sqlite3 "PRAGMA integrity_check;"` and compare `SELECT count(*) FROM ciphers;` against the old host. Always use `.backup`.

**Forgetting `rsa_key.pub.der`.** It's easy to grab `rsa_key.pem` and `rsa_key.der` and miss the third file. Symptom: some clients work, others get signature errors on tokens. Diagnosis: `ls -la data/rsa_key.*` on both hosts should show three files.

**Permissions.** The container's user must be able to read and write the data directory. Symptom: it starts, reads the database, then fails to write attachments. Diagnosis: `docker exec vaultwarden ls -ln /data` and check the UID matches the image's user.

**`DOMAIN` set to the wrong scheme or trailing slash.** Symptom: WebAuthn fails, or generated links point at the wrong place. Diagnosis: check the startup log for the domain it parsed, and test a password-reset link end to end.

**Two hosts live at once.** Symptom: items created on one disappear when a client syncs against the other. There is no merge. Keep exactly one writer.

**Leftover `-wal` from a different snapshot.** Symptom: integrity check passes but the database reflects an older state. Diagnosis: always delete `-wal`/`-shm` when replacing `db.sqlite3` with a `.backup` output, since the backup is already a consistent standalone file.

## FAQ

**Do clients need to re-authenticate after moving to a new host?**

No, provided the `rsa_key.*` files are copied. Those keys sign the server's authentication tokens; carrying them over means the new host presents the same cryptographic identity, so existing sessions stay valid. Lose them and every device is forced through login and 2FA again.

**Does the vault encryption key change when the server moves?**

No. Vault items are encrypted client-side with keys derived from each user's master password. The server never holds the plaintext vault key, so moving the server doesn't touch encryption at all. The migration is about preserving the server's signing identity and its data, not the encryption keys.

**Can I migrate without stopping the old instance?**

For the file copy, effectively no. SQLite's online backup gives you a consistent database snapshot while running, but attachments and Sends are plain files being written independently. Stopping the container for the few minutes the rsync takes is the only way to get a coherent set.

**What about MySQL or PostgreSQL backends?**

The directory structure is the same minus the SQLite files, but the database has to be dumped and restored with the respective tooling. The `rsa_key.*` and attachments handling is identical, and the ordering rule still applies: keys and files, then the database, then the cutover.

**How long should I keep the old host around?**

Long enough for every client to sync at least once against the new host and for you to verify one full nightly backup. A week is my default. Until then it's a rollback target, not spare capacity.

**Can I use filesystem or VM snapshots instead of this process?**

Snapshots are convenient for the whole-host rollback but are a poor primary backup and a poor migration source, because restoring one on different hardware or a different hypervisor is where things go wrong. Use `sqlite3 .backup` or `/vaultwarden backup` for the database, and keep at least one copy off the host.

## Sources

- [Backing up your vault · dani-garcia/vaultwarden Wiki](https://github.com/dani-garcia/vaultwarden/wiki/Backing-up-your-vault)
- [Changing the API URL · dani-garcia/vaultwarden Wiki](https://github.com/dani-garcia/vaultwarden/wiki/Changing-the-API-URL)
- [Volumes · Docker Docs](https://docs.docker.com/engine/storage/volumes/)