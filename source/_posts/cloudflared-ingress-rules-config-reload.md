---
title: Writing cloudflared ingress rules that survive a config reload
date: 2026-12-20 05:41:05
updated: 2026-12-20 05:41:05
tags:
  - cost
categories:
  - Servers & Network
  - Cloudflare
keywords: cloudflare, cdn, dns, cloudflared ingress rules config reload
description: Ingress rules in cloudflared are evaluated top to bottom and the first match wins
cover: /img/covers/a118d5f2.webp
abbrlink: "a118d5f2"
---

Ingress rules in cloudflared are evaluated top to bottom and the first match wins, so a hostname rule placed after the catch-all is dead config — it will never be reached, and traffic for that hostname gets whatever the catch-all returns.

The catch-all is not optional. Any configuration file that contains an `ingress` list must end with a rule that has no `hostname` and no `path`, and that rule terminates evaluation. Everything above it is reachable; everything below it is not. The failure mode is quiet: `cloudflared` starts, the connector registers, the tunnel reports healthy, and one hostname returns 404 while the rest of the config works. Nothing in the logs points at the ordering mistake unless request logging is on.

## The precedence model, stated plainly

`cloudflared` does not score rules, rank them by specificity, or merge them. It walks the `ingress` array in file order and stops at the first rule whose conditions all match the incoming request. A rule's conditions are the keys it declares: `hostname`, `path`, or both. A rule with neither key matches everything.

That gives three practical consequences:

- **Order is the only priority mechanism.** There is no weight field, no `priority:` key, no implicit "most specific hostname wins."
- **A rule with both `hostname` and `path` is more restrictive than one with `hostname` alone**, so it must appear earlier if the narrower route is meant to win. Put `static.example.com` with a [path regex](/posts/374e2caf/) above the bare `static.example.com` rule, or the bare rule swallows everything.
- **The catch-all must be last.** The docs are explicit: configurations containing ingress rules "must always include a catch-all rule that concludes the file."

Wildcards follow the same first-match logic. `*.example.com` matches `alpha.example.com` and `beta.example.com`, but `cloudflared` does not support wildcards in the middle of a hostname — `test.*.example.com` is not valid. Because `*` is a single-label wildcard, a rule for `*.example.com` will not match `example.com` itself, so the apex needs its own rule above or below it depending on intent.

| Rule form | Matches | Typical placement |
|---|---|---|
| `hostname: app.example.com` + `path: \.(jpg\|png\|css\|js)$` | One host, static asset paths only | First — narrowest |
| `hostname: app.example.com` | Entire host, any path | After path-specific rules for the same host |
| `hostname: "*.example.com"` | Any single-label subdomain | After explicit subdomain rules |
| `service: http_status:404` (no keys) | Everything not already matched | Last, always |

The table is the whole mental model. Read top to bottom, it is also the order the file should be written in.

## A config that routes correctly

The documented example maps a hostname to a local service, adds a path-regex rule, adds a wildcard, and closes with a catch-all:

```yaml
tunnel: 6ff42ae2-765d-4adf-8112-31c55c1551ef
credentials-file: /root/.cloudflared/6ff42ae2-765d-4adf-8112-31c55c1551ef.json

ingress:
  # Rules map traffic from a hostname to a local service:
  - hostname: example.com
    service: https://localhost:8000
  # Rules can match the request's path to a regular expression:
  - hostname: static.example.com
    path: \.(jpg|png|css|js)$
    service: https://localhost:8001
  # Rules can match the request's hostname to a wildcard character:
  - hostname: "*.example.com"
    service: https://localhost:8002
  # An example of a catch-all rule:
  - service: https://localhost:8003
```

Note what the ordering buys here. `static.example.com/data.js` hits the second rule because the path regex matches and that rule comes before the wildcard. `static.example.com/index.html` falls through the path rule — the regex is anchored to those four extensions — and lands on the wildcard, which sends it to port 8002. That may or may not be intended, but it is deterministic, and it is visible from the file.

The catch-all in this example points at a live origin rather than returning a status. Both are legal. `service: http_status:404` is the safer default for a published application because an unmatched hostname gets an explicit 404 instead of being proxied to whatever is listening on the fallback port.

Services are not limited to HTTP. The same `ingress` list can carry `ssh://localhost:22`, arbitrary TCP, Unix sockets, or the built-in `hello_world` test server, and `http_status:` can return any status code. That matters for ordering too: an SSH rule keyed on `gitlab-ssh.widgetcorp.tech` is just another entry in the same array and obeys the same first-match rule.

## Validate before you restart

The expensive mistake is editing the config, [restarting the connector](/posts/7d141026/), and discovering the ordering problem from a user report. `cloudflared` ships validation and route-testing commands that catch this before the restart.

Validate the file's structure and rule syntax:

```bash
cloudflared tunnel ingress validate --config /etc/cloudflared/config.yml
```

This checks that the ingress list parses, that the catch-all is present and terminal, and that the rules are well-formed. It does not tell you which rule a given URL will hit.

For that, use the route test subcommand, which reports the rule `cloudflared` would select for a URL without sending any traffic:

```bash
cloudflared tunnel ingress rule https://static.example.com/data.js \
  --config /etc/cloudflared/config.yml
```

Run it once per hostname and path shape in the config — the apex, each explicit subdomain, a path that should hit a regex rule, a path that should fall through, and a hostname that should hit the catch-all. If the reported rule is not the one intended, the file order is wrong, and the fix is a cut-and-paste, not a debugging session.

Two more commands belong in the same pre-restart checklist. `cloudflared tunnel info <NAME or UUID>` shows the active connectors for the tunnel, which confirms whether a restart actually replaced the running process or left an old replica attached. `cloudflared tunnel route dns` is what creates the CNAME pointing a hostname at the tunnel; a correct ingress rule for a hostname with no DNS record routes nothing, and the symptom looks identical to a blackholed rule.

## Path normalization changes which rule matches

From `cloudflared` 2026.10.0 onward, URLs can be normalized before ingress matching. Normalization removes dot segments (`.` and `..`) per RFC 3986, converts backslashes to forward slashes, and merges repeated slashes. From 2026.11.0 it also strips semicolon-delimited path parameters for matching purposes.

The critical detail: normalization affects only the path used for *matching*. The path sent to the origin is unchanged.

| Incoming path | Path used for ingress matching | Path sent to origin |
|---|---|---|
| `/hello/../path` | `/path` | `/hello/../path` |
| `/hello//path` | `/hello/path` | `/hello//path` |
| `/hello\path` | `/hello/path` | `/hello\path` |

This matters because a path regex written against the raw request may stop matching once normalization is on. A rule keyed on `\/hello\/\/path` will never fire if the matcher sees `/hello/path`. Normalization is off by default in 2026.10.0 and 2026.11.0 and is enabled with `--disable-path-normalization=false` before `run`. Configurations without rules requiring Access JWT validation are unaffected, but any config with path regexes and Access in front of it should be tested against both settings before the default changes.

## Pitfalls and how to diagnose them

**Hostname rule below the catch-all.** The single most common ordering bug. Symptom: one hostname returns the catch-all's status (usually 404) while every other route works, and the connector logs show no error. Diagnosis: `cloudflared tunnel ingress rule <url>` reports the catch-all for a URL you expect to match a specific rule. Fix: move the catch-all to the last line of the `ingress` array.

**Missing catch-all.** `cloudflared tunnel ingress validate` fails, and the connector refuses to start with a config error. This one is loud — it is the ordering bugs that are quiet.

**Path rule after the bare hostname rule for the same host.** The bare `hostname:` rule matches every path on that host, so the regex rule below it is unreachable. Diagnosis: route-test a URL that should hit the regex and confirm which rule is selected. Fix: reorder so the path-constrained rule precedes the host-wide rule.

**Wildcard assumed to cover the apex.** `*.example.com` does not match `example.com`. A request to the apex falls to the catch-all. Diagnosis: route-test the apex explicitly. Fix: add an explicit `hostname: example.com` rule.

**DNS not pointed at the tunnel.** The ingress rule is correct and ordered correctly, but no CNAME exists for the hostname, so requests never reach the tunnel. Diagnosis: `cloudflared tunnel route dns` output or the DNS record itself; `cloudflared tunnel info` confirms the connector is up, which rules out the tunnel side. Fix: create the route.

**Stale connector after a config edit.** The file is fixed but the running process still holds the old config, or an old replica is still attached. Diagnosis: `cloudflared tunnel info <NAME or UUID>` lists connectors; compare against what should be running. Fix: restart cleanly, and use `cloudflared tunnel cleanup` if a previous process was killed without a graceful shutdown and left connections behind.

**Path regex silently broken by normalization.** A rule that matched before an upgrade stops matching. Diagnosis: compare the incoming path against the normalized path in the table above, and test with normalization both on and off. Fix: rewrite the regex against the normalized form, or pin the normalization flag until the config is updated.

## FAQ

**Does cloudflared pick the most specific ingress rule automatically?**

No. There is no specificity ranking. Rules are evaluated in file order and the first rule whose declared keys all match wins. A rule with both `hostname` and `path` beats a hostname-only rule only because it is written earlier in the array, not because it is narrower.

**What happens if the ingress list has no catch-all rule?**

The configuration is invalid. The documentation states that configs containing ingress rules must always end with a catch-all, and `cloudflared tunnel ingress validate` will reject a file that omits it. The connector will not run with that config.

**Can the catch-all return something other than 404?**

Yes. `service: http_status:<code>` returns any status code, and the catch-all can also point at a live origin such as `https://localhost:8003`. Returning an explicit 404 is the safer default for published applications because unmatched hostnames fail visibly instead of being proxied to a fallback service.

**How do I check which rule a URL will hit without restarting the tunnel?**

Use `cloudflared tunnel ingress rule <url> --config <path>`. It reports the selected rule for that URL against the config file on disk, with no traffic sent and no connector restart. Pair it with `cloudflared tunnel ingress validate` to confirm the file is structurally sound first.

**Does a wildcard hostname like `*.example.com` match the apex domain?**

No. The wildcard covers a single subdomain label, so `alpha.example.com` matches and `example.com` does not. Wildcards in the middle of a hostname, such as `test.*.example.com`, are not supported at all. The apex needs its own rule.

**Why did a path regex rule stop matching after an upgrade?**

Path normalization, available from 2026.10.0 and extended in 2026.11.0, changes the path used for matching — dot segments removed, backslashes converted, repeated slashes merged, and from 2026.11.0 semicolon parameters stripped — while the path sent to the origin stays as received. A regex written against the raw path can stop matching the normalized one. Test with `--disable-path-normalization=false` and rewrite the regex against the normalized form.

## Sources

- [Configuration file · Cloudflare One docs](https://developers.cloudflare.com/cloudflare-one/connections/connect-networks/configure-tunnels/local-management/configuration-file/)
- [Useful commands · Cloudflare One docs](https://developers.cloudflare.com/cloudflare-one/connections/connect-networks/configure-tunnels/local-management/tunnel-useful-commands/)
- [cloudflare/cloudflared on GitHub](https://github.com/cloudflare/cloudflared)