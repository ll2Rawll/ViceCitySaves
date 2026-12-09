/* ViceCitySaves shell. Engine actions remain owned by app.js. GPL-3.0 + NOTICE. */
(() => {
  'use strict';
  if (document.documentElement.dataset.preview === 'true') {
    const banner = document.createElement('div');
    banner.className = 'vc-preview-banner';
    banner.setAttribute('role', 'note');
    banner.textContent = 'Design preview · Run ViceCitySaves on your own computer to connect a console or edit saves.';
    document.querySelector('.vc-topbar').after(banner);
    const lockPreview = () => document.querySelectorAll('[data-act="discover"], [data-act="signin"], [data-form="ip"] input, [data-form="ip"] button').forEach(control => { control.disabled = true; control.title = 'Available when running locally'; });
    new MutationObserver(lockPreview).observe(document.querySelector('main'), {childList:true, subtree:true});
    lockPreview();
  }
  const key = 'vicecitysaves-appearance';
  const button = document.querySelector('[data-vc-theme]');
  function apply(theme) {
    document.documentElement.dataset.vcTheme = theme;
    button.setAttribute('aria-label', `Switch to ${theme === 'dark' ? 'light' : 'dark'} appearance`);
    button.querySelector('span').textContent = `${theme === 'dark' ? 'Dark' : 'Light'} appearance`;
    document.querySelector('meta[name="theme-color"]').content = theme === 'dark' ? '#17171d' : '#f5f5f7';
  }
  let initial = 'light';
  try { initial = localStorage.getItem(key) === 'dark' ? 'dark' : 'light'; } catch { /* storage optional */ }
  apply(initial);
  button.addEventListener('click', () => {
    const next = document.documentElement.dataset.vcTheme === 'dark' ? 'light' : 'dark';
    apply(next);
    try { localStorage.setItem(key, next); } catch { /* private browsing */ }
  });
  document.addEventListener('click', event => {
    if (!event.target.closest('[data-vc-capabilities]')) return;
    const caps = document.querySelector('.caps');
    if (!caps) return;
    caps.open = true;
    caps.querySelector('summary').focus();
    caps.scrollIntoView({behavior:matchMedia('(prefers-reduced-motion: reduce)').matches ? 'instant' : 'smooth', block:'start'});
  });
})();
