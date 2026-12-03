(function () {
  'use strict';

  // 1. 修复 a.extend.next / a.extend.prev 缺少 discernible text 的问题
  function fixAccessibilityLinks() {
    var nextLinks = document.querySelectorAll('a.extend.next');
    var prevLinks = document.querySelectorAll('a.extend.prev');

    nextLinks.forEach(function (link) {
      if (!link.getAttribute('aria-label')) {
        link.setAttribute('aria-label', '下一页');
      }
      if (!link.innerText.trim()) {
        link.setAttribute('title', '下一页');
      }
    });

    prevLinks.forEach(function (link) {
      if (!link.getAttribute('aria-label')) {
        link.setAttribute('aria-label', '上一页');
      }
      if (!link.innerText.trim()) {
        link.setAttribute('title', '上一页');
      }
    });
  }

  // 2. 核心 Hook PJAX 重定向逻辑（安全判定，绝不报错）
  function applyPjaxRedirectHook() {
    // 防护：只有在 pjax 存在且尚未被 Hook 时才执行
    if (typeof pjax !== 'undefined' && pjax && !pjax.site_handleResponse) {
      pjax.site_handleResponse = pjax.handleResponse;
      pjax.handleResponse = function (responseText, request, href, options) {
        Object.defineProperty(request, 'responseURL', {
          value: href
        });
        pjax.site_handleResponse(responseText, request, href, options);
      };
    }
  }

  // 执行主任务
  function initAll() {
    applyPjaxRedirectHook();
    fixAccessibilityLinks();
  }

  // 立即尝试
  initAll();

  // DOM 准备就绪时尝试
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initAll);
  }

  // 页面彻底加载完（如异步 Pjax 初始化后）再次安全覆盖
  window.addEventListener('load', initAll);

  // 定时轮询兜底（最多检查 3 秒），确保无论 Pjax 何时载入都能无缝拦截且绝对不报错
  var checkCount = 0;
  var timer = setInterval(function () {
    checkCount++;
    initAll();
    if ((typeof pjax !== 'undefined' && pjax.site_handleResponse) || checkCount > 30) {
      clearInterval(timer);
    }
  }, 100);
})();