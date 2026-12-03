#!/usr/bin/env python3
"""Strip the duplicated tail that the one-shot batch generator appended.

Those posts take the shape:

    ## <topic section>   ... real content, tables, code ...
    ...
    ## Operating notes  <- start of a condensed restatement
    ## <same headings as above>
    ## Verify

Everything from `## Operating notes` onwards repeats the body in shorter form:
same conclusions, same code blocks, near-identical prose. Readers notice, and
Google's helpful-content signals treat restatement as padding.

This removes that tail. It is conservative on purpose:
  * only fires when a section from the tail duplicates a heading above it,
  * only removes whole sections, never partial paragraphs,
  * leaves the post alone if removing the tail would drop it below a usable length.

Run with --dry to preview.
"""
import glob
import os
import re
import sys

POSTS = "/root/enblog/source/_posts"
TAIL_MARKERS = ("operating notes",)
MIN_WORDS_AFTER = 350   # below this the "duplicate" tail is load-bearing


def split_sections(body):
    """Return (preamble, [(heading_line, text)]) for `## ` level sections."""
    parts = re.split(r"^(## .+)$", body, flags=re.M)
    preamble = parts[0]
    sections = []
    for i in range(1, len(parts), 2):
        heading = parts[i]
        text = parts[i + 1] if i + 1 < len(parts) else ""
        sections.append((heading, text))
    return preamble, sections


def norm(h):
    return re.sub(r"[^a-z0-9 ]", "", h.replace("##", "").strip().lower())


def words(s):
    return len(re.findall(r"[A-Za-z']+", s))


def process(path, dry):
    raw = open(path, encoding="utf-8").read()
    m = re.match(r"^(---\r?\n[\s\S]*?\r?\n---\r?\n)", raw)
    if not m:
        return None
    fm, body = m.group(1), raw[m.end():]

    preamble, sections = split_sections(body)
    if len(sections) < 4:
        return None

    # Find the first tail marker.
    cut = None
    for i, (h, _) in enumerate(sections):
        if norm(h) in TAIL_MARKERS:
            cut = i
            break
    if cut is None:
        return None

    head = [norm(h) for h, _ in sections[:cut]]
    tail = [norm(h) for h, _ in sections[cut:]]
    overlap = set(tail) & set(head)
    if not overlap:
        return None   # not the templated shape; leave it alone

    kept = sections[:cut]
    kept_body = preamble + "".join(h + t for h, t in kept)
    if words(kept_body) < MIN_WORDS_AFTER:
        return None   # removing the tail would gut the post

    removed = len(sections) - len(kept)
    if not dry:
        open(path, "w", encoding="utf-8").write(fm + kept_body.rstrip() + "\n")

    return (os.path.basename(path), removed, len(overlap), words(kept_body))


def main():
    dry = "--dry" in sys.argv
    changed = 0
    total_removed = 0
    for path in sorted(glob.glob(os.path.join(POSTS, "*.md"))):
        r = process(path, dry)
        if r:
            name, removed, overlap, w = r
            print(f"  {name}: -{removed} sections ({overlap} dup), now {w} words")
            changed += 1
            total_removed += removed
    print(f"\nposts changed {changed}, sections removed {total_removed}"
          + ("  (dry run)" if dry else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
