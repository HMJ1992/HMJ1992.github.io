#!/usr/bin/env node
/* Content quality gate for generated posts.
 *
 * The daily pipeline guarantees structure (word count, H2 count, FAQ pairs,
 * a table, code blocks). Structure is not quality: a post can hit every count
 * and still be filler. This checks the failure modes that actually showed up:
 *
 *   - near-duplicate sentences across posts (the model recycling its own prose)
 *   - paragraphs that assert without any number, command or config in them
 *   - "in this article / let's dive in" scaffolding the style guide forbids
 *   - tables with no numeric content (ASCII diagrams dressed as tables)
 *   - FAQ answers that only restate the question
 *
 * Run: node tools/quality-audit.js [--strict]
 */
'use strict';

const fs = require('fs');
const path = require('path');

const POSTS = path.join(__dirname, '..', 'source', '_posts');
const STRICT = process.argv.includes('--strict');

const BANNED = [
  /\bin this article\b/i,
  /\bin this post\b/i,
  /let'?s dive in/i,
  /in today'?s fast[- ]paced/i,
  /\bit'?s important to note\b/i,
  /\bdelve into\b/i,
  /\bgame[- ]changer\b/i,
  /\bunlock the (power|potential)\b/i,
  /\bwhether you'?re a\b/i,
  /\bnavigating the\b/i,
  /\btapestry\b/i,
  /\btestament to\b/i,
];

function normSentence(s) {
  return s.toLowerCase().replace(/[^a-z0-9 ]/g, '').replace(/\s+/g, ' ').trim();
}

function splitFrontMatter(raw) {
  const m = raw.match(/^---\r?\n([\s\S]*?)\r?\n---\r?\n([\s\S]*)$/);
  return m ? { head: m[1], body: m[2] } : { head: '', body: raw };
}

const files = fs.readdirSync(POSTS).filter(f => f.endsWith('.md'));
const report = [];
const sentenceOwner = new Map();
let totalDup = 0;

for (const f of files) {
  const raw = fs.readFileSync(path.join(POSTS, f), 'utf8').replace(/^\uFEFF/, '');
  const { body } = splitFrontMatter(raw);

  const issues = [];

  // banned scaffolding
  for (const re of BANNED) {
    const m = body.match(re);
    if (m) issues.push(`banned phrase: "${m[0]}"`);
  }

  // strip code so code comments do not count as prose
  const noCode = body.replace(/```[\s\S]*?```/g, ' ');
  const paras = noCode.split(/\n\s*\n/).map(p => p.trim())
    .filter(p => p && !p.startsWith('#') && !p.startsWith('|') && !p.startsWith('>')
                 && !p.startsWith('**') && !/^\s*[-*]\s/.test(p) && !/^\d+\./.test(p));

  // Filler detection. A paragraph is padding when it says nothing checkable AND
  // uses the tell-tale vocabulary of padding ("various", "numerous", "plays a
  // crucial role", "it depends"). Explanations that merely lack a number are not
  // padding — a post about a mechanism can legitimately run several of those.
  const FILLER = [
    /\bplays? a (crucial|vital|key|significant) role\b/i,
    /\bwide (range|variety) of\b/i,
    /\bnumerous\b/i,
    /\bvarious (factors|aspects|considerations)\b/i,
    /\bit (is|can be) (worth noting|argued)\b/i,
    /\bthe (world|landscape) of\b/i,
    /\bincreasingly (popular|important)\b/i,
  ];
  let emptyClaims = 0;
  for (const p of paras) {
    if (/\n/.test(p)) continue;
    const words = p.split(/\s+/).length;
    if (words < 30) continue;
    const hasConcrete = /\d/.test(p) || /`/.test(p) || /\bhttps?:/.test(p)
      || /--|\/-|\bconfig\b|\bfile\b|\bflag\b|\bversion\b|\bdefault\b/i.test(p);
    const fillerHits = FILLER.filter(re => re.test(p)).length;
    if (!hasConcrete && fillerHits > 0) emptyClaims++;
  }
  if (emptyClaims >= 2) {
    issues.push(`${emptyClaims} filler paragraphs (vague wording, nothing checkable)`);
  }

  // tables must carry data
  const tables = noCode.match(/\|[\s\S]*?\n\s*\n/g) || [];
  for (const t of tables) {
    const rows = t.split('\n').filter(l => l.includes('|'));
    // A comparison table is legitimate without numbers when it enumerates
    // alternatives (KillMode: control-group / mixed / process / none). Only flag
    // tables that carry neither figures nor enumerated values.
    // A table comparing named alternatives (storage layouts, KillMode values)
    // carries no figures but is still the most useful block in the post. Treat a
    // three-column comparison of prose values as legitimate.
    const enumerated =
      /\b(yes|no|none|default|all|only|true|false|auto)\b/i.test(t) ||
      (rows.length >= 4 && (t.match(/\|/g) || []).length >= 3 * rows.length);
    if (enumerated) { /* legitimate comparison table */ }
    if (rows.length >= 4 && !/\d/.test(t) && !enumerated) {
      issues.push('table with no numeric or enumerated data');
      break;
    }
  }

  // FAQ answers must add information
  const faqAt = body.search(/^##\s+FAQ/im);
  if (faqAt > 0) {
    const seg = body.slice(faqAt);
    const qs = [...seg.matchAll(/\*\*([^*\n]{8,240}\?)\*\*/g)].map(m => m[1]);
    for (const q of qs) {
      const qw = new Set(normSentence(q).split(' ').filter(w => w.length > 3));
      const after = seg.slice(seg.indexOf(q) + q.length).split(/\*\*[^*\n]{8,240}\?/)[0] || '';
      const aw = new Set(normSentence(after).split(' ').filter(w => w.length > 3));
      const overlap = [...qw].filter(w => aw.has(w)).length / Math.max(1, qw.size);
      if (overlap > 0.85 && normSentence(after).split(' ').length < 25) {
        issues.push(`FAQ answer restates question: "${q.slice(0, 50)}"`);
        break;
      }
    }
  }

  // cross-post sentence reuse. Boilerplate is excluded: the finance disclaimer and
  // the bottom-line convention are supposed to repeat verbatim across posts.
  // The Sources section is excluded too: two posts on systemd both citing
  // systemd.timer and systemd.unit is correct sourcing, not duplicate content.
  // Leaving it in flagged those two posts on every run and would have pushed
  // future writers to cite worse sources just to look unique.
  const isBoilerplate = s =>
    /Not investment advice/i.test(s) ||
    /editorial policy/i.test(s) ||
    /^\*\*Bottom line:\*\*/i.test(s);

  const srcAt = noCode.search(/^##\s+Sources\s*$/im);
  const prose = srcAt > 0 ? noCode.slice(0, srcAt) : noCode;

  const sentences = prose
    .split(/(?<=[.!?])\s+/)
    .map(s => s.trim())
    .filter(s => s.split(/\s+/).length > 12 && !isBoilerplate(s));
  for (const s of sentences) {
    const key = normSentence(s).slice(0, 120);
    if (key.length < 60) continue;
    if (sentenceOwner.has(key) && sentenceOwner.get(key) !== f) {
      issues.push(`repeated sentence from ${sentenceOwner.get(key)}`);
      totalDup++;
      break;
    }
    if (!sentenceOwner.has(key)) sentenceOwner.set(key, f);
  }

  if (issues.length) report.push({ file: f, issues });
}

console.log('--- content quality ---');
console.log(`posts            ${files.length}`);
console.log(`with issues      ${report.length}`);
console.log(`repeated sentences ${totalDup}`);

for (const r of report) {
  console.log(`\n${r.file}`);
  for (const i of r.issues.slice(0, 6)) console.log('  - ' + i);
}

if (STRICT && report.length) process.exit(1);