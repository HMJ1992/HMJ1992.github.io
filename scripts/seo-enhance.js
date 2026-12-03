/* SEO / GEO structured data for Bytecraft (English).
 * Injected at build time so the theme stays untouched.
 * 1) BlogPosting: description / keywords / articleSection / wordCount / publisher / mainEntityOfPage / timeRequired
 * 2) FAQPage when the post has an FAQ section
 * 3) BreadcrumbList
 * 4) meta keywords fallback
 * 5) twitter:summary_large_image when a cover exists
 */
'use strict';

const SITE = 'https://getbytecraft.com';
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

// Locate "## FAQ" / "## Frequently asked questions" and pull question/answer pairs.
// Tolerant on purpose: the writer may put the answer in the same <p> as the
// question, or use <br> instead of a new paragraph. A strict HTML shape check
// silently drops the FAQ schema for otherwise correct posts.
function extractFaq(html) {
  const heading = html.match(/<h2[^>]*>\s*(?:<a[^>]*><\/a>)?\s*(?:FAQ|Frequently [Aa]sked [Qq]uestions)\s*<\/h2>/);
  if (!heading) return [];
  const rest = html.slice(heading.index + heading[0].length);
  const nextH2 = rest.search(/<h2[^>]*>/);
  const seg = nextH2 >= 0 ? rest.slice(0, nextH2) : rest;

  const marks = [];
  const markRe = /<(?:strong|h3|h4)[^>]*>\s*([^<]{8,240}\?)\s*<\/(?:strong|h3|h4)>/g;
  let m;
  while ((m = markRe.exec(seg)) !== null) {
    marks.push({ q: m[1].trim(), start: m.index + m[0].length });
  }

  const faq = [];
  for (let i = 0; i < marks.length; i++) {
    const end = i + 1 < marks.length ? marks[i + 1].start : seg.length;
    let answer = seg.slice(marks[i].start, end);
    answer = answer.replace(/^<(\/p|br\s*\/?|\/li)>/i, '');
    const a = stripTags(answer).replace(/^[\s:–—-]+/, '');
    if (a.length >= 40) faq.push({ q: marks[i].q, a });
  }
  return faq;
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