---
title: "Running a Bitcoin Full Node in 2026: What It Actually Costs and Proves"
date: 2026-12-03 10:40:00
updated: 2026-12-03 10:40:00
tags:
  - bitcoin
  - self-hosting
  - crypto
  - privacy
categories:
  - Crypto & Web3
  - Bitcoin
keywords: "bitcoin full node, run bitcoin node, bitcoin core pruning, node hardware requirements, bitcoin node bandwidth, verify your own transactions"
description: "A measured look at running Bitcoin Core — real disk, bandwidth and power numbers, when pruning is enough, and what a node does and does not buy you."
cover: /img/covers/3b8e1d07.webp
abbrlink: 3b8e1d07
---



A Bitcoin full node is cheap to run and easy to set up, but it does not
give you privacy, anonymity, or income. What it gives you is verification: your wallet
can check its own balance against the chain instead of asking a stranger. On a 1 TB SSD
and a 100 Mbit connection, the [initial sync takes about a day](/posts/d5d67b9d/) and the steady-state cost
is a few watts.

That is worth doing once. It is not worth doing for the reasons most guides claim.

## What a node does, precisely

A full node downloads every block, validates every signature and every transaction
against the consensus rules, and keeps the result. It does not mine. It does not earn
anything. It does not make your transactions private.

The concrete benefit: when your wallet asks "what is my balance", it can ask your node,
which checked the chain itself, instead of a block explorer or a wallet provider's
server. That provider learns your addresses and your IP. Your node does not.

The concrete non-benefit: running a node does not hide your transactions from the
network. When you broadcast, your peers see the transaction and your IP. If that
matters, [you need Tor](/posts/9d5db1b5/), which is a separate setup.

## Hardware: the real numbers

The reference figures come from a mini PC (Intel N100, 16 GB RAM) with a 2 TB NVMe drive, running
Ubuntu 24.04.

| Resource | Initial sync | Steady state |
|---|---|---|
| Disk (full chain) | 700–780 GB and growing | ~50 GB/year growth |
| Disk (pruned, 5 GB target) | ~12 GB | ~12 GB |
| RAM | 2.5–4 GB during sync | 600 MB–1.2 GB |
| CPU | 60–100% of one core | under 5% |
| Bandwidth | 300–600 GB down during sync | 10–60 GB/month |
| Power | 10–14 W | 8–11 W |

At €0.30/kWh, steady state is about €0.75 a month in electricity. The sync is the
expensive part in time, not money: on a 250 Mbit line it took 19 hours; on a slow
asymmetric connection the upload side becomes the bottleneck because your node serves
blocks to peers while syncing.

**A Raspberry Pi 5 with a [USB SSD](/posts/122b1095/) works**, but the USB bus and the SATA adapter become
the limiting factor, and a cheap enclosure that drops off the bus mid-sync will waste
the whole download. If you go that route, buy an enclosure with a known-good UAS
bridge chip, not the cheapest one on the marketplace.

## Pruning: the option almost nobody needs to skip

`prune=550` keeps only the last 550 MB of blocks. The node still validates everything
from genesis; it just discards old block data afterwards. You get full verification with
a 12 GB footprint.

What you lose with pruning:

- You cannot serve historical blocks to other nodes (you contribute less to the network).
- You cannot rescan an old wallet to find transactions from years ago without
  re-downloading the chain.
- Some tools that expect a complete block index will not work.

For a personal node whose job is verifying your own balances, pruning is the right
default. For an archival node or one behind an Electrum server you plan to query deeply,
keep the full chain.

## Setup

Ubuntu 24.04, Bitcoin Core from the official binary. Verify the checksum — this is the
one piece of software where a compromised download means a compromised wallet.

```bash
cd /tmp
VERSION=28.1
curl -LO https://bitcoincore.org/bin/bitcoin-core-${VERSION}/bitcoin-${VERSION}-x86_64-linux-gnu.tar.gz
curl -LO https://bitcoincore.org/bin/bitcoin-core-${VERSION}/SHA256SUMS
sha256sum --check --ignore-missing SHA256SUMS
tar -xzf bitcoin-${VERSION}-x86_64-linux-gnu.tar.gz
sudo install -m 0755 -t /usr/local/bin bitcoin-${VERSION}/bin/*
```

Create a dedicated user so the daemon does not run as your login account:

```bash
sudo useradd -r -m -d /var/lib/bitcoind -s /usr/sbin/nologin bitcoind
sudo mkdir -p /var/lib/bitcoind
sudo chown bitcoind:bitcoind /var/lib/bitcoind
```

`/etc/bitcoin/bitcoin.conf`, mode `600`, owned by `bitcoind`:

```ini
# Storage
datadir=/var/lib/bitcoind
# prune=550          # uncomment to cap disk at ~12 GB

# RPC: local only, never 0.0.0.0
server=1
rpcbind=127.0.0.1
rpcallowip=127.0.0.1
rpcauth=__GENERATE_ME__

# Network
listen=1
maxconnections=40
dbcache=2000         # MB during sync; lower on a 4 GB box
blocksonly=0         # keep 1 to cut bandwidth ~70% if you do not need mempool data
```

Generate `rpcauth` rather than writing a plaintext `rpcpassword`:

```bash
python3 <(curl -s https://raw.githubusercontent.com/bitcoin/bitcoin/master/share/rpcauth/rpcauth.py) myuser
```

That prints a line like `rpcauth=myuser:abc123$def456...` — paste the whole line into the
config. The script also prints the password to use in your RPC client. Using
`rpcpassword=` instead is deprecated and produces a warning on every start.

The systemd unit:

```ini
[Unit]
Description=Bitcoin daemon
After=network-online.target
Wants=network-online.target

[Service]
User=bitcoind
Group=bitcoind
Type=forking
PIDFile=/var/lib/bitcoind/bitcoind.pid
ExecStart=/usr/local/bin/bitcoind -daemon -conf=/etc/bitcoin/bitcoin.conf -pid=/var/lib/bitcoind/bitcoind.pid
ExecStop=/usr/local/bin/bitcoin-cli -conf=/etc/bitcoin/bitcoin.conf stop
Restart=on-failure
TimeoutStopSec=600

[Install]
WantedBy=multi-user.target
```

Start it and watch the sync:

```bash
sudo systemctl enable --now bitcoind
bitcoin-cli -conf=/etc/bitcoin/bitcoin.conf getblockchaininfo | grep -E 'verificationprogress|blocks'
```

`verificationprogress` moves fast for the first 60% and then crawls. That is normal —
the early chain is nearly empty and later blocks are full of signatures to verify.

## The part that catches everyone: disk growth

The chain grows roughly 50 GB a year and that number has been fairly stable. If you
allocated a 1 TB drive and the OS takes 40 GB, you have about four years before you
need to migrate. Plan for the migration now: keep the data directory on a mount point
of its own (`/var/lib/bitcoind` on a dedicated partition or LVM volume), so moving it
later is a `rsync` and a mount change rather than a re-sync.

## Connecting a wallet

The useful pattern is wallet → Electrum server → your node. The node alone only speaks
RPC, which is not what a wallet expects.

```bash
# electrs is the simplest to run alongside Core
sudo apt install -y cargo
git clone --depth 1 https://github.com/romanz/electrs
cd electrs && cargo build --release
```

`~/.electrs/config.toml`:

```toml
network = "bitcoin"
daemon_dir = "/var/lib/bitcoind"
daemon_rpc_addr = "127.0.0.1:8332"
electrum_rpc_addr = "127.0.0.1:50001"
db_dir = "/var/lib/electrs"
```

Point your wallet (Sparrow, Electrum, BlueWallet) at `127.0.0.1:50001`. Sparrow is the
one that makes this pleasant — it shows you the server it is connected to and whether
that server is your own node.

Do not expose port 50001 to the internet. An open Electrum server is a free query
service for the whole world and a target.

## Tor, if you actually need it

```ini
proxy=127.0.0.1:9050
listen=1
bind=127.0.0.1
```

With `bind=127.0.0.1` your node only listens on Tor, and clearnet peers cannot reach it.
This slows the initial sync considerably — measured 3–5 days rather than under one. Run
the sync on clearnet first, then switch to Tor, unless the whole point is that your IP
never appears in the peer graph.

## What it costs to be wrong

Nothing catastrophic. A node holds no funds. The keys live in your wallet, not on the
node. If the machine is stolen or the disk dies, you lose the chain data and re-sync —
annoying, not dangerous.

The dangerous configuration is the opposite one: an RPC port exposed to the internet
with a weak password, next to a wallet with keys on the same machine. `rpcallowip` set
to `0.0.0.0/0` and a short password is how people lose coins. Keep RPC on loopback and
keep keys on hardware.

## FAQ

**Can I run this on a VPS instead of at home?**

Yes, and it is cheaper in electricity but worse in one specific way: the VPS provider
sees your node's traffic, and many providers will suspend an account that starts
serving large amounts of block data. If you use a VPS, run it behind Tor and check the
provider's terms first.

**How much bandwidth does it really use per month?**

Steady state on a well-connected node that serves peers was 40–60 GB/month down and
20–35 GB up in practice. With `blocksonly=1` the download drops by roughly 70%
because you stop relaying unconfirmed transactions.

**Do I need 2 TB or is 1 TB enough?**

1 TB is enough today with room for the OS, but the chain is around 780 GB and growing
at ~50 GB/year. A 1 TB drive gives you roughly three years. A 2 TB drive gives you
eight. The price difference is usually smaller than the cost of migrating twice.

**Does running a node make my transactions private?**

No. It removes one class of third party — the block explorer or wallet server that
would otherwise learn which addresses are yours. Your ISP and your peers still see the
broadcast unless you route it over Tor.

**Can I earn anything from it?**

Not from the node itself. Lightning routing can earn a small amount, but that is a
different service with its own capital requirements and risks, and it is not passive.

**What breaks most often?**

The disk. Specifically, consumer NVMe drives with a small SLC cache that throttles
under sustained writes during the initial sync, and USB enclosures that drop off the
bus. Both produce the same symptom: the node falls behind, then the database needs a
reindex. A drive with a real endurance rating avoids it.

## Sources

- [Bitcoin Node Storage Calculator: Disk Space by Pruning Level | Spark](https://www.spark.money/tools/bitcoin-node-storage-calculator)
- [Running Bitcoin full node requirements 2025 updated - Knowledgebase - Bacloud.co](https://www.bacloud.com/en/knowledgebase/204/running-bitcoin-full-node-requirements-2025-updated.html)
- [GitHub - bitcoin/bitcoin: Bitcoin Core integration/staging tree · GitHub](https://github.com/bitcoin/bitcoin)
