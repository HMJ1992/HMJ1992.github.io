#!/usr/bin/env node
/**
 * 构建期压缩 public/ 下的 CSS 与 JS（英文站用）。
 *
 * 为什么需要：中文站有 gulpfile 做这一步，英文站没有，Lighthouse 报
 * 「unminified-css 省 7KiB / unminified-javascript 省 5KiB」，直接扣分。
 *
 * 复用中文站的 clean-css / terser（同一个 node_modules），不额外装依赖。
 *
 * 必须在 hexo generate 之后、fa-css-slim 之前跑：
 * 先压缩再子集化，子集化是基于压缩后的内容做匹配的。
 */
'use strict';

const fs = require('fs');
const path = require('path');

const SITE = path.join(__dirname, '..');
const PUBLIC = path.join(SITE, 'public');
const CN_NM = '/root/blog/node_modules';

// 先找本站 node_modules（CI 里 npm install 会装好）；
// 本地开发时英文站没装依赖，退回复用中文站那份，避免为此多装一遍。
let CleanCSS, terser;
try {
  CleanCSS = require('clean-css');
  terser = require('terser');
} catch (e) {
  try {
    CleanCSS = require(path.join(CN_NM, 'clean-css'));
    terser = require(path.join(CN_NM, 'terser'));
  } catch (e2) {
    console.error('[minify] 压缩工具不可用，跳过:', e2.message);
    process.exit(0);
  }
}

function walk(dir, ext, out) {
  for (const e of fs.readdirSync(dir, { withFileTypes: true })) {
    const full = path.join(dir, e.name);
    if (e.isDirectory()) walk(full, ext, out);
    else if (e.name.endsWith(ext) && !e.name.endsWith('.min' + ext)) out.push(full);
  }
  return out;
}

async function main() {
  const cc = new CleanCSS({ compatibility: 'ie11' });

  let cssBefore = 0, cssAfter = 0, cssN = 0;
  for (const f of walk(PUBLIC, '.css', [])) {
    const src = fs.readFileSync(f, 'utf8');
    const out = cc.minify(src);
    if (out.errors && out.errors.length) {
      console.error('  CSS 压缩失败', f, out.errors[0]);
      continue;
    }
    cssBefore += src.length;
    cssAfter += out.styles.length;
    cssN++;
    fs.writeFileSync(f, out.styles);
  }

  let jsBefore = 0, jsAfter = 0, jsN = 0;
  for (const f of walk(PUBLIC, '.js', [])) {
    // /img/worker.js 是给读者复制去 Cloudflare 的源码，压成单行没法核对，跳过
    if (f.endsWith(path.join('img', 'worker.js'))) continue;
    const src = fs.readFileSync(f, 'utf8');
    try {
      const out = await terser.minify(src, { compress: true, mangle: true });
      if (!out.code) continue;
      jsBefore += src.length;
      jsAfter += out.code.length;
      jsN++;
      fs.writeFileSync(f, out.code);
    } catch (e) {
      console.error('  JS 压缩失败', path.relative(PUBLIC, f), e.message.split('\n')[0]);
    }
  }

  const kb = n => (n / 1024).toFixed(1);
  console.log(`   CSS ${cssN} 个：${kb(cssBefore)}KB → ${kb(cssAfter)}KB`);
  console.log(`   JS  ${jsN} 个：${kb(jsBefore)}KB → ${kb(jsAfter)}KB`);
}

main();
