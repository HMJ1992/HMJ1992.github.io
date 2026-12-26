---
title: "12 to 19% Slower Since 7.2: Finding the LLC Scheduling Regression on Your Own Machine"
date: 2026-12-13 10:05:08
updated: 2026-12-13 10:05:08
tags:
  - hardware
categories:
  - Hardware
keywords: "kernel, scheduler, performance, 12 to 19 slower since 7 2 finding the llc scheduling regression on you"
description: "The regression only appears when one last-level cache serves fewer than 32 CPUs. Read the number off your own machine before 7.4 stable lands"
cover: /img/covers/8930022d.webp
abbrlink: "8930022d"
---
*

A 12 to 19% regression that only appears when one last-level cache serves fewer than 32 CPUs, which describes every desktop and most small servers. It has been in the kernel since 7.2 and the fix lands in 7.4-rc7.

Phoronix reported on 13 December that tomorrow's [Linux 7.4-rc7 kernel](/posts/a814cda8/) carries a fix for a scheduler performance regression reported against small last-level cache systems. The bug report came from a 12-core Arm board, an Orange Pi 6, where CPU-bound multi-threaded work ran 12 to 19% slower than on 7.1 and earlier. [llama.cpp was among the affected workloads](/posts/4625b861/), which is how most people will meet this.

The cause is a change to idle-CPU selection introduced in commit 61ea17a63719, "sched/fair: Add SIS_UTIL support to select_idle_capacity()". The scheduler limits how many CPUs it scans when looking for an idle core, and the limit is derived from the size of the last-level cache. On a system with a large LLC the cap is generous. On a system with a small one it is not, and the scheduler stops looking early on a machine where looking further costs almost nothing.

## Is your machine in the window

The fix expands the scan depth so that systems with fewer than 32 CPUs per LLC behave as if they had 32. That single sentence splits the entire installed base.

| Machine class | Cores per LLC | In the affected window |
|---|---|---|
| Consumer desktop, 8 to 16 cores, one CCD | 8 to 16 | Yes |
| Ryzen with two CCDs, 6 to 8 cores each | 6 to 8 per CCD | Yes, each CCD is its own LLC domain |
| Small Arm SBC, 4 to 12 cores | 4 to 12 | Yes, this is where it was found |
| Mainstream Xeon, 20 to 32 cores per socket | 20 to 32 | Borderline |
| Large Xeon or EPYC with 32 or more per LLC | 32 or more | No |

Phoronix notes that Intel server parts typically run more than 23 CPUs per LLC while AMD parts sit below the 32-core threshold, so AMD servers may see a benefit too. An AMD engineer confirmed some wins from the patch in the mailing list thread. If you run a Ryzen box, a laptop, or an Arm board, you are in the first three rows.

## Read the number off your own machine

Do not guess at cores per LLC. The kernel tells you, per CPU, which siblings share each cache level.

```bash
# which CPUs share the last-level cache with CPU 0
cat /sys/devices/system/cpu/cpu0/cache/index3/shared_cpu_list
cat /sys/devices/system/cpu/cpu0/cache/index3/size

# count them, and compare with the total
nproc
for c in /sys/devices/system/cpu/cpu*/cache/index3/shared_cpu_list; do
  cat "$c"; echo
done | sort -u
```

If the first line prints something like `0-11`, that is 12 CPUs sharing one LLC and you are in the affected range. If it prints `0-7`, you have eight. If it prints a single number, you have a CPU whose LLC is not shared, which is unusual outside very small parts and worth investigating separately.

One trap: on some Arm systems and on kernels with certain topology descriptions, `index3` is missing and you need to check `index2` instead. Confirm which index holds the shared cache before you conclude anything.

## Measuring the regression instead of trusting the report

The reported 12 to 19% is a measurement on one board with one workload. Your number will be different, and the only way to know whether the fix matters to you is to measure the same workload before and after.

The workload shape that triggers this is CPU-bound, multi-threaded, and frequently waking threads that have work to do. That last part is why llama.cpp shows up: it has worker threads that spin, sleep, and get rescheduled constantly, and each wakeup goes through the idle-selection path.

```bash
# a fixed-work CPU-bound loop, one process per core, timed
CORES=$(nproc)
cat > /tmp/load.sh <<'EOF'
#!/bin/sh
n=0; i=0
while [ $i -lt 4000000 ]; do n=$(( (n*1103515245 + 12345) & 0x7fffffff )); i=$((i+1)); done
echo $n
EOF
chmod +x /tmp/load.sh

for run in 1 2 3; do
  /usr/bin/time -f "run $run: %e s wall, %P cpu" \
    sh -c "for i in \$(seq $CORES); do /tmp/load.sh & done; wait" 2>&1
done
```

Three runs, same kernel, take the median. Then boot 7.4-rc7, or apply the back-ported patch to 7.3, and repeat with the machine otherwise identical: same governor set to `performance`, no other load, same thermal state. A 12% difference is well above run-to-run noise on a quiet box and well below it on a laptop that is thermally throttling, so pin the governor first.

For a more direct signal, watch the scheduler counters rather than the wall clock.

```bash
perf stat -e sched:sched_migrate_task,sched:sched_wakeup -a -- sleep 10
```

Migration counts moving without throughput moving is the fingerprint of a scheduler making worse placement decisions, and it is visible even when the wall-clock difference is inside your noise band.

One measurement trap worth naming before you spend a weekend on this. The regression is in idle-CPU selection, so it only shows up when the machine has idle CPUs to select between and threads that keep waking. A workload that saturates every core with a single process per core, each in a long uninterruptible compute loop, will barely move, because the scheduler makes its placement decision once and then stops being involved. The workloads that move are the ones with more runnable threads than cores, or with threads that block and wake: inference servers, build systems with many short-lived jobs, and anything with a thread pool larger than the core count. If your benchmark is `sysbench cpu` with one thread per core, you may measure a clean zero and conclude the regression does not exist.

## What to do before 7.4 stable lands

Phoronix expects 7.4 stable around 20 December, and the fix is being back-ported to 7.3, so the practical question is whether to wait, patch, or downgrade.

If you are on 7.2 or 7.3 and running CPU-bound multi-threaded work on a machine in the first three rows of the table above, take the back-port rather than waiting. Two weeks of a 15% throughput loss on a box you pay for by the hour is a real number, and the patch is a scan-depth change, not a scheduler rewrite.

If you are on 7.1 or earlier and everything works, do not move to 7.3 for an unrelated reason without measuring first. The regression is silent. Nothing errors, nothing logs, the load average looks the same, and the only symptom is that the same job takes longer.

One thing to check before you conclude your distribution is safe: the fix has to reach you. A vendor kernel that back-ports scheduler changes on its own schedule can carry the regression without the fix, and a distribution that ships 7.3 will need the back-port pulled in separately. Check the kernel version string, not the distribution version, and check whether the scheduler fixes pull request is in the changelog. If it is not, the version number tells you nothing about which side of this you are on.

Write the number down now, on whatever kernel you are running today: the median of three runs of a fixed workload, with the core count and the LLC sibling list next to it. That is the baseline. When 7.4 lands, one command tells you whether the patch bought you anything, and if it did not, you have saved yourself from chasing a phantom on a machine that was never in the window.

## FAQ

**How do I know if my machine is affected by the LLC scheduling regression?**

Check how many CPUs share your last-level cache by reading `/sys/devices/system/cpu/cpu0/cache/index3/shared_cpu_list`. Systems with fewer than 32 CPUs per LLC are in the affected window. That covers consumer desktops with 8 to 16 cores, Ryzen chips with two CCDs at 6 to 8 cores each, and small Arm SBCs with 4 to 12 cores. On some Arm systems `index3` is missing and you check `index2` instead.

**Which kernel versions have the regression and which one fixes it?**

The regression has been in the kernel since 7.2, introduced by commit 61ea17a63719, "sched/fair: Add SIS_UTIL support to select_idle_capacity()". The fix lands in 7.4-rc7 and is being back-ported to 7.3. If you are on 7.1 or earlier you are not affected.

**Why does llama.cpp show the slowdown when other benchmarks don't?**

The regression is in idle-CPU selection, so it only appears when the machine has idle CPUs to choose between and threads that keep waking. llama.cpp has worker threads that spin, sleep, and get rescheduled constantly, and each wakeup goes through that path. A benchmark like `sysbench cpu` with one thread per core may measure a clean zero because the scheduler makes its placement decision once and stops being involved.

**How should I measure the regression on my own machine?**

Run a fixed CPU-bound workload with one process per core three times on the same kernel and take the median. Set the governor to `performance` and keep thermal state and other load identical. Then boot 7.4-rc7 or apply the back-ported patch to 7.3 and repeat. A 12% difference is well above run-to-run noise on a quiet box.

**Should I wait for 7.4 stable or patch now?**

If you run CPU-bound multi-threaded work on a machine in the affected window and are on 7.2 or 7.3, take the back-port rather than waiting. Phoronix expects 7.4 stable around 20 December, but two weeks of a 15% throughput loss is a real number. The patch is a scan-depth change, not a scheduler rewrite.

## Sources

- [Linux-Kernel Archive: Re: [REGRESSION] sched/fair: SIS_UTIL limit in select_idle](https://lkml.iu.edu/2611.3/04277.html)
- [sched/fair: allow disabling sched_balance_newidle with sched_relax_domain_level](https://lwn.net/Articles/972694/)
- [[v1] sched/fair: Revert max_newidle_lb_cost bump | Patchew](https://patchew.org/linux/20251203202933.826777-3-sashal@kernel.org/)
