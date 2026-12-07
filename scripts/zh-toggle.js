/* Inject the English → Chinese toggle into post pages only.
 *
 * The button sits just above the article body rather than floating, so it never
 * covers text on a phone. Index, archives, tags and categories are untouched.
 *
 * Match on data.page.layout === 'post' (what seo-enhance.js does) instead of a
 * URL regex — the filter's `this.path` is not the page path, and the rendered
 * <article> tag carries class before id, so a literal
 * '<article id="article-container"' marker never matches.
 */
hexo.extend.filter.register('after_render:html', function (str, data) {
  var page = data && data.page;
  if (!page || page.layout !== 'post') return str;

  var ab = page.abbrlink;
  if (!ab) return str;
  ab = String(ab);
  if (!/^[0-9A-Za-z]+$/.test(ab)) return str;

  var m = str.match(/<article[^>]*id="article-container"[^>]*>/);
  if (!m) return str;

  var html =
    '<div class="zh-bar">' +
      '<button id="zh-toggle" type="button" data-ab="' + ab + '" ' +
              'aria-label="显示中文" title="显示中文">中文</button>' +
    '</div>';

  str = str.replace(m[0], html + m[0]);

  if (str.indexOf('/js/zh-toggle.js') < 0) {
    str = str.replace('</body>',
      '<script src="/js/zh-toggle.js" defer></script></body>');
  }
  return str;
});
