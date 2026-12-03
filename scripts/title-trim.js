/* Keep <title> inside the SERP width (~60 chars) without mangling the post title.
 *
 * The theme renders post pages as "<post title> | Bytecraft". Long post titles
 * push that past 70 characters, and Google truncates with an ellipsis — which
 * usually cuts the most informative part of the headline. This trims the post
 * portion at a word boundary and leaves og:title untouched (social cards have
 * more room).
 */
'use strict';

const MAX = 62;
const SUFFIX = ' | Bytecraft';

function trimWords(s, budget) {
  if (s.length <= budget) return s;
  let cut = s.slice(0, budget - 1);
  const sp = cut.lastIndexOf(' ');
  if (sp > budget * 0.5) cut = cut.slice(0, sp);
  return cut.replace(/[\s:;,\-–—(]+$/, '') + '…';
}

hexo.extend.filter.register('after_render:html', function (str) {
  const m = str.match(/<title>([\s\S]*?)<\/title>/);
  if (!m) return str;

  const raw = m[1];
  if (raw.length <= MAX) return str;

  let next;
  if (raw.endsWith(SUFFIX)) {
    const head = raw.slice(0, -SUFFIX.length);
    next = trimWords(head, MAX - SUFFIX.length) + SUFFIX;
  } else {
    next = trimWords(raw, MAX);
  }

  if (next === raw) return str;
  return str.replace(m[0], '<title>' + next + '</title>');
}, 9);
