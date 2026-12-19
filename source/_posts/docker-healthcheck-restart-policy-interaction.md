---
title: How Docker Healthchecks and Restart Policies Interact
date: 2026-12-19 05:41:18
updated: 2026-12-19 05:41:18
tags:
  - docker
categories:
  - Servers & Network
  - Docker
keywords: docker, containers, compose, docker healthcheck restart policy interaction
description: The engine has two independent mechanisms. The healthcheck, defined in the Dockerfile HEALTHCHECK instruction or the Compose healthcheck block
cover: /img/covers/f13aeb0c.webp
abbrlink: "f13aeb0c"
---

A failing Docker healthcheck does not restart a container. The health status is metadata: Docker records it, `docker ps` displays it, and nothing in the engine acts on an `unhealthy` result unless something else is configured to act. That gap between "the probe says the app is broken" and "the container gets recycled" is where most production surprises live.

The engine has two independent mechanisms. The healthcheck, defined in the Dockerfile `HEALTHCHECK` instruction or the Compose `healthcheck` block, runs a command inside the container on an interval and records one of three states: `starting`, `healthy`, or `unhealthy`. The [restart policy](/posts/b4820271/), set with `--restart` or `restart:` in Compose, decides what the engine does when the container's main process exits. A healthcheck never causes a process exit. A restart policy never reads health status. They touch the same container and never talk to each other.

## What the healthcheck actually does

The `HEALTHCHECK` instruction takes a command, an interval, a timeout, a start period, and a retry count. The engine runs the command inside the container's namespace on the interval, marks the result, and after `retries` consecutive failures flips the status to `unhealthy`. The status is visible in `docker inspect` under `.State.Health.Status` and in `docker ps` under the `STATUS` column as `(healthy)` or `(unhealthy)`.

```dockerfile
HEALTHCHECK --interval=10s --timeout=3s --start-period=20s --retries=3 \
  CMD curl -fsS http://localhost:8080/healthz || exit 1
```

The exit code is the whole contract: `0` is healthy, `1` is unhealthy, `2` is reserved and treated as unhealthy. Anything the command prints is truncated and stored as the health log, capped at 4096 bytes. The `--start-period` is the important flag for slow-booting services: failures during the start period do not count toward the retry threshold, so a JVM that takes 40 seconds to open its port does not get marked unhealthy before it has had a chance.

Compose exposes the same fields under a service:

```yaml
services:
  api:
    image: registry.example/api:2.4.1
    healthcheck:
      test: ["CMD", "curl", "-fsS", "http://localhost:8080/healthz"]
      interval: 10s
      timeout: 3s
      retries: 3
      start_period: 20s
```

The `test` field accepts either a string (run through the shell) or an array (exec form, no shell). The array form is preferable because it avoids a shell dependency in minimal images.

## What the restart policy actually does

The restart policy is evaluated by the daemon when the container's PID 1 exits. The documented values are `no` (the default), `on-failure[:max-retries]`, `always`, and `unless-stopped`. `on-failure` restarts only on a non-zero exit code and honours an optional retry cap. `always` restarts regardless of exit code, including after a daemon restart. `unless-stopped` behaves like `always` except that a container explicitly stopped by an operator stays stopped across daemon restarts.

```bash
docker run -d --name api \
  --restart=on-failure:5 \
  --health-cmd='curl -fsS http://localhost:8080/healthz || exit 1' \
  --health-interval=10s \
  --health-retries=3 \
  registry.example/api:2.4.1
```

None of those flags reference health. The daemon's restart logic reads the exit status of the container process and the restart counter, nothing else. A container whose healthcheck has failed a hundred times but whose process is still running will sit there, `unhealthy`, indefinitely.

## The combinations, and what each one does

The behaviour depends on whether the main process exits and what the restart policy says. Health status only matters when a third party is watching it.

| Healthcheck | Restart policy | Main process exits | Result |
|---|---|---|---|
| Defined, failing | `no` | No | Container stays up, marked `unhealthy`, no restart |
| Defined, failing | `always` | No | Container stays up, marked `unhealthy`, no restart |
| Defined, failing | `on-failure` | No | Container stays up, marked `unhealthy`, no restart |
| Defined, failing | `always` | Yes, exit 0 | Restarted by policy, health irrelevant |
| Defined, failing | `on-failure` | Yes, exit 1 | Restarted up to the retry cap |
| Not defined | `always` | Yes, any code | Restarted by policy |
| Defined, failing | Swarm service | No | Task killed and rescheduled by the orchestrator |
| Defined, failing | Kubernetes probe | No | Kubelet restarts the container per `restartPolicy` |

The row that matters for most homelab and small-production setups is the first three: a healthcheck alone changes nothing about lifecycle. The orchestrator rows are different because Swarm and Kubernetes both read health signals and act on them. Swarm's task health check, when configured, will kill and reschedule a task that reports unhealthy. Kubernetes liveness probes restart the container when they fail, and readiness probes remove it from Service endpoints without restarting it. That is why the same image behaves differently under `docker run` and under `docker service create`.

## Making a healthcheck trigger a restart without an orchestrator

If the deployment target is plain Docker or Compose and the requirement is "recycle the container when the probe fails", the restart has to be driven externally. Two patterns work.

The first is `autoheal`, a small sidecar that watches the Docker event stream and restarts containers labelled for it. It reads health status events and issues a restart via the API.

```bash
docker run -d --name autoheal \
  --restart=always \
  -e AUTOHEAL_CONTAINER_LABEL=autoheal \
  -e AUTOHEAL_START_PERIOD=30 \
  -v /var/run/docker.sock:/var/run/docker.sock \
  willfarrell/autoheal
```

Containers opt in with `--label autoheal=true`. The sidecar needs access to the [Docker socket](/posts/044ff407/), which is root-equivalent on the host; treat that as a real privilege grant, not a convenience.

The second is a healthcheck command that exits the main process on failure, so the restart policy takes over. This is blunt but effective: if the probe fails, the container kills itself, and `--restart=always` brings it back. The command must signal PID 1 rather than exit, because the healthcheck runs in a child process.

```dockerfile
HEALTHCHECK --interval=15s --timeout=5s --retries=3 \
  CMD curl -fsS http://localhost:8080/healthz || kill -TERM 1
```

This couples the probe to the lifecycle, which is exactly what the engine does not do by default. It also means a transient probe failure during a GC pause or a slow dependency can take down a healthy process, so the retry count and interval need to be sized against the real failure modes.

## Pitfalls and how to diagnose them

**Assuming `unhealthy` means `restarting`.** Check `docker inspect --format '{{.State.Health.Status}} {{.RestartCount}}' <container>`. If the status is `unhealthy` and the restart count is unchanged, the policy is not involved and never will be.

**`on-failure` with a clean exit.** A process that crashes with exit 0, or is killed by a supervisor that exits cleanly, will not be restarted under `on-failure`. Use `always` or `unless-stopped` if the process is expected to run forever.

**Start period too short.** A service that needs 60 seconds to become ready with a 20-second start period and three retries at 10-second intervals will be marked unhealthy before it ever answers. Set `--start-period` above the observed boot time, then verify with `docker inspect` that the first `healthy` transition happens inside it.

**Healthcheck command not present in the image.** A `curl`-based probe on a distroless or scratch image fails every time with "executable file not found", which reads as an application failure. Use a probe binary that ships in the image, or add one.

**Compose `depends_on` without conditions.** `depends_on` alone only orders startup, not readiness. The `condition: service_healthy` form waits for the dependency's healthcheck to pass, which is the only case where a healthcheck gates anything in Compose.

**Swarm and Kubernetes behaving differently from `docker run`.** The same image with the same healthcheck will be recycled by Swarm or by a liveness probe but left alone by the engine. Confirm which scheduler is actually running the workload before debugging the probe.

## FAQ

**Does a failing healthcheck restart a container under the default restart policy?**

No. The default policy is `no`, and even with `always` or `on-failure` the engine never reads health status. Only an orchestrator or an external watcher acts on an `unhealthy` result.

**What is the difference between `always` and `unless-stopped`?**

Both restart the container on exit and after a daemon restart. `unless-stopped` additionally keeps a container that was explicitly stopped by an operator in the stopped state when the daemon comes back up; `always` restarts it regardless.

**How many failed probes before a container is marked unhealthy?**

The `--retries` value, defaulting to 3. Failures during the `--start-period` do not count toward that threshold.

**Can a healthcheck command restart the container itself?**

Only indirectly. The healthcheck runs as a child process, so it can signal PID 1 with `kill -TERM 1`, which causes the main process to exit and lets the restart policy take over. That is a deliberate coupling, not default behaviour.

**Does Docker Compose wait for a dependency to be healthy?**

Only with the long-form `depends_on` and `condition: service_healthy`. The short list form orders startup but does not wait for health.

**Why does the same image get restarted under Kubernetes but not under `docker run`?**

Kubernetes liveness probes are read by the kubelet, which restarts the container when they fail. The Docker engine has no equivalent component; under plain `docker run` the health status is recorded and displayed but never acted on.

## Sources

- [Dockerfile reference: HEALTHCHECK](https://docs.docker.com/reference/dockerfile/#healthcheck)
- [Start containers automatically](https://docs.docker.com/engine/containers/start-containers-automatically/)
- [Define services in Docker Compose: healthcheck](https://docs.docker.com/reference/compose-file/services/#healthcheck)