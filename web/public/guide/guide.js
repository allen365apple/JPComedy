// 最後更新：2026-12-06 18:13（台北時間）
// 誰幫忙的：網站小柏（Claude Code Opus 5.5 協助）
// 修改摘要：改成單一複製按鈕（逐字複製 prompt），並替原生 dialog 補上不支援 Invoker Commands、點背景關閉時的後備與焦點歸還

(function () {
  'use strict';

  // 支援 <dialog> 才標記 .js；不支援的舊瀏覽器會沿用 CSS 的無 JS 版面，把對話框內容直接攤開在頁面上。
  if (typeof HTMLDialogElement !== 'function') return;
  document.documentElement.classList.add('js');

  /* ---------- 對話框 ---------- */

  var openers = new WeakMap();

  function openDialog(dialog, button) {
    if (!dialog || dialog.open) return;
    openers.set(dialog, button);
    dialog.showModal();
  }

  // 原生 Invoker Commands：只記下是哪顆按鈕開的，開啟交給瀏覽器。command 事件不會冒泡，所以用捕獲階段。
  document.addEventListener('command', function (event) {
    if (event.command === 'show-modal' && event.target instanceof HTMLDialogElement) {
      openers.set(event.target, event.source);
    }
  }, true);

  // 不支援 Invoker Commands 的瀏覽器：同樣的按鈕改用 click 打開。
  if (!('commandForElement' in HTMLButtonElement.prototype)) {
    document.addEventListener('click', function (event) {
      if (event.defaultPrevented) return;
      var button = event.target.closest('button[command="show-modal"][commandfor]');
      if (!button) return;
      openDialog(document.getElementById(button.getAttribute('commandfor')), button);
    });
  }

  document.querySelectorAll('dialog.dlg').forEach(function (dialog) {
    // 關閉後把焦點還給打開它的按鈕（Safari 點按鈕時不一定會給按鈕焦點）。
    dialog.addEventListener('close', function () {
      var button = openers.get(dialog);
      if (button && document.activeElement !== button) button.focus({ preventScroll: true });
    });
  });

  // 不支援 closedby 的瀏覽器：按下和放開都在對話框外（背景）才關閉，避免拖曳選字時誤關。
  if (!('closedBy' in HTMLDialogElement.prototype)) {
    var outside = function (event, dialog) {
      var r = dialog.getBoundingClientRect();
      return event.clientX < r.left || event.clientX > r.right || event.clientY < r.top || event.clientY > r.bottom;
    };
    document.querySelectorAll('dialog[closedby="any"]').forEach(function (dialog) {
      var pressedOutside = false;
      dialog.addEventListener('pointerdown', function (event) { pressedOutside = outside(event, dialog); });
      dialog.addEventListener('pointerup', function (event) {
        if (pressedOutside && outside(event, dialog)) dialog.close();
      });
    });
  }

  /* ---------- 一鍵複製 ---------- */

  var RESET_MS = 2500;
  var lastMessage = '';

  // 舊瀏覽器或非 HTTPS 時的備援：用暫時的 textarea 加 execCommand 複製，再把焦點還回去。
  function legacyCopy(text) {
    var previous = document.activeElement;
    var field = document.createElement('textarea');
    field.value = text;
    field.setAttribute('readonly', '');
    field.className = 'copy__scratch';
    document.body.append(field);
    field.select();
    try {
      return document.execCommand('copy');
    } catch (err) {
      return false;
    } finally {
      field.remove();
      if (previous && previous.focus) previous.focus({ preventScroll: true });
    }
  }

  function copyText(text) {
    if (navigator.clipboard && navigator.clipboard.writeText) {
      return navigator.clipboard.writeText(text).then(
        function () { return true; },
        function () { return legacyCopy(text); }
      );
    }
    return Promise.resolve(legacyCopy(text));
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
      // textContent 逐字保留換行與全形標點，跟 README 的 prompt 區塊一字不差。
      copyText(source.textContent).then(function (ok) {
        window.clearTimeout(timer);
        button.removeAttribute('data-copied');
        button.removeAttribute('data-failed');
        var message = ok ? '已複製到剪貼簿' : '無法自動複製，請長按或選取文字手動複製';
        if (message === lastMessage) message += ' ';
        lastMessage = message;
        label.textContent = ok ? '已複製' : '請手動複製';
        button.setAttribute(ok ? 'data-copied' : 'data-failed', '');
        if (status) {
          status.textContent = '';
          window.requestAnimationFrame(function () { status.textContent = message; });
        }
        timer = window.setTimeout(function () {
          label.textContent = idleText;
          button.removeAttribute('data-copied');
          button.removeAttribute('data-failed');
          if (status) status.textContent = '';
        }, RESET_MS);
      });
    });
  });
})();
