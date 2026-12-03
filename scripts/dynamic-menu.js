/* Build the navigation menu from the real category tree at generate time.
 *
 * A hand-written menu drifts: the moment a subtopic has no posts, its link 404s,
 * and a 404 in the primary navigation is one of the cheapest ways to lose crawl
 * budget and reader trust. Deriving the menu from locals.categories means every
 * link points at a page that exists, and new subtopics appear automatically.
 *
 * Ordering: top-level verticals follow VERTICAL_ORDER; subtopics sort by post
 * count (busiest first), so the menu reflects what the site actually covers.
 */
'use strict';

const VERTICAL_ORDER = [
  'AI',
  'Crypto & Web3',
  'Investing',
  'Hardware',
  'Servers & Network',
  'Software',
  'IT'
];

const ICONS = {
  'AI': 'fa-solid fa-robot',
  'Crypto & Web3': 'fa-solid fa-coins',
  'Investing': 'fa-solid fa-chart-line',
  'Hardware': 'fa-solid fa-microchip',
  'Servers & Network': 'fa-solid fa-server',
  'Software': 'fa-solid fa-code',
  'IT': 'fa-solid fa-briefcase'
};

// A vertical with fewer than this many posts gets a plain link instead of a
// dropdown — a dropdown containing one item looks broken.
const DROPDOWN_MIN = 2;

hexo.extend.filter.register('before_generate', function () {
  const locals = this.locals;
  if (!locals) return;

  const coll = typeof locals.get === 'function' ? locals.get('categories') : locals.categories;
  if (!coll || typeof coll.toArray !== 'function') return;

  const all = coll.toArray();
  const byParent = new Map();
  for (const c of all) {
    if (!c.length) continue;                       // skip categories with no posts
    const parentName = (c.parent && c.parent.name) || null;
    if (!byParent.has(parentName)) byParent.set(parentName, []);
    byParent.get(parentName).push(c);
  }

  const tops = (byParent.get(null) || []).slice();
  tops.sort((a, b) => {
    const ia = VERTICAL_ORDER.indexOf(a.name);
    const ib = VERTICAL_ORDER.indexOf(b.name);
    if (ia !== -1 || ib !== -1) {
      return (ia === -1 ? 999 : ia) - (ib === -1 ? 999 : ib);
    }
    return b.length - a.length;
  });

  const menu = {};
  for (const top of tops) {
    const kids = (byParent.get(top.name) || []).slice()
      .sort((a, b) => b.length - a.length || a.name.localeCompare(b.name));

    const icon = ICONS[top.name] || 'fa-solid fa-folder';
    const url = '/' + top.path.replace(/\/$/, '') + '/';

    if (kids.length >= DROPDOWN_MIN) {
      const sub = {};
      for (const k of kids) {
        sub[k.name] = '/' + k.path.replace(/\/$/, '') + '/';
      }
      menu[top.name + '||' + icon + '||hide:'] = sub;
    } else {
      menu[top.name + '||' + icon] = url;
    }
  }

  menu['Deals||fa-solid fa-tags'] = '/deals/';
  menu['About||fa-solid fa-user'] = '/about/';

  this.theme.config.menu = menu;
}, 1);
