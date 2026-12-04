#!/usr/bin/env python3
"""Generate the Bytecraft cover images.

Each cover is a single brand or product mark, white, centred on a dark aurora
field. No typography: the list card already prints the title twice (headline and
permalink), so a third copy baked into the artwork only added noise. Dropping all
text is also what makes the set look calm at 364x235, where a title block is
unreadable anyway.

Style is uniform on purpose — every mark is a filled glyph, never a mix of filled
logos and thin line icons, which read as different weights side by side.

Mapping: a keyword table picks the mark from the post's title, tags and filename;
anything unmatched falls back to a per-category default, so no cover is ever
missing. The background hue comes from the category, and each post shifts its
lightness, so two posts sharing a logo still differ.

Icons are vendored into tools/icons/ so a regeneration does not depend on npm.
Requires cairosvg (SVG rasterising) — use /usr/bin/python3, which has it.

Usage:
    make_covers.py --dry              report what would be regenerated
    make_covers.py --all              regenerate every post's cover
    make_covers.py --sample 6         write 6 samples to /tmp, change nothing
"""
import glob
import hashlib
import io
import os
import random
import re
import shutil
import subprocess
import sys

from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter

POSTS = "/root/enblog/source/_posts"
COVERS = "/root/enblog/source/img/covers"
ICON_SRC = "/tmp/icontest/node_modules/simple-icons/icons"
ICON_DST = "/root/enblog/tools/icons"

W, H = 1200, 630
BASE = (9, 10, 15)

CATEGORY_HUE = {
    "AI": 212, "Crypto & Web3": 268, "Investing": 168, "Hardware": 24,
    "Servers & Network": 196, "Software": 338, "Self-Hosted": 142, "IT": 44,
}

# Keyword -> simple-icons slug. Longest key wins, so "index fund" beats "fund".
KEYWORDS = {
    # --- infrastructure / devops
    "docker": "docker", "nginx": "nginx", "caddy": "caddy", "traefik": "traefikproxy",
    "haproxy": "haproxy", "postgres": "postgresql", "postgresql": "postgresql",
    "mysql": "mysql", "mariadb": "mariadb", "redis": "redis", "sqlite": "sqlite",
    "mongodb": "mongodb", "elasticsearch": "elasticsearch", "kafka": "apachekafka",
    "grafana": "grafana", "prometheus": "prometheus", "influxdb": "influxdb",
    "kubernetes": "kubernetes", "helm": "helm", "ansible": "ansible",
    "terraform": "terraform", "jenkins": "jenkins", "gitlab": "gitlab",
    "github": "github", "proxmox": "proxmox", "zfs": "openzfs", "raidz": "openzfs",
    "restic": "borgbackup", "borg": "borgbackup", "vaultwarden": "vaultwarden",
    "bitwarden": "bitwarden", "immich": "immich", "photoprism": "immich",
    "jellyfin": "jellyfin", "plex": "plex", "nextcloud": "nextcloud",
    "syncthing": "syncthing", "pihole": "pihole", "adguard": "adguard",
    "homeassistant": "homeassistant",
    # --- network
    "wireguard": "wireguard", "openvpn": "openvpn", "tailscale": "tailscale",
    "cloudflare": "cloudflare", "letsencrypt": "letsencrypt", "openssl": "openssl",
    "dns": "cloudflare", "vpn": "wireguard", "tls": "letsencrypt",
    "mtu": "cisco", "conntrack": "linux", "rate limit": "nginx",
    "websocket": "nginx", "deliverability": "maildotru", "mail server": "maildotru",
    # --- operating systems
    "linux": "linux", "ubuntu": "ubuntu", "debian": "debian", "archlinux": "archlinux",
    "alpine": "alpinelinux", "redhat": "redhat", "systemd": "linux",
    "journald": "linux", "kernel": "linux", "cgroup": "linux", "sigkill": "linux",
    "socket": "linux", "cron": "linux", "flock": "linux",
    # --- crypto
    "bitcoin": "bitcoin", "btc": "bitcoin", "mempool": "bitcoin", "seed": "bitcoin",
    "ethereum": "ethereum", "eip-2612": "ethereum", "erc-20": "ethereum",
    "allowance": "ethereum", "permit": "ethereum", "sstore": "ethereum",
    "calldata": "ethereum", "revert": "ethereum", "gas": "ethereum",
    "solana": "solana", "cardano": "cardano", "polkadot": "polkadot",
    "chainlink": "chainlink", "monero": "monero", "litecoin": "litecoin",
    "binance": "binance", "coinbase": "coinbase", "wallet": "blockchaindotcom",
    "bridge": "ethereum", "defi": "ethereum", "uniswap": "ethereum",
    "token": "ethereum", "onchain": "ethereum", "stablecoin": "ethereum",
    "dex": "ethereum", "liquidity": "ethereum", "airdrop": "ethereum",
    # --- ai
    "llm": "huggingface", "llama": "huggingface", "whisper": "huggingface",
    "embedding": "huggingface", "rag": "huggingface", "transformer": "huggingface",
    "tokenizer": "huggingface", "quantisation": "huggingface", "prompt": "huggingface",
    "context window": "huggingface", "reranker": "huggingface", "finetune": "huggingface",
    "inference": "nvidia", "gpu": "nvidia", "vram": "nvidia", "cuda": "nvidia",
    "4090": "nvidia", "model": "huggingface", "agent": "huggingface",
    # --- hardware
    "intel": "intel", "12600k": "intel", "undervolt": "intel", "cpu": "intel",
    "amd": "amd", "ryzen": "amd", "expo": "amd", "ddr5": "amd",
    "nvidia": "nvidia", "rtx": "nvidia", "samsung": "samsung", "ssd": "seagate",
    "nvme": "seagate", "hdd": "seagate", "smr": "seagate", "cmr": "seagate",
    "nas": "synology", "psu": "corsair", "fan": "corsair", "thermal": "amd",
    "laptop": "dell", "battery": "framework", "usb-c": "framework",
    "ups": "corsair", "nut": "corsair", "raspberry": "raspberrypi",
    "keyboard": "razer", "monitor": "dell", "m-2": "seagate", "bios": "intel",
    # --- languages / software
    "python": "python", "rust": "rust", "golang": "go", "nodejs": "nodedotjs",
    "typescript": "typescript", "javascript": "javascript", "php": "php",
    "swift": "swift", "kotlin": "kotlin", "bash": "gnubash", "json": "json",
    "yaml": "yaml", "markdown": "markdown", "api": "json", "batch": "json",
    # --- it / career
    "comptia": "comptia", "certification": "comptia", "aws": "googlecloud",
    "career": "indeed", "hr": "indeed", "resume": "indeed", "remote": "gitlab",
    "vmware": "vmware", "virtualbox": "virtualbox", "qemu": "qemu",
    # --- investing
    "index fund": "tradingview", "etf": "tradingview", "sp 500": "tradingview",
    "dca": "tradingview", "portfolio": "tradingview", "backtest": "tradingview",
    "sharpe": "tradingview", "bond": "tradingview", "dividend": "tradingview",
    "tax": "tradingview", "broker": "tradingview", "expense ratio": "tradingview",
    "rebalance": "tradingview", "withholding": "tradingview", "currency": "tradingview",
    "ibkr": "tradingview", "valuation": "tradingview", "put": "tradingview",
    "leverage": "tradingview", "inflation": "tradingview", "yield": "tradingview",
}

CATEGORY_DEFAULT = {
    "AI": "huggingface", "Crypto & Web3": "bitcoin", "Investing": "tradingview",
    "Hardware": "nvidia", "Servers & Network": "docker", "Software": "github",
    "Self-Hosted": "linux", "IT": "cisco",
}


def hls_rgb(h_deg, light, sat):
    import colorsys
    r, g, b = colorsys.hls_to_rgb((h_deg % 360) / 360, light, sat)
    return (int(r * 255), int(g * 255), int(b * 255))


def ensure_icon(slug):
    """Return a local path for `slug`, vendoring it out of the npm package."""
    dst = os.path.join(ICON_DST, slug + ".svg")
    if os.path.exists(dst):
        return dst
    src = os.path.join(ICON_SRC, slug + ".svg")
    if not os.path.exists(src):
        return None
    os.makedirs(ICON_DST, exist_ok=True)
    shutil.copyfile(src, dst)
    return dst


def rasterise(slug, size):
    """Render a brand mark, normalised so every icon reads the same size.

    simple-icons keep wildly different internal padding — a circle mark fills its
    24x24 box while a wordmark or a detailed glyph leaves 20-30% empty. Scaling by
    the viewBox therefore gave optically different sizes. Rendering large, cropping
    to the alpha bounding box and scaling that box to a fixed edge equalises them.
    """
    import cairosvg

    path = ensure_icon(slug)
    if path is None:
        return None
    src = open(path, encoding="utf-8").read()
    # simple-icons draw with fill="currentColor"; cairosvg does not resolve it.
    src = src.replace("currentColor", "#ffffff")

    big = 1024
    png = cairosvg.svg2png(bytestring=src.encode(), output_width=big,
                           output_height=big, background_color="transparent")
    im = Image.open(io.BytesIO(png)).convert("RGBA")
    bbox = im.split()[-1].getbbox()
    if bbox:
        im = im.crop(bbox)
    # Fit inside a 1.7:1 box, preserving aspect. A square box punished wordmarks:
    # CompTIA (4.6:1) and AMD (4.2:1) are wide-and-short by design, so fitting
    # their longest edge to `size` left them ~33px tall — legible as a glyph, but
    # reading as a smudge beside a filled disc. The wider box lets a wordmark use
    # the plate's full width instead of shrinking to fit a square it never fills.
    box_w = int(size * 1.7)
    im.thumbnail((box_w, size), Image.LANCZOS)
    canvas = Image.new("RGBA", (box_w, size), (0, 0, 0, 0))
    canvas.paste(im, ((box_w - im.width) // 2, (size - im.height) // 2), im)
    mask = canvas.split()[-1]

    # Equalise optical weight. A mark drawn as a thin outline (PostgreSQL's
    # elephant) covers far fewer pixels than a filled disc of the same height, so
    # side by side in a feed one looks twice as loud. Measure coverage inside the
    # mark's own box and thicken the sparse ones until it lands in a common band.
    box = mask.getbbox()
    if box:
        area = (box[2] - box[0]) * (box[3] - box[1])
        covered = sum(1 for px in mask.crop(box).getdata() if px > 128)
        coverage = covered / area if area else 1.0
        if coverage < 0.34:
            steps = 1 if coverage > 0.24 else 2 if coverage > 0.15 else 3
            for _ in range(steps):
                mask = mask.filter(ImageFilter.MaxFilter(5))

    white = Image.new("RGBA", canvas.size, (255, 255, 255, 255))
    white.putalpha(mask)
    return white


def field(hue, lshift):
    """Dark aurora field: one soft glow, faint grid, vignette."""
    sw, sh = W // 6, H // 6
    small = Image.new("RGB", (sw, sh), BASE)
    d = ImageDraw.Draw(small)
    col = hls_rgb(hue, min(0.50, max(0.26, 0.34 + lshift * 0.14)), 0.55)
    cx, cy, r = sw * 0.5, sh * 0.44, sw * 0.80
    for i in range(20, 0, -1):
        t = i / 20
        rad = r * t
        shade = 1 - t * 0.82
        c = tuple(int(v * shade + BASE[k] * (1 - shade)) for k, v in enumerate(col))
        d.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], fill=c)
    img = small.resize((W, H), Image.LANCZOS).filter(ImageFilter.GaussianBlur(28))

    g = Image.new("RGB", (W, H), (0, 0, 0))
    gd = ImageDraw.Draw(g)
    for x in range(0, W + 1, 60):
        gd.line([(x, 0), (x, H)], fill=(255, 255, 255))
    for y in range(0, H + 1, 60):
        gd.line([(0, y), (W, y)], fill=(255, 255, 255))
    img = Image.blend(img, ImageChops.add(img, g), 0.055)

    v = Image.new("L", (W, H), 0)
    ImageDraw.Draw(v).ellipse([-W * .26, -H * .42, W * 1.26, H * 1.42], fill=255)
    v = v.filter(ImageFilter.GaussianBlur(120))
    return Image.composite(img, Image.new("RGB", (W, H), (4, 5, 9)), v)


PHOTOS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "photos")

# One or two stock photos per category. Vendored into tools/photos so a rebuild
# never needs the network, and so the same post always gets the same background.
CATEGORY_PHOTO = {
    "AI": ["photo-1677442136019-21780ecad995", "photo-1461749280684-dccba630e2f6"],
    "Crypto & Web3": ["photo-1622630998477-20aa696ecb05", "photo-1451187580459-43490279c0fa"],
    "Investing": ["photo-1611974789855-9c2a0a7236a3", "photo-1498050108023-c5249f4df085"],
    "Hardware": ["photo-1597872200969-2b65d56bd16b", "photo-1587829741301-dc798b83add3"],
    "Servers & Network": ["photo-1558494949-ef010cbdcc31", "photo-1544197150-b99a580bb7a8"],
    "Software": ["photo-1461749280684-dccba630e2f6", "photo-1629654297299-c8506221ca97"],
    "Self-Hosted": ["photo-1629654297299-c8506221ca97", "photo-1558494949-ef010cbdcc31"],
    "IT": ["photo-1498050108023-c5249f4df085", "photo-1605745341112-85968b19335b"],
}
GENERIC_PHOTOS = []   # filled below: abstract / city / texture shots usable anywhere

# Photos that fit any technical post: racks, code, terminals, keyboards, city at
# night. A container ship or a bitcoin coin does not belong on a CPU article, so
# those stay locked to their category — mixing the whole pool freely produced a
# cargo vessel as the cover for a Ryzen undervolting piece.
UNIVERSAL = {
    "photo-1558494949-ef010cbdcc31",   # server room
    "photo-1461749280684-dccba630e2f6",  # code on screen
    "photo-1629654297299-c8506221ca97",  # terminal
    "photo-1498050108023-c5249f4df085",  # desk with laptop
    "photo-1587829741301-dc798b83add3",  # keyboard macro
    "photo-1451187580459-43490279c0fa",  # earth at night
    "picsum-232", "picsum-88", "picsum-321", "picsum-181", "picsum-171",
}


def _photo_files():
    return sorted(glob.glob(PHOTOS + "/*.webp") + glob.glob(PHOTOS + "/*.jpg"))


FALLBACK_PHOTOS = [os.path.basename(f).rsplit(".", 1)[0] for f in _photo_files()]
GENERIC_PHOTOS = [p for p in FALLBACK_PHOTOS if p.startswith("picsum-")]


def _photo_path(pid):
    for ext in (".webp", ".jpg"):
        p = os.path.join(PHOTOS, pid + ext)
        if os.path.exists(p):
            return p
    return None


def plate(cat, stem, hue, variant=0):
    """Photo background for a post, or None if no photo is available.

    Cover-fit with a little zoom and an offset, both derived from the abbrlink, so
    two posts sharing a source photo do not produce the same crop. Then a scrim
    scaled to the picture's own brightness, plus a soft dark pool under the mark.

    Photo choice leans on the category but is not locked to it. With two photos per
    category, seventeen Self-Hosted posts meant eight covers with the same picture
    and only the crop to tell them apart; `variant` (the post's index within its
    logo group) and a one-in-three fall-through to the whole pool spread them out.
    """
    if not FALLBACK_PHOTOS:
        return None
    h = hashlib.sha1(stem.encode()).digest()
    # Category photos first, then the generic abstract set. Two per category was not
    # enough: thirteen Crypto posts over two photos meant the same bitcoin-on-keyboard
    # frame three times in a nine-card grid. Widening every category's pool to about
    # ten makes a repeat rare without putting a mountain landscape on a ZFS post.
    pool_cat = [p for p in CATEGORY_PHOTO.get(cat, []) if p in FALLBACK_PHOTOS]
    pool_gen = [g for g in sorted(UNIVERSAL) if g in FALLBACK_PHOTOS and g not in pool_cat]
    # Category photos lead. A neutral frame is fine anywhere, but "rain on a window
    # at night" under a Ryzen undervolting post is worse than seeing the same server
    # rack twice: the reader notices the mismatch, not the repeat. Six in ten posts
    # take a category photo, the rest draw from the neutral set for variety.
    if pool_cat and (h[9] % 10) < 6:
        pool = pool_cat
    else:
        pool = pool_cat + pool_gen
    if not pool:
        pool = FALLBACK_PHOTOS
    src_id = pool[(h[0] + variant * 5) % len(pool)]
    src = _photo_path(src_id)
    if src is None:
        return None
    try:
        im = Image.open(src).convert("RGB")
    except Exception:
        return None

    # Zoom 1.00-1.30, then cover-crop at an offset the hash chooses.
    zoom = 1.0 + (h[2] / 255) * 0.30
    cw = int(im.width / zoom)
    ch = int(cw * H / W)
    if ch > im.height:
        ch = im.height
        cw = int(ch * W / H)
    ox = int((im.width - cw) * (h[4] / 255))
    oy = int((im.height - ch) * (h[5] / 255))
    im = im.crop((ox, oy, ox + cw, oy + ch)).resize((W, H), Image.LANCZOS)

    im = ImageEnhance.Color(im).enhance(0.80 + (h[6] / 255) * 0.15)

    # Normalise every cover to one exposure. With a brand mark in the middle, a
    # per-photo scrim was enough because the mark carried the consistency; with no
    # mark, a bright desk shot next to a black server room reads as two different
    # sites. Measure mean luminance and scale toward a common target, then a light
    # cool tint so the set shares a colour temperature too.
    from PIL import ImageStat
    import math
    target = 0.17 + (h[7] / 255) * 0.04

    # Pull the highlights down first. Mean luminance alone is a poor guide: a cargo
    # ship is mostly white container tops, so its mean can match a server room's
    # while the card still glares off the page. Clamp the 95th percentile, then
    # normalise the mean with gamma.
    g = im.convert("L")
    hist = g.histogram()
    total = sum(hist)
    cum, p95 = 0, 255
    for v, n in enumerate(hist):
        cum += n
        if cum >= total * 0.95:
            p95 = v
            break
    if p95 > 190:
        k = 190.0 / p95
        im = im.point(lambda v, kk=k: int(v * kk))

    # Two passes: one gamma move gets close, a second corrects for the fact that a
    # photo's mean does not land exactly where the curve predicts (clipping, a large
    # blown highlight). Cheap, and it converges instead of leaving bright office
    # shots 2x the brightness of a server room.
    for _ in range(2):
        lum = max(ImageStat.Stat(im.convert("L")).mean[0] / 255.0, 0.02)
        if abs(lum - target) / target < 0.12:
            break
        gamma = max(0.25, min(4.5, math.log(target) / math.log(lum)))
        im = im.point(lambda v, g=gamma: int(255 * ((v / 255) ** g)))
    # A touch of contrast back, since lifting shadows flattens the picture.
    im = ImageEnhance.Contrast(im).enhance(1.12)

    # Cool cast, heavier on already-cool photos so the whole set leans the same way.
    im = Image.blend(im, Image.new("RGB", im.size, (8, 13, 26)), 0.11)

    # A flat veil on top: exposure is normalised, so this only guards against a
    # blown highlight, it is not doing the work any more.
    scrim = 0.16

    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    for y in range(H):
        t = max(0.0, (y - H * 0.30) / (H * 0.70))
        od.line([(0, y), (W, y)], fill=(5, 6, 10, int(255 * scrim * (t ** 1.7))))
    od.rectangle([0, 0, W, H], fill=(5, 6, 10, int(255 * scrim * 0.45)))

    # Vignette instead of the old centre pool. The dark pool existed to hold the
    # brand mark; with no mark in the middle it read as a hole. A soft edge
    # darkening keeps the eye on the picture and matches the dark theme without
    # drawing attention to anything that is not there.
    vig = Image.new("L", (W, H), 0)
    ImageDraw.Draw(vig).ellipse([-W * .10, -H * .18, W * 1.10, H * 1.18], fill=255)
    vig = vig.filter(ImageFilter.GaussianBlur(90))
    dark = Image.new("RGBA", (W, H), (3, 4, 8, 255))
    dark.putalpha(vig.point(lambda v: int((255 - v) * 0.55)))
    ov = Image.alpha_composite(ov, dark)
    return Image.alpha_composite(im.convert("RGBA"), ov)


def make(slug, hue, lshift, out_path, icon_size=170, cat=None, variant=0):
    stem = os.path.basename(out_path).rsplit(".", 1)[0]
    img = plate(cat, stem, hue, variant)
    if img is None:
        img = field(hue, lshift).convert("RGBA")

    # Deterministic grain, seeded from the abbrlink. Image.effect_noise() draws from
    # an unseeded RNG, so re-rendering an unchanged post produced different bytes
    # every time and a full --all rewrote all 103 files. Same input now yields the
    # same file, which keeps git diffs honest and lets the cache hash stay stable.
    stem = os.path.basename(out_path).rsplit(".", 1)[0]
    rnd = random.Random(int.from_bytes(hashlib.sha1(stem.encode()).digest()[:4], "big"))
    # Uniform bytes squeezed toward mid-grey: a flat 0-255 field is far higher
    # contrast than the sigma=22 gaussian effect_noise() used before, and webp then
    # spent ~3x the bytes encoding grain nobody can see (55 KB vs 15 KB a cover).
    lut = bytes(128 + int((v - 127.5) * 0.35) for v in range(256))
    n = Image.frombytes("L", (W, H), rnd.randbytes(W * H)).point(lut)
    n = Image.merge("RGB", (n, n, n))
    img = Image.blend(img.convert("RGB"), ImageChops.overlay(img.convert("RGB"), n), 0.05)

    img.save(out_path, "WEBP", quality=82, method=6)
    return out_path


def pick_icon(title, tags, cat, slug_text):
    blob = " ".join([title, " ".join(tags), slug_text]).lower()
    for key in sorted(KEYWORDS, key=len, reverse=True):
        if re.search(r"(?<![a-z0-9])" + re.escape(key) + r"(?![a-z0-9])", blob):
            slug = KEYWORDS[key]
            if os.path.exists(os.path.join(ICON_SRC, slug + ".svg")):
                return slug
            # A slug missing from simple-icons used to fail silently: make() returned
            # None, main() kept the old cover, and the post shipped with a text cover
            # in an otherwise text-free set. Fall through instead of returning it.
            print(f"  ! missing icon '{slug}' for '{key}' — falling back")
            break
    return CATEGORY_DEFAULT.get(cat, "github")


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
        tagblock = re.search(r"^tags:\s*\n((?:[ \t]*-.*\n?)+)", head, re.M)
        if not (title and cover and abbr):
            continue
        tags = [t.strip().lstrip("- ").strip()
                for t in (tagblock.group(1).splitlines() if tagblock else []) if t.strip()]
        out.append({
            "path": path,
            "title": title.group(1).strip().strip('"'),
            "cat": cat.group(1).strip() if cat else "Software",
            "cover": cover.group(1).strip(),
            "key": abbr.group(1).strip(),
            "tags": tags,
            "slug": os.path.basename(path)[:-3].replace("-", " "),
        })
    return out


def main():
    dry = "--dry" in sys.argv
    posts = read_posts()

    # --only <abbrlink>[,<abbrlink>] renders just those posts. The daily pipeline
    # calls this once per new post: it runs under /usr/bin/python3 (the only
    # interpreter here with cairosvg), so it cannot import this module directly.
    if "--only" in sys.argv:
        want = sys.argv[sys.argv.index("--only") + 1].split(",")
        todo = [p for p in posts if p["key"] in want]
        missing = set(want) - {p["key"] for p in todo}
        if missing:
            print(f"no such post: {sorted(missing)}")
            return 2
        # Reuse the full-run grouping so a new post sharing TradingView still lands
        # on a different hue than its siblings.
        groups = {}
        for p in posts:
            groups.setdefault(pick_icon(p["title"], p["tags"], p["cat"], p["slug"]), []).append(p["key"])
        made = 0
        for p in todo:
            slug = pick_icon(p["title"], p["tags"], p["cat"], p["slug"])
            d = hashlib.sha1(p["key"].encode()).digest()
            siblings = groups[slug]
            n, idx = len(siblings), siblings.index(p["key"]) + 1
            if n > 1:
                spread = min(72.0, 30.0 + 4.0 * n)
                off = (idx - 1) / (n - 1) - 0.5
                hue = CATEGORY_HUE.get(p["cat"], 212) + off * spread
                lshift = off * 0.55 + (d[1] / 255 - 0.5) * 0.25
            else:
                hue = CATEGORY_HUE.get(p["cat"], 212) + (d[3] / 255 - 0.5) * 12
                lshift = d[1] / 255 - 0.5
            os.makedirs(COVERS, exist_ok=True)
            out = os.path.join(COVERS, f"{p['key']}.webp")
            if make(slug, hue, lshift, out, cat=p["cat"], variant=idx):
                made += 1
                print(f"{p['key']} {slug} {os.path.getsize(out)}B")
                new_ref = f"/img/covers/{p['key']}.webp"
                if p["cover"] != new_ref:
                    raw = open(p["path"], encoding="utf-8").read()
                    open(p["path"], "w", encoding="utf-8").write(
                        raw.replace(f"cover: {p['cover']}", f"cover: {new_ref}", 1))
        return 0 if made == len(todo) else 1

    if "--sample" in sys.argv:
        n = int(sys.argv[sys.argv.index("--sample") + 1])
        os.makedirs("/tmp", exist_ok=True)
        outs = []
        for i, p in enumerate(posts[:n]):
            d = hashlib.sha1(p["key"].encode()).digest()
            slug = pick_icon(p["title"], p["tags"], p["cat"], p["slug"])
            hue = CATEGORY_HUE.get(p["cat"], 212)
            o = f"/tmp/cv_{p['key']}.webp"
            if make(slug, hue, (d[1] / 255 - 0.5), o, cat=p["cat"], variant=i):
                outs.append(o)
                print(f"  {p['key']:10s} {p['cat']:18s} {slug:14s} -> {o}")
        return 0

    print(f"posts {len(posts)}")
    if dry:
        from collections import Counter
        c = Counter(pick_icon(p["title"], p["tags"], p["cat"], p["slug"]) for p in posts)
        print("icon spread:", c.most_common())
        return 0

    os.makedirs(COVERS, exist_ok=True)

    # Pre-pass: how many posts share each mark. Fourteen Investing posts all land
    # on TradingView, and a +/-9 degree hue jitter is not enough to tell them apart
    # — two of them side by side read as the same file. Spread the whole group
    # across a wide hue band instead, so repeats stay in the category's colour
    # family but are unmistakably different images.
    picks = [(p, pick_icon(p["title"], p["tags"], p["cat"], p["slug"])) for p in posts]
    groups = {}
    for p, slug in picks:
        groups.setdefault(slug, []).append(p["key"])
    seen = {}

    done = 0
    for i, (p, slug) in enumerate(picks, 1):
        d = hashlib.sha1(p["key"].encode()).digest()
        n = len(groups[slug])
        idx = seen[slug] = seen.get(slug, 0) + 1
        if n > 1:
            # Widen with the group size: 2 repeats need ~40 degrees, 14 need ~70.
            spread = min(72.0, 30.0 + 4.0 * n)
            off = (idx - 1) / (n - 1) - 0.5
            hue = CATEGORY_HUE.get(p["cat"], 212) + off * spread
            lshift = off * 0.55 + (d[1] / 255 - 0.5) * 0.25
        else:
            hue = CATEGORY_HUE.get(p["cat"], 212) + (d[3] / 255 - 0.5) * 12
            lshift = d[1] / 255 - 0.5
        out = os.path.join(COVERS, f"{p['key']}.webp")
        if make(slug, hue, lshift, out, cat=p["cat"], variant=idx):
            done += 1
            print(f"  [{i}/{len(posts)}] {p['key']} {slug:14s} {p['title'][:40]}")
            new_ref = f"/img/covers/{p['key']}.webp"
            if p["cover"] != new_ref:
                raw = open(p["path"], encoding="utf-8").read()
                open(p["path"], "w", encoding="utf-8").write(
                    raw.replace(f"cover: {p['cover']}", f"cover: {new_ref}", 1))
    print(f"\ngenerated {done} covers")
    if done != len(posts):
        # Never let a silent skip through again: a post that failed keeps its old
        # cover, which is how one text cover survived in a text-free set.
        missing = [p["key"] for p, slug in picks
                   if not os.path.exists(os.path.join(COVERS, f"{p['key']}.webp"))]
        print(f"FAILED {len(posts) - done}: {missing}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
