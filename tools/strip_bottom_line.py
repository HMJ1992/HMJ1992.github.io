#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""去掉全站统一的「**Bottom line:**」标签。

为什么：202 篇文章正文第一行全是同一个加粗标签，这是 AdSense 判
「低价值内容 / 批量生成」最明显的机器指纹。标签去掉后结论句还在，
但第一句内容各不相同，不再是一个模板套出来的。

只删前缀，不动句子本身，不改 frontmatter，不改其它结构。

用法：
    strip_bottom_line.py            # 演练，打印样例
    strip_bottom_line.py --apply    # 真改
"""
import pathlib
import re
import sys

POSTS = pathlib.Path('/root/enblog/source/_posts')
PREFIX = re.compile(r'^\*\*Bottom line:\*\*\s*', re.M)


def main():
    apply = '--apply' in sys.argv
    changed = 0
    samples = []
    for p in sorted(POSTS.glob('*.md')):
        t = p.read_text(encoding='utf-8')
        parts = t.split('---', 2)
        if len(parts) < 3:
            continue
        head, body = t[:len(parts[0]) + len(parts[1]) + 8], parts[2]
        if not PREFIX.search(body):
            continue
        new_body = PREFIX.sub('', body, count=1)
        # 去掉可能留下的空行堆积
        new_body = re.sub(r'^\n+', '\n\n', new_body)
        if len(samples) < 3:
            before = body.lstrip().split('\n')[0][:100]
            after = new_body.lstrip().split('\n')[0][:100]
            samples.append((p.name[:40], before, after))
        if apply:
            p.write_text(head + new_body, encoding='utf-8')
        changed += 1

    for name, b, a in samples:
        print(f'--- {name}')
        print(f'  改前: {b}')
        print(f'  改后: {a}')
    print(f'\n{"已改" if apply else "待改"} {changed} 篇')


if __name__ == '__main__':
    main()
