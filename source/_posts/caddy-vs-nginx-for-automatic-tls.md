---
title: "Caddy vs Nginx for Automatic TLS"
date: 2026-12-04 03:31:03
updated: 2026-12-04 03:31:03
tags:
  - caddy
  - nginx
  - tls
categories:
  - Self-Hosted
keywords: "caddy, nginx, tls, caddy vs nginx for automatic tls"
description: "Caddy gets a valid certificate with three lines of config and renews it forever; Nginx needs certbot, a renewal hook, a reload path and a monitoring…"
cover: /img/covers/f60389bc.webp
abbrlink: f60389bc
---
**Bottom line:** Caddy gets a valid certificate with three lines of config and renews it forever; Nginx needs certbot, a renewal hook, a reload path and a monitoring check. Nginx wins on throughput and ecosystem breadth. For a personal site, the operational difference dominates.

## The two configurations

Caddy:

```
example.com {
    root * /var/www
    file_server
}
```

Nginx, plus certbot, plus a systemd timer, plus a deploy hook, plus `proxy_pass` care:

```nginx
server {
  listen 443 ssl;
  server_name example.com;
  ssl_certificate     /etc/letsencrypt/live/example.com/fullchain.pem;
  ssl_certificate_key /etc/letsencrypt/live/example.com/privkey.pem;
  location / { root /var/www; try_files $uri $uri/ =404; }
}
```

Caddy does ACME, HTTP-01/TLS-ALPN, renewal at 2/3 of lifetime, OCSP stapling, HTTP/3 and sane cipher defaults without any of it being written down.

## Where Nginx still wins

| Need | Winner |
|---|---|
| Raw request throughput | Nginx (~1.4×) |
| Third-party modules (ModSecurity, GeoIP) | Nginx |
| Existing team familiarity | Nginx |
| Per-location rate limiting | Nginx |
| Configuring from zero | Caddy |

Throughput at these scales rarely decides: both serve thousands of req/s on a $5 VPS and the application is the bottleneck.

## Renewal failure modes

Certbot's renewal succeeds but the running server keeps the old certificate in memory until reloaded. A missing `--deploy-hook "systemctl reload nginx"` means a green renew log and an expired certificate served 90 days later.

```bash
# the hook that is usually missing
certbot renew --deploy-hook "systemctl reload nginx"
```

Caddy reloads itself. There is no equivalent gap.

## Verification either way

```bash
echo | openssl s_client -connect example.com:443 -servername example.com 2>/dev/null \
  | openssl x509 -noout -dates
```

The `notAfter` value is the only certificate fact that matters. Check it monthly regardless of what the ACME client claims — and alert at 20 days remaining.

## Choosing

Personal site, homelab, small service: Caddy, and stop thinking about certificates. Anything needing WAF rules, complex rewrite chains or a module ecosystem: Nginx with certbot and the deploy hook. Running both is also legitimate — Caddy in front for TLS, Nginx behind for the rules.

## Operating notes

Personal site, homelab, small service: Caddy. Stop thinking about certificates — it does ACME, renewal at two-thirds lifetime and HTTP/3 with no config text.

```
example.com { root * /var/www  file_server }
```

## If you stay on Nginx

The missing piece is almost always the deploy hook. Renewal succeeds, the running server keeps the old certificate in memory, and the log is green for 90 days.

```bash
certbot renew --deploy-hook "systemctl reload nginx"
```

## Verify either way

```bash
echo | openssl s_client -connect example.com:443 -servername example.com 2>/dev/null | openssl x509 -noout -dates
```

`notAfter` is the only certificate fact that matters. Alert at 20 days remaining regardless of what the ACME client reports.

## Both is legitimate

Caddy in front for TLS, Nginx behind for WAF rules and rewrite chains. The split puts each tool where it is strongest.
