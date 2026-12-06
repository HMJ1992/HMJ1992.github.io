#!/usr/bin/env node
/* Static SEO/GEO audit over the generated site.
 * Runs after `hexo generate` and fails the build on hard errors, so a broken
 * canonical or a missing description never reaches production.
 *
 *   node tools/seo-audit.js [--strict]
 */
'use strict';

const fs = require('fs');
const path = require('path');

const PUB = path.join(__dirname, '..', 'public');
const STRICT = process.argv.includes('--strict');

const HARD = [];   // fails the build
const WARN = [];   // reported only

// Search-engine ownership proofs sit at the site root as bare HTML with no head.
// They must be served verbatim, so they are not pages and cannot carry metadata.
const NOT_A_PAGE = /^(google[0-9a-f]{8,}\.html|[0-9a-f]{32}\.html|yandex_[0-9a-f]+\.html|BingSiteAuth\.xml)$/i;

function walk(dir, out = []) {
  for (const e of fs.readdirSync(dir, { withFileTypes: true })) {
    const p = path.join(dir, e.name);
    if (e.isDirectory()) walk(p, out);
    else if (e.name.endsWith('.html') && !NOT_A_PAGE.test(e.name)) out.push(p);
  }
  return out;
}

function attr(html, re) {
  const m = html.match(re);
  return m ? m[1] : null;
}

function textOf(html) {
  return html
    .replace(/<script[\s\S]*?<\/script>/gi, ' ')
    .replace(/<style[\s\S]*?<\/style>/gi, ' ')
    .replace(/<[^>]+>/g, ' ')
    .replace(/&nbsp;/g, ' ')
    .replace(/&amp;/g, '&')
    .replace(/\s+/g, ' ')
    .trim();
}

const files = walk(PUB);
const stats = {
  pages: files.length,
  missingDesc: 0,
  longTitle: 0,
  shortDesc: 0,
  noCanonical: 0,
  noOgImage: 0,
  imgNoAlt: 0,
  withFaq: 0,
  withBreadcrumb: 0,
  thin: 0,
};

for (const f of files) {
  const rel = '/' + path.relative(PUB, f).replace(/\\/g, '/');
  const html = fs.readFileSync(f, 'utf8');
  const isPost = rel.startsWith('/posts/');

  // prune.py leaves a meta-refresh stub behind when a post is retired. It has no
  // meta description and no JSON-LD by design — it exists only to forward the URL.
  if (/<title>Page moved<\/title>/.test(html)) continue;

  // attr() returns the raw attribute, which is HTML-escaped: a backtick becomes
  // the six characters `&#96;`. Measuring that inflates every description that
  // quotes a shell command, so unescape before any length test. Named entities
  // matter too — a post ending in "…" ships as `&hellip;`, worth seven characters
  // of false length on a description that is exactly at the limit.
  const NAMED = {
    amp: '&', lt: '<', gt: '>', quot: '"', apos: "'", nbsp: ' ',
    hellip: '…', ndash: '–', mdash: '—', lsquo: '‘', rsquo: '’',
    ldquo: '“', rdquo: '”', laquo: '«', raquo: '»', bull: '•',
    middot: '·', deg: '°', times: '×', divide: '÷', minus: '−',
    rarr: '→', larr: '←', uarr: '↑', darr: '↓', hellips: '…',
  };
  const unesc = s => s
    .replace(/&#(\d+);/g, (_, d) => String.fromCharCode(+d))
    .replace(/&#x([0-9a-f]+);/gi, (_, h) => String.fromCharCode(parseInt(h, 16)))
    .replace(/&([a-z]+);/gi, (m, n) => {
      const v = NAMED[n.toLowerCase()];
      return v === undefined ? m : v;
    });

  const title = attr(html, /<title>([\s\S]*?)<\/title>/);
  const descRaw = attr(html, /<meta name="description" content="([^"]*)"/);
  const desc = descRaw ? unesc(descRaw) : descRaw;
  const canonical = attr(html, /<link rel="canonical" href="([^"]*)"/);
  const ogImage = attr(html, /<meta property="og:image" content="([^"]*)"/);

  if (!title) HARD.push(`${rel}: no <title>`);
  else if (title.length > 70) {
    stats.longTitle++;
    WARN.push(`${rel}: title ${title.length} chars`);
  }

  if (!desc) {
    stats.missingDesc++;
    HARD.push(`${rel}: no meta description`);
  } else if (desc.length < 70) {
    stats.shortDesc++;
    WARN.push(`${rel}: description only ${desc.length} chars`);
  } else if (desc.length > 160) {
    WARN.push(`${rel}: description ${desc.length} chars (may truncate)`);
  }

  if (!canonical) {
    stats.noCanonical++;
    HARD.push(`${rel}: no canonical`);
  }

  if (isPost) {
    if (!ogImage) {
      stats.noOgImage++;
      WARN.push(`${rel}: no og:image`);
    }
    const body = textOf(html);
    const words = body.split(/\s+/).filter(Boolean).length;
    if (words < 700) {
      stats.thin++;
      WARN.push(`${rel}: only ~${words} words`);
    }
    if (/application\/ld\+json/.test(html)) {
      if (/"FAQPage"/.test(html)) stats.withFaq++;
      if (/"BreadcrumbList"/.test(html)) stats.withBreadcrumb++;
      if (!/"BlogPosting"/.test(html)) HARD.push(`${rel}: no BlogPosting schema`);
    } else {
      HARD.push(`${rel}: no JSON-LD at all`);
    }
  }

  const imgs = html.match(/<img\b[^>]*>/gi) || [];
  for (const im of imgs) {
    if (!/\balt=/.test(im)) stats.imgNoAlt++;
  }
}

// required files
for (const req of ['sitemap.xml', 'robots.txt', 'llms.txt', 'atom.xml', 'index.html']) {
  if (!fs.existsSync(path.join(PUB, req))) HARD.push(`missing /${req}`);
}

// robots must not block CSS/JS
const robots = fs.existsSync(path.join(PUB, 'robots.txt'))
  ? fs.readFileSync(path.join(PUB, 'robots.txt'), 'utf8') : '';
if (/^Disallow:\s*\/css\//m.test(robots) || /^Disallow:\s*\/js\//m.test(robots)) {
  HARD.push('robots.txt blocks /css/ or /js/ — Google cannot render pages');
}

console.log('--- SEO audit ---');
console.log(`pages            ${stats.pages}`);
console.log(`posts w/ FAQPage ${stats.withFaq}`);
console.log(`posts w/ crumbs  ${stats.withBreadcrumb}`);
console.log(`thin posts       ${stats.thin}`);
console.log(`img without alt  ${stats.imgNoAlt}`);
console.log(`hard errors      ${HARD.length}`);
console.log(`warnings         ${WARN.length}`);

if (WARN.length) {
  console.log('\nwarnings:');
  for (const w of WARN.slice(0, 30)) console.log('  ' + w);
  if (WARN.length > 30) console.log(`  ... ${WARN.length - 30} more`);
}

if (HARD.length) {
  console.log('\nHARD ERRORS:');
  for (const e of HARD) console.log('  ' + e);
  process.exit(1);
}

if (STRICT && WARN.length) process.exit(1);
console.log('\nOK');