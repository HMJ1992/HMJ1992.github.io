---
title: "Distrobox 2.0 Rewrites the Tool in Go and Migrates Existing Containers"
date: 2026-12-26 09:35:43
updated: 2026-12-26 09:35:43
tags:
  - self-hosting
  - linux
categories:
  - Self-Hosted
keywords: "distrobox, podman, linux containers, go rewrite, distrobox 2 0 rewrites the tool in go and migrates existing containers"
description: "Distrobox 2.0 is a rewrite in Go that keeps the v1 command line and config files but parses configuration as INI and needs an explicit migration step for existing containers."
cover: /img/covers/15c692bc.webp
abbrlink: "15c692bc"
---
If your `.distroboxrc` still uses shell expansion such as `$HOME` or `$PATH`, Distrobox 2.0 will read those lines as literal text. Phoronix reported on 25 December that the project published the 2.0.0 tag on GitHub, the first stable release after a complete rewrite from POSIX shell scripts into one Go binary, following five release candidates.

The release notes put compatibility first, and that part decides whether an upgrade is boring or not. Command line arguments, manifest files and configuration files are described as working the same way as in v1, so existing `.distrobox` folders and scripts carry over. The `distrobox-enter`, `distrobox-create` and other `distrobox-*` entry points still exist, and v1 containers that depend on them keep running. What changed underneath is that the helper scripts now ship inside the binary and are written to a host directory at run time, which is the reason a separate migration step exists at all.

The maintainers say more than 200 people contributed to the project over the years and 18 joined during the rewrite. The result is one binary with subcommands instead of a folder of shell scripts, plus a test suite that runs end to end across distributions and container engines, NVIDIA GPU runs included. The rewrite was not started for speed: the announcement says early benchmarks showed a sensible performance increase, without publishing numbers.

The practical differences between the legacy 1.8.2.6 scripts and the 2.0.0 binary are listed below. The legacy version number comes from the `LEGACY_VERSION` variable in the install script at the time of writing.

| Area | Distrobox 1.8.2.6 legacy | Distrobox 2.0.0 |
|---|---|---|
| Entry points | Separate `distrobox-*` scripts on PATH | One `distrobox` binary, commands as subcommands |
| Installed files | Shell scripts and helpers | Binary in `/usr/local/bin` plus bundled helpers, completions, man pages and icons |
| Existing containers | Native | Still run; `distrobox migrate` moves them to the v2 mount layout |
| Exported bins and apps | Native | Must be recreated, per the release candidate announcement |
| Config files | Sourced by the shell | Parsed as INI, values taken literally |
| Container manager | podman, docker or lilipod | podman, podman-launcher or docker, auto-detected |
| Build requirement | None, scripts only | Go 1.25 or newer and make |

## What the rewrite moves into one binary

Every command that used to be its own file is now a subcommand: `distrobox create`, `distrobox enter`, `distrobox assemble`, `distrobox list`, `distrobox rm`, `distrobox stop`, `distrobox upgrade` and the rest. Bash and zsh completions ship with the binary, and the release notes mention an `ls` alias for `list`. The commands and the container manager abstraction live under `pkg/` and are meant to be usable from other Go programs as a library, which is a new kind of interface for a tool that spent its first years as shell.

NVIDIA and ROCm integration got attention during the rewrite, and the end to end suite includes GPU runs inside virtual machines. None of that changes how a container is entered from a terminal, but it matters for anyone who pinned a specific Distrobox version because GPU passthrough was fragile on the shell implementation.

Assemble is the other surface a scripted setup depends on. The release notes say manifest files work exactly as before, and the changelog for 2.0.0 lists fixes around accepting the manifest file as a positional argument, preserving section names from the manifest, and handling a `start_now` field. That keeps the pattern of declaring a set of containers in one file and recreating them on a new machine intact, which is usually how a dotfiles repository or a provisioning script drives the tool.

## Install the stable tag, not the script default

The standalone install script at the repository root still defaults to the legacy line, and on the main branch at the time of writing its `V2_VERSION` variable is set to `2.0.0-rc.4`. Passing `--v2` alone therefore installs a release candidate rather than the tag published on 25 December. The script chooses the v1 path for tags starting with `1.` and the v2 path for anything else, so naming the version explicitly gives the stable binary:

```sh
# v2 install script path, pinned to the stable tag
curl -fsSL https://raw.githubusercontent.com/89luca89/distrobox/main/install | sh -s -- --version 2.0.0

# or build from a checkout; docs require Go 1.25 or newer and make
git clone https://github.com/89luca89/distrobox.git
cd distrobox
git checkout 2.0.0
make build
sudo make install

# local install without sudo, destination must be on PATH
make install PREFIX=~/.local
```

The default prefix is `/usr/local` when running as root and `~/.local` otherwise, and `make uninstall` with the same prefix removes the files again. The script accepts `--prefix`, `--version`, `--no-color` and `--verbose`.

## Config files are parsed as INI, not sourced

This is the change most likely to break a working setup quietly. Version 1 sourced `distrobox.conf` and `~/.distroboxrc` as shell, so variable expansion, command substitution and conditionals worked. The Go implementation reads them as plain key and value pairs. The documentation states the consequences directly: values are taken literally, so `container_user_custom_home="$HOME/..."` and `PATH="$PATH:..."` are not expanded, and arbitrary shell logic in `.distroboxrc` is never executed.

The files are read in this order, least important first: `/usr/share/distrobox/distrobox.conf`, `/usr/etc/distrobox/distrobox.conf`, `/etc/distrobox/distrobox.conf`, `~/.config/distrobox/distrobox.conf`, `~/.distroboxrc`. A configuration file written for v2 with absolute paths looks like this:

```conf
container_manager="podman"
container_always_pull="1"
container_user_custom_home="/home/ana/containers/devbox-home"
container_additional_volumes="/srv/data:/srv/data:ro"
non_interactive="1"
```

Grep is the fastest way to find the lines that will change meaning before upgrading:

```sh
grep -n '[$`]' ~/.distroboxrc ~/.config/distrobox/distrobox.conf 2>/dev/null
```

Any hit with a dollar sign or a backtick is shell that v2 will pass through as text. The old key `distrobox_sudo_program` is still accepted and mapped to `sudo_program`. The same settings can be set with `DBX_` environment variables such as `DBX_CONTAINER_MANAGER`, `DBX_CONTAINER_IMAGE` and `DBX_NON_INTERACTIVE`, which is handy when a script needs to override one value.

## What migrate does to a running container

`distrobox migrate` recreates a v1 container with the mount points the Go binary expects. It is not an in-place edit; the confirmation prompt spells out the steps: stop, commit, remove and recreate. The code in `pkg/commands/migrate.go` runs them in that order, committing the stopped container to a local image tagged `<name>:migrate-<UTC timestamp>` with the timestamp formatted as `YYYYMMDD-HHMMSS`, removing the old container with force, provisioning the v2 helper scripts, then creating the container again from the committed image.

Before touching anything it inspects the container and asks the container manager whether migration is needed, skipping containers that already carry the v2 marker. `--force` skips that check and recreates anyway, `--all` walks every container returned by `list`, and `--dry-run` prints what would happen without provisioning files on the host:

```sh
distrobox list
distrobox migrate --dry-run devbox
distrobox migrate devbox
distrobox migrate --all --yes
```

The recovered options are read back from the container's inspect data rather than from your notes. The code reconstructs `--init`, `--nvidia`, `--pre-init-hooks`, `--additional-packages`, `--home`, the unshare flags, the no-password mount, and user volumes that are neither standard Distrobox mounts nor under `/run/host`. Helper script mounts from the old directory are dropped on purpose, because v2 regenerates them. That reconstruction is best effort: a container created by hand with unusual flags is worth a look at the output before deleting anything.

One side effect of using a committed image as the new base is that the temporary tag stays in local image storage. Check `podman images` after the first migration if disk space matters.

The order of operations is worth reading once before the first run. Commit happens before remove, so by the time the old container is deleted its filesystem is already in a local image; if the create step then fails, the old container is gone but the committed image is still there to inspect or create from by hand. A container that is already stopped skips the stop step, and a running one is stopped first. The scripts directory used for the new mounts comes from the same configuration lookup that `create` uses, so a custom scripts path belongs in the config before the migration rather than after it. On a terminal the prompt asks for confirmation per container; the `--yes` flag answers it for scripts.

## Which container manager gets picked

With no manager configured, the provider autodetection in the main branch checks for the `podman` binary first, then `podman-launcher`, then `docker`, and returns an error if none of the three is on PATH. The 2.0.0 release notes name Podman, Docker and podman-launcher support. The documentation page still lists lilipod as a supported manager, so if you run a lilipod-only host, verify what the binary detects before removing v1. Setting `container_manager` in the config or `DBX_CONTAINER_MANAGER` in the environment overrides detection.

## After the first migration, check three things

Exported binaries and application entries are the documented exception to v1 compatibility: the release candidate announcement says containers with exported bins and apps must be recreated. Check the symlinks under `~/.local/bin`, then enter the recreated container and confirm the packages are still there:

```sh
ls -l ~/.local/bin
distrobox enter devbox -- cat /etc/os-release
podman inspect devbox --format '{{range .Mounts}}{{.Source}} -> {{.Destination}}{{"\n"}}{{end}}'
```

The mount listing should show the user volumes listed in the old container and no paths from the v1 helper script directory. If an export is missing, recreate that container with `distrobox create` and run `distrobox export` inside it again. Until the export check passes on the first box, the documented way back is the legacy install script, which installs the 1.8.2.6 shell release:

```sh
curl -fsSL https://raw.githubusercontent.com/89luca89/distrobox/legacy/install | sh
```

## Sources

- [Distrobox 2.0.0 release notes](https://github.com/89luca89/distrobox/releases/tag/2.0.0)
- [Distrobox documentation: configuration, installation and migrate](https://github.com/89luca89/distrobox/blob/main/docs/README.md)
- [Announcing the next generation of Distrobox](https://github.com/89luca89/distrobox/blob/main/docs/posts/announcing_distrobox_next.md)
- [Distrobox install script](https://github.com/89luca89/distrobox/blob/main/install)

## FAQ

**Does Distrobox 2.0 break my existing containers?**

No. The release notes state that v1 containers that depend on the `distrobox-*` entry points keep running, and existing `.distrobox` folders and scripts carry over. To move a container to the v2 mount layout, run `distrobox migrate`, which recreates it from a committed image.

**Why did my `.distroboxrc` stop expanding `$HOME` and `$PATH`?**

Version 2 parses config files as INI rather than sourcing them as shell, so values are taken literally. Variable expansion, command substitution and conditionals no longer work, and arbitrary shell logic in `.distroboxrc` is never executed. Use absolute paths instead, and grep for `$` or backticks to find affected lines.

**What does `distrobox migrate` actually do to a container?**

It stops, commits, removes and recreates the container rather than editing it in place. The stopped container is committed to a local image tagged `<name>:migrate-<UTC timestamp>`, the old container is force-removed, v2 helper scripts are provisioned, and the container is created again from that image. `--dry-run` prints the steps without provisioning files.

**Why does the install script give me a release candidate instead of 2.0.0?**

The script's `V2_VERSION` variable is set to `2.0.0-rc.4`, so passing `--v2` alone installs a release candidate. Naming the version explicitly, with `--version 2.0.0`, installs the stable tag published on 25 December. The script picks the v1 path for tags starting with `1.` and the v2 path for anything else.

**Do my exported binaries and apps survive the upgrade?**

No. The release candidate announcement states that exported bins and apps must be recreated after upgrading. Containers themselves still run, but exports are not carried over, so plan to re-run your export commands once the migration is complete.
