---
title: Automating git bisect run to Pin Down a Build Regression
date: 2026-12-23 05:40:21
updated: 2026-12-23 05:40:21
tags:
  - software
categories:
  - Software
  - Dev Tools
keywords: software, cli, dev-tools, git bisect run automate regression hunting
description: A 400-commit regression range collapses to about seven builds when git bisect run is wired to a script that returns the right exit codes.
cover: /img/covers/69140792.webp
abbrlink: "69140792"
---

A 400-commit regression range collapses to about seven builds when `git bisect run` is wired to a script that returns the right exit codes. The binary search halves the range on every probe, so the number of builds is logarithmic in the commit count: roughly log2(400) ≈ 8.6, and with a clean skip policy the practical count lands at seven or eight. The work is in the script, not the search.

`git bisect run <cmd>` automates the good/bad decision by invoking a command at each checked-out commit and reading its exit status. Exit 0 means good, exit 1 means bad, and exit 125 means skip. Everything else aborts the bisect. Getting those three codes right, and handling build failures as skips rather than bads, is the whole discipline.

## What `git bisect run` actually does with the exit code

The subcommand is documented in `git-bisect(1)` as `git bisect run [--reset-when-found[=<where>]] <cmd> [<arg>…]`. After `git bisect start`, `git bisect bad`, and `git bisect good <rev>`, each subsequent `git bisect run` call checks out the midpoint commit, runs the command, and interprets the status:

| Exit status | Meaning to bisect | Effect on the search |
|---|---|---|
| 0 | good | Commit is excluded; search moves to the newer half |
| 1–127 (except 125) | bad | Commit is included; search moves to the older half |
| 125 | skip | Commit is excluded from the candidate set but does not narrow the range |
| 126 | abort | Command found but not executable; bisect stops |
| 127 | abort | Command not found; bisect stops |
| ≥128 or signal | abort | Treated as a fatal error, bisect stops |

The 125 convention exists precisely for the case where a commit cannot be tested: it does not build, its dependencies are missing, or the test harness itself is broken at that revision. Marking such a commit "bad" would be a lie, because the regression may not be present at all. Marking it "good" is also a lie. Skip tells bisect to leave that commit out of the candidate set and continue.

The man page also notes that `git bisect run` will not work if the working tree has local modifications, because the checkout between steps would clobber them. The script must operate on a clean tree.

## Writing the run script

The script has one job: build the commit, run the specific test that distinguishes good from bad, and translate the outcome into 0, 1, or 125. A minimal version for a C project using `make`:

```bash
#!/usr/bin/env bash
# bisect-run.sh — exit 0 = good, 1 = bad, 125 = skip
set -u

# Build the current checkout. A build failure is a skip, not a bad.
if ! make -j"$(nproc)" >/tmp/bisect-build.log 2>&1; then
    echo "build failed at $(git rev-parse --short HEAD) — skipping" >&2
    exit 125
fi

# Run the specific test. Only this test decides good vs bad.
if ./tests/run-regression-test.sh >/tmp/bisect-test.log 2>&1; then
    exit 0
else
    exit 1
fi
```

Two design points matter. First, the build failure path exits 125, not 1. Second, the test invocation is narrow. Running the full suite at every midpoint is slow and can surface unrelated flakiness that turns a clean bisect into a noisy one. The regression under investigation should be pinned to one test or one small group.

For projects where the build is expensive, a [build cache](/posts/dacf1510/) keyed on `git rev-parse HEAD` avoids rebuilding identical trees. The script can check the cache, restore if present, and only invoke the compiler on a miss.

## Driving the bisect

The full session, from a known-good tag to a known-bad HEAD:

```bash
git bisect start
git bisect bad HEAD
git bisect good v2.6.13-rc2
git bisect run ./bisect-run.sh
```

After the first `bad` and `good` are set, git prints the midpoint and the estimated number of remaining steps. For a 400-commit range, the first message reads roughly `Bisecting: 199 revisions left to test after this (roughly 8 steps)`. Each `run` invocation consumes one step. When the search concludes, git prints the first bad commit and the bisect log. `git bisect log` dumps the full transcript, which can be replayed later with `git bisect replay <logfile>` — useful for reproducing the search on another machine or in CI.

`git bisect reset` returns the tree to the original HEAD. Without it, the repository stays on the last tested commit.

## Why skips keep the result honest

Consider a range where five of the 400 commits fail to compile because of an unrelated toolchain change that was later reverted. If the script exits 1 on those build failures, bisect treats each as a bad commit and the reported "first bad commit" will be one of the broken builds, not the actual regression. The result looks plausible and is wrong.

With exit 125, bisect removes those commits from the candidate set and continues. The final answer is the first commit where the test genuinely fails and the build genuinely succeeds. The trade-off is that skips do not narrow the range as efficiently as a good/bad answer, so a range with many skips can require a few extra steps. In practice, a handful of skips in a 400-commit range adds at most one or two builds.

The man page warns that when skips are involved, the result may be a range rather than a single commit, because bisect cannot always distinguish between adjacent commits where one is skipped. The output in that case names the range explicitly.

## Timings: 400 commits to seven builds

The arithmetic is straightforward. Each good/bad answer halves the remaining candidate set. Starting from 400:

| Step | Commits remaining | Build time (typical) | Cumulative |
|---|---|---|---|
| 1 | 199 | 90 s | 1 m 30 s |
| 2 | 99 | 90 s | 3 m 00 s |
| 3 | 49 | 90 s | 4 m 30 s |
| 4 | 24 | 90 s | 6 m 00 s |
| 5 | 11 | 90 s | 7 m 30 s |
| 6 | 5 | 90 s | 9 m 00 s |
| 7 | 2 | 90 s | 10 m 30 s |
| 8 | 0 (resolved) | — | 10 m 30 s |

Build times vary by project; 90 seconds is a plausible figure for a mid-sized C or Rust project on a laptop. The point is the shape: eight builds, not four hundred. A manual bisect with a human deciding at each step takes the same number of builds but adds minutes of context-switching per step. The script removes that overhead entirely.

## Pitfalls and how to diagnose them

**Exit 125 leaking from a tool.** Some test runners and build tools return 125 for their own reasons. If the script calls `make` and `make` returns 125, bisect will skip a commit that should have been tested. Diagnose by wrapping the build in an explicit `if` and mapping its status to 0/1/125 deliberately, as in the script above.

**Dirty working tree.** `git bisect run` refuses to proceed if the tree has uncommitted changes. `git status --porcelain` should be empty before starting. Build artefacts in the tree are the usual culprit; add them to `.gitignore` or build out-of-tree.

**Test flakiness.** A test that fails intermittently will produce a wrong first-bad-commit. Run the test a few times in the script and require a consistent result before exiting 1, or fix the flake first. A bisect that reports a commit unrelated to the regression wastes more time than the flake would have.

**Submodules and vendored dependencies.** If the build depends on submodule state, the checkout between steps may leave submodules at stale revisions. Run `git submodule update --init --recursive` inside the script before building, and treat its failure as 125.

**Long builds with no cache.** A 20-minute build makes the whole bisect take nearly three hours. Cache build outputs keyed on the commit hash, or use `ccache`/`sccache` so unchanged translation units are not recompiled.

**Aborting on signal.** If the test process is killed (OOM, timeout), the exit status is ≥128 and bisect aborts. Wrap the test in `timeout` and map a timeout to 125 rather than letting it kill the session.

## FAQ

**What is the difference between exit 1 and exit 125 in `git bisect run`?**

Exit 1 tells bisect the commit is bad and should be included in the search for the first bad commit. Exit 125 tells bisect the commit cannot be tested and should be excluded from the candidate set without narrowing the range. Use 125 for build failures, missing dependencies, and broken harnesses; use 1 only when the test genuinely fails.

**Can `git bisect run` be used with a script that takes arguments?**

Yes. The syntax is `git bisect run <cmd> [<arg>…]`, so `git bisect run ./bisect-run.sh --test regression-42` passes `--test regression-42` to the script. The script is responsible for parsing them.

**What happens if the script returns an exit code other than 0, 1, or 125?**

Bisect aborts. Exit 126 means the command was found but not executable; 127 means it was not found; anything ≥128 or a terminating signal is treated as a fatal error. The session can be resumed with `git bisect run` after fixing the script, or restarted with `git bisect reset`.

**How many builds does a bisect of 400 commits require?**

Roughly log2(400) ≈ 8.6 steps, so eight or nine builds in the worst case, and typically seven or eight when the search resolves cleanly. Skips add steps but do not change the order of magnitude.

**Can the bisect log be replayed on another machine?**

Yes. `git bisect log` writes the full transcript of the session, and `git bisect replay <logfile>` re-runs it against the same repository. This is useful for reproducing a search in CI or on a faster build host.

**Does `git bisect run` work with `--first-parent` or custom terms?**

Yes. `git bisect start` accepts `--first-parent` to restrict the search to the first-parent history, and `--term-(bad|new)=<term>` and `--term-(good|old)=<term>` to rename the good and bad labels. The exit-code contract of `run` is unchanged.

## Sources

- [Git - git-bisect Documentation](https://git-scm.com/docs/git-bisect)
- [Git - git-bisect-lk2009 Documentation](https://git-scm.com/docs/git-bisect-lk2009)
- [Git - Debugging with Git](https://git-scm.com/book/en/v2/Git-Tools-Debugging-with-Git)