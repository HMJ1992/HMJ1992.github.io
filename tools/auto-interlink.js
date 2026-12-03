#!/usr/bin/env node
/* Add contextual internal links between posts.
 *
 * Generated posts arrive as islands: each one links out to source docs but never
 * to a sibling. That costs crawl depth (the archive is the only way in) and
 * wastes the strongest relevance signal a small site has — a link from a related
 * post with matching keywords.
 *
 * Strategy: score post pairs by shared tags, shared top-level category, and
 * keyword overlap in title/description. Insert up to N links per post, in the
 * body, on the first plain-text occurrence of a phrase that identifies the
 * target. Never inside code fences, headings, existing links or the FAQ block,
 * and never more than one link to the same target.
 *
 * Run: node tools/auto-interlink.js [--dry] [--max 3]
 */
'use strict';

const fs = require('fs');
const path = require('path');

const POSTS = path.join(__dirname, '..', 'source', '_posts');
const DRY = process.argv.includes('--dry');
const MAX = (() => {
  const i = process.argv.indexOf('--max');
  return i > -1 ? parseInt(process.argv[i + 1], 10) : 3;
})();

const STOP = new Set(('the of and to in a is that for it on with as was at by from be this are or an not '
  + 'you your we our they their his her its can will would could should may might must '
  + 'how what when where which who why all any more most some such than then there these those '
  + 'about into over under between during before after above below up down out off '
  + 'one two three four five use used using make made get got set run runs '
  + 'not no yes also just only very much many few same other another each every both '
  + 'post guide article read see here click link page site').split(' '));

// Words too generic to anchor a link, on top of the stop-word list.
const GENERIC = new Set(('practice real actual complete guide full basics introduction overview '
  + 'simple quick easy better best worse good bad thing things stuff way ways part parts '
  + 'case cases example examples time times day days year years number numbers '
  + 'work works working build builds building test tests testing '
  + 'cost costs price prices free cheap expensive small large big high low '
  + 'new old first last next long short hard soft fast slow').split(' '));

const PROPER = new Set(('docker kubernetes vaultwarden proxmox wireguard nginx caddy '
      + 'cloudflare zfs raidz restic bitcoin ethereum geth electrs forgejo gitea '
      + 'llama.cpp llama.cpp vram gguf quantisation systemd sqlite postgres redis '
      + 'ansible terraform tailscale cifs nfs smb iperf3 fio hdparm racadm idrac').split(' '));

function frontMatter(raw) {
  const m = raw.match(/^---\r?\n([\s\S]*?)\r?\n---\r?\n([\s\S]*)$/);
  if (!m) return null;
  const head = m[1];
  const get = re => { const k = head.match(re); return k ? k[1].trim() : ''; };
  const list = re => {
    const blk = head.match(re);
    if (!blk) return [];
    return blk[1].split('\n').map(l => l.replace(/^\s*-\s*/, '').replace(/^["']|["']$/g, '').trim()).filter(Boolean);
  };
  return {
    head,
    body: m[2],
    title: get(/^title:\s*(.*)$/m).replace(/^["']|["']$/g, ''),
    abbrlink: get(/^abbrlink:\s*(\S+)/m),
    description: get(/^description:\s*(.*)$/m).replace(/^["']|["']$/g, ''),
    tags: list(/^tags:\s*\n((?:[ \t]*-.*\n?)+)/m).map(s => s.toLowerCase()),
    cats: list(/^categories:\s*\n((?:[ \t]*-.*\n?)+)/m).map(s => s.toLowerCase()),
  };
}

function terms(p) {
  const text = (p.title + ' ' + p.description + ' ' + p.tags.join(' ') + ' ' + p.cats.join(' ')).toLowerCase();
  return new Set(text.split(/[^a-z0-9+#.-]+/).filter(w => w.length > 2 && !STOP.has(w)));
}

const files = fs.readdirSync(POSTS).filter(f => f.endsWith('.md'));
const posts = [];
for (const f of files) {
  const raw = fs.readFileSync(path.join(POSTS, f), 'utf8').replace(/^\uFEFF/, '');
  const p = frontMatter(raw);
  if (!p || !p.abbrlink) continue;
  p.file = f;
  p.set = terms(p);
  posts.push(p);
}

function similarity(a, b) {
  let shared = 0;
  for (const t of a.set) if (b.set.has(t)) shared++;
  if (!shared) return 0;
  const jaccard = shared / (a.set.size + b.set.size - shared);
  // same vertical is a strong signal on its own
  const catBonus = a.cats[0] && a.cats[0] === b.cats[0] ? 0.25 : 0;
  const tagOverlap = a.tags.filter(t => b.tags.includes(t)).length * 0.12;
  return jaccard + catBonus + tagOverlap;
}

// A phrase from the target's title that can anchor a link. Prefer a multiword
// term that is unambiguous, and drop leading articles.
function anchorCandidates(p) {
  const t = p.title.replace(/[:—–].*$/, '').trim();
  const words = t.split(/\s+/).filter(w => !/^(the|a|an|how|what|why|when|your|that)$/i.test(w));
  const out = [];
  // Multiword phrases only. A single noun ("Docker", "Bitcoin") makes a link that
  // tells the crawler nothing about the destination and reads as spam to the user.
  if (words.length >= 3) out.push(words.slice(0, 6).join(' '));
  if (words.length >= 2) out.push(words.slice(0, 4).join(' '));
  if (words.length >= 2) out.push(words.slice(-2).join(' '));
  // A phrase is a usable anchor only if it carries at least one term that is
  // distinctive to the target post — "in practice" is two words but describes
  // nothing, and linking on it teaches a crawler nothing.
  const distinctive = w => w.length > 4 && !STOP.has(w) && !GENERIC.has(w);

  return out
    .map(x => x.replace(/[.,;:]+$/, ''))
    .filter(x => {
      const ws = x.split(/\s+/);
      if (ws.length < 2 || x.length < 12) return false;
      if (!/^[A-Za-z0-9]/.test(x)) return false;
      // Require a real subject: either a proper noun, or two distinct content words.
      const content = ws.filter(distinctive);
      return content.length >= 2 || content.some(w => PROPER.has(w));
    });
}

// The bottom-line paragraph is the post's thesis; linking out of it steals
// attention at the exact moment the reader decides to keep reading.
function isBottomLine(line) {
  return /^\s*\*\*Bottom line:?\*\*/i.test(line);
}

// Split a body into lines we may edit and lines we must not.
function editableLine(line) {
  if (/^\s*```|^\s*~~~/.test(line)) return false;
  if (/^#{1,6}\s/.test(line)) return false;
  if (/^\s*\|/.test(line)) return false;
  if (/^\s*>/.test(line)) return false;
  if (/\[[^\]]*\]\([^)]*\)/.test(line)) return false;
  if (/<[a-zA-Z]/.test(line)) return false;
  if (!/[A-Za-z]{4}/.test(line)) return false;
  if (isBottomLine(line)) return false;
  // Skip lines where the only candidate sits inside inline code: linking a
  // package name like `ethereum-etl` breaks the identifier and misleads.
  if (/`/.test(line)) return false;
  return true;
}

let totalAdded = 0;
const report = [];

for (const p of posts) {
  const scored = posts
    .filter(q => q !== p)
    .map(q => ({ q, s: similarity(p, q) }))
    .sort((a, b) => b.s - a.s);

  let body = p.body;
  const inFaq = body.search(/^##\s+FAQ/im);
  const headPart = inFaq > 0 ? body.slice(0, inFaq) : body;
  const tailPart = inFaq > 0 ? body.slice(inFaq) : '';

  let added = 0;
  const usedTargets = new Set();
  const lines = headPart.split('\n');

  for (const { q, s } of scored) {
    if (added >= MAX || s < 0.04) break;
    if (usedTargets.has(q.abbrlink)) continue;

    // Two anchor sources, tried in order:
    //   1. a distinctive noun phrase from the target's title, matched verbatim
    //   2. failing that, the target's most distinctive single term, matched as a
    //      whole word — a link on "RAIDZ2" or "Vaultwarden" is specific even
    //      though it is one word.
    const anchors = anchorCandidates(q);
    // Single-word anchors are only allowed for technology proper nouns. A generic
    // English word ("running", "actually") appears in almost every post, so linking
    // on it produces the worst kind of link: grammatically invisible but topically
    // wrong.

    const singleTerms = [...q.set]
      .filter(w => PROPER.has(w) || /^[a-z]+\.[a-z]+$/.test(w))
      .slice(0, 4);
    let done = false;

    for (let i = 0; i < lines.length && !done; i++) {
      if (!editableLine(lines[i])) continue;

      for (const a of anchors) {
        const re = new RegExp('\\b(' + a.replace(/[.*+?^${}()|[\]\\]/g, '\\$&') + ')\\b', 'i');
        if (re.test(lines[i])) {
          // Refuse to link immediately before a possessive or a hyphenated
          // compound: "[Docker](/posts/x)'s restart policies" and
          // "[ethereum](/posts/x)-etl" both read as broken.
          const pos = lines[i].search(re);
          const after = lines[i].slice(pos + lines[i].match(re)[0].length, pos + lines[i].match(re)[0].length + 2);
          if (/^('s|-)/.test(after)) continue;
          lines[i] = lines[i].replace(re, `[$1](/posts/${q.abbrlink}/)`);
          usedTargets.add(q.abbrlink);
          added++;
          done = true;
          break;
        }
      }
      if (done) break;

      for (const t of singleTerms) {
        const re = new RegExp('\\b(' + t.replace(/[.*+?^${}()|[\]\\]/g, '\\$&') + ')\\b', 'i');
        if (re.test(lines[i])) {
          lines[i] = lines[i].replace(re, `[$1](/posts/${q.abbrlink}/)`);
          usedTargets.add(q.abbrlink);
          added++;
          done = true;
          break;
        }
      }
    }
  }

  if (added > 0) {
    const newBody = lines.join('\n') + tailPart;
    report.push({ file: p.file, added, score: scored[0] ? scored[0].s.toFixed(2) : '-' });
    totalAdded += added;
    if (!DRY) {
      const newRaw = fs.readFileSync(path.join(POSTS, p.file), 'utf8');
      fs.writeFileSync(path.join(POSTS, p.file),
        newRaw.replace(p.body, newBody), 'utf8');
    }
  }
}

console.log(`--- auto-interlink ${DRY ? '(dry)' : ''} ---`);
console.log(`posts        ${posts.length}`);
console.log(`posts linked ${report.length}`);
console.log(`links added  ${totalAdded}`);
if (totalAdded === 0) {
  console.log('\nno anchor phrases matched. Check titles share distinctive nouns.');
}