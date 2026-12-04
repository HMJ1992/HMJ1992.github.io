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

from PIL import Image, ImageChops, ImageDraw, ImageFilter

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


def make(slug, hue, lshift, out_path, icon_size=170):
    img = field(hue, lshift).convert("RGBA")
    ic = rasterise(slug, icon_size)
    if ic is None:
        return None

    # Uniform container. simple-icons vary wildly in silhouette — a filled disc,
    # a thin diamond, a detailed elephant — so scaling them to one height still
    # left the row looking uneven. A fixed-size translucent plate with a hairline
    # border gives every cover the same anchor, and the glyph varies inside it.
    plate = 300
    px0, py0 = (W - plate) // 2, (H - plate) // 2
    chip = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    cd = ImageDraw.Draw(chip)
    cd.rounded_rectangle([px0, py0, px0 + plate, py0 + plate], radius=74,
                         fill=(255, 255, 255, 13),
                         outline=(255, 255, 255, 46), width=2)
    # Inner highlight along the top edge: reads as a lit surface, not a flat box.
    cd.arc([px0 + 6, py0 + 6, px0 + plate - 6, py0 + plate - 6],
           start=200, end=340, fill=(255, 255, 255, 40), width=2)
    img = Image.alpha_composite(img, chip)

    gx, gy = (W - ic.width) // 2, (H - ic.height) // 2

    # Colour bloom behind the mark so it reads as lit rather than pasted on.
    tint = Image.new("RGBA", ic.size, hls_rgb(hue, 0.58, 0.60) + (255,))
    tint.putalpha(ic.split()[-1].point(lambda a: int(a * 0.5)))
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    glow.paste(tint, (gx, gy), tint)
    glow = glow.filter(ImageFilter.GaussianBlur(44))
    img = Image.alpha_composite(img, glow)

    img.paste(ic, (gx, gy), ic)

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

    img.save(out_path, "WEBP", quality=90, method=6)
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
            if make(slug, hue, lshift, out):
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
        for p in posts[:n]:
            d = hashlib.sha1(p["key"].encode()).digest()
            slug = pick_icon(p["title"], p["tags"], p["cat"], p["slug"])
            hue = CATEGORY_HUE.get(p["cat"], 212)
            o = f"/tmp/cv_{p['key']}.webp"
            if make(slug, hue, (d[1] / 255 - 0.5), o):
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
        if make(slug, hue, lshift, out):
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
