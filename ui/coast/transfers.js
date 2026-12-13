// ViceCitySaves • transfer presentation only. No storage or service calls.
(() => {
  'use strict';
  const main = document.getElementById('main');
  if (!main) return;

  // Small isometric studies, drawn in the active palette. Keep the original text,
  // risk labels and controls in charge of keyboard, narration and platform choice.
  const drawings = {
    playstation: `
      <ellipse class="tf-shadow" cx="62" cy="77" rx="38" ry="7"/>
      <path class="tf-side" d="M42 17 72 7l10 6-7 13 2 37-20 12-17-6q-5-24 2-52Z"/>
      <path class="tf-face" d="M34 12 67 4q-7 33 3 58L39 75Q30 42 34 12Z"/>
      <path d="M34 12q7 8 14 7L78 9m-39 66 10 4 27-13M33 39l32-10"/>
      <path class="tf-face" d="M48 19 80 9Q72 38 81 66L49 80Q43 49 48 19Z"/>
      <path d="M46 45l31-11M52 62v8m4-10v4m-3-40 9-3"/>
      <g transform="translate(65 54) rotate(-12)">
        <path class="tf-solid" d="M4 8Q9 0 16 4l9 1q10-6 13 5l2 12q-1 7-6 4l-7-7H15l-7 6q-8 4-7-4Z"/>
        <path d="M8 11h6m-3-3v6m18-4h.5m4 2h.5m-3-5h.5M15 16h.5m9 0h.5"/>
      </g>`,
    xbox: `
      <ellipse class="tf-shadow" cx="61" cy="77" rx="43" ry="7"/>
      <path class="tf-side" d="M29 17 61 5l26 11v49L54 80 29 68Z"/>
      <path class="tf-face" d="M29 17 55 29v51L29 68Z"/>
      <path d="M55 29 87 16M36 39v20m0 4v1m13 4v1m18-36 13-5m-13 10 13-5"/>
      <circle cx="48" cy="34" r="2.3"/>
      <path class="tf-face" d="M29 17 61 5l26 11L55 29Z"/>
      <g stroke-width="2.4" stroke-dasharray=".1 4.6">
        <path d="m40 17 22-8m-17 10 22-8m-17 10 22-8m-17 10 22-8"/>
      </g>
      <g transform="translate(64 52) rotate(-8)">
        <path class="tf-solid" d="M5 8Q8 1 17 4h9q10-4 13 5l3 13q0 8-6 6l-9-8H15l-7 7q-8 4-7-5Z"/>
        <circle cx="11" cy="10" r="2.4"/><circle cx="26" cy="15" r="2.4"/>
        <path d="M14 16h6m-3-3v6m13-9h.5m4 2h.5m-3-5h.5"/>
      </g>`,
    local: `
      <ellipse class="tf-shadow" cx="60" cy="76" rx="45" ry="7"/>
      <path class="tf-side" d="m25 63-5-35 24-9 10 4 35-12 3 43-52 20Z"/>
      <path class="tf-face" d="m33 28 30-13 11 5 3 29-42 16Z"/>
      <path class="tf-solid" d="m40 34 39-17 8 5 2 28-44 20Z"/>
      <path d="m48 36 23-10m-22 15 19-8"/>
      <path class="tf-face" d="m37 75 9-29 51-22q5-1 4 4L92 58 39 79l-14-8-4-36 6-2Z"/>
      <path d="m37 75 2 4m-13-45 12 5 8 7m10 4 15-6M55 55l8-3"/>
      <circle class="tf-solid" cx="86" cy="64" r="13"/><path d="M80 64h12m-6-6v12"/>`
  };
  function illustrate(button, model) {
    if (!button || button.querySelector('.tf-machine')) return;
    button.insertAdjacentHTML('afterbegin', `
      <svg class="tf-machine" viewBox="0 0 120 90" fill="none" stroke="currentColor" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
        ${drawings[model]}
      </svg>
      <svg class="tf-forward" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 12h14m-6-6 6 6-6 6"/></svg>`);
  }

  const normal = text => text.normalize('NFD').replace(/\p{M}/gu, '').toLocaleLowerCase();
  function addSearch(host, list, backups, previous) {
    const entries = [...list.querySelectorAll(backups ? '.sgxb-kept-item' : '.dl-list > li')];
    if (entries.length < 2 || host.querySelector('.tf-search')) return;
    const bar = document.createElement('div');
    bar.className = 'tf-search';
    bar.innerHTML = `<label><svg aria-hidden="true" class="icon"><use href="#i-search"/></svg>
      <input type="search" autocomplete="off" spellcheck="false" placeholder="Search" aria-label="Search">
      </label><output data-no-i18n aria-live="polite"></output>`;
    const input = bar.querySelector('input');
    const count = bar.querySelector('output');
    const folds = new Map();
    const update = () => {
      const words = normal(input.value).trim().split(/\s+/);
      let shown = 0;
      for (const row of entries) {
        const text = normal(row.textContent);
        // Keep a backup together. Never conceal a ticked save on a restore.
        const pinned = backups && row.querySelector('[data-xbox-kept]:checked');
        row.hidden = !pinned && !words.every(word => text.includes(word));
        if (!row.hidden) shown++;
      }
      if (!backups) {
        for (const group of list.querySelectorAll('details.dl-more')) {
          if (words[0]) {
            if (!folds.has(group)) folds.set(group, group.open);
            group.hidden = !group.querySelector('.dl-list > li:not([hidden])');
            if (!group.hidden) group.open = true;
          } else if (folds.has(group)) {
            group.hidden = false;
            group.open = folds.get(group);
            folds.delete(group);
          }
        }
      }
      count.value = shown + ' / ' + entries.length;
    };
    input.addEventListener('input', update);
    if (backups && previous?.key === entries[0].dataset.keptId) input.value = previous.input.value;
    host.insertBefore(bar, backups ? list : host.firstChild);
    update();
    if (backups) return {key: entries[0].dataset.keptId, input};
  }

  // Both app renderers replace the children of main on navigation. Observe just
  // that boundary, plus the async library response, never the editor's subtree.
  let priorBackups;
  const library = new MutationObserver(([record]) => decorateLibrary(record.target));
  function decorateLibrary(box) {
    if (!box.querySelector('.tf-search')) addSearch(box, box, false);
  }
  function mount() {
    library.disconnect();
    if (!['connect','download','xbox-download','xbox-operations'].includes(document.body.dataset.vcView)) {
      priorBackups = undefined;
      return;
    }
    const choice = main.querySelector(':scope > .sgpm');
    if (choice) {
      illustrate(choice.querySelector('[data-sgpm-choice="playstation"]'), 'playstation');
      illustrate(choice.querySelector('[data-sgpm-choice="xbox"]'), 'xbox');
      illustrate(choice.querySelector('.sgpm-local'), 'local');
    }
    const box = main.querySelector('[data-local-recent]');
    if (box) {
      // Keep tab order aligned with the two side-by-side file actions. Do
      // this before the asynchronous library response creates focusable rows.
      const found = box.parentElement.querySelector(':scope > [data-found]');
      if (found && !box.hasAttribute('data-filled')) found.after(box);
      decorateLibrary(box);
      library.observe(box, {childList: true});
    }
    // The normal file-button style visually hides the native input while
    // keeping it in the tab sequence. Match that here for keyboard users.
    for (const input of main.querySelectorAll('.sgxb-place .file-btn input[type=file][hidden]')) input.hidden = false;
    const history = main.querySelector('.sgxb-kept-list');
    priorBackups = history ? addSearch(history.parentElement, history, true, priorBackups) : undefined;
  }
  // Xbox replaces the history after each tick. Preserve the keyboard
  // position within that backup, without carrying focus to another account.
  main.addEventListener('change', event => {
    const box = event.target;
    if (!box.matches('[data-xbox-kept]')) return;
    requestAnimationFrame(() => {
      if (box.isConnected || document.activeElement !== document.body) return;
      const items = main.querySelectorAll('[data-xbox-kept]');
      for (const item of items) {
        if (item.dataset.xboxKept !== box.dataset.xboxKept || item.value !== box.value) continue;
        const target = item.closest('[hidden]') ? main.querySelector('.sgxb-kept .tf-search input') : item;
        target?.focus({preventScroll:true});
        break;
      }
    });
  }, true);
  new MutationObserver(mount).observe(main, {childList: true});
  mount();
})();
