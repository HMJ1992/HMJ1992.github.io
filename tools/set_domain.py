#!/usr/bin/env python3
"""Switch the site's canonical domain in one shot.

The domain appears in more places than is comfortable: Hexo's url/permalink
config, the CNAME file GitHub Pages reads, the sitemap and feed generators,
hardcoded absolute URLs in the structured-data scripts, robots.txt, and the
IndexNow key host. Missing one leaves the site emitting mixed canonicals, which
is worse than not switching at all.

Usage:
  set_domain.py --domain example.com            # apply
  set_domain.py --domain example.com --check    # show what would change
  set_domain.py --show                          # current domain
"""
import argparse, os, re, sys

SITE = "/root/enblog"

# Every file that carries the domain, with the pattern that identifies the spot.
TARGETS = [
    ("_config.yml", r"^url:\s*\S+$", "url: https://{d}"),
    ("scripts/seo-enhance.js", r"^const SITE = 'https?://[^']+';$", "const SITE = 'https://{d}';"),
    ("scripts/llms-txt.js", r"https?://hmj1992\.github\.io", None),
    ("source/robots.txt", r"^Sitemap:\s*\S+$", "Sitemap: https://{d}/sitemap.xml"),
]

INDEXNOW = "/root/.hermes/profiles/chengxuyuan/scripts/bytecraft_indexnow.py"


def current_domain():
    cfg = open(os.path.join(SITE, "_config.yml"), encoding="utf-8").read()
    m = re.search(r"^url:\s*https?://(\S+)", cfg, re.M)
    return m.group(1) if m else None


def apply(new, check_only):
    changed = []

    # 1. Hexo config
    p = os.path.join(SITE, "_config.yml")
    s = open(p, encoding="utf-8").read()
    s2 = re.sub(r"^url:\s*\S+$", f"url: https://{new}", s, count=1, flags=re.M)
    if s2 != s:
        changed.append(p)
        if not check_only:
            open(p, "w", encoding="utf-8").write(s2)

    # 2. structured data script
    p = os.path.join(SITE, "scripts/seo-enhance.js")
    s = open(p, encoding="utf-8").read()
    s2 = re.sub(r"^const SITE = 'https?://[^']+';$", f"const SITE = 'https://{new}';", s, count=1, flags=re.M)
    if s2 != s:
        changed.append(p)
        if not check_only:
            open(p, "w", encoding="utf-8").write(s2)

    # 3. llms.txt generator fallback url
    p = os.path.join(SITE, "scripts/llms-txt.js")
    s = open(p, encoding="utf-8").read()
    s2 = re.sub(r"https?://[a-z0-9.-]+\.(?:io|top|com|dev|org|net)(?=['\"])", f"https://{new}", s)
    if s2 != s:
        changed.append(p)
        if not check_only:
            open(p, "w", encoding="utf-8").write(s2)

    # 4. robots.txt
    p = os.path.join(SITE, "source/robots.txt")
    s = open(p, encoding="utf-8").read()
    s2 = re.sub(r"^Sitemap:\s*\S+$", f"Sitemap: https://{new}/sitemap.xml", s, count=1, flags=re.M)
    if s2 != s:
        changed.append(p)
        if not check_only:
            open(p, "w", encoding="utf-8").write(s2)

    # 5. CNAME — GitHub Pages custom domain. Remove it when going back to *.github.io.
    p = os.path.join(SITE, "source/CNAME")
    if new.endswith("github.io"):
        if os.path.exists(p):
            changed.append(p + " (removed)")
            if not check_only:
                os.remove(p)
    else:
        old = open(p, encoding="utf-8").read().strip() if os.path.exists(p) else None
        if old != new:
            changed.append(p)
            if not check_only:
                open(p, "w", encoding="utf-8").write(new + "\n")

    # 6. IndexNow host
    if os.path.exists(INDEXNOW):
        s = open(INDEXNOW, encoding="utf-8").read()
        s2 = re.sub(r'^HOST = "[^"]+"$', f'HOST = "{new}"', s, count=1, flags=re.M)
        if s2 != s:
            changed.append(INDEXNOW)
            if not check_only:
                open(INDEXNOW, "w", encoding="utf-8").write(s2)

    return changed


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--domain")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--show", action="store_true")
    a = ap.parse_args()

    if a.show or not a.domain:
        print("current:", current_domain())
        return 0

    new = a.domain.strip().lower()
    new = re.sub(r"^https?://", "", new).rstrip("/")
    if not re.fullmatch(r"[a-z0-9.-]+\.[a-z]{2,}", new):
        print(f"not a valid domain: {new}")
        return 2

    old = current_domain()
    print(f"{old}  ->  {new}")
    changed = apply(new, a.check)
    if not changed:
        print("nothing to change")
        return 0
    print(("would update" if a.check else "updated") + f" {len(changed)} file(s):")
    for c in changed:
        print("  " + c.replace("/root/", "~/"))
    if a.check:
        return 0

    print("\nnext:")
    print("  1. node node_modules/hexo/bin/hexo clean && node node_modules/hexo/bin/hexo generate")
    print("  2. node tools/seo-audit.js")
    print("  3. git add -A && git commit -m 'switch domain' && git push")
    if not new.endswith("github.io"):
        print(f"  4. Cloudflare: A records for @ -> 185.199.108-111.153, CNAME www -> {new}")
        print("  5. GitHub repo Settings > Pages > custom domain, enable HTTPS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
