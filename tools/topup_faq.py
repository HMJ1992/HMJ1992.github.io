#!/usr/bin/env python3
"""Top up a post's FAQ to five pairs.

The generator asks for five but its validator rejects any answer that is too
short or that cites a number absent from the article. A post that loses one pair
ends up with four, which renders a shorter FAQPage block. Rather than regenerate
the whole section (losing good pairs), this asks for replacements only, telling
the model which questions already exist and what was wrong with the rejected one.

Usage:
    topup_faq.py <slug> [<slug> ...]      fix specific posts
    topup_faq.py --dry <slug>             show the plan only
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from add_faq import chat, answer_ok, POSTS, parse_pairs  # noqa: E402

TARGET = 5

PROMPT = """Add {need} more question/answer pair(s) to the FAQ of this article.

Already covered (do NOT repeat or rephrase these):
{existing}

HARD RULES
- Each question must be one a reader would genuinely search for.
- Each answer: 2-4 sentences, 40-90 words.
- Use ONLY facts and figures already present in the article body. If the article
  has no number for a question, do not ask that question.
- Answers must stand alone.

FORMAT (exactly this, nothing else):
**Question ending with a question mark?**

Answer paragraph.

ARTICLE BODY:
{body}
"""


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    dry = "--dry" in sys.argv
    if not args:
        print("usage: topup_faq.py [--dry] <slug> [...]")
        return 1

    for slug in args:
        path = os.path.join(POSTS, slug + ".md")
        if not os.path.exists(path):
            print(f"{slug}: not found")
            continue

        raw = open(path, encoding="utf-8").read()
        m = re.search(r"^(## FAQ\s*)$", raw, re.M)
        if not m:
            print(f"{slug}: no FAQ section")
            continue

        head, faq = raw[:m.end()], raw[m.end():]
        pairs = parse_pairs(faq)
        need = TARGET - len(pairs)
        if need <= 0:
            print(f"{slug}: already {len(pairs)} pairs, nothing to do")
            continue

        existing = "\n".join(f"- {q}" for q, _ in pairs)
        body = re.sub(r"^---\r?\n[\s\S]*?\r?\n---\r?\n", "", head)
        prompt = PROMPT.format(need=need, existing=existing, body=body[:9000])

        print(f"{slug}: {len(pairs)} pairs, need {need}")
        if dry:
            continue

        out = chat([{"role": "user", "content": prompt}])
        if not out:
            print("  llm failed")
            continue
        out = re.sub(r"^```(?:markdown|md)\s*\n([\s\S]*?)\n```\s*$", r"\1", out.strip())

        added = []
        for q, a in parse_pairs(out):
            if any(q.lower() == eq.lower() for eq, _ in pairs):
                print(f"  skip duplicate: {q[:50]}")
                continue
            ok, why = answer_ok(a, body)
            if not ok:
                print(f"  reject '{q[:44]}': {why}")
                continue
            added.append((q, a))
            if len(added) == need:
                break

        if not added:
            print("  nothing usable returned")
            continue

        block = "\n\n" + "\n\n".join(f"**{q}**\n\n{a}" for q, a in added) + "\n"
        open(path, "w", encoding="utf-8").write(raw.rstrip() + block)
        print(f"  added {len(added)} -> {len(pairs) + len(added)} pairs")


if __name__ == "__main__":
    sys.exit(main())
