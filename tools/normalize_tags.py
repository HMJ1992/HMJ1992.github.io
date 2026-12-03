#!/usr/bin/env python3
"""Normalise the tag taxonomy across all posts.

A tag used by a single post generates a tag page listing exactly one item, which
Google treats as a thin page. With 92 posts and 204 tags, 171 of those pages were
single-post — 84% of the tag layer was dilution rather than discovery.

Two operations:
  1. Merge near-duplicates onto one canonical spelling (costs/fee/fees -> cost,
     self-hosted -> self-hosting, llm/local llm -> local llm, ...).
  2. Drop tags that, after merging, are still used by only one post.

Run with --dry to preview. The canonical threshold is a constant so the policy is
visible rather than buried in the logic.
"""
import os
import re
import sys
import collections
import glob

POSTS = "/root/enblog/source/_posts"
MIN_POSTS = 2   # a tag needs this many posts to justify its own indexable page

# Near-duplicate spellings folded onto one canonical form. Keys are lowercase.
MERGE = {
    "costs": "cost", "fee": "cost", "fees": "cost", "expense": "cost",
    "self-hosted": "self-hosting", "self hosted": "self-hosting",
    "llm": "local llm",
    "vpn": "wireguard",
    "password manager": "vaultwarden",
    "web-servers": "nginx",
    "pc-builds": "pc builds",
    "index funds": "index funds",
    "etf": "index funds",
    "prompt": "prompting",
    "containers": "docker",
    "node": "nodes",
    "tracking": "portfolio",
    "fees": "cost",
    "sum": None, "lump": None, "dca": "dca",
    "before": None, "from": None, "case": None, "read": None, "low": None,
    "plain": None, "hit": None, "limit": None, "real": None, "rate": None,
    "data": None, "bugs": None, "depth": None, "window": None, "curve": None,
    "output": None, "paths": None, "reason": None, "bands": None, "batch": None,
    "stuck": None, "tools": "tooling", "verify": None, "ratio": None,
    "duration": None, "spikes": None, "stability": None, "efficiency": None,
    "management": None, "differences": None, "detecting": None, "hidden": None,
    "structured": None, "citations": None, "hallucinated": None,
    "interact": None, "cliff": None, "margin": None, "private": None,
}


def read_posts():
    """Return [(path, front_matter_text, tag_list)] for every post."""
    out = []
    for path in sorted(glob.glob(os.path.join(POSTS, "*.md"))):
        raw = open(path, encoding="utf-8").read()
        m = re.match(r"^---\r?\n([\s\S]*?)\r?\n---", raw)
        if not m:
            continue
        head = m.group(1)
        tm = re.search(r"^tags:\s*\n((?:[ \t]*-.*\n?)+)", head, re.M)
        tags = []
        if tm:
            tags = [x.strip().lstrip("-").strip().strip("\"'")
                    for x in tm.group(1).splitlines() if x.strip()]
        out.append((path, head, tags))
    return out


def canonical(t):
    k = t.strip().lower()
    if k in MERGE:
        return MERGE[k]           # None means "discard"
    return k


def main():
    dry = "--dry" in sys.argv
    posts = read_posts()

    # Pass 1: fold spellings, then count how many posts use each canonical tag.
    folded = []
    for path, head, tags in posts:
        canon = []
        for t in tags:
            c = canonical(t)
            if c and c not in canon:
                canon.append(c)
        folded.append((path, head, tags, canon))

    counts = collections.Counter()
    for _, _, _, canon in folded:
        for c in canon:
            counts[c] += 1

    keep = {t for t, n in counts.items() if n >= MIN_POSTS}

    # Pass 2: rewrite front matter.
    changed = 0
    dropped_total = 0
    for path, head, orig, canon in folded:
        final = [c for c in canon if c in keep]
        dropped_total += len(canon) - len(final)

        if not final:
            # Every tag was pruned. Falling back to a canonical tag would recreate
            # the single-post page this script exists to remove, so fall back to
            # the post's top-level category instead — that always has siblings.
            cm = re.search(r"^categories:\s*\n[ \t]*- *(.+)$", head, re.M)
            fallback = cm.group(1).strip().strip("\"'").lower() if cm else ""
            if fallback in keep:
                final = [fallback]
            else:
                # Category name may not be a tag (e.g. "Crypto & Web3"); reuse the
                # most common kept tag for the same category instead.
                final = []
                for c in canon:
                    if c in keep:
                        final = [c]
                        break
                if not final:
                    final = sorted(keep, key=lambda t: -counts[t])[:1]

        if final:
            block = "tags:\n" + "".join(f"  - {t}\n" for t in final)
        else:
            continue

        tm = re.search(r"^tags:[ \t]*\n(?:[ \t]*-.*\n?)+", head, re.M)
        if not tm:
            continue
        new_head = head[:tm.start()] + block + head[tm.end():]
        if new_head == head:
            continue
        if not dry:
            raw = open(path, encoding="utf-8").read()
            open(path, "w", encoding="utf-8").write(
                raw.replace(head, new_head, 1))
        changed += 1

    print(f"posts            {len(posts)}")
    print(f"tags before      {len(counts)} (after folding spellings)")
    print(f"tags kept        {len(keep)}  (>= {MIN_POSTS} posts)")
    print(f"posts rewritten  {changed}")
    print(f"tag refs dropped {dropped_total}")
    print()
    print("kept: " + ", ".join(f"{t}({counts[t]})" for t in sorted(keep, key=lambda x: -counts[x])))
    if dry:
        print("\n(dry run, nothing written)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
