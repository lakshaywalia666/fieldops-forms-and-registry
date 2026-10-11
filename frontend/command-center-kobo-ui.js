(function () {
  function addStyle() {
    var old = document.getElementById('lw-command-center-kobo-style');
    if (old) old.remove();

    var style = document.createElement('style');
    style.id = 'lw-command-center-kobo-style';
    style.textContent = `
      .lw-command-center-kobo {
        position: fixed !important;
        top: 184px !important;
        left: 0 !important;
        right: auto !important;
        bottom: auto !important;

        width: 72px !important;
        height: 56px !important;
        min-width: 72px !important;
        max-width: 72px !important;

        padding: 0 !important;
        margin: 0 !important;
        z-index: 9999 !important;

        display: flex !important;
        align-items: center !important;
        justify-content: center !important;

        background: #f3f5f8 !important;
        color: #5b647c !important;

        border: 0 !important;
        border-left: 4px solid transparent !important;
        border-radius: 0 !important;
        box-shadow: none !important;
        outline: none !important;

        font-size: 0 !important;
        line-height: 0 !important;
        text-decoration: none !important;
        cursor: pointer !important;
        overflow: hidden !important;
      }

      .lw-command-center-kobo:hover {
        background: #e9eef5 !important;
        border-left-color: #35bfd3 !important;
      }

      .lw-command-center-kobo .lw-cc-icon {
        width: 28px !important;
        height: 28px !important;
        display: block !important;
      }

      .lw-command-center-kobo .lw-cc-icon svg {
        width: 28px !important;
        height: 28px !important;
        display: block !important;
        fill: #5b647c !important;
      }

      .lw-command-center-kobo:hover .lw-cc-icon svg {
        fill: #35bfd3 !important;
      }

      .lw-command-center-kobo .lw-cc-label {
        display: none !important;
      }
    `;
    document.head.appendChild(style);
  }

  function applyCommandCenterStyle() {
    addStyle();

    var all = Array.prototype.slice.call(
      document.querySelectorAll('a, button, [role="button"], div, span')
    );

    var matches = all.filter(function (el) {
      var text = (el.textContent || '').replace(/\s+/g, ' ').trim();
      return /^⚡?\s*Command Center$/i.test(text);
    });

    matches.forEach(function (el) {
      var button = el.closest('a, button, [role="button"]') || el;
      if (!button || button === document.body || button === document.documentElement) return;

      button.classList.add('lw-command-center-kobo');
      button.setAttribute('title', 'Command Center');

      if (button.getAttribute('data-lw-cc-icon-only') !== '1') {
        button.setAttribute('data-lw-cc-icon-only', '1');
        button.innerHTML = `
          <span class="lw-cc-icon" aria-hidden="true">
            <svg viewBox="0 0 24 24">
              <path d="M4 5.5A1.5 1.5 0 0 1 5.5 4h4A1.5 1.5 0 0 1 11 5.5v4A1.5 1.5 0 0 1 9.5 11h-4A1.5 1.5 0 0 1 4 9.5v-4zm9 0A1.5 1.5 0 0 1 14.5 4h4A1.5 1.5 0 0 1 20 5.5v4a1.5 1.5 0 0 1-1.5 1.5h-4A1.5 1.5 0 0 1 13 9.5v-4zm-9 9A1.5 1.5 0 0 1 5.5 13h4a1.5 1.5 0 0 1 1.5 1.5v4A1.5 1.5 0 0 1 9.5 20h-4A1.5 1.5 0 0 1 4 18.5v-4zm9 0a1.5 1.5 0 0 1 1.5-1.5h4a1.5 1.5 0 0 1 1.5 1.5v4a1.5 1.5 0 0 1-1.5 1.5h-4a1.5 1.5 0 0 1-1.5-1.5v-4z"/>
            </svg>
          </span>
          <span class="lw-cc-label">Command Center</span>
        `;
      }
    });
  }

  applyCommandCenterStyle();

  var observer = new MutationObserver(function () {
    applyCommandCenterStyle();
  });

  observer.observe(document.documentElement, {
    childList: true,
    subtree: true
  });
})();
