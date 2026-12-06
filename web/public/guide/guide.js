// 最後更新：2026-12-06 17:45（台北時間）
// 誰幫忙的：網站小柏（Claude Code 協助）
// 修改摘要：新增教學頁的一鍵複製按鈕（Clipboard API，失敗時改用選取文字加 execCommand）

(function () {
  'use strict';

  document.documentElement.classList.add('js');

  var RESET_MS = 2500;

  function selectNode(node) {
    var range = document.createRange();
    range.selectNodeContents(node);
    var selection = window.getSelection();
    selection.removeAllRanges();
    selection.addRange(range);
    return selection;
  }

  // 舊瀏覽器或非 HTTPS 時的備援：選取文字後用 execCommand 複製。
  function fallbackCopy(node) {
    var selection = selectNode(node);
    var ok = false;
    try {
      ok = document.execCommand('copy');
    } catch (err) {
      ok = false;
    }
    if (ok) selection.removeAllRanges();
    return ok;
  }

  function copyText(node) {
    var text = node.textContent;
    if (navigator.clipboard && navigator.clipboard.writeText) {
      return navigator.clipboard.writeText(text).then(
        function () { return true; },
        function () { return fallbackCopy(node); }
      );
    }
    return Promise.resolve(fallbackCopy(node));
  }

  document.querySelectorAll('button[data-copy]').forEach(function (button) {
    var id = button.getAttribute('data-copy');
    var source = document.getElementById(id);
    var label = button.querySelector('[data-copy-label]');
    var status = document.querySelector('[data-copy-status="' + id + '"]');
    if (!source || !label) return;

    var idleText = label.textContent;
    var timer = 0;

    button.addEventListener('click', function () {
      copyText(source).then(function (ok) {
        window.clearTimeout(timer);
        if (ok) {
          label.textContent = '已複製';
          button.setAttribute('data-copied', 'true');
          if (status) status.textContent = '已複製到剪貼簿';
        } else {
          // 兩種方式都失敗：文字已經選取好，請使用者自己按複製。
          label.textContent = '請手動複製';
          if (status) status.textContent = '無法自動複製，文字已選取，請手動複製';
        }
        timer = window.setTimeout(function () {
          label.textContent = idleText;
          button.removeAttribute('data-copied');
          if (status) status.textContent = '';
        }, RESET_MS);
      });
    });
  });
})();
