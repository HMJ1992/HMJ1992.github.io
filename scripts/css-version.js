/* Append a content hash to the custom stylesheet's URL.
 *
 * Why: hebing.css is injected as a static <link href="/css/hebing.css"> with no
 * version query. Every edit therefore sat behind both the browser and Fastly
 * cache, so a style fix looked like it had not applied — the HTML referenced the
 * new build while the visitor still parsed a month-old stylesheet. Hashing the
 * file means the URL changes exactly when the bytes change, and stays stable
 * otherwise so caching still works.
 */
'use strict';

const fs = require('fs');
const path = require('path');
const crypto = require('crypto');

const TARGET = '/css/hebing.css';
const SOURCE = path.join(hexo.base_dir, 'source/css/hebing.css');

function currentHash() {
  try {
    const buf = fs.readFileSync(SOURCE);
    return crypto.createHash('sha1').update(buf).digest('hex').slice(0, 10);
  } catch (e) {
    return null;
  }
}

hexo.extend.filter.register('after_render:html', function (str) {
  const hash = currentHash();
  if (!hash) return str;

  // Only touch the plain-href form; leave anything already versioned alone.
  const needle = `href="${TARGET}"`;
  if (!str.includes(needle)) return str;

  return str.split(needle).join(`href="${TARGET}?v=${hash}"`);
}, 10);
