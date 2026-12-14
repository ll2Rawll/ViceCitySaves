// ViceCitySaves • transfer presentation only. No storage or service calls.
(() => {
  'use strict';
  const main = document.getElementById('main');
  if (!main) return;

  const fx = window.CoastFX;
  // Decorative only. The native buttons still own choice, focus and narration.
  // Separate the controllers, files and lights so each can move independently.
  const drawings = {
    vodka: `
      <defs>
        <linearGradient id="tf-screen" x1="0" y1="0" x2="0.2" y2="1">
          <stop stop-color="#583bb1"/><stop offset=".55" stop-color="#fd7bae"/><stop offset="1" stop-color="#ffc976"/>
        </linearGradient>
      </defs>
      <g class="tf-body">
        <path fill="#7368bc" stroke="#c6bdff" d="m55 51 12-3v23l19 5-27 7-22-6 18-5Z"/>
        <path fill="#1e1a3d" stroke="#d8cbff" d="m12 21 83-18 5 4v48L17 75l-5-3Z"/>
        <path fill="url(#tf-screen)" stroke="#896eef" d="m19 24 76-16v42L19 69Z"/>
        <ellipse fill="#fff2bc" cx="58" cy="36" rx="11" ry="10"/>
        <path fill="#2e1c57" d="M19 54l7-2V37l7-2v14l7-2v-7l6-2v8l17-4v-9l5-1V20l6-1v21l5-1V25l7-2v14l9-2v15L19 69Z"/>
        <path class="tf-led" stroke="#8ffcfe" stroke-width="2" d="m24 62 65-15"/>
      </g>
      <g class="tf-pad">
        <path fill="#433475" stroke="#d6cbff" d="m87 34 19-5 17 6v38l-20 6-16-7Z"/>
        <path fill="#171632" stroke="#ab93ec" d="m103 40 20-5v38l-20 6Z"/>
        <path stroke="#c8b9fe" d="m107 46 12-3m-12 6 12-3"/>
        <ellipse stroke="#fa9eea" stroke-width="3" cx="113" cy="63" rx="6" ry="7"/>
        <path class="tf-led" stroke="#97ffff" stroke-width="2" d="M90 41v26"/>
      </g>`,
    playstation: `
      <defs>
        <linearGradient id="tf-shell" x2=".85" y2="1">
          <stop stop-color="#fff"/><stop offset=".5" stop-color="#dee9ff"/><stop offset="1" stop-color="#7c9dcf"/>
        </linearGradient>
        <linearGradient id="tf-edge" x2="0" y2="1">
          <stop stop-color="#70caff"/><stop offset="1" stop-color="#495ffa"/>
        </linearGradient>
      </defs>
      <g class="tf-body">
        <ellipse fill="#060d25" cx="58" cy="77" rx="30" ry="6"/>
        <path fill="#8faedd" stroke="#deeeff" d="M27 15 63 3q-7 34 3 57L33 77q-8-28-6-62Z"/>
        <path fill="#142447" d="M28 16 63 4l22 11-8 51-29 15-16-5q-7-33-4-60Z"/>
        <path fill="#080e22" d="M29 17q8 7 16 7l-1 51-11-5q-6-29-4-53Z"/>
        <path stroke="#5275b0" stroke-width="2.6" stroke-dasharray=".1 4" d="m40 20 25-9"/>
        <path stroke="url(#tf-edge)" stroke-width="2.8" d="M29 18q-1 28 5 53m10-48q-4 26 3 52"/>
        <path class="tf-led" stroke="#b4fbff" stroke-width="1.8" d="M29 18q-1 28 5 53m10-48q-4 26 3 52"/>
        <path stroke="#f3faff" stroke-width="2" d="M27 15Q25 47 33 77"/>
        <path fill="url(#tf-shell)" stroke="#eff8ff" d="M45 22 86 8q-8 26 0 57L48 81q-8-31-3-59Z"/>
        <path stroke="#5f7eaf" stroke-width="1.4" d="m43 47 38-14"/>
        <path stroke="#fff" d="M47 24q-4 26 2 55"/>
        <path stroke="#98aee1" stroke-width="1.6" d="m35 46 .5 3m1 4 .5 3"/>
      </g>
      <g class="tf-pad">
        <g transform="translate(70 53) rotate(-10 27 16)">
          <path fill="url(#tf-shell)" stroke="#e8f4ff" d="M4 9Q7 0 16 4h21q10-4 13 6l3 16q0 9-6 6L36 22H17L7 32q-7 4-6-5Z"/>
          <path fill="#101b31" d="M11 19h5l3-8h15l3 8h5l6 12-10-8H15L5 31Z"/>
          <path fill="#efefff" stroke="#3276e5" d="M17 5h19l-3 8H20Z"/>
          <g stroke="#0d1830" stroke-width="2.4"><path d="M8 13h7m-3.5-3.5v7"/><path d="M39 13h.1m6 0h.1m-3-3h.1m0 6h.1"/></g>
          <g fill="#101b31" stroke="#667ba4"><circle cx="20" cy="19" r="3.6"/><circle cx="33" cy="19" r="3.6"/></g>
        </g>
      </g>`,
    xbox: `
      <defs>
        <linearGradient id="tf-carbon" x2=".8" y2="1">
          <stop stop-color="#386064"/><stop offset=".46" stop-color="#1e3543"/><stop offset="1" stop-color="#0c1626"/>
        </linearGradient>
        <linearGradient id="tf-vent" x2=".5" y2="1">
          <stop stop-color="#174246"/><stop offset=".6" stop-color="#31a97c"/><stop offset="1" stop-color="#80f6ad"/>
        </linearGradient>
      </defs>
      <g class="tf-body">
        <path fill="#0c1f2b" stroke="#328b7d" d="M28 18 61 5l34 13v49L62 82 28 68Z"/>
        <path fill="url(#tf-carbon)" stroke="#62bca6" d="M28 18 62 31v51L28 68Z"/>
        <path fill="url(#tf-vent)" stroke="#60dab7" d="M28 18 61 5l34 13-33 13Z"/>
        <path class="tf-led" fill="#86ffc5" d="M30 18 61 6l32 12-31 12Z"/>
        <path stroke="#10212c" stroke-width="3.2" stroke-dasharray=".1 4.45"
          d="m35 18 26-10m-22 11.6 26-10m-22 11.6 26-10m-22 11.6 26-10m-22 11.6 26-10m-22 11.6 26-10m-22 11.6 26-10"/>
        <path stroke="#060d18" stroke-width="2.4" d="M36 42v19m0 5v.1m19 5v.1"/>
        <path stroke="#69b2aa" d="M34.5 42v19m16 7 4 1"/>
        <circle cx="54" cy="36" r="3.6" fill="#c0faef"/>
        <circle class="tf-led" cx="54" cy="36" r="5" fill="#58ffac"/>
        <path stroke="#172730" stroke-width="1.15" d="m51.6 34 4.7 4m0-4-4.7 4"/>
      </g>
      <g class="tf-pad">
        <g transform="translate(72 54) rotate(-8 27 16)">
          <path fill="url(#tf-carbon)" stroke="#8ce8cf" d="M4 10Q7 0 17 4h19q11-4 14 6l3 17q0 9-7 6l-9-9H16l-9 9q-8 3-6-7Z"/>
          <g fill="#0d1827" stroke="#6e989d"><circle cx="12" cy="12" r="4"/><circle cx="32" cy="19" r="4"/></g>
          <path stroke="#071222" stroke-width="3.2" d="M16 20h7m-3.5-3.5v7"/>
          <circle cx="26" cy="8" r="2" fill="#d0fff5"/>
          <circle cx="38" cy="12" r="1.6" fill="#6ecaff"/><circle cx="45" cy="12" r="1.6" fill="#ff8e91"/>
          <circle cx="41.5" cy="8.5" r="1.6" fill="#ffce78"/><circle cx="41.5" cy="15.5" r="1.6" fill="#6cf0a8"/>
        </g>
      </g>`,
    local: `
      <defs>
        <linearGradient id="tf-folder" x1=".3" y1="0" x2=".6" y2=".96">
          <stop stop-color="#ffce80"/><stop offset=".54" stop-color="#fc986c"/><stop offset="1" stop-color="#e96858"/>
        </linearGradient>
      </defs>
      <path fill="#bd4c3a" stroke="#f6885c" d="M34 80 19 32q-1-4 4-6l22-8 11 4 35-12q4-1 5 3l7 33Z"/>
      <g class="tf-sheets">
        <path fill="#a9c6ed" d="m27 32 50-18 11 37-51 19Z"/>
        <path fill="#fff3dc" d="m35 38 59-20 5 40-53 17Z"/>
        <path stroke="#947280" stroke-width="2" d="m47 40 29-10m-28 15 21-7"/>
      </g>
      <path fill="#eb7353" d="m20 29 15 8 10 11-9 33-5-2Z"/>
      <g class="tf-cover">
        <path fill="url(#tf-folder)" stroke="#ffbe83" d="m35 80 9-30q1-4 6-6l61-20q5-2 4 4l-10 32q-1 3-5 4L40 83q-6 2-5-3Z"/>
        <path stroke="#fff3c1" stroke-width="2" d="m48 49 62-21"/>
        <path stroke="#b44741" stroke-width="2" d="m54 57 17-6m-18 11 9-3"/>
      </g>
      <g class="tf-plus">
        <circle fill="#46263b" stroke="#ffdaaf" stroke-width="1.8" cx="97" cy="65" r="16"/>
        <path stroke="#ffe6b9" stroke-width="3" d="M90 65h14m-7-7v14"/>
      </g>`
  };
  function illustrate(button, model) {
    if (!button || button.querySelector('.tf-machine')) return;
    button.insertAdjacentHTML('afterbegin', `
      <svg class="tf-machine" viewBox="0 0 140 94" fill="none" stroke-width="1.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
        <ellipse class="tf-ring" cx="70" cy="79" rx="55" ry="9" stroke="currentColor" stroke-width="1.6"/>
        <ellipse class="tf-shadow" cx="70" cy="79" rx="55" ry="8"/>
        ${drawings[model]}
        <path class="tf-glint" fill="currentColor" d="M111 3q1 10 10 11-9 1-10 11-1-10-10-11 9-1 10-11Zm15 14q0 5 5 6-5 1-5 6-1-5-6-6 5-1 6-6Z"/>
      </svg>
      <svg class="tf-forward" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 12h14m-6-6 6 6-6 6"/></svg>`);
  }

  // Seat each device on its pool of light. Only the illustration moves,
  // so the button and its focus rectangle stay under the pointer throughout.
  function present(button, delay) {
    if (!fx.enabled()) return;
    const machine = button.querySelector('.tf-machine');
    if (!machine) return;
    if (!fx.full()) return reveal([machine]);
    fx.play(machine, [
      {opacity:.25, transform:'translateY(12px) scale(.78)'},
      {opacity:1, transform:'translateY(-2px) scale(1.04)', offset:.64},
      {opacity:1, transform:'none'}
    ], {id:'coast-device', duration:460, delay, fill:'backwards', easing:'cubic-bezier(.22,.62,.32,1)'});
    fx.play(machine.querySelector('.tf-pad,.tf-plus'), [
      {opacity:0, translate:'-11px 6px', rotate:'-14deg'},
      {opacity:1, translate:'2px -1px', rotate:'3deg', offset:.65},
      {opacity:1, translate:'none', rotate:'none'}
    ], {id:'coast-accessory', duration:390, delay:delay+95, fill:'backwards'});
    fx.play(machine.querySelector('.tf-ring'), [
      {opacity:0, transform:'scale(.52)'},
      {opacity:.76, offset:.24},
      {opacity:0, transform:'scale(1.24,1.55)'}
    ], {id:'coast-device-ring', duration:590, delay:delay+130, easing:'ease-out'});
  }

  // Keep the first few rows in sequence. Long histories remain immediately usable.
  function reveal(nodes) {
    if (!fx.enabled()) return;
    const full = fx.full();
    let i = 0;
    for (const node of nodes) {
      fx.play(node, [
        {opacity: .65, transform: full ? 'translateY(8px)' : 'none'},
        {opacity: 1, transform: 'none'}
      ], {id: 'coast-transfer-in', duration: 310, delay: i * 40, fill: 'backwards'});
      if (++i === 6) break;
    }
  }

  // A session-only view preference. Both layouts use the same grouped entries,
  // file buttons and confirmation handlers, even while a search is active.
  let layout = 'list';
  function layoutSwitch(bar, box) {
    const picker = document.createElement('div');
    picker.className = 'tf-layout';
    picker.innerHTML = `
      <button type="button" data-tf-layout="list" aria-label="List" title="List"><svg class="icon" aria-hidden="true"><use href="#i-list"/></svg></button>
      <button type="button" data-tf-layout="grid" aria-label="Grid" title="Grid"><svg class="icon" aria-hidden="true"><use href="#i-grid"/></svg></button>`;
    const sync = () => {
      box.dataset.tfView = layout;
      for (const button of picker.children) button.setAttribute('aria-pressed', String(button.dataset.tfLayout === layout));
    };
    sync();
    picker.addEventListener('click', event => {
      const value = event.target.closest('button')?.dataset.tfLayout;
      if (!value || value === layout) return;
      layout = value;
      sync();
      if (fx.enabled()) reveal(box.querySelectorAll(':scope > .dl-list > li:not([hidden]), .dl-more[open] .dl-list > li:not([hidden])'));
    });
    bar.append(picker);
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
    if (!backups) layoutSwitch(bar, list);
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

  fx.after('[data-act=open-local-pick], [data-keep=localPick] > summary', () => {
    if (main.querySelector('[data-keep=localPick][open]')) return;
    return () => reveal(main.querySelectorAll('[data-keep=localPick][open] .file-pick'));
  });
  fx.after('[data-vc-connect]', () => () => {
    const sheet = main.querySelector('.vc-connection-sheet[open]');
    if (!sheet) return;
    reveal(sheet.querySelectorAll('.st3-head, .st3-ready li'));
    if (fx.full()) fx.play(sheet.querySelector('.vc-sheet-icon .icon'), [
      {transform:'scale(.65)'}, {transform:'scale(1.15)',offset:.45}, {transform:'none'}
    ], {id:'coast-connect', duration:380});
  });
  fx.after('.local-recent .dl-more > summary', button => () => {
    const group = button.parentElement;
    if (group?.open) reveal(group.querySelectorAll('.dl-list > li:not([hidden])'));
  });
  fx.after('.local-recent [data-act=choose-backup]', button => {
    const slots = button.closest('li')?.querySelector('[data-backup-slots]');
    if (slots && fx.enabled()) updates.observe(slots, {childList: true});
  });

  // The engine replaces the job markup on every timing change. Use stage
  // position rather than translated text or elapsed time to recognise a step.
  const progress = new Map();
  function updateJob(box) {
    const stage = box.querySelector('.stages [aria-current=step]');
    const key = box.dataset.job;
    if (!stage) { progress.delete(key); return; }
    const step = Array.prototype.indexOf.call(stage.parentElement.children, stage);
    const bar = box.querySelector('.bar.fixed > span');
    // An ETA is an estimate. Only interpolate successive reported file totals.
    const width = bar && !box.querySelector('.eta') ? parseFloat(bar.style.width) : null;
    const prior = progress.get(key);
    progress.set(key, {step, width});
    if (!fx.enabled()) return;
    if (prior?.step !== step) reveal([stage]);
    else if (prior.width != null && width > prior.width) {
      fx.play(bar, [{transform: 'scaleX(' + prior.width / width + ')'}, {transform: 'scaleX(1)'}],
        {id: 'coast-transfer-progress', duration: 260});
    }
  }
  // Only observe the renderer boundaries, never the whole editor or logs.
  let priorBackups, lastView, verified = false, hasPlacement = false;
  let choosing = false, searching = false;
  const updates = new MutationObserver(records => {
    for (const record of records) {
      const box = record.target;
      if (box.hasAttribute('data-job')) updateJob(box);
      else if ([...record.removedNodes].some(node => node.classList?.contains('loading'))) {
        reveal(box.querySelectorAll('.save'));
      }
    }
  });
  const library = new MutationObserver(([record]) => decorateLibrary(record.target));
  function decorateLibrary(box) {
    if (!box.querySelector('.tf-search')) addSearch(box, box, false);
  }
  function mount() {
    library.disconnect();
    updates.disconnect();
    const view = document.body.dataset.vcView;
    const changed = lastView !== view;
    lastView = view;
    if (changed) {
      progress.clear();
      verified = hasPlacement = false;
      choosing = searching = false;
    }
    if (!['connect','pair','download','send','xbox-connect','xbox-download','xbox-operations','xbox-send'].includes(view)) {
      priorBackups = undefined;
      return;
    }
    const choice = main.querySelector(':scope > .sgpm');
    if (choice) {
      illustrate(choice.querySelector('[data-sgpm-choice="playstation"]'), 'playstation');
      illustrate(choice.querySelector('[data-sgpm-choice="xbox"]'), 'xbox');
      illustrate(choice.querySelector('.sgpm-local[data-act="open-local-pick"]'), 'local');
      illustrate(choice.querySelector('.sgpm-vodka'), 'vodka');
      if (!choosing) choice.querySelectorAll('.sgpm-choice').forEach((button, i) => present(button, i * 65));
    }
    choosing = !!choice;
    const scanning = !!main.querySelector('[data-act=discover][aria-busy=true]');
    if (searching && !scanning) reveal(main.querySelectorAll('.st3-found .field'));
    searching = scanning;
    if (changed) reveal(main.querySelectorAll('.st3-steps > .how > li, .sgxb-about li, .sgxb-saves > .save'));
    const receipt = main.querySelector('.sgxb-status--done');
    if (receipt && !verified) reveal([receipt]);
    verified = !!receipt;
    const placement = main.querySelector('.sgxb-place .sgxb-replace');
    if (placement && !hasPlacement) reveal([placement]);
    hasPlacement = !!placement;
    for (const job of main.querySelectorAll('.st3-body [data-job]')) {
      updateJob(job);
      updates.observe(job, {childList: true});
    }
    const box = main.querySelector('[data-local-recent]');
    if (box) {
      // Keep tab order aligned with the two side-by-side file actions. Do
      // this before the asynchronous library response creates focusable rows.
      const found = box.parentElement.querySelector(':scope > [data-found]');
      if (found && !box.hasAttribute('data-filled')) found.after(box);
      if (found) updates.observe(found, {childList: true});
      decorateLibrary(box);
      library.observe(box, {childList: true});
    }
    // The normal file-button style visually hides the native input while
    // keeping it in the tab sequence. Match that here for keyboard users.
    for (const input of main.querySelectorAll('.sgxb-place .file-btn input[type=file][hidden]')) input.hidden = false;
    const history = main.querySelector('.sgxb-kept-list');
    priorBackups = history ? addSearch(history.parentElement, history, true, priorBackups) : undefined;
  }
  // Xbox replaces its controls on every selection. Restore a lost keyboard
  // position only for the matching value, without moving on to an action.
  main.addEventListener('change', event => {
    const box = event.target;
    if (!event.isTrusted) return;
    if (box.matches('#xbox-place-save, #xbox-place-slot, [data-xbox-ack]')) {
      const focused = document.activeElement === box;
      requestAnimationFrame(() => {
        const current = box.id ? document.getElementById(box.id) : main.querySelector('[data-xbox-ack]');
        if (!current || current.value !== box.value || current.checked !== box.checked) return;
        if (focused && !box.isConnected && document.activeElement === document.body) current.focus({preventScroll:true});
        if (box.id === 'xbox-place-slot') reveal(main.querySelectorAll('.sgxb-replace .sgxb-fact:first-child'));
      });
      return;
    }
    if (!box.matches('[data-xbox-kept]')) return;
    requestAnimationFrame(() => {
      if (box.isConnected || document.activeElement !== document.body) return;
      const items = main.querySelectorAll('[data-xbox-kept]');
      for (const item of items) {
        if (item.dataset.xboxKept !== box.dataset.xboxKept || item.value !== box.value) continue;
        const target = item.closest('[hidden]') ? main.querySelector('.sgxb-kept .tf-search input') : item;
        target?.focus({preventScroll:true});
        if (item.checked) {
          fx.play(item.closest('label'), [{transform: 'scale(.978)'}, {transform: 'scale(1)'}],
            {id: 'coast-transfer-pick', duration: 230});
        }
        break;
      }
    });
  }, true);
  main.addEventListener('vc-vodka-ready', () => {
    const button = main.querySelector('.sgpm-vodka');
    if (!button) return;
    illustrate(button, 'vodka');
    present(button, 195);
  });
  new MutationObserver(mount).observe(main, {childList: true});
  mount();
})();
