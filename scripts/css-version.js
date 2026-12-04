/* Content-hash the URLs of hand-injected assets, so an edit is never trapped
 * behind the browser or Fastly cache.
 *
 * Why: these files are referenced by a fixed path (`/css/hebing.css`,
 * `/img/covers/<abbrlink>.webp`). GitHub Pages serves assets with
 * `cache-control: max-age=600` and Fastly keeps its own copy, so after a rebuild
 * the HTML is new while visitors keep the old bytes under the same URL. That made
 * a finished style fix look like it had done nothing. A hash in the query string
 * changes the URL exactly when the bytes change, and stays stable otherwise, so
 * caching still works.
 *
 * The cover map is built once per build rather than per page: there are ~93
 * covers across ~350 pages, and hashing inside the filter would re-read every file
 * hundreds of times.
 */
'use strict';

const fs = require('fs');
const path = require('path');
const crypto = require('crypto');

const CSS_URL = '/css/hebing.css';
const CSS_SRC = path.join(hexo.base_dir, 'source/css/hebing.css');
const COVER_DIR = path.join(hexo.base_dir, 'source/img/covers');
const COVER_URL = '/img/covers/';


function hashFile(p) {
  try {
    return crypto.createHash('sha1').update(fs.readFileSync(p)).digest('hex').slice(0, 10);
  } catch (e) {
    return null;
  }
}

// Built lazily on first use so the filter stays cheap if rendering never happens.
let coverMap = null;

function covers() {
  if (coverMap) return coverMap;
  coverMap = new Map();
  let names = [];
  try {
    names = fs.readdirSync(COVER_DIR).filter((f) => f.endsWith('.webp'));
  } catch (e) {
    return coverMap;
  }
  for (const name of names) {
    const h = hashFile(path.join(COVER_DIR, name));
    if (h) coverMap.set(name, h);
  }
  return coverMap;
}

hexo.extend.filter.register('after_render:html', function (str) {
  // 1. The custom stylesheet.
  const cssHash = hashFile(CSS_SRC);
  if (cssHash) {
    const needle = `href="${CSS_URL}"`;
    if (str.includes(needle)) {
      str = str.split(needle).join(`href="${CSS_URL}?v=${cssHash}"`);
    }
  }

  // 2. Cover images. Replaced as a bare path so it catches <img src>, inline
  //    background-image in style attributes, and og:image alike.
  const map = covers();
  if (map.size) {
    str = str.replace(
      /\/img\/covers\/([A-Za-z0-9_-]+\.webp)(?!\?)/g,
      (whole, name) => (map.has(name) ? `/img/covers/${name}?v=${map.get(name)}` : whole)
    );
  }

  return str;
}, 10);
