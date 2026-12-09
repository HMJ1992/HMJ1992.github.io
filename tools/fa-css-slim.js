#!/usr/bin/env node
/**
 * Font Awesome CSS 子集化（构建期执行）
 *
 * 为什么需要：
 *   all.min.css 有 92K，包含 1992 个图标定义，但本站实际只用了 50 多个。
 *   字体文件早就子集化了（116K→3K），CSS 却还是全量，白下载 63K。
 *
 * 怎么做：
 *   扫 public 下所有 HTML 提取真实用到的 .fa-* 类，只保留这些图标的 --fa 定义，
 *   基础规则（字体族、::before 渲染、工具类、keyframes）全部保留。
 *
 * 安全阀：
 *   统计到的类少于 20 个直接报错退出，防止扫描失败时把 CSS 裁成空壳。
 *
 * 必须在 hexo generate 之后、asset-version 之前跑（版本号要基于裁剪后的内容算）。
 */
'use strict';

const fs = require('fs');
const path = require('path');

const PUBLIC_DIR = path.join(__dirname, '..', 'public');
const CSS_REL = 'pluginsSrc/@fortawesome/fontawesome-free/css/all.min.css';
const CSS_ABS = path.join(PUBLIC_DIR, CSS_REL);

/** 递归收集所有 HTML 文件 */
function walkHtml(dir, out) {
  for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
    const full = path.join(dir, entry.name);
    if (entry.isDirectory()) {
      walkHtml(full, out);
    } else if (entry.name.endsWith('.html')) {
      out.push(full);
    }
  }
  return out;
}

/** 从 HTML 里提取 class="..." 中的所有 fa-* 类名 */
function collectUsedClasses(files) {
  const used = new Set();
  const classRe = /class="([^"]*)"/g;
  const faRe = /\bfa-[a-z0-9-]+/g;
  for (const f of files) {
    let html;
    try {
      html = fs.readFileSync(f, 'utf8');
    } catch {
      continue;
    }
    let m;
    while ((m = classRe.exec(html)) !== null) {
      let c;
      faRe.lastIndex = 0;
      while ((c = faRe.exec(m[1])) !== null) used.add(c[0]);
    }
  }
  return used;
}

function main() {
  if (!fs.existsSync(CSS_ABS)) {
    console.warn(`[fa-css-slim] 跳过：未找到 ${CSS_REL}（可能使用了 CDN）`);
    return;
  }

  const htmlFiles = walkHtml(PUBLIC_DIR, []);
  const used = collectUsedClasses(htmlFiles);

  // 运行时动态拼接的类（fancybox 全屏按钮），HTML 里扫不到，硬编码兜底
  ['fa-down-left-and-up-right-to-center', 'fa-up-right-and-down-left-from-center'].forEach(
    c => used.add(c)
  );

  if (used.size < 20) {
    console.error(
      `[fa-css-slim] 中止：只统计到 ${used.size} 个图标类（扫描了 ${htmlFiles.length} 个 HTML），` +
        '疑似扫描异常，为免裁坏样式，保持原文件不动。'
    );
    process.exit(1);
  }

  const css = fs.readFileSync(CSS_ABS, 'utf8');
  const before = Buffer.byteLength(css, 'utf8');

  // 匹配单层规则 selector{body}；@font-face / @keyframes 的 body 内含 {} 不会被此正则匹配到，
  // 因而自动保留，正是我们想要的。
  const ruleRe = /([^{}@]+)\{([^{}]*)\}/g;
  let out = '';
  let last = 0;
  let dropped = 0;
  let m;

  while ((m = ruleRe.exec(css)) !== null) {
    const [whole, sel, body] = m;

    // 只处理「图标定义」规则：body 里有 --fa 定义
    if (!/--fa\s*:/.test(body)) continue;

    const names = new Set();
    for (const one of sel.split(',')) {
      const found = one.match(/\.fa-[a-z0-9-]+/g);
      if (found) found.forEach(n => names.add(n.slice(1)));
    }
    if (names.size === 0) continue;

    // 选择器里只要有一个类在用，就整条保留（兼容 .fa-a,.fa-b{...} 别名写法）
    let hit = false;
    for (const n of names) {
      if (used.has(n)) {
        hit = true;
        break;
      }
    }
    if (hit) continue;

    out += css.slice(last, m.index);
    last = m.index + whole.length;
    dropped++;
  }

  out += css.slice(last);

  // 即使没有可裁剪的规则，也要过一遍 font-display（二次运行时 dropped 会是 0，
  // 但 font-display 可能还没换过）。

  // font-display: block 会让图标字体最多 3 秒不显示文字（FOIT），
  // Lighthouse 在英文站实测这项浪费 1815ms，直接压低 FCP/LCP。
  // 图标是装饰性的，swap 更合适：先显示占位再换图标，不阻塞任何文字渲染。
  // 用到的图标都带 fa-fw 固定宽度，不会因此抖动。
  const swapped = out.replace(/font-display:\s*block/g, 'font-display:swap');
  if (swapped !== out) out = swapped;

  const after = Buffer.byteLength(out, 'utf8');
  fs.writeFileSync(CSS_ABS, out);

  console.log(
    `[fa-css-slim] 用到 ${used.size} 个图标类，删除 ${dropped} 条未使用定义：` +
      `${(before / 1024).toFixed(1)}K -> ${(after / 1024).toFixed(1)}K ` +
      `（省 ${((before - after) / 1024).toFixed(1)}K）`
  );
}

main();
