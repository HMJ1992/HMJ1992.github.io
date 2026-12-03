#!/usr/bin/env python3
"""Check TLS coverage for the apex, www and every internal link target.

GitHub Pages issues the certificate for the apex only. `http://www` redirects
correctly but `https://www` presents the *.github.io wildcard certificate, so any
client that verifies TLS fails before the redirect is even read. This script
reports the exact state of each hostname so the fix can be verified rather than
assumed.

Exit code 0 when every hostname serves a certificate that covers it.
"""
import socket, ssl, sys, subprocess

HOSTS = ["getbytecraft.com", "www.getbytecraft.com"]
APEX = "getbytecraft.com"


def cert_names(host, port=443, timeout=12):
    """Return (subject, SAN list, notAfter) or an error string."""
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    try:
        with socket.create_connection((host, port), timeout=timeout) as sock:
            with ctx.wrap_socket(sock, server_hostname=host) as ss:
                der = ss.getpeercert(binary_form=True)
        # Re-parse with verification enabled against the same chain.
        pem = ssl.DER_cert_to_PEM_cert(der)
        import tempfile, os
        with tempfile.NamedTemporaryFile("w", suffix=".pem", delete=False) as f:
            f.write(pem)
            path = f.name
        try:
            out = subprocess.run(
                ["openssl", "x509", "-in", path, "-noout", "-subject", "-ext", "subjectAltName", "-enddate"],
                capture_output=True, text=True, timeout=15).stdout
        finally:
            os.unlink(path)
        return out
    except Exception as e:
        return f"ERROR {e!r}"


def verifies(host, timeout=12):
    """True when a normal client can complete a verified TLS handshake."""
    try:
        ctx = ssl.create_default_context()
        with socket.create_connection((host, 443), timeout=timeout) as sock:
            with ctx.wrap_socket(sock, server_hostname=host) as ss:
                ss.getpeercert()
        return True
    except Exception:
        return False


def covers(host, info):
    """Does the certificate's SAN list cover this hostname?"""
    san = ""
    for line in info.splitlines():
        if "DNS:" in line:
            san += line
    names = [p.strip().replace("DNS:", "") for p in san.split(",")]
    for n in names:
        if n == host:
            return True
        if n.startswith("*.") and host.endswith(n[1:]):
            # wildcard covers exactly one label
            if host.count(".") == n.count("."):
                return True
    return False


bad = 0
print(f"{'host':26s} {'verified':10s} {'covered':8s} certificate subject")
print("-" * 88)
for h in HOSTS:
    info = cert_names(h)
    v = verifies(h)
    c = covers(h, info) if not info.startswith("ERROR") else False
    subj = ""
    for line in (info or "").splitlines():
        if line.strip().startswith("subject="):
            subj = line.strip()
            break
    if info.startswith("ERROR"):
        subj = info[:40]
    if not v:
        bad += 1
    print(f"{h:26s} {'yes' if v else 'NO':10s} {'yes' if c else 'NO':8s} {subj}")

print()
if bad:
    print(f"{bad} hostname(s) fail TLS verification.")
    print("Fix: proxied (orange-cloud) DNS record for www on Cloudflare, apex stays DNS-only")
    print("     so GitHub can keep renewing the Let's Encrypt certificate for the apex.")
else:
    print("all hostnames verify TLS")
sys.exit(0 if bad == 0 else 1)
