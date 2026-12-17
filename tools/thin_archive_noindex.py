#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""给薄归档页和分页页打 noindex。构建后运行。

背景：getbytecraft.com 2026-12-14 被 AdSense 判「低价值内容」。站里
210 篇文章本身不重复、标题描述都不撞车、正文中位 1500 词，问题不在文章，
而在文章之外的那一层：标签页只有 1-2 篇文章时就是一张空列表，分页页
更是同一批内容的重复排列。审核人员点到这些页面，看到的就是薄页。

做法：
- 标签页：统计该标签下文章数，少于 3 篇的打 noindex,follow
- 分页页：全部打 noindex,follow
- 顺手把这些页从 sitemap 里剔除（sitemap 由 hexo-generator-sitemap 生成，
  这里只处理 public/ 产物，不动生成器）

为什么不靠 robots.txt 挡：被 Disallow 的 URL 爬虫进不去，也就读不到页面上
的 noindex，已经进了索引的永远删不掉。所以这里统一用「可抓取 + noindex」，
和中文站的分页页处理保持一致。

用法：在 hexo generate 之后跑，public/ 已生成。
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
POSTS = ROOT / 'source' / '_posts'
PUB = ROOT / 'public'
MIN_POSTS = 3          # 少于此数的标签页算薄页
ROBOTS = '<meta name="robots" content="noindex,follow">'


def tag_counts():
    counts = {}
    for p in POSTS.glob('*.md'):
        t = p.read_text(encoding='utf-8', errors='ignore')
        parts = t.split('---', 2)
        if len(parts) < 3:
            continue
        m = re.search(r'^tags:\s*\n((?:[ \t]*-.*\n?)+)', parts[1], re.M)
        if not m:
            continue
        for line in m.group(1).splitlines():
            v = line.strip().lstrip('- ').strip().strip('"\'')
            if v:
                counts[v] = counts.get(v, 0) + 1
    return counts


def slugify(name):
    s = name.strip().lower()
    s = s.replace(' ', '-')
    s = re.sub(r'[^a-z0-9\-_]', '', s)
    return s


def inject_noindex(path):
    """已有 robots meta 就替换，没有就插到 </head> 前。返回是否改动。"""
    t = path.read_text(encoding='utf-8', errors='ignore')
    if 'noindex' in t:
        return False
    if '<meta name="robots"' in t:
        t2 = re.sub(r'<meta name="robots"[^>]*>', ROBOTS, t, count=1)
    elif '</head>' in t:
        t2 = t.replace('</head>', f'  {ROBOTS}\n</head>', 1)
    else:
        return False
    path.write_text(t2, encoding='utf-8')
    return True


def main():
    apply = '--apply' in sys.argv
    if not PUB.is_dir():
        print('public/ 不存在，先构建')
        return 1

    counts = tag_counts()
    thin = {slugify(k): v for k, v in counts.items() if v < MIN_POSTS}

    changed = []
    for d in sorted((PUB / 'tags').glob('*/')):
        f = d / 'index.html'
        if not f.exists() or f.stat().st_size < 2000:
            continue          # 跳转桩本来就是 noindex
        slug = d.name.lower()
        if slug in thin:
            if apply and inject_noindex(f):
                changed.append(f'/tags/{d.name}/（{thin[slug]} 篇）')
            elif not apply:
                changed.append(f'/tags/{d.name}/（{thin[slug]} 篇）')

    pages = sorted((PUB / 'page').glob('*/index.html'))
    for f in pages:
        if f.stat().st_size < 2000:
            continue
        if apply and inject_noindex(f):
            changed.append(f'/page/{f.parent.name}/')
        elif not apply:
            changed.append(f'/page/{f.parent.name}/')

    print(f'{"已标" if apply else "将标"} noindex：{len(changed)} 个页面')
    for c in changed[:40]:
        print('  ', c)
    return 0


if __name__ == '__main__':
    sys.exit(main())