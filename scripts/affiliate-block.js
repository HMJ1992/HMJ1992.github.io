/* Append a "what this ran on" block to posts that are genuinely about hosting,
 * storage or parts.
 *
 * Why not inline links: these guides almost never name a provider — they say "a $5
 * VPS", not "a DigitalOcean droplet". There is nothing in the prose to turn into a
 * link, and rewriting sentences to plant one reads like an ad. A single block at the
 * end of the relevant posts is honest about what it is and leaves the article alone.
 *
 * Placement is before the FAQ heading: the reader finishes the argument, sees what
 * the author actually used, then gets the Q&A. Appending after the FAQ buries it
 * under six questions.
 *
 * Links carry rel="sponsored nofollow" — Google's requirement for paid links, and
 * the thing that keeps a disclosure-required link from passing PageRank.
 */
'use strict';

const MAX_ITEMS = 2;      // two is a recommendation, five is a shop
const MIN_HITS = 5;       // a single stray mention is not enough to trigger a block

hexo.extend.filter.register('after_post_render', function (data) {
  // Read the YAML directly. hexo.locals.get('data') is not populated yet when
  // after_post_render runs, so asking the locals for it silently yields nothing and
  // the block never appears.
  let table;
  try {
    table = hexo.render.renderSync({ path: hexo.base_dir + 'source/_data/affiliate.yml', engine: 'yaml' });
  } catch (e) {
    return data;
  }
  if (!table) return data;

  const body = (data.content || '').toLowerCase();
  if (!body) return data;

  // Category gate. Without it a post about ETF rebalancing matched on the word
  // "server" once and got a VPS recommendation stapled to it.
  const postCats = (data.categories || []).map((c) => String(c.name || c).toLowerCase());

  const scored = [];
  for (const key of Object.keys(table)) {
    const item = table[key];
    if (!item || !item.url || item.url.includes('REPLACE_ME')) continue;
    const allowed = (item.categories || []).map((s) => String(s).toLowerCase());
    if (allowed.length && !postCats.some((c) => allowed.includes(c))) continue;
    let hits = 0;
    for (const word of item.match || []) {
      // Count per keyword, capped, so one repeated term cannot carry the whole post.
      const n = (body.match(new RegExp('\\b' + word.replace(/[.*+?^${}()|[\]\\]/g, '\\$&') + '\\b', 'g')) || []).length;
      hits += Math.min(n, 3);
    }
    if (hits >= MIN_HITS) scored.push({ item, hits });
  }
  if (!scored.length) return data;

  scored.sort((a, b) => b.hits - a.hits);
  const picked = scored.slice(0, MAX_ITEMS);

  const rows = picked.map(({ item }) => (
    '    <li><a href="' + item.url + '" rel="sponsored nofollow noopener" target="_blank">'
    + item.label + '</a> — ' + item.note + '</li>'
  )).join('\n');

  const block = [
    '<div class="aff-note">',
    '  <p class="aff-note-title">What this guide was run on</p>',
    '  <ul>',
    rows,
    '  </ul>',
    '  <p class="aff-note-disc">Links above are affiliate links: the price is the same, and a',
    '  signup through them is how the site pays for the machines these tests run on.</p>',
    '</div>',
  ].join('\n');

  // Insert before the FAQ heading if there is one, otherwise append.
  // Hexo appends an anchor link inside the heading, so `>FAQ</h2>` never matches:
  // the real markup is <h2 id="FAQ">FAQ<a class="headerlink" ...></a></h2>. Match the
  // id, then the heading's contents up to its closing tag.
  const faq = /<h2[^>]*id="FAQ"[^>]*>[\s\S]{0,200}?<\/h2>/i;
  if (faq.test(data.content)) {
    data.content = data.content.replace(faq, block + '\n$&');
  } else {
    data.content += '\n' + block;
  }
  return data;
}, 5);
