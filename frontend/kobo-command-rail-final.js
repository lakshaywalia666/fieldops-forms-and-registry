(function () {
  var ORIGINAL_BUTTON = null;

  function isCommandCenterPage() {
    var path = window.location.pathname || '';
    var bodyText = document.body ? document.body.innerText || '' : '';

    if (path.indexOf('/person-registry') !== -1) return true;
    if (bodyText.indexOf('Kobo Registry') !== -1 && bodyText.indexOf('Operations Center') !== -1) return true;
    if (bodyText.indexOf('Universal Search') !== -1 && bodyText.indexOf('Form Studio / AI Bot') !== -1) return true;

    return false;
  }

  function normalizeText(el) {
    return (el && el.textContent ? el.textContent : '').replace(/\s+/g, ' ').trim();
  }

  function findOriginalCommandButton() {
    var nodes = document.querySelectorAll('a, button, [role="button"]');

    for (var i = 0; i < nodes.length; i++) {
      var el = nodes[i];

      if (el.id === 'lw-kobo-command-rail') continue;
      if (el.id === 'lw-kobo-dashboard-back') continue;
      if (el.getAttribute('data-lw-command-rail-original') === '1') return el;

      var text = normalizeText(el);
      if (/^⚡?\s*Command Center$/i.test(text)) {
        el.setAttribute('data-lw-command-rail-original', '1');
        return el;
      }
    }

    return null;
  }

  function hideOriginalButton() {
    var btn = findOriginalCommandButton();
    if (!btn) return;

    ORIGINAL_BUTTON = btn;
    btn.style.setProperty('display', 'none', 'important');
    btn.style.setProperty('visibility', 'hidden', 'important');
    btn.style.setProperty('pointer-events', 'none', 'important');
  }

  function openCommandCenter(e) {
    e.preventDefault();

    var btn = ORIGINAL_BUTTON || findOriginalCommandButton();

    if (btn) {
      try {
        btn.click();
        return;
      } catch (err) {}
    }

    window.location.href = '/api/v2/person-registry/people/';
  }

  function addStyle() {
    var old = document.getElementById('lw-kobo-command-rail-style');
    if (old) old.remove();

    var style = document.createElement('style');
    style.id = 'lw-kobo-command-rail-style';
    style.textContent = `
      #lw-kobo-command-rail {
        position: fixed;
        left: 0;
        top: 176px;
        width: 67px;
        height: 56px;
        z-index: 8000;

        display: flex;
        align-items: center;
        justify-content: center;

        background: #f3f5f8;
        border-left: 4px solid transparent;
        box-sizing: border-box;

        text-decoration: none;
        cursor: pointer;
        overflow: hidden;
      }

      #lw-kobo-command-rail:hover {
        background: #e9eef5;
        border-left-color: #35bfd3;
      }

      #lw-kobo-command-rail svg {
        width: 26px;
        height: 26px;
        display: block;
        fill: #5b647c;
      }

      #lw-kobo-command-rail:hover svg {
        fill: #35bfd3;
      }

      #lw-kobo-dashboard-back {
        position: fixed;
        right: 22px;
        bottom: 22px;
        z-index: 9999;

        height: 36px;
        padding: 0 14px;

        display: inline-flex;
        align-items: center;
        justify-content: center;
        gap: 8px;

        background: #ffffff;
        color: #006c75;

        border: 1px solid #00a8b5;
        border-radius: 6px;
        box-shadow: 0 2px 6px rgba(0,0,0,0.08);

        font-family: "Open Sans", Arial, sans-serif;
        font-size: 13px;
        font-weight: 600;
        line-height: 36px;
        text-decoration: none;
        cursor: pointer;
      }

      #lw-kobo-dashboard-back:hover {
        background: #e6f7f8;
        color: #005b63;
        border-color: #008d99;
        text-decoration: none;
      }

      #lw-kobo-dashboard-back:active {
        background: #d8f0f2;
      }

      #lw-kobo-dashboard-back .lw-back-arrow {
        font-size: 17px;
        line-height: 1;
        margin-top: -1px;
      }
    `;

    document.head.appendChild(style);
  }

  function removeRailButton() {
    var old = document.getElementById('lw-kobo-command-rail');
    if (old) old.remove();
  }

  function createRailButton() {
    if (isCommandCenterPage()) {
      removeRailButton();
      return;
    }

    if (document.getElementById('lw-kobo-command-rail')) return;

    var a = document.createElement('a');
    a.id = 'lw-kobo-command-rail';
    a.href = '#';
    a.title = 'Command Center';
    a.setAttribute('aria-label', 'Command Center');

    a.innerHTML = `
      <svg viewBox="0 0 24 24" aria-hidden="true">
        <path d="M5 4h4.5A1.5 1.5 0 0 1 11 5.5V10H5V4zm8 0h4.5A1.5 1.5 0 0 1 19 5.5V10h-6V4zM5 12h6v6H6.5A1.5 1.5 0 0 1 5 16.5V12zm8 0h6v4.5a1.5 1.5 0 0 1-1.5 1.5H13v-6z"/>
      </svg>
    `;

    a.addEventListener('click', openCommandCenter);
    document.body.appendChild(a);
  }

  function createBackButton() {
    if (!isCommandCenterPage()) {
      var old = document.getElementById('lw-kobo-dashboard-back');
      if (old) old.remove();
      return;
    }

    if (document.getElementById('lw-kobo-dashboard-back')) return;

    var a = document.createElement('a');
    a.id = 'lw-kobo-dashboard-back';
    a.href = '/';
    a.title = 'Back to Kobo Dashboard';
    a.innerHTML = '<span class="lw-back-arrow">←</span><span>Kobo Dashboard</span>';

    document.body.appendChild(a);
  }

  function init() {
    addStyle();

    if (isCommandCenterPage()) {
      removeRailButton();
      createBackButton();
      return;
    }

    hideOriginalButton();
    createRailButton();
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }

  var tries = 0;
  var timer = setInterval(function () {
    tries++;

    if (isCommandCenterPage()) {
      removeRailButton();
      createBackButton();
    } else {
      hideOriginalButton();
      createRailButton();
      createBackButton();
    }

    if (tries >= 12) clearInterval(timer);
  }, 500);
})();
