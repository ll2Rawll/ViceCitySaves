/* Coast • visual feedback for the editor. Read the app's rendered values,
   including its asynchronous completion preview. Never submit an edit. */
(() => {
  'use strict';
  const fx = window.CoastFX;
  const main = document.getElementById('main');
  if (!main || !fx) return;

  // The receipt is replaced in place as the amount changes. Keep the bank's
  // limit marker beside checking. One amber tick represents one $1m payment.
  function receiptView(receipt) {
    const rows = receipt.querySelectorAll('.vc-reserve-split > div');
    const track = receipt.querySelector('.vc-reserve-track');
    const [checking, pending] = [...rows].map(row => {
      const text = row.querySelector('strong')?.textContent;
      return /^\$[\d,]+$/.test(text) ? Number(text.slice(1).replaceAll(',', '')) : NaN;
    });
    const valid = rows.length === 2 && !!track && Number.isFinite(checking + pending);
    for (const preset of receipt.closest('.vc-reserve').querySelectorAll('[data-act="reserve-preset"]')) {
      preset.toggleAttribute('data-matches-total', valid && checking + pending === Number(preset.dataset.total));
    }
    if (!valid) return;
    rows[0].append(track);
    const payments = document.createElement('div');
    payments.className = 'coast-payments';
    payments.setAttribute('aria-hidden', 'true');
    const fill = document.createElement('i');
    fill.style.transform = 'scaleX(' + Math.min(1, pending / 48000000) + ')';
    payments.append(fill);
    rows[1].append(payments);
  }

  fx.after('#panel [data-act="reserve-preset"]', button => {
    if (!fx.enabled() || button.hasAttribute('data-matches-total')) return;
    const receipt = button.closest('.vc-reserve').querySelector('.vc-reserve-receipt');
    const from = receipt.querySelector('.coast-payments i')?.style.transform;
    return () => {
      const fill = receipt.querySelector('.coast-payments i');
      if (!fill || !button.hasAttribute('data-matches-total')) return;
      fx.play(fill, [{transform: from || 'scaleX(0)'}, {transform: fill.style.transform}],
        {duration: 440, id: 'coast-payments'});
      reveal(receipt.querySelector('.vc-reserve-split > div:last-child strong'));
    };
  });

  // The Stats search retains its own matching rules. Count visible results
  // and leave a jump link only when its destination exists on the page.
  function statsView(stats) {
    const links = [...stats.querySelectorAll('[data-pp3-jump]')];
    function counts() {
      for (const link of links) {
        const group = document.getElementById(link.hash.slice(1));
        if (!group) continue;
        const count = group.querySelectorAll('.pp3-stat:not([hidden])').length;
        link.hidden = count === 0;
        if (link.dataset.coastCount !== String(count)) link.dataset.coastCount = count;
      }
    }
    counts();
    const bounded = '.pp3-stat-vals input[type="number"][min][max]';
    function level(input) {
      const min = Number(input.min), max = Number(input.max), value = input.valueAsNumber;
      const wrap = input.closest('.with-unit');
      if (!wrap || !(max > min)) return;
      const valid = Number.isFinite(value) && value >= min && value <= max;
      wrap.setAttribute('data-coast-level', valid ? 'valid' : 'invalid');
      wrap.style.setProperty('--coast-level', valid ? (value - min) / (max - min) : 0);
    }
    stats.querySelectorAll(bounded).forEach(level);
    stats.addEventListener('input', ({target}) => {
      if (target.matches('[data-pp3-q]')) requestAnimationFrame(() => { if (stats.isConnected) counts(); });
      else if (target.matches(bounded)) level(target);
    });
  }

  // This finder belongs only to the read-only list. The editable trophies,
  // their explanations, and the scope of bulk actions remain unchanged.
  function trophyFinder(body) {
    const groups = [...body.querySelectorAll('.cp3-trgroup')];
    const rows = [...body.querySelectorAll('.cp3-trophy')];
    if (rows.length < 6) return;
    const finder = document.createElement('div');
    finder.className = 'coast-trophy-finder';
    const input = document.createElement('input');
    input.type = 'search';
    input.placeholder = 'Search';
    input.setAttribute('aria-label', 'Search');
    input.autocomplete = 'off';
    const choices = document.createElement('div');
    choices.className = 'cp3-seg';
    choices.setAttribute('role', 'group');
    choices.setAttribute('aria-label', 'Which lines to show');
    const status = document.createElement('output');
    status.className = 'cp3-count';
    const all = document.createElement('button');
    all.type = 'button';
    all.className = 'btn small';
    all.textContent = 'All';
    choices.append(all);
    let selected = all;
    const badges = [...body.querySelectorAll('.cp3-trophy .tgrade')];
    for (const grade of ['Bronze', 'Silver', 'Gold', 'Platinum']) {
      const translated = window.SGI18N?.tr(grade);
      const badge = badges.find(node => node.textContent === grade || node.textContent === translated);
      if (!badge) continue;
      const button = document.createElement('button');
      button.type = 'button';
      button.className = 'btn small';
      button.append(badge.querySelector('i').cloneNode(true), grade);
      choices.append(button);
    }
    const fold = text => text.normalize('NFKD').replace(/\p{M}/gu, '').toLowerCase();
    function filter() {
      const terms = fold(input.value.trim()).split(/\s+/);
      let count = 0;
      for (const row of rows) {
        const match = selected === all || row.querySelector('.tgrade')?.textContent === selected.textContent;
        const text = fold(row.textContent);
        row.hidden = !match || !terms.every(term => text.includes(term));
        if (!row.hidden) count++;
      }
      for (const group of groups) group.hidden = !group.querySelector('.cp3-trophy:not([hidden])');
      for (const button of choices.children) button.setAttribute('aria-pressed', String(button === selected));
      status.textContent = 'Showing ' + count + ' of ' + rows.length + ' lines.';
    }
    input.addEventListener('input', filter);
    choices.addEventListener('click', event => {
      const button = event.target.closest('button');
      if (!button || button === selected) return;
      selected = button;
      filter();
    });
    finder.append(input, choices, status);
    body.prepend(finder);
    filter();
  }

  function reveal(element, delay = 0) {
    if (!element || !fx.enabled()) return;
    const from = fx.full() ? {opacity: .42, transform: 'translateY(6px)'} : {opacity: .64};
    fx.play(element, [from, {opacity: 1, transform: 'none'}],
      {duration: 260, delay, fill: 'backwards', id: 'coast-tool-reveal'});
  }

  // Completion is rendered once while waiting, then again with the actual
  // result. Compare the completed previews so a redraw never refills a bar.
  let previous = null;
  function progressView(hero, panel) {
    if (!hero) { previous = null; return; }
    const tab = panel.getAttribute('aria-labelledby');
    if (hero.matches('.cp3-tr-hero')) {
      const n = panel.querySelectorAll('.cp3-trset .cp3-trophy').length;
      if (n) hero.querySelector('.meter').style.setProperty('--coast-ticks', n);
    }
    if (hero.querySelector('.after .big + .lbl')) return;
    const last = previous?.tab === tab ? previous : null;
    const gains = new Map();
    for (const bar of panel.querySelectorAll('.cp3-hero .meter, .cp3-card .cp3-bar')) {
      const key = bar.closest('.cp3-card')?.getAttribute('aria-labelledby') || 'summary';
      const gain = bar.querySelector('.gain');
      const width = gain ? parseFloat(gain.style.width) : 0;
      gains.set(key, width);
      if (!last || !fx.enabled()) continue;
      const before = last.gains.get(key) || 0;
      if (width === before) continue;
      if (gain && width > 0) fx.play(gain, [{transform: 'scaleX(' + before / width + ')'}, {transform: 'none'}],
        {duration: 430, id: 'coast-preview-gain'});
      if (key === 'summary') reveal(hero.querySelector('.after .big'));
    }
    // A single pick can be many screens below the summary. Confirm its
    // change in place, without starting an animation for every bulk edit.
    const picks = new Set();
    const added = [];
    for (const fill of panel.querySelectorAll('.cp3-line.is-picked .mini .add')) {
      const row = fill.closest('.cp3-line');
      const key = row.dataset.cp3Name || row.querySelector('[data-act="trophy-set"]')?.dataset.id;
      if (!key) continue;
      picks.add(key);
      if (last && !last.picks.has(key)) added.push(fill);
    }
    if (added.length === 1) fx.play(added[0], [{transform: 'scaleX(0)'}, {transform: 'none'}],
      {duration: 340, id: 'coast-line-gain'});
    previous = {tab, gains, picks};
  }

  fx.after('#panel .cp3-seg button', button => {
    if (!fx.enabled() || button.matches('[aria-pressed=true]')) return;
    const body = button.closest('.cp3-lines-body, .cp3-fold-body');
    if (!body) return;
    return () => {
      if (!button.matches('[aria-pressed=true]')) return;
      const rows = body.querySelectorAll('.cp3-line:not([hidden])');
      if (!rows.length) reveal(body.querySelector('.cp3-count'));
      for (let i = 0; i < Math.min(rows.length, fx.full() ? 4 : 1); i++) reveal(rows[i], i * 32);
    };
  });

  fx.after('#panel [data-act="pp3-who"]', button => {
    if (!fx.enabled() || button.matches('[aria-pressed=true]')) return;
    return () => {
      if (!button.matches('[aria-pressed=true]')) return;
      const person = document.getElementById(button.getAttribute('aria-controls'));
      if (!person) return;
      reveal(person.querySelector('.pp3-char-head'));
      if (fx.full()) {
        fx.play(person.querySelector('.pp3-face'), [{transform: 'scale(.85)'}, {transform: 'scale(1.06)'}, {transform: 'none'}],
          {duration: 360, id: 'coast-character'});
        reveal(person.querySelector('.pp3-cards'), 45);
      }
    };
  });

  fx.after('#panel :is(.cp3-lines,.cp3-fold,.cp3-details,.pp3-more,.vc-reserve-notes,.mg3-about) > summary', summary => {
    if (!fx.enabled() || summary.parentElement.open) return;
    return () => {
      if (summary.parentElement?.open) reveal(summary.nextElementSibling);
    };
  });

  const receiptObserver = new MutationObserver(records => {
    // Moving the checking track under its figure only removes a child.
    if (records.some(record => record.addedNodes.length)) receiptView(records[0].target);
  });
  let current;
  function mount() {
    const panel = document.getElementById('panel');
    if (panel === current) return;
    current = panel;
    receiptObserver.disconnect();
    const tab = panel?.getAttribute('aria-labelledby');
    if (tab === 'tab-completion' || tab === 'tab-trophies') progressView(panel.querySelector('.cp3-hero'), panel);
    else previous = null;
    if (tab === 'tab-trophies') {
      const body = panel.querySelector('.cp3-fold[data-keep="trNot"] > .cp3-fold-body');
      if (body) trophyFinder(body);
    }
    if (tab === 'tab-stats') {
      const stats = panel.querySelector('.pp3-stats');
      if (stats) statsView(stats);
    }
    if (tab !== 'tab-money') return;
    const receipt = panel.querySelector('.vc-reserve-receipt');
    if (receipt) {
      receiptView(receipt);
      receiptObserver.observe(receipt, {childList: true});
    }
  }
  new MutationObserver(mount).observe(main, {childList: true});
  mount();
})();
