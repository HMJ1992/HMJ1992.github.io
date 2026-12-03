---
title: "Monitoring a Homelab With node_exporter and Grafana"
date: 2026-12-04 04:06:03
updated: 2026-12-04 04:06:03
tags:
  - prometheus
  - node
  - exporter
categories:
  - Self-Hosted
keywords: "prometheus, node, exporter, monitoring a homelab with node exporter and grafana"
description: "Node_exporter plus Prometheus plus Grafana gives real alerting on temperatures, SMART, disk fill and service state for about 200 MB of RAM. The value…"
cover: /img/covers/593b9375.webp
abbrlink: 593b9375
---
**Bottom line:** Node_exporter plus Prometheus plus Grafana gives real alerting on temperatures, SMART, disk fill and service state for about 200 MB of RAM. The value is not the graphs — it is the alert rules, so write those first and treat the dashboards as debugging aids.

## Components

- `node_exporter` per host, 9100
- `smartctl_exporter` for drive attributes
- Prometheus scraping every 15 s, 30-day retention
- Alertmanager routing to a chat webhook
- Grafana for read-only debugging views

## The rules worth writing

```yaml
- alert: DiskWillFillIn4Days
  expr: predict_linear(node_filesystem_avail_bytes{mountpoint="/"} [6h], 4*86400) < 0
  for: 1h
- alert: DriveTempHigh
  expr: smartctl_device_temperature > 50
  for: 15m
- alert: ServiceDown
  expr: up{job="node"} == 0
  for: 3m
- alert: MemoryPressure
  expr: node_memory_MemAvailable_bytes / node_memory_MemTotal_bytes < 0.08
  for: 10m
```

`predict_linear` on the *available bytes* is the one people skip and the one that prevents the outage: it fires on trend, days before the disk is full.

## SMART specifically

`node_exporter --collector.textfile.directory` plus a `smartctl -a` cron writing a `.prom` file. Watch `Reallocated_Sector_Ct`, `Media_Wearout_Indication` and `Temperature_Celsius` — a nonzero reallocated count that grows is a failing disk regardless of what the overall SMART verdict says.

## Retention and cardinality

Do not keep raw per-core CPU series for 30 days; drop them with `metric_relabel_configs` and keep aggregates. A homelab Prometheus that hits 40 GB is a configuration problem.

## Alert fatigue control

Every rule needs `for:` so a blip does not page. Route warnings to a muted channel and only criticals to the phone. A rule that fires more than twice a week without action should be widened or deleted.

## Grafana as secondary

One dashboard per host with CPU, memory, disk trend, network and temperatures. Read it when an alert fires; do not monitor it as a primary surface.

## Operating notes

Write the alert rules first; the dashboards are for debugging after an alert fires.

```yaml
- alert: DiskWillFillIn4Days
  expr: predict_linear(node_filesystem_avail_bytes{mountpoint="/"}[6h], 4*86400) < 0
  for: 1h
- alert: DriveTempHigh
  expr: smartctl_device_temperature > 50
  for: 15m
```

`predict_linear` on available bytes fires on trend, days before the disk fills — the rule people skip.

## SMART

`--collector.textfile.directory` plus a `smartctl -a` cron writing `.prom`. Watch reallocated sectors, wear indication and temperature; a growing reallocated count is a failing disk regardless of the overall verdict.

## Cardinality

Drop per-core CPU series after 30 days with `metric_relabel_configs`; keep aggregates. A homelab Prometheus at 40 GB is a config problem.

## Fatigue control

Every rule needs `for:`. Warnings to a muted channel, criticals to the phone. A rule firing twice a week without action gets widened or deleted.
