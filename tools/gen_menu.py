#!/usr/bin/env python3
"""Regenerate the `menu:` block in _config.butterfly.yml from the real category tree.

Why this exists rather than a Hexo filter: theme/layout/includes/header/nav.pug
renders the menu via `partial('includes/header/menu_item', {}, {cache: true})`.
Mutating `theme.config.menu` from a `before_generate` filter therefore produced
stale output — every entry rendered as a flat leaf link with no dropdowns, and the
label/icon split never ran. Writing the block into the config file before Hexo
starts sidesteps the cache entirely.

Menu entries that point at a category with no posts are omitted, so the nav can
never contain a 404.
"""
import os, re, sys

SITE = "/root/enblog"
POSTS = os.path.join(SITE, "source", "_posts")
CFG = os.path.join(SITE, "_config.butterfly.yml")

# Display order for verticals; anything else falls to the end by post count.
ORDER = ["AI", "Crypto & Web3", "Investing", "Hardware",
         "Servers & Network", "Software", "IT"]

ICONS = {
    "AI": "fa-solid fa-robot",
    "Crypto & Web3": "fa-solid fa-coins",
    "Investing": "fa-solid fa-chart-line",
    "Hardware": "fa-solid fa-microchip",
    "Servers & Network": "fa-solid fa-server",
    "Software": "fa-solid fa-code",
    "IT": "fa-solid fa-briefcase",
}

SUBTITLE_ICON = "fa-solid fa-folder"
DROPDOWN_MIN = 2      # a one-item dropdown looks broken; render it as a link
MAX_LABEL = 16        # keep the nav inside its width budget on a 1440px screen


def scan():
    """Return {(top, sub_or_None): post_count} from post front matter."""
    counts = {}
    for fn in os.listdir(POSTS):
        if not fn.endswith(".md"):
            continue
        raw = open(os.path.join(POSTS, fn), encoding="utf-8").read().lstrip("\ufeff")
        m = re.match(r"^---\r?\n([\s\S]*?)\r?\n---", raw)
        if not m:
            continue
        cm = re.search(r"^categories:\s*\n((?:[ \t]*-.*\n?)+)", m.group(1), re.M)
        if not cm:
            continue
        cats = [x.strip().lstrip("-").strip().strip("\"'")
                for x in cm.group(1).splitlines() if x.strip()]
        if not cats:
            continue
        top = cats[0]
        sub = cats[1] if len(cats) > 1 else None
        counts[(top, None)] = counts.get((top, None), 0) + 1
        if sub:
            counts[(top, sub)] = counts.get((top, sub), 0) + 1
    return counts


def slug(name):
    """Category display name -> URL slug, matching category_map in _config.yml."""
    cfg = open(os.path.join(SITE, "_config.yml"), encoding="utf-8").read()
    m = re.search(r"^category_map:\s*\n((?:  .+\n)+)", cfg, re.M)
    mapping = {}
    if m:
        for line in m.group(1).splitlines():
            kv = re.match(r"\s+(.+?):\s*(\S+)\s*$", line)
            if kv:
                mapping[kv.group(1).strip().strip("\"'")] = kv.group(2).strip()
    return mapping.get(name) or re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def build(counts):
    tops = {}
    for (top, sub), n in counts.items():
        tops.setdefault(top, {"total": 0, "subs": {}})
        if sub is None:
            tops[top]["total"] = n
        else:
            tops[top]["subs"][sub] = n
            tops[top]["total"] = max(tops[top]["total"], n)

    live = {t: v for t, v in tops.items() if v["total"] > 0}
    ranked = sorted(live.items(),
                    key=lambda kv: (ORDER.index(kv[0]) if kv[0] in ORDER else 99,
                                    -kv[1]["total"]))

    lines = ["menu:"]
    for top, info in ranked:
        icon = ICONS.get(top, SUBTITLE_ICON)
        subs = sorted(info["subs"].items(), key=lambda kv: -kv[1])
        if len(subs) >= DROPDOWN_MIN:
            # Group label is `Label||icon||class`; the theme compares class === 'hide'
            # exactly, so a trailing colon here silently disables the class.
            lines.append(f"  {top}||{icon}||hide:")
            for sub, n in subs:
                if n <= 0:
                    continue
                # No icon on sub-items: a folder glyph on every child added noise
                # without adding meaning — they are all categories, and the parent
                # already carries one. The value is just the URL.
                lines.append(f"    {sub}: /categories/{slug(top)}/{slug(sub)}/")
        else:
            # Leaf form puts the icon in the VALUE: the theme splits the value into
            # [link, icon]. Putting it in the key printed the raw `||fa-...` text as
            # the visible label and widened the nav into mobile layout.
            lines.append(f"  {top}: /categories/{slug(top)}/||{icon}")

    lines.append("  Deals: /deals/||fa-solid fa-tags")
    lines.append("  About: /about/||fa-solid fa-user")
    return "\n".join(lines) + "\n"


def main():
    counts = scan()
    block = build(counts)
    src = open(CFG, encoding="utf-8").read()

    start = src.find("menu:\n")
    if start < 0:
        print("no menu: block found in config")
        return 1
    m = re.search(r"\n(?=[a-z_]+:)", src[start + 6:])
    end = start + 6 + (m.start() if m else len(src[start + 6:]))

    new = src[:start] + block + src[end:]
    if new == src:
        print("menu unchanged")
        return 0
    open(CFG, "w", encoding="utf-8").write(new)

    tops = block.count("\n  ") - block.count("\n    ")
    print(f"menu rewritten: {tops} top-level entries")
    for line in block.splitlines()[1:]:
        print("  " + line.strip())
    return 0


if __name__ == "__main__":
    sys.exit(main())
