#!/usr/bin/env python3
"""给 Bytecraft 按文章主题配真实技术照片，跟 macin.top 共用一套照片池。

为什么重做：原来 157 篇封面里，有 5 组图片内容完全相同（每组 5-6 篇共用
同一张），还有悬索桥、太空地球这种跟技术无关的图混进来。列表页一屏就能
看到重复。

做法与中文站一致：先按标题关键词匹配主题池，没命中再按分类兜底；同一池内
按 abbrlink 轮换 + 不同裁切窗口。

用法：
  python3 tools/gen_covers_topic.py --sample 8
  python3 tools/gen_covers_topic.py --force
"""
import argparse
import hashlib
import random
import re
from collections import Counter
from pathlib import Path

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

SITE = Path('/root/enblog')
POSTS = SITE / 'source' / '_posts'
OUT = SITE / 'source' / 'img' / 'covers'
TOPICS = Path('/root/.hermes/profiles/chengxuyuan/data/photo-topics')

W, H = 1200, 630
QUALITY = 82

# 英文标题关键词 → 主题大类
KEYWORDS = [
    ('hard drive', 'storage'), ('hard disk', 'storage'), ('hdd', 'storage'),
    ('ssd', 'storage'), ('zfs', 'storage'), ('raid', 'storage'),
    ('storage', 'storage'), ('backup', 'storage'), ('filesystem', 'storage'),
    ('vram', 'ai'), ('gpu', 'ai'), ('npu', 'ai'), ('inference', 'ai'),
    ('quantis', 'ai'), ('quantiz', 'ai'), ('local llm', 'ai'), ('llm', 'ai'),
    ('embedding', 'ai'), ('model', 'ai'), ('token', 'ai'), ('agent', 'ai'),
    # 硬件类文章多是算力话题（显存、带宽、TOPS、跑分），归 AI 比归存储准
    ('memory', 'ai'), ('tops', 'ai'), ('bandwidth', 'ai'), ('rtx', 'ai'),
    ('cinebench', 'ai'), ('undervolt', 'ai'), ('watt', 'ai'),
    ('unified memory', 'ai'), ('arc pro', 'ai'), ('arc a', 'ai'),
    ('firmware', 'linux'), ('blob', 'linux'), ('driver', 'linux'),
    ('vps', 'server'), ('server', 'server'), ('homelab', 'server'),
    ('self-host', 'server'), ('selfhost', 'server'), ('datacenter', 'server'),
    ('data center', 'server'), ('rack', 'server'), ('egress', 'server'),
    ('proxmox', 'server'), ('docker', 'linux'), ('container', 'linux'),
    ('linux', 'linux'), ('ubuntu', 'linux'), ('debian', 'linux'),
    ('sshd', 'linux'), ('nftables', 'linux'), ('fail2ban', 'linux'),
    ('kernel', 'linux'), ('llvm', 'linux'), ('systemd', 'linux'),
    ('flock', 'linux'), ('cron', 'linux'), ('shell', 'linux'),
    ('windows', 'windows'),
    ('macos', 'mac'), ('mac mini', 'mac'), ('apple silicon', 'mac'),
    ('wireguard', 'proxy'), ('tailscale', 'proxy'), ('vpn', 'proxy'),
    ('mtu', 'proxy'), ('tunnel', 'proxy'), ('proxy', 'proxy'),
    ('router', 'router'), ('switch', 'router'), ('ethernet', 'router'),
    ('bitcoin', 'security'), ('monero', 'security'), ('crypto', 'security'),
    ('wallet', 'security'), ('quantum', 'security'), ('ransom', 'security'),
    ('lockout', 'security'), ('hardening', 'security'), ('exploit', 'security'),
    ('tax', 'finance'), ('portfolio', 'finance'), ('hedg', 'finance'),
    ('investing', 'finance'), ('investor', 'finance'), ('currency', 'finance'),
    ('yield', 'finance'), ('stablecoin', 'finance'), ('t-bill', 'finance'),
    ('broker', 'finance'), ('equity', 'finance'), ('market', 'finance'),
    ('schema', 'software'), ('json', 'software'), ('api', 'software'),
    ('python', 'software'), ('code', 'software'), ('script', 'software'),
    ('benchmark', 'software'), ('latency', 'software'),
]

CAT_TOPIC = {
    'ai': 'ai', 'hardware': 'ai', 'self-hosted': 'server',
    'crypto & web3': 'security', 'investing': 'finance',
    'servers & network': 'server', 'software': 'software',
    'linux': 'linux', 'security': 'security', 'storage': 'storage',
}
DEFAULT_TOPIC = 'server'

EXCLUDE = {
    'app-interface-screen__photo-1717323454555-f053c31ff4b4.jpg',
    'data-center__photo-1451187580459-43490279c0fa.jpg',
    'data-center__photo-1715026323215-a2dbb71272f6.jpg',
    'data-server-room__photo-1614508569207-3295ac89d75f.jpg',
    'data-server-room__photo-1763128516808-785e80c1dd68.jpg',
    'credit-card-phone__photo-1556742521-9713bf272865.jpg',
    'linux-terminal__photo-1607743386760-88ac62b89b8a.jpg',
    # 明确显示 iOS 主屏/iPhone 界面的图，手机类统一用中性特写
    'smartphone-closeup__photo-1480694313141-fce5e697ee25.jpg',
    'smartphone-closeup__photo-1531312267124-cd1f431feb1e.jpg',
    'smartphone-closeup__photo-1535303311164-664fc9ec6532.jpg',
}

TOPIC_SOURCES = {
    'software': ['monitor-screen-code', 'laptop-code', 'coding-screen-dark',
                 'programming-screen-dark', 'code-on-monitor',
                 'app-interface-screen', 'keyboard-typing'],
    'ai': ['artificial-intelligence-chip', 'machine-learning', 'neural-network',
           'server-gpu', 'gpu-graphics-card'],
    'server': ['server-rack', 'data-server-room', 'network-switch',
               'ethernet-cable', 'data-center'],
    'storage': ['hard-drive', 'ssd', 'usb-drive'],
    'linux': ['linux-terminal', 'circuit-board', 'motherboard-closeup', 'raspberry-pi'],
    'windows': ['windows-laptop'],
    'mac': ['macbook-desk'],
    'phone': ['smartphone-closeup'],
    'router': ['router', 'network-switch', 'ethernet-cable'],
    'proxy': ['vpn-network-cable', 'ethernet-cable', 'network-switch'],
    'finance': ['credit-card-phone'],
    'security': ['cybersecurity-lock', 'encryption-code', 'circuit-board'],
}


def load_groups():
    raw = {}
    for f in sorted(TOPICS.glob('*.jpg')):
        if f.stat().st_size < 20000 or f.name in EXCLUDE:
            continue
        raw.setdefault(f.name.split('__')[0], []).append(f)
    groups = {}
    for big, parts in TOPIC_SOURCES.items():
        pool = []
        for part in parts:
            pool += raw.get(part, [])
        if pool:
            groups[big] = pool
    return groups


def parse_post(p):
    t = p.read_text(encoding='utf-8', errors='ignore')
    m = re.match(r'^---\r?\n([\s\S]*?)\r?\n---', t)
    if not m:
        return None
    fm = m.group(1)
    title = re.search(r'^title:\s*(.+)$', fm, re.M)
    abbr = re.search(r'^abbrlink:\s*[\'"]?([0-9A-Za-z_-]+)', fm, re.M)
    if not abbr:
        return None
    title = title.group(1).strip().strip('"').strip("'") if title else ''
    cat = ''
    blk = re.search(r'^categories:\s*\n((?:\s+-.*\n)+)', fm, re.M)
    if blk:
        mm = re.search(r'^\s*-\s*(?!-)(.+)$', blk.group(1), re.M)
        if mm:
            cat = mm.group(1).strip()
    return {'title': title, 'abbr': abbr.group(1), 'cat': cat}


def pick_topic(rec):
    low = rec['title'].lower()
    for kw, topic in KEYWORDS:
        if kw in low:
            return topic, f'标题「{kw}」'
    cat = rec['cat'].strip().lower()
    if cat in CAT_TOPIC:
        return CAT_TOPIC[cat], f'分类「{cat}」'
    return DEFAULT_TOPIC, '默认'


def seed_of(abbr):
    return int(hashlib.md5(abbr.encode()).hexdigest()[:12], 16)


def make_cover(rec, groups, dst, topic=None, idx=None):
    if topic is None:
        topic, _ = pick_topic(rec)
    pool = groups.get(topic) or groups[DEFAULT_TOPIC]
    s = seed_of(rec['abbr'])
    src = pool[idx if idx is not None else s % len(pool)]

    img = Image.open(src).convert('RGB')
    iw, ih = img.size
    scale = max(W / iw, H / ih)
    cw, ch = min(int(W / scale), iw), min(int(H / scale), ih)
    max_x, max_y = iw - cw, ih - ch
    rnd = random.Random(s >> 8)
    x = rnd.randint(0, max_x) if max_x > 0 else 0
    y = rnd.randint(0, max_y) if max_y > 0 else 0
    img = img.crop((x, y, x + cw, y + ch)).resize((W, H), Image.Resampling.LANCZOS)

    rnd2 = random.Random(s >> 20)
    img = ImageEnhance.Color(img).enhance(0.82 + rnd2.uniform(-0.06, 0.06))
    img = ImageEnhance.Contrast(img).enhance(1.08 + rnd2.uniform(-0.05, 0.05))
    img = ImageEnhance.Brightness(img).enhance(0.97 + rnd2.uniform(-0.04, 0.04))

    vig = Image.new('L', (W, H), 0)
    d = ImageDraw.Draw(vig)
    d.ellipse([-W * 0.22, -H * 0.22, W * 1.22, H * 1.22], fill=255)
    vig = vig.filter(ImageFilter.GaussianBlur(110))
    img = Image.composite(img, ImageEnhance.Brightness(img).enhance(0.84), vig)

    dst.parent.mkdir(parents=True, exist_ok=True)
    img.save(dst, 'WEBP', quality=QUALITY, method=6)
    return dst.stat().st_size, topic, src.name


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--sample', type=int, default=0)
    ap.add_argument('--force', action='store_true')
    ap.add_argument('--dry', action='store_true')
    args = ap.parse_args()

    groups = load_groups()
    if not groups:
        raise SystemExit('照片池是空的，先跑 /root/blog/tools/fetch_topic_photos.py')
    print('主题组：' + '，'.join(f'{k}({len(v)})' for k, v in sorted(groups.items())))

    recs = [r for r in (parse_post(p) for p in sorted(POSTS.glob('*.md'))) if r]
    print(f'文章 {len(recs)} 篇')

    if args.sample:
        outdir = Path('/tmp/en-sample')
        outdir.mkdir(parents=True, exist_ok=True)
        for r in recs[:args.sample]:
            kb, topic, src = make_cover(r, groups, outdir / f"{r['abbr']}.webp")
            print(f'  {topic:10s} {kb / 1024:3.0f}KB  {r["title"][:52]}')
        return

    todo = [r for r in recs if args.force or not (OUT / f"{r['abbr']}.webp").exists()]
    print(f'待生成 {len(todo)} 张')
    if args.dry:
        return

    # 同池内均匀分配，避免同一张图被多篇共用
    need = Counter(pick_topic(r)[0] for r in todo)
    loads = {k: [0] * len(groups.get(k, [])) for k in groups}
    assign = {}
    for r in todo:
        topic, _ = pick_topic(r)
        pool = groups.get(topic) or groups[DEFAULT_TOPIC]
        cap = max(-(-need.get(topic, 1) // len(pool)), 1)
        base = seed_of(r['abbr']) % len(pool)
        for step in range(len(pool)):
            k = (base + step) % len(pool)
            if loads[topic][k] < cap:
                assign[r['abbr']] = (topic, k)
                loads[topic][k] += 1
                break
        else:
            assign[r['abbr']] = (topic, base)

    total = 0
    used = Counter()
    for n, r in enumerate(todo, 1):
        topic, idx = assign[r['abbr']]
        kb, tp, _ = make_cover(r, groups, OUT / f"{r['abbr']}.webp", topic, idx)
        total += kb
        used[tp] += 1
    print(f'完成：{len(todo)} 张，{total / 1048576:.1f}MB')
    print('主题分布：' + '，'.join(f'{k}={v}' for k, v in used.most_common()))


if __name__ == '__main__':
    main()
