/* One-click English → Chinese for post pages.
 *
 * Translations are pre-generated at build time into /zh/<abbrlink>.json by
 * scripts/bytecraft_zh.py. This only swaps text nodes, so the page structure,
 * inline formatting (strong/em/a), tables and code blocks stay exactly as they
 * are — code is never translated, which is the whole point on a technical blog.
 *
 * The node order here MUST match the extractor in bytecraft_zh.py: same document
 * order, skip <pre>/<code>/<script>/<style>, skip whitespace-only nodes.
 */
(function () {
  'use strict';

  var btn = document.getElementById('zh-toggle');
  if (!btn) return;

  var container = document.getElementById('article-container');
  if (!container) return;

  var ab = btn.getAttribute('data-ab');
  var SKIP = { PRE: 1, CODE: 1, SCRIPT: 1, STYLE: 1 };

  var nodes = null;      // text nodes in order
  var original = null;   // their English text
  var zh = null;         // translated strings
  var showingZh = false;
  var loading = false;

  function collect() {
    var out = [];
    var walker = document.createTreeWalker(container, NodeFilter.SHOW_TEXT, {
      acceptNode: function (n) {
        var p = n.parentElement;
        while (p && p !== container) {
          if (SKIP[p.tagName]) return NodeFilter.FILTER_REJECT;
          p = p.parentElement;
        }
        if (!n.nodeValue || !n.nodeValue.trim()) return NodeFilter.FILTER_REJECT;
        return NodeFilter.FILTER_ACCEPT;
      }
    });
    var n;
    while ((n = walker.nextNode())) out.push(n);
    return out;
  }

  function setBusy(on) {
    loading = on;
    btn.classList.toggle('is-busy', on);
    btn.textContent = on ? '…' : (showingZh ? 'EN' : '中文');
    btn.setAttribute('aria-label', showingZh ? 'Show English' : '显示中文');
  }

  function applyZh() {
    if (!nodes) {
      nodes = collect();
      original = nodes.map(function (n) { return n.nodeValue; });
    }
    if (nodes.length !== zh.length) {
      console.warn('[zh] 节点数不符', nodes.length, zh.length);
      return;
    }
    for (var i = 0; i < nodes.length; i++) nodes[i].nodeValue = zh[i];
    showingZh = true;
    document.documentElement.setAttribute('lang', 'zh-CN');
    setBusy(false);
  }

  function applyEn() {
    if (!nodes || !original) return;
    for (var i = 0; i < nodes.length; i++) nodes[i].nodeValue = original[i];
    showingZh = false;
    document.documentElement.setAttribute('lang', 'en');
    setBusy(false);
  }

  btn.addEventListener('click', function () {
    if (loading) return;
    if (showingZh) { applyEn(); return; }
    if (zh) { applyZh(); return; }

    setBusy(true);
    fetch('/zh/' + ab + '.json', { cache: 'force-cache' })
      .then(function (r) {
        if (!r.ok) throw new Error('HTTP ' + r.status);
        return r.json();
      })
      .then(function (data) {
        zh = data;
        applyZh();
      })
      .catch(function (e) {
        console.warn('[zh] 加载译文失败', e);
        setBusy(false);
        btn.textContent = '中文';
        btn.title = '译文未生成';
      });
  });

  setBusy(false);
})();
