#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""给历史文章补 Sources 小节，只用手稿生成时实际拿到的来源链接。

2026-12-14 AdSense 整改后要求每篇有 Sources 小节。新文章产线已经强制了，
但 12-04 到 12-13 的 38 篇没有——它们的手稿生成记录在 daily_ledger.jsonl 里，
sources 字段就是当时喂给模型的真实链接。用这批补，是如实的，不是编的。

先验证链接可达（200/403/401 都算活着，403 是拦爬虫不是死链），
只写活着的；一个活的都没有就不写。

用法：
    backfill_sources.py            # 演练：列出会写什么
    backfill_sources.py --apply    # 真写
"""
import json
import pathlib
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

LEDGER = pathlib.Path('/root/.hermes/profiles/chengxuyuan/data/bytecraft/daily_ledger.jsonl')
POSTS = pathlib.Path('/root/enblog/source/_posts')
PROXY = 'http://127.0.0.1:7897'
UA = ('Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 '
      '(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36')
ALIVE = {'200', '301', '302', '403', '401', '429'}


def check(url):
    for extra in (['-x', PROXY], ['--noproxy', '*']):
        p = subprocess.run(
            ['curl', '-sS', '-o', '/dev/null', '-w', '%{http_code}', '--max-time', '20',
             '-L', '--http2', '-A', UA, *extra, url],
            capture_output=True, text=True)
        code = (p.stdout or '').strip()
        if code and code != '000':
            return url, code
    return url, '000'


def title_for(url):
    """把 URL 变成一个可读标题：域名 + 路径末段。"""
    from urllib.parse import urlsplit
    s = urlsplit(url)
    host = s.netloc.replace('www.', '')
    seg = [x for x in s.path.split('/') if x]
    tail = seg[-1] if seg else ''
    tail = tail.replace('.html', '').replace('.pdf', '').replace('-', ' ').replace('_', ' ')
    tail = tail[:70].strip()
    return f'{host} — {tail}' if tail else host


def main():
    apply = '--apply' in sys.argv
    rows = [json.loads(l) for l in LEDGER.read_text(encoding='utf-8').splitlines() if l.strip()]
    rows = [r for r in rows if r.get('sources') and r.get('path')]

    # 收集所有 URL 一次性并发验证
    urls = sorted({u for r in rows for u in r['sources']})
    print(f'验证 {len(urls)} 个来源链接…', flush=True)
    with ThreadPoolExecutor(max_workers=8) as ex:
        res = dict(ex.map(check, urls))
    bad = {u: c for u, c in res.items() if c not in ALIVE}
    print(f'  活着 {len(res) - len(bad)}，不可达 {len(bad)}')
    for u, c in list(bad.items())[:8]:
        print(f'    {c} {u[:90]}')

    written = skipped = 0
    for r in rows:
        p = pathlib.Path(r['path'])
        if not p.exists():
            continue
        t = p.read_text(encoding='utf-8')
        if '## Sources' in t:
            skipped += 1
            continue
        good = [u for u in r['sources'] if res.get(u) in ALIVE]
        if len(good) < 2:
            skipped += 1
            continue
        block = '\n## Sources\n\n' + '\n'.join(
            f'- [{title_for(u)}]({u})' for u in good) + '\n'
        if apply:
            p.write_text(t.rstrip('\n') + '\n' + block, encoding='utf-8')
        written += 1
        if written <= 3:
            print(f'  {"写" if apply else "将写"} {p.name[:52]}: {len(good)} 个链接')

    print(f'\n{"已补" if apply else "待补"} {written} 篇，跳过 {skipped} 篇')


if __name__ == '__main__':
    main()
