/* llms.txt — GEO: a plain-text map of the site for retrieval-based AI systems.
 * Spec: https://llmstxt.org — site summary + category index + recent posts.
 */
'use strict';

hexo.extend.generator.register('llms_txt', function (locals) {
  const cfg = this.config;
  const url = (cfg.url || 'https://getbytecraft.com').replace(/\/$/, '');

  const posts = locals.posts.toArray()
    .filter(p => p.published !== false)
    .sort((a, b) => b.date - a.date);

  const catName = p => {
    const arr = (p.categories && p.categories.toArray) ? p.categories.toArray() : [];
    return arr.length ? arr.map(c => c.name).join(' / ') : 'Uncategorized';
  };

  const line = p => {
    const d = (p.description || '').replace(/\s+/g, ' ').trim();
    const short = d.length > 110 ? d.slice(0, 108) + '…' : d;
    return '- [' + p.title.replace(/[\[\]]/g, '') + '](' + url + '/' +
      String(p.path || '').replace(/^\//, '') + ')' + (short ? ': ' + short : '');
  };

  const catCount = {};
  posts.forEach(p => { const k = catName(p); catCount[k] = (catCount[k] || 0) + 1; });
  const catLines = Object.entries(catCount)
    .sort((a, b) => b[1] - a[1])
    .slice(0, 20)
    .map(([k, v]) => '- ' + k + ' (' + v + ' posts)');

  const recent = posts.slice(0, 150).map(line).join('\n');

  const txt = [
    '# ' + cfg.title,
    '',
    '> ' + (cfg.description || ''),
    '',
    'Bytecraft publishes hands-on, English-language guides for developers, homelab operators',
    'and technically literate investors. Coverage spans AI models and tooling, crypto and',
    'Web3 infrastructure, investing mechanics and portfolio tooling, PC and GPU hardware,',
    'servers, networking and self-hosted software.',
    'Every guide is run end to end on real hardware before publication, and includes the',
    'exact commands, versions and failure modes involved.',
    '',
    '## Site',
    '- Language: en',
    '- Total posts: ' + posts.length,
    '- Home: ' + url + '/',
    '- Archives: ' + url + '/archives/',
    '- Sitemap: ' + url + '/sitemap.xml',
    '- RSS: ' + url + '/atom.xml',
    '',
    '## Categories',
    catLines.join('\n'),
    '',
    '## Recent posts',
    recent,
    ''
  ].join('\n');

  return { path: 'llms.txt', data: txt };
});
