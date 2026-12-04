/* Remove the AdSense loader from the legal pages.
 *
 * Google's requirement for the privacy-policy URL that AdSense links from a
 * European regulations message is explicit: the page must not host any script
 * that needs user consent, "including ad code". The AdSense snippet is injected
 * globally through inject.head, so /privacy/ was serving it like every other
 * page — which is exactly the condition that gets a consent message rejected
 * when Google crawls the policy URL.
 *
 * Only the loader is removed, and only on these paths. Ad units are inserted by
 * the loader, so a page without it renders no ads — the legal pages have no
 * editorial value for ads anyway. Every other page keeps the snippet, because
 * AdSense requires it wherever ads are shown.
 */
'use strict';

const LEGAL = ['privacy/', 'privacy/index.html', 'disclaimer/', 'disclaimer/index.html'];

hexo.extend.filter.register('after_render:html', function (str, data) {
  const p = (data && data.path) || '';
  if (!LEGAL.some((x) => p === x || p.startsWith(x))) return str;

  // The loader tag, self-closing or not, with any attribute order.
  str = str.replace(/<script[^>]*adsbygoogle\.js[^>]*>\s*<\/script>/gi, '');
  str = str.replace(/<script[^>]*adsbygoogle\.js[^>]*\/>/gi, '');
  // Preconnect to the ad host is pointless once the loader is gone.
  str = str.replace(/<link[^>]*pagead2\.googlesyndication\.com[^>]*>/gi, '');
  // Any in-page ad slot that would otherwise call adsbygoogle.push() and throw.
  str = str.replace(/<ins[^>]*class="[^"]*adsbygoogle[^"]*"[^>]*>[\s\S]*?<\/ins>/gi, '');

  return str;
}, 9);
