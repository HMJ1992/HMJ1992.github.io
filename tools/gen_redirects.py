#!/usr/bin/env python3
"""旧地址补跳转页：把已经死掉的分类/标签地址并到现存页面。

背景
----
2026-12-10 Search Console 报「站点地图中的网页无法编入索引（未找到 404）」。
实测线上 sitemap 272 条全部 200，站内也没有指向死链的内链——问题在历史地址：
分类从平铺改成分层（/categories/bitcoin/ → /categories/crypto/bitcoin/），
标签被 normalize_tags.py 合并、删单篇标签，旧地址在 Google 那边还留着。

处理口径（重要）
----------------
- **分类 24 个：全部补跳转。** 每个都有明确的新家，一对一映射，没有任何歧义。
- **标签：只补有继承者的（9 个）。** 例如 costs/fee/fees → cost、vpn → wireguard。
- **其余约 260 个旧标签：保持 404，不补。** 它们是「只有一篇文章」的薄标签页，
  当初就是按这个标准删的。给它们批量补跳转等于把删掉的薄页原样加回来；
  而且旧标签没有对应页面，只能指向标签总览，Google 会把这种跳转判成「软 404」，
  等于把「未找到」换成另一种报错。删除的内容返回 404 是正确状态，Google 处理完
  就不再报，不需要动。

为什么写进 public/ 而不是 source/
----------------------------------
放 source/ 里 Hexo 会把它当普通页面，套上主题模板重新渲染，meta refresh 和
noindex 会被埋进正文。直接写进构建产物最省事，代价是要挂在构建脚本里每次重建。

用法
----
  gen_redirects.py --dry
  gen_redirects.py
"""
import sys
from pathlib import Path

# 从脚本位置推导项目根目录：CI 的工作目录不是 /root/enblog，写死会让构建挂掉。
ROOT = Path(__file__).resolve().parent.parent
BASE = "https://getbytecraft.com"

# 旧平铺分类 → 新的分层分类
CAT_MAP = {
    "ai-hardware": "ai/ai-hardware",
    "local-llm": "ai/local-llm",
    "tools": "ai/tools",
    "bitcoin": "crypto/bitcoin",
    "defi": "crypto/defi",
    "ethereum": "crypto/ethereum",
    "nodes": "crypto/nodes",
    "onchain": "crypto/onchain",
    "wallets": "crypto/wallets",
    "homelab": "hardware/homelab",
    "pc-builds": "hardware/pc-builds",
    "storage": "hardware/storage",
    "brokers": "investing/brokers",
    "index-funds": "investing/index-funds",
    "certification": "it/certification",
    "remote-work": "it/remote-work",
    "docker": "servers/docker",
    "linux": "servers/linux",
    "networking": "servers/networking",
    "vps": "servers/vps",
    "web-servers": "servers/web-servers",
    "automation": "software/automation",
    "privacy": "software/privacy",
    "self-hosting": "self-hosted",
}

# 旧标签 → 现存标签。只列有明确继承者的；其余旧标签保持 404。
TAG_MAP = {
    "costs": "cost",
    "fee": "cost",
    "fees": "cost",
    "expense": "cost",
    "self-hosted": "self-hosting",
    "llm": "local-llm",
    "vpn": "wireguard",
    "web-servers": "nginx",
    "prompt": "prompting",
    "containers": "docker",
    "node": "nodes",
    "tracking": "portfolio",
}

TPL = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Page moved</title>
<link rel="canonical" href="{target}">
<meta name="robots" content="noindex,follow">
<meta http-equiv="refresh" content="0; url={target}">
<script>location.replace("{target}");</script>
</head>
<body>
<p>This page has moved to <a href="{target}">{target}</a>.</p>
</body>
</html>
"""


def emit(out_dir, kind, old, new, dry):
    target = f"{BASE}/{kind}/{new}/"
    dest = out_dir / kind / old / "index.html"
    if dry:
        print(f"{kind}/{old:18s} -> {target}")
        return 1
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(TPL.format(target=target), encoding="utf-8")
    return 1


def main():
    dry = "--dry" in sys.argv
    out_dir = Path(sys.argv[sys.argv.index("--dir") + 1]) if "--dir" in sys.argv else ROOT / "public"
    n = 0
    for old, new in sorted(CAT_MAP.items()):
        n += emit(out_dir, "categories", old, new, dry)
    for old, new in sorted(TAG_MAP.items()):
        n += emit(out_dir, "tags", old, new, dry)
    verb = "将写入" if dry else "已写入"
    print(f"[redirects] {verb} {n} 个旧地址跳转页"
          f"（分类 {len(CAT_MAP)}、标签 {len(TAG_MAP)}）-> {out_dir}")


if __name__ == "__main__":
    main()