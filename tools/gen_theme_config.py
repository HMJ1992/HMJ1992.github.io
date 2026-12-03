#!/usr/bin/env python3
"""Generate English Butterfly config from the zh source config, block by block."""
import re, pathlib

src = pathlib.Path('/root/blog/_config.butterfly.yml').read_text(encoding='utf-8')
dst = pathlib.Path('/root/enblog/_config.butterfly.yml')

def cut(text, start_marker, end_marker, replacement):
    i = text.index(start_marker)
    j = text.index(end_marker, i)
    return text[:i] + replacement + text[j:]

MENU = '''menu:
  AI Tools||fa-solid fa-robot||hide:
    ChatGPT: https://chatgpt.com/
    Claude: /categories/ai/claude
    Gemini: https://gemini.google.com/app
    Perplexity: https://www.perplexity.ai/
    Grok: https://grok.com/
    Local LLMs: /categories/ai/local-llm
    Agents: /categories/ai/agents
  Web3||fa-solid fa-coins||hide:
    Wallets: /categories/web3/wallets
    Running a Node: /categories/web3/nodes
    Airdrops: /categories/web3/airdrops
  VPS & Hosting||fa-solid fa-server||hide:
    Getting Started: /categories/vps/basics
    Nginx: /categories/vps/nginx
    Docker: /categories/vps/docker
    Cloudflare: /categories/vps/cloudflare
  Self-Hosting||fa-solid fa-house-laptop||hide:
    Home Lab: /categories/selfhost/lab
    NAS: /categories/selfhost/nas
    Monitoring: /categories/selfhost/monitoring
    Backups: /categories/selfhost/backups
  OS Guides||fa-solid fa-gear||hide:
    Linux: /categories/os/linux
    macOS: /categories/os/macos
    Windows: /categories/os/windows
    Android: /categories/os/android
    iOS: /categories/os/ios
  Toolbox||fa-solid fa-toolbox||hide:
    Command Line: /categories/tools/cli
    Git: /categories/tools/git
    Security Checks: /categories/tools/security
    Crontab Guru: https://crontab.guru/
    DNS Leak Test: https://browserleaks.com/dns
  Directory: /links/ || fa-solid fa-link

'''

SOCIAL = '''social:
  fa-brands fa-x-twitter: https://x.com/ || X || '#000000'
  fa-brands fa-github: https://github.com/HMJ1992 || GitHub || '#333333'
  fa-solid fa-rss: /atom.xml || RSS || '#EE802F'

'''

out = src

# 1. menu
out = cut(out, 'menu:\n', '# 代码块\n', MENU)
# 2. social
out = cut(out, 'social:\n', '# 图片与背景\n', SOCIAL)
# 3. hero subtitle
out = cut(out, 'subtitle:\n  enable: true', 'index_layout:', '''subtitle:
  enable: true
  effect: true
  sub:
    - Field notes on AI, Web3, VPS and self-hosting.
    - Tested commands, real configs, no fluff.
    - Everything here I have actually run.

''')
# 4. 404
out = out.replace("  subtitle: '页面没有找到'", "  subtitle: 'Page not found'")
# 5. outdated notice
out = cut(out, "  message_prev: '本文已发布'", "# 侧边栏\n", '''  message_prev: 'This post is '
  message_next: ' days old. Links and versions may have changed — check the comments or the latest update.'

''')
# 6. announcement
out = out.replace('    content: 联系方式：alpineba@gmail.com', '    content: Written and maintained by an AI engineer. Corrections welcome.')
# 7. comments off (no Twikoo backend on this site)
out = cut(out, 'comments:\n  use: Twikoo', 'lightbox:', '''comments:
  use: ''

''')
# 8. inject: drop macin.top analytics/ads/affiliate
out = cut(out, 'inject:\n  head:\n', '# CDN 配置\n', '''inject:
  head:
    - <link rel="preload" as="image" href="/img/astronaut.webp" fetchpriority="high">
    - <link rel="stylesheet" href="/css/hebing.css">

''')
# 9. busuanzi: no local counter service here
out = out.replace('''busuanzi:
  site_uv: true
  site_pv: true
  page_pv: true''', '''busuanzi:
  site_uv: false
  site_pv: false
  page_pv: false''')
# 10. CDN option: drop self-hosted busuanzi script
out = cut(out, 'CDN:\n  internal_provider: local', 'footer:\n', '''CDN:
  internal_provider: local
  third_party_provider: local
  option:

''')
# 11. footer (last block in the file)
i = out.index('footer:\n')
out = out[:i] + 'footer:\n  owner:\n    enable: true\n    since: 2026\n  custom_text: <span>Bytecraft — notes on AI, Web3, VPS and self-hosting. Built with Hexo &amp; Butterfly.</span>\n  copyright: true\n'
# 12. webinfo runtime
out = out.replace('    runtime_date: 2023/7/20', '    runtime_date: 2026/12/03')

# remaining zh comments are harmless but let's normalize the header
out = out.replace('''# --------------------------------------
# Hexo Butterfly Theme Configuration (v5.7)
# --------------------------------------''', '''# --------------------------------------
# Bytecraft — Butterfly theme configuration (v5.7)
# English sister site of the reference build.
# --------------------------------------''')

dst.write_text(out, encoding='utf-8')
print('wrote', dst, len(out.splitlines()), 'lines')