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
  AI||fa-solid fa-robot||hide:
    AI Tools: /categories/ai/tools
    Local LLMs: /categories/ai/local-llm
    AI Agents: /categories/ai/agents
    AI Hardware: /categories/ai/hardware
    Prompting: /categories/ai/prompting
  Crypto & Web3||fa-solid fa-coins||hide:
    Bitcoin: /categories/crypto/bitcoin
    Ethereum: /categories/crypto/ethereum
    Wallets & Keys: /categories/crypto/wallets
    Running a Node: /categories/crypto/nodes
    DeFi: /categories/crypto/defi
    On-Chain Data: /categories/crypto/onchain
  Investing||fa-solid fa-chart-line||hide:
    Index Funds: /categories/investing/index-funds
    Brokers: /categories/investing/brokers
    Portfolio Tracking: /categories/investing/tracking
    Tax & Records: /categories/investing/tax
  Hardware||fa-solid fa-microchip||hide:
    PC Builds: /categories/hardware/pc-builds
    Homelab Gear: /categories/hardware/homelab
    Storage: /categories/hardware/storage
    Reviews: /categories/hardware/reviews
  Servers & Network||fa-solid fa-server||hide:
    VPS: /categories/servers/vps
    Linux: /categories/servers/linux
    Docker: /categories/servers/docker
    Nginx & Caddy: /categories/servers/web-servers
    Networking: /categories/servers/networking
    Cloudflare: /categories/servers/cloudflare
  Software||fa-solid fa-code||hide:
    Developer Tools: /categories/software/dev-tools
    Self-Hosted Apps: /categories/software/self-hosted
    Privacy: /categories/software/privacy
    Automation: /categories/software/automation
  IT & Career||fa-solid fa-briefcase||hide:
    Certification: /categories/it/certification
    Sysadmin: /categories/it/sysadmin
    Remote Work: /categories/it/remote-work
  Deals: /deals/ || fa-solid fa-tags
  About: /about/ || fa-solid fa-user

'''

SOCIAL = '''social:
  fa-brands fa-github: https://github.com/HMJ1992 || GitHub || '#333333'
  fa-solid fa-rss: /atom.xml || RSS || '#EE802F'
  fa-solid fa-envelope: /contact/ || Email || '#2f6feb'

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
    - AI, crypto, hardware and the servers behind them.
    - Tested commands, real configs, actual numbers.
    - Written by an engineer, for people who run things.

''')
# 4. 404
out = out.replace("  subtitle: '页面没有找到'", "  subtitle: 'Page not found'")
# 5. outdated notice
out = cut(out, "  message_prev: '本文已发布'", "# 侧边栏\n", '''  message_prev: 'This post is '
  message_next: ' days old. Links and versions may have changed — check the comments or the latest update.'

''')
# 6. announcement
out = out.replace('    content: 联系方式：alpineba@gmail.com', '    content: Independent testing, no sponsored verdicts. Corrections welcome.')
# 7. comments off (no Twikoo backend on this site)
out = cut(out, 'comments:\n  use: Twikoo', 'lightbox:', '''comments:
  use: ''

''')
# 8. inject: drop macin.top analytics/ads/affiliate
out = cut(out, 'inject:\n  head:\n', '# CDN 配置\n', '''inject:
  head:
    - <link rel="preload" as="image" href="/img/astronaut.webp" fetchpriority="high">
    - <link rel="stylesheet" href="/css/hebing.css">
    - <meta name="google-adsense-account" content="ca-pub-7304614629052385">
    - <link rel="preconnect" href="https://pagead2.googlesyndication.com" crossorigin="">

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

# 13. AdSense: load the verification script, but no ad units until the site is
# approved. Blank slots on an unapproved site hurt UX and give reviewers nothing.
if 'google_adsense:' not in out:
    out += '''
google_adsense:
  enable: true
  auto_ads: false
  js: https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js
  client: ca-pub-7304614629052385
  enable_page_level_ads: false
'''


# remaining zh comments are harmless but let's normalize the header
out = out.replace('''# --------------------------------------
# Hexo Butterfly Theme Configuration (v5.7)
# --------------------------------------''', '''# --------------------------------------
# Bytecraft — Butterfly theme configuration (v5.7)
# English sister site of the reference build.
# --------------------------------------''')

dst.write_text(out, encoding='utf-8')
print('wrote', dst, len(out.splitlines()), 'lines')