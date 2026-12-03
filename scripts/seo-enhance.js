/* SEO / GEO structured data for Bytecraft (English).
 * Injected at build time so the theme stays untouched.
 * 1) BlogPosting: description / keywords / articleSection / wordCount / publisher / mainEntityOfPage / timeRequired
 * 2) FAQPage when the post has an FAQ section
 * 3) BreadcrumbList
 * 4) meta keywords fallback
 * 5) twitter:summary_large_image when a cover exists
 */
'use strict';

const SITE = 'https://hmj1992.github.io';
const SITE_NAME = 'Bytecraft';
const AUTHOR = {
  '@type': 'Person',
  name: 'Bytecraft',
  url: SITE + '/about/'
};
const PUBLISHER = {
  '@type': 'Organization',
  name: SITE_NAME,
  url: SITE,
  logo: { '@type': 'ImageObject', url: SITE + '/img/ast.webp' }
};

function stripTags(s) {
  return String(s || '')
    .replace(/<script[\s\S]*?<\/script>/g, ' ')
    .replace(/<style[\s\S]*?<\/style>/g, ' ')
    .replace(/<[^>]*>/g, '')
    .replace(/&nbsp;/g, ' ')
    .replace(/&amp;/g, '&')
    .replace(/&lt;/g, '<')
    .replace(/&gt;/g, '>')
    .replace(/&quot;/g, '"')
    .replace(/&#39;/g, "'")
    .replace(/\s+/g, ' ')
    .trim();
}

function escAttr(s) {
  return String(s || '')
    .replace(/&/g, '&amp;')
    .replace(/"/g, '&quot;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;');
}

// English FAQ heading: "## FAQ" or "## Frequently asked questions"
function extractFaq(html) {
  const h2 = html.match(/<h2[^>]*>\s*(?:<a[^>]*><\/a>)?\s*(?:FAQ|Frequently [Aa]sked [Qq]uestions)\s*<\/h2>/);
  if (!h2) return [];
  const rest = html.slice(h2.index + h2[0].length);
  const nextH2 = rest.search(/<h2[^>]*>/);
  const seg = nextH2 >= 0 ? rest.slice(0, nextH2) : rest;

  const qa = [];
  const re = /<p>\s*<strong>([\s\S]{4,300}?)<\/strong>\s*(?:<br\s*\/?>|\s*<\/p>\s*<p>)\s*([\s\S]*?)<\/p>/g;
  let m;
  while ((m = re.exec(seg)) !== null) {
    const q = stripTags(m[1]);
    const a = stripTags(m[2]);
    if (!q || !a || a.length < 20) continue;
    if (!/\?$/.test(q)) continue;
    qa.push({ q, a });
  }
  return qa;
}

hexo.extend.filter.register('after_render:html', function (str, data) {
  try {
    const page = data && data.page;
    if (!page || page.layout !== 'post') return str;

    const m = str.match(/<script type="application\/ld\+json">\s*(\{[\s\S]*?"@type"\s*:\s*"BlogPosting"[\s\S]*?\})\s*<\/script>/);
    if (!m) return str;

    let ld;
    try { ld = JSON.parse(m[1]); } catch (e) { return str; }

    const cats = (page.categories && page.categories.toArray) ? page.categories.toArray().map(c => c.name) : [];
    const tags = (page.tags && page.tags.toArray) ? page.tags.toArray().map(t => t.name) : [];
    const desc = page.description || ld.description || '';
    const kw = String(page.keywords || '').split(/[,，]/).map(s => s.trim()).filter(Boolean);
    const kwAll = Array.from(new Set(kw.concat(tags))).join(', ');
    const plain = stripTags(page.content || '');
    const words = plain ? plain.split(/\s+/).length : 0;
    const minutes = Math.max(1, Math.round(words / 220));
    const url = ld.url || SITE + '/' + (page.path || '');

    const enhanced = Object.assign({}, ld, {
      description: desc,
      inLanguage: 'en',
      author: AUTHOR,
      mainEntityOfPage: { '@type': 'WebPage', '@id': url },
      isPartOf: { '@type': 'Blog', name: SITE_NAME, url: SITE },
      publisher: PUBLISHER,
      wordCount: words,
      timeRequired: 'PT' + minutes + 'M'
    });
    if (kwAll) enhanced.keywords = kwAll;
    if (cats.length) enhanced.articleSection = cats[cats.length - 1];

    let out = str.replace(m[0], '<script type="application/ld+json">\n' +
      JSON.stringify(enhanced, null, 2) + '\n</script>');

    const inject = [];

    if (/property="og:image"\s+content="https?:\/\//.test(out)) {
      out = out.replace(/<meta name="twitter:card" content="summary">/,
        '<meta name="twitter:card" content="summary_large_image">');
    }

    if (!/<meta name="keywords"/.test(out) && kwAll) {
      inject.push('<meta name="keywords" content="' + escAttr(kwAll) + '">');
    }

    const faq = extractFaq(page.content || '');
    if (faq.length >= 2) {
      inject.push('<script type="application/ld+json">\n' + JSON.stringify({
        '@context': 'https://schema.org',
        '@type': 'FAQPage',
        mainEntity: faq.map(x => ({
          '@type': 'Question',
          name: x.q,
          acceptedAnswer: { '@type': 'Answer', text: x.a }
        }))
      }, null, 2) + '\n</script>');
    }

    const items = [{ '@type': 'ListItem', position: 1, name: 'Home', item: SITE + '/' }];
    if (cats.length) {
      items.push({
        '@type': 'ListItem', position: 2, name: cats.join(' / '),
        item: SITE + '/categories/' + cats.join('/') + '/'
      });
    }
    items.push({ '@type': 'ListItem', position: items.length + 1, name: page.title || '', item: url });
    inject.push('<script type="application/ld+json">\n' + JSON.stringify({
      '@context': 'https://schema.org', '@type': 'BreadcrumbList', itemListElement: items
    }, null, 2) + '\n</script>');

    out = out.replace('</head>', inject.join('\n') + '\n</head>');
    return out;
  } catch (e) {
    return str;
  }
}, 10);
