#!/usr/bin/env python3
"""Add a FAQ section to posts that lack one.

The one-shot batch that produced 60 posts bypassed this pipeline's validator, so
those posts ship without a `## FAQ` block. That costs the FAQPage structured data
the other 32 posts carry, which is the single most useful schema for AI answer
engines — it turns the post into a directly quotable Q&A pair.

Questions are generated from the post's own body. The prompt forbids introducing
figures that are not already present, because a FAQ that invents a number is worse
than no FAQ at all. Answers are checked against the body for length and for being
non-trivial before insertion.

Usage:
    add_faq.py --dry               list which posts would be touched
    add_faq.py --limit 5           process at most 5 posts
    add_faq.py --all               process every post without a FAQ
"""
import json
import os
import re
import sys
import glob
import time
import urllib.request

POSTS = "/root/enblog/source/_posts"
PROF = "/root/.hermes/profiles/chengxuyuan"

# Reuse the generator's endpoint credentials so there is one place to rotate keys.
sys.path.insert(0, os.path.join(PROF, "scripts"))


def load_llm():
    """Pull BASE/KEY/MODEL out of bytecraft_daily without importing it.

    Importing would execute that module's top-level work, so parse the source for
    the constants. The key is read from the profile .env the same way that module
    does — relying on the environment alone fails when the script is launched by
    cron or a bare shell that never sourced .env, which silently produced 59
    "llm failed" lines with no other symptom.
    """
    src = open(os.path.join(PROF, "scripts/bytecraft_daily.py"), encoding="utf-8").read()
    base = re.search(r'^BASE\s*=\s*"([^"]+)"', src, re.M)
    model = re.search(r'^MODEL\s*=\s*"([^"]+)"', src, re.M)
    keyvar = re.search(r"^KEY\s*=\s*env\[[\"']([^\"']+)", src, re.M)
    if not (base and model and keyvar):
        return None, None, None

    name = keyvar.group(1)
    key = os.environ.get(name)
    if not key:
        envpath = os.path.join(PROF, ".env")
        if os.path.exists(envpath):
            for line in open(envpath, encoding="utf-8"):
                s = line.strip()
                if s and not s.startswith("#") and "=" in s:
                    k, v = s.split("=", 1)
                    if k.strip() == name:
                        key = v.strip().strip("\"'")
                        break
    return base.group(1), model.group(1), key


BASE, MODEL, KEY = load_llm()


def chat(msgs, max_tokens=2500, temp=0.4, tries=3):
    if not KEY:
        return None
    body = json.dumps({"model": MODEL, "messages": msgs, "temperature": temp,
                       "max_tokens": max_tokens, "reasoning_effort": "off"}).encode()
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(
                BASE + "/chat/completions", data=body,
                headers={"Authorization": "Bearer " + KEY,
                         "Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=300) as resp:
                return json.loads(resp.read())["choices"][0]["message"]["content"]
        except Exception as e:
            last = e
            time.sleep(2 + 3 * i)
    print("    llm failed:", repr(last)[:120])
    return None


PROMPT = """You are adding a FAQ section to an existing technical article.

RULES
- Write exactly 5 questions. Each must be something a reader would actually search
  for after reading the article.
- Each answer: 2-4 sentences, 40-90 words. Direct, specific, no filler.
- Use ONLY facts already stated in the article. Never introduce a number, price,
  benchmark or product name that is not in the text. If the article has no figure
  for a question, do not ask that question.
- Answers must be self-contained: a reader who sees only the FAQ should understand.
- No marketing language. No "it depends" as a whole answer.

FORMAT (exactly this, no extra text):
**Question ending with a question mark?**

Answer paragraph.

**Second question?**

Second answer.

ARTICLE TITLE: {title}

ARTICLE BODY:
{body}
"""


def split_body(raw):
    m = re.match(r"^(---\r?\n[\s\S]*?\r?\n---\r?\n)([\s\S]*)$", raw)
    return (m.group(1), m.group(2)) if m else (None, None)


def parse_pairs(seg):
    marks = list(re.finditer(r"\*\*([^*\n]{10,200}\?)\*\*", seg))
    pairs = []
    for i, m in enumerate(marks):
        end = marks[i + 1].start() if i + 1 < len(marks) else len(seg)
        ans = seg[m.end():end].strip()
        pairs.append((m.group(1).strip(), ans))
    return pairs


def _nums(text):
    """Numeric values in text, normalised.

    Compares by value, not by spelling: the body holds "$80.00" while an answer
    naturally writes "$80", and a literal string match rejects that as invented.
    Stripping trailing zeros and separators makes 80.00 and 80 the same number.
    """
    out = set()
    for raw in re.findall(r"\d[\d,]*(?:\.\d+)?", text):
        v = raw.replace(",", "")
        try:
            f = float(v)
        except ValueError:
            continue
        out.add(round(f, 4))
    return out


def answer_ok(text, body):
    """Reject answers that are thin, or that cite numbers absent from the body."""
    w = len(re.findall(r"[A-Za-z']+", text))
    if w < 25 or w > 140:
        return False, f"length {w}"
    body_nums = _nums(body)
    for n in _nums(text):
        # Small integers are usually counts of things named in prose ("2 sentences",
        # "3 chunks") rather than fabricated measurements; only guard figures that
        # read as data.
        if n not in body_nums and abs(n) >= 5:
            return False, f"invented number {n:g}"
    return True, ""


def process(path, dry):
    raw = open(path, encoding="utf-8").read()
    if re.search(r"^##\s*FAQ", raw, re.M | re.I):
        return None
    fm, body = split_body(raw)
    if not fm:
        return None
    words = len(re.findall(r"[A-Za-z']+", body))
    if words < 150:
        return ("skip: too short", 0)

    title = re.search(r"^title:\s*\"?([^\"\n]+)", fm, re.M)
    title = title.group(1) if title else os.path.basename(path)

    out = chat([{"role": "user", "content": PROMPT.format(title=title, body=body[:9000])}])
    if not out:
        return ("llm failed", 0)

    out = re.sub(r"^```(?:markdown|md)\s*\n([\s\S]*?)\n```\s*$", r"\1", out.strip())
    pairs = parse_pairs(out)
    good = []
    for q, a in pairs:
        ok, why = answer_ok(a, body)
        if ok:
            good.append((q, a))
        else:
            print(f"      reject '{q[:40]}': {why}")
    if len(good) < 4:
        return (f"only {len(good)} valid pairs", 0)

    block = "\n\n## FAQ\n\n" + "\n\n".join(f"**{q}**\n\n{a}" for q, a in good) + "\n"
    if not dry:
        open(path, "w", encoding="utf-8").write(raw.rstrip() + block)
    return ("ok", len(good))


def main():
    dry = "--dry" in sys.argv
    limit = None
    if "--limit" in sys.argv:
        limit = int(sys.argv[sys.argv.index("--limit") + 1])

    targets = []
    for p in sorted(glob.glob(os.path.join(POSTS, "*.md"))):
        raw = open(p, encoding="utf-8").read()
        if not re.search(r"^##\s*FAQ", raw, re.M | re.I):
            targets.append(p)

    print(f"posts without FAQ: {len(targets)}")
    if dry:
        for p in targets[:15]:
            print("  ", os.path.basename(p))
        if len(targets) > 15:
            print(f"   ... and {len(targets)-15} more")
        return 0

    if limit:
        targets = targets[:limit]

    done = 0
    for i, p in enumerate(targets, 1):
        name = os.path.basename(p)
        status, n = process(p, dry=False)
        print(f"[{i}/{len(targets)}] {name}: {status} ({n} pairs)")
        if status == "ok":
            done += 1
    print(f"\nupdated {done} / {len(targets)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
