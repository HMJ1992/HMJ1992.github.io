#!/usr/bin/env python3
"""Generate cover images for Bytecraft.

Design: a dark aurora field with a fine technical grid, film grain and a
vignette, then a tight typographic block. Soft out-of-focus colour fields rather
than flat fills — the treatment Stripe and Linear use for docs art.

Three things make it read as designed rather than generated:
  * the glow is drawn on a 1/6-scale canvas and upscaled with LANCZOS, so the
    falloff is optically smooth instead of showing concentric banding,
  * grain sits over everything including the type, which removes residual banding
    and gives the surface a printed quality,
  * there are four compositions keyed to the post, so a feed of covers is varied
    while every single one stays inside the same family.

Usage:
    make_covers.py --dry          report what would be regenerated
    make_covers.py --all          regenerate every post's cover
    make_covers.py --missing      only posts with no cover file yet
    make_covers.py --sample 4     write 4 samples to /tmp, change nothing
"""
import glob
import hashlib
import os
import re
import sys

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

POSTS = "/root/enblog/source/_posts"
COVERS = "/root/enblog/source/img/covers"
W, H = 1200, 630

# Each category owns a hue; every post shifts within it so siblings differ.
CATEGORY_HUE = {
    "AI": (212, 0.78),              # azure
    "Crypto & Web3": (268, 0.72),   # violet
    "Investing": (168, 0.62),       # teal
    "Hardware": (24, 0.85),         # amber
    "Servers & Network": (196, 0.70),
    "Software": (338, 0.68),        # rose
    "Self-Hosted": (142, 0.60),     # green
    "IT": (44, 0.80),               # gold
}
FALLBACK_HUES = [(212, .75), (268, .7), (168, .6), (24, .8), (338, .65)]

BASE = (8, 9, 14)      # near-black with a faint blue cast
INK = (255, 255, 255)


def hls_rgb(h_deg, light, sat):
    """HSL -> RGB. h in degrees, light/sat in 0..1."""
    h = (h_deg % 360) / 360.0
    if sat == 0:
        v = int(light * 255)
        return (v, v, v)
    q = light * (1 + sat) if light < 0.5 else light + sat - light * sat
    p = 2 * light - q

    def ch(t):
        t = t % 1.0
        if t < 1 / 6:
            r = p + (q - p) * 6 * t
        elif t < 1 / 2:
            r = q
        elif t < 2 / 3:
            r = p + (q - p) * (2 / 3 - t) * 6
        else:
            r = p
        return int(round(r * 255))

    return (ch(h + 1 / 3), ch(h), ch(h - 1 / 3))


def font(size, bold=True):
    for path in (
        "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf" if bold
        else "/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf",
        "/usr/share/fonts/truetype/ubuntu/Ubuntu-B.ttf" if bold
        else "/usr/share/fonts/truetype/ubuntu/Ubuntu-R.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold
        else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ):
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size)
            except Exception:
                continue
    return ImageFont.load_default()


def hue_for(key, category):
    """Category sets the hue family; the post key varies inside it."""
    if category in CATEGORY_HUE:
        base_hue, base_sat = CATEGORY_HUE[category]
    else:
        d0 = hashlib.sha1(key.encode()).digest()
        base_hue, base_sat = FALLBACK_HUES[d0[0] % len(FALLBACK_HUES)]

    d = hashlib.sha1(key.encode()).digest()
    # +/-18 degrees keeps the category recognisable. The second blob uses a much
    # larger offset, so two posts never land on the same colour pair.
    # +/-10 degrees only. At +/-18 the teal-based categories (Investing at 168)
    # straddled the cyan/green boundary, so two Investing covers came out
    # visibly different hues and the category colour stopped being a signal.
    # Variation now comes mostly from lightness, which cannot cross a hue boundary.
    h = base_hue + (d[0] / 255 - 0.5) * 20
    # Hold saturation down. At 0.7+ the blobs read as neon candy and the whole set
    # looks like a template; 0.45-0.62 reads as light on a dark surface instead.
    s = min(0.66, max(0.38, base_sat * 0.80 + (d[1] / 255 - 0.5) * 0.16))
    return h, s, d, (d[4] / 255 - 0.5)


# Four compositions. Each entry is (cx, cy, radius, hue_offset, light) in
# fractions of width/height; hue_offset is in degrees.
# Secondary blobs stay within ~30 degrees of the category hue. Wider offsets
# looked richer in isolation but pulled the average colour off the category:
# two Investing covers measured 175 and 221 degrees, i.e. green and blue, so the
# colour stopped identifying the category.
LAYOUTS = [
    [(-0.05, 0.18, 0.85, 0, 0.40), (1.02, 0.95, 0.78, 16, 0.34),
     (0.62, 0.30, 0.40, -13, 0.28)],
    [(0.92, 0.08, 0.80, 0, 0.38), (-0.08, 0.92, 0.72, 15, 0.32),
     (0.30, 0.62, 0.42, -11, 0.26)],
    [(0.50, -0.18, 0.95, 0, 0.36), (0.08, 1.05, 0.70, 17, 0.30),
     (0.88, 0.72, 0.44, -14, 0.24)],
    [(-0.10, 0.62, 0.90, 0, 0.38), (1.05, 0.20, 0.74, -16, 0.32),
     (0.52, 0.86, 0.40, 13, 0.26)],
]


def glow_layer(hue, sat, layout):
    """Render the aurora field small, then upscale.

    Drawing at 1/6 scale and enlarging is what makes the falloff look optical
    rather than like stacked circles: at full resolution the ellipse edges band
    visibly even after a blur.
    """
    sw, sh = W // 6, H // 6
    canvas = Image.new("RGB", (sw, sh), BASE)
    d = ImageDraw.Draw(canvas)

    for cx, cy, r, dh, light in layout:
        col = hls_rgb(hue + dh, light, sat)
        x, y = cx * sw, cy * sh
        rr = r * sw
        # Concentric rings approximate a radial falloff; the upscale smooths it.
        steps = 16
        for i in range(steps, 0, -1):
            t = i / steps
            rad = rr * t
            shade = 1.0 - (t * 0.72)
            c = tuple(int(v * shade + BASE[k] * (1 - shade)) for k, v in enumerate(col))
            d.ellipse([x - rad, y - rad, x + rad, y + rad], fill=c)
        d.ellipse([x - rr * 0.50, y - rr * 0.50, x + rr * 0.50, y + rr * 0.50], fill=col)

    canvas = canvas.resize((W, H), Image.LANCZOS)
    return canvas.filter(ImageFilter.GaussianBlur(34))


def grid_layer():
    """Hairline technical grid; nearly invisible but reads as precision."""
    g = Image.new("RGB", (W, H), (0, 0, 0))
    d = ImageDraw.Draw(g)
    step = 60
    for x in range(0, W + 1, step):
        d.line([(x, 0), (x, H)], fill=(255, 255, 255), width=1)
    for y in range(0, H + 1, step):
        d.line([(0, y), (W, y)], fill=(255, 255, 255), width=1)
    return g


def grain_layer():
    """Fine noise; also breaks up residual banding in the gradients."""
    n = Image.effect_noise((W, H), 24).convert("L")
    return Image.merge("RGB", (n, n, n))


def vignette():
    """Mask that is white in the centre and dark at the edges."""
    v = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(v)
    d.ellipse([-W * 0.28, -H * 0.42, W * 1.28, H * 1.42], fill=255)
    return v.filter(ImageFilter.GaussianBlur(130))


def tracked(draw, xy, text, fnt, fill, tracking=0.0):
    x, y = xy
    for c in text:
        draw.text((x, y), c, font=fnt, fill=fill)
        x += draw.textlength(c, font=fnt) + tracking
    return x


def tracked_width(draw, text, fnt, tracking=0.0):
    return (sum(draw.textlength(c, font=fnt) for c in text)
            + tracking * max(len(text) - 1, 0))


def wrap(draw, text, fnt, max_w):
    """Break into lines; returns every line, no truncation.

    The caller shrinks the font until the result fits its line budget. Truncating
    here instead produced titles ending in an ellipsis, which reads as a bug on a
    cover — the one place the full title has to be legible.
    """
    words, lines, cur = text.split(), [], ""
    for w in words:
        trial = (cur + " " + w).strip()
        if draw.textlength(trial, font=fnt) <= max_w:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def scrim():
    """Left-to-right dark gradient behind the type column.

    The glow blobs move with the post, so without this a light blob occasionally
    lands under the headline and white text loses contrast. A scrim makes legibility
    independent of where the colour fell.
    """
    m = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(m)
    for x in range(int(W * 0.72)):
        a = int(150 * (1 - x / (W * 0.72)) ** 1.35)
        d.line([(x, 0), (x, H)], fill=a)
    return m.filter(ImageFilter.GaussianBlur(30))


def make(kicker, title, key, category, out_path):
    hue, sat, d, lshift = hue_for(key, category)
    layout = LAYOUTS[d[2] % len(LAYOUTS)]
    # Lightness varies per post; hue does not. Two covers in the same category stay
    # the same colour and differ in how bright the field is.
    layout = [(cx, cy, r, dh, min(0.56, max(0.22, light + lshift * 0.16)))
              for cx, cy, r, dh, light in layout]

    # 1. Aurora field.
    img = glow_layer(hue, sat, layout)

    # 2. Lift the corner away from the main blob so the field is not monotone.
    # Same hue family, just lighter — a complementary lift washed the category
    # colour out of the frame.
    lift = Image.new("RGB", (W, H), hls_rgb(hue + 16, 0.30, sat * 0.45))
    mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(mask).ellipse(
        [W * 0.52, H * 0.50, W * 1.30, H * 1.35], fill=105)
    mask = mask.filter(ImageFilter.GaussianBlur(115))
    img = Image.composite(ImageChops.screen(img, lift), img, mask)

    # 3. Grid, at a whisper.
    # 0.045 was below the threshold of perception at feed size; at 0.07 the grid
    # reads as texture instead of noise, and still sits under the type.
    img = Image.blend(img, ImageChops.add(img, grid_layer()), 0.07)

    # 3b. Concentric rings around the main blob. At feed-thumbnail size the type is
    # illegible but a shape still registers, and this gives the thumbnail something
    # to read without adding clutter. Drawn over the glow so it catches the colour.
    rings = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    rd = ImageDraw.Draw(rings)
    cx, cy = layout[0][0] * W, layout[0][1] * H
    ring_col = hls_rgb(hue + 8, 0.62, min(0.9, sat + 0.15))
    for radius, alpha in ((330, 52), (430, 36), (540, 22)):
        rd.ellipse([cx - radius, cy - radius, cx + radius, cy + radius],
                   outline=ring_col + (alpha,), width=2)
    img = Image.alpha_composite(img.convert("RGBA"), rings).convert("RGB")

    # 4. Scrim under the type column, then a vignette so the whole frame settles.
    img = Image.composite(img, Image.new("RGB", (W, H), (5, 6, 11)), scrim())
    img = Image.composite(img, Image.new("RGB", (W, H), (3, 4, 8)), vignette())

    # 5. Type.
    dr = ImageDraw.Draw(img, "RGBA")
    accent = hls_rgb(hue + 10, 0.68, min(0.95, sat + 0.12))
    pad = 88

    # Sized for the feed thumbnail, not the full-size cover: at 22px the kicker
    # vanished once the image was scaled to a ~300px card.
    kf = font(31, True)
    label = kicker.upper()
    tracked(dr, (pad, 120), label, kf, accent + (255,), tracking=2.6)
    kw = tracked_width(dr, label, kf, 2.6)

    # Hairline rule under the kicker, fading out to the right.
    rule_y = 172
    total = int(kw) + 58
    for i in range(total):
        a = int(200 * (1 - i / total) ** 0.65)
        dr.line([(pad + i, rule_y), (pad + i, rule_y + 2)], fill=accent + (a,))

    # Title: shrink until the whole string fits in three lines. Ellipsis is the
    # last resort, only if even the smallest size overflows.
    max_w = W - pad * 2 - 70
    size = 64
    lines = []
    while size >= 26:
        tf = font(size, True)
        lines = wrap(dr, title, tf, max_w)
        if len(lines) <= 3:
            break
        size -= 2
    tf = font(size, True)
    if len(lines) > 3:
        lines = lines[:3]
        lines[-1] = lines[-1].rstrip(" ,;:.") + "\u2026"

    y = 212
    lh = int(size * 1.27)
    for line in lines:
        dr.text((pad, y), line, font=tf, fill=INK + (253,))
        y += lh

    # Brand mark, bottom-left: hairline rule then wordmark.
    dr.rectangle([pad, H - 118, pad + 36, H - 113], fill=accent + (255,))
    tracked(dr, (pad, H - 98), "bytecraft", font(33, True),
            (255, 255, 255, 235), tracking=1.1)

    # 6. Grain last, over the type too — that is what makes it look printed
    #    rather than composited.
    img = Image.blend(img, ImageChops.overlay(img, grain_layer()), 0.06)

    img.save(out_path, "WEBP", quality=90, method=6)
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
            "key": abbr.group(1).strip() if abbr else os.path.basename(path)[:-3],
        })
    return out


def main():
    dry = "--dry" in sys.argv
    only_missing = "--missing" in sys.argv
    posts = read_posts()

    if "--sample" in sys.argv:
        n = int(sys.argv[sys.argv.index("--sample") + 1])
        for p in posts[:n]:
            out = f"/tmp/sample_{p['key']}.webp"
            size = make(p["cat"], p["title"], p["key"], p["cat"], out)
            print(f"  {p['key']:10s} {p['cat']:18s} {size // 1024}K  {out}")
        return 0

    targets = []
    for p in posts:
        exists = os.path.exists(
            os.path.join("/root/enblog/source", p["cover"].lstrip("/")))
        if only_missing and exists:
            continue
        targets.append(p)

    print(f"posts {len(posts)}, targets {len(targets)}")
    if dry:
        for p in targets[:8]:
            print(f"  {p['key']:10s} {p['cat']:18s} {p['title'][:50]}")
        if len(targets) > 8:
            print(f"  ... and {len(targets) - 8} more")
        return 0

    os.makedirs(COVERS, exist_ok=True)
    for i, p in enumerate(targets, 1):
        # Name the file after the post, not the category, so each article owns its
        # art and a future batch cannot silently reuse another post's image.
        out = os.path.join(COVERS, f"{p['key']}.webp")
        size = make(p["cat"], p["title"], p["key"], p["cat"], out)
        new_ref = f"/img/covers/{p['key']}.webp"
        if p["cover"] != new_ref:
            raw = open(p["path"], encoding="utf-8").read()
            open(p["path"], "w", encoding="utf-8").write(
                raw.replace(f"cover: {p['cover']}", f"cover: {new_ref}", 1))
        print(f"  [{i}/{len(targets)}] {p['key']} {size // 1024}K {p['title'][:42]}")

    print(f"\ngenerated {len(targets)} covers")
    return 0


if __name__ == "__main__":
    sys.exit(main())
