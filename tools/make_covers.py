#!/usr/bin/env python3
"""Generate per-article cover images for Bytecraft.

Why this exists: the batch that added 60 posts shipped one cover per category, so
93 files held only 16 distinct images — Self-Hosted had 13 posts sharing a single
picture. On the index page that reads as duplication and wastes the only visual
signal a reader gets before the title.

Layout matches the existing house template (dark indigo gradient, a large accent
disc top-right, a translucent brand disc bottom-left, category kicker upper-left)
so the new covers sit alongside the old ones. What changes is the accent colour:
it is derived from the post's abbrlink, so every article gets its own hue while
staying inside the same visual family.

Usage:
    make_covers.py --dry          report what would be regenerated
    make_covers.py --all          regenerate every cover referenced by a post
    make_covers.py --missing      only posts whose cover file is absent
    make_covers.py --dedupe       only posts sharing a cover with another post
"""
import glob
import hashlib
import os
import re
import sys

from PIL import Image, ImageDraw, ImageFont

POSTS = "/root/enblog/source/_posts"
COVERS = "/root/enblog/source/img/covers"
W, H = 1200, 630

# Accent colours, one per category, so covers from different verticals are
# instantly distinguishable at thumbnail size. Keyed by the post's top-level
# category; anything unmatched hashes into the list.
CATEGORY_ACCENT = {
    "AI": (56, 132, 255),
    "Crypto & Web3": (168, 108, 255),
    "Investing": (0, 184, 169),
    "Hardware": (255, 138, 61),
    "Servers & Network": (38, 199, 235),
    "Software": (232, 93, 117),
    "Self-Hosted": (124, 196, 79),
    "IT": (247, 178, 60),
}

# Fallback pool for categories not in the map. Muted enough to sit on indigo.
ACCENTS = [
    (108, 76, 216),
    (56, 132, 255),
    (0, 184, 169),
    (232, 93, 117),
    (255, 138, 61),
    (124, 196, 79),
    (168, 108, 255),
    (38, 199, 235),
]

TEXT_RIGHT_MARGIN = 260   # keeps the title clear of the accent disc

BASE_TOP = (26, 15, 60)
BASE_BOTTOM = (14, 8, 34)


def font(size, bold=False):
    """Find any usable sans face; fall back to Pillow's bitmap default."""
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold
        else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf" if bold
        else "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    ]
    for c in candidates:
        if os.path.exists(c):
            try:
                return ImageFont.truetype(c, size)
            except Exception:
                pass
    return ImageFont.load_default()


def accent_for(key, category=""):
    """Category sets the hue family; the post key varies within it.

    Pure per-category colour made the index page monotone: the homepage shows ten
    recent posts, which were all Self-Hosted, so every cover came out the same
    green. Rotating hue and lightness inside the category's range keeps the
    "same series" read while giving each article its own colour.
    """
    import colorsys

    base = CATEGORY_ACCENT.get(category)
    if base is None:
        h = hashlib.sha1(key.encode()).digest()
        return ACCENTS[h[0] % len(ACCENTS)]

    r, g, b = [c / 255 for c in base]
    hh, ll, ss = colorsys.rgb_to_hls(r, g, b)

    d = hashlib.sha1(key.encode()).digest()
    # A small hue jitter inside the category keeps sibling posts distinguishable
    # when they happen to sit next to each other in the index feed, while the
    # category hue still dominates. Kept narrow (+/-13 deg) so a Self-Hosted cover
    # never looks like an AI one.
    hh = (hh + ((d[0] / 255) - 0.5) * 0.072) % 1.0
    # Lightness carries most of the variation: two greens a reader can still name
    # "green" but tell apart at a glance.
    ll = min(0.70, max(0.35, ll + ((d[1] / 255) - 0.5) * 0.34))
    ss = min(0.95, max(0.50, ss + ((d[2] / 255) - 0.5) * 0.28))

    r2, g2, b2 = colorsys.hls_to_rgb(hh, ll, ss)
    return (int(r2 * 255), int(g2 * 255), int(b2 * 255))


def vertical_gradient(w, h, top, bottom):
    img = Image.new("RGB", (1, h))
    px = img.load()
    for y in range(h):
        t = y / max(h - 1, 1)
        px[0, y] = tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3))
    return img.resize((w, h))


def fit_text(draw, text, font_path_size, max_width, bold=True):
    """Shrink the font until the string fits, so long titles never overflow."""
    size = font_path_size
    while size > 20:
        f = font(size, bold)
        if draw.textlength(text, font=f) <= max_width:
            return f
        size -= 2
    return font(20, bold)


def make(kicker, title, accent, out_path):
    img = vertical_gradient(W, H, BASE_TOP, BASE_BOTTOM)
    d = ImageDraw.Draw(img, "RGBA")

    # Large accent disc, top-right, cropped by the edge — matches the house style.
    r = 300
    d.ellipse([W - r + 90, -r + 70, W + 90, r + 70], fill=accent + (255,))

    # Soft echo disc, left of centre, barely visible: keeps the field from
    # looking empty without competing with the type.
    d.ellipse([-180, H - 300, 260, H + 140], fill=accent + (38,))

    # Category kicker, upper left.
    kf = font(30, True)
    d.text((90, 118), kicker.upper(), font=kf, fill=(255, 255, 255, 235))

    # Vertical accent rule under the kicker.
    d.rectangle([90, 168, 92 + 76, 172], fill=accent + (255,))

    # Title: up to three lines, wrapped on word boundaries.
    tf = fit_text(d, title[:90], 56, W - TEXT_RIGHT_MARGIN)
    words = title.split()
    lines, cur = [], ""
    for word in words:
        trial = (cur + " " + word).strip()
        if d.textlength(trial, font=tf) <= W - TEXT_RIGHT_MARGIN:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = word
            if len(lines) == 3:
                break
    if cur and len(lines) < 3:
        lines.append(cur)
    if len(lines) == 3 and " ".join(lines) != title:
        lines[-1] = lines[-1].rstrip(" ,;:") + "…"

    y = 214
    for line in lines:
        d.text((90, y), line, font=tf, fill=(255, 255, 255, 250))
        y += 72

    # Brand mark, bottom-left. A translucent disc at alpha 30 read as a smudge on
    # the dark base (measured 64,51,92 against a 26,15,60 field). A hairline rule
    # plus plain white text is cleaner and survives JPEG-ish webp compression.
    d.rectangle([90, H - 96, 92 + 74, H - 92], fill=accent + (255,))
    d.text((90, H - 80), "bytecraft", font=font(26, True), fill=(255, 255, 255, 220))

    img.save(out_path, "WEBP", quality=82, method=6)
    return os.path.getsize(out_path)


def read_posts():
    out = []
    for path in sorted(glob.glob(os.path.join(POSTS, "*.md"))):
        raw = open(path, encoding="utf-8").read()
        fm = re.match(r"^---\r?\n([\s\S]*?)\r?\n---", raw)
        if not fm:
            continue
        head = fm.group(1)
        title = re.search(r'^title:\s*"?(.+?)"?\s*$', head, re.M)
        cat = re.search(r"^categories:\s*\n[ \t]*- *(.+)$", head, re.M)
        cover = re.search(r"^cover:\s*(\S+)", head, re.M)
        abbr = re.search(r"^abbrlink:\s*(\S+)", head, re.M)
        if not (title and cover):
            continue
        out.append({
            "path": path,
            "title": title.group(1).strip().strip('"'),
            "cat": cat.group(1).strip() if cat else "Article",
            "cover": cover.group(1).strip(),
            "key": abbr.group(1).strip() if abbr else os.path.basename(path),
        })
    return out


def main():
    dry = "--dry" in sys.argv
    only_missing = "--missing" in sys.argv
    only_dupe = "--dedupe" in sys.argv
    posts = read_posts()

    # Which cover files are shared by more than one post?
    counts = {}
    for p in posts:
        counts[p["cover"]] = counts.get(p["cover"], 0) + 1

    targets = []
    for p in posts:
        exists = os.path.exists(os.path.join("/root/enblog/source", p["cover"].lstrip("/")))
        if only_missing and exists:
            continue
        if only_dupe and counts[p["cover"]] <= 1:
            continue
        targets.append(p)

    print(f"posts {len(posts)}, distinct cover refs {len(counts)}, targets {len(targets)}")
    if dry:
        for p in targets[:10]:
            print(f"  {p['key']:10s} {p['cat']:18s} {p['title'][:52]}")
        if len(targets) > 10:
            print(f"  ... and {len(targets)-10} more")
        return 0

    os.makedirs(COVERS, exist_ok=True)
    done = 0
    for p in targets:
        # Name the output after the post, not the category, so each article owns
        # its file and a future batch cannot silently reuse another post's art.
        out = os.path.join(COVERS, f"{p['key']}.webp")
        size = make(p["cat"], p["title"], accent_for(p["key"], p["cat"]), out)
        new_ref = f"/img/covers/{p['key']}.webp"
        if p["cover"] != new_ref:
            raw = open(p["path"], encoding="utf-8").read()
            raw = raw.replace(f"cover: {p['cover']}", f"cover: {new_ref}", 1)
            open(p["path"], "w", encoding="utf-8").write(raw)
        done += 1
        print(f"  [{done}/{len(targets)}] {p['key']} {size//1024}K  {p['title'][:44]}")

    print(f"\ngenerated {done} covers")
    return 0


if __name__ == "__main__":
    sys.exit(main())
