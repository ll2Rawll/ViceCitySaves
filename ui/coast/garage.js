// Coast • Garage and Studio. Read the curated gallery already on screen.
// The comparison never mounts a 3D viewer or calls a garage action.
(() => {
  'use strict';
  const fx = window.CoastFX;
  const main = document.getElementById('main');
  if (!main || !fx) return;
  const text = s => window.SGI18N?.tr(s) ?? s;
  const direction = () => document.documentElement.dir === 'rtl' ? -1 : 1;
  const zoomIcon = '<svg class="icon" aria-hidden="true"><use href="#i-zoom"/></svg>';

  // A short reflection along the frame. Never touch the viewer, its canvas,
  // or the gallery's pan/zoom transform. Rapid choices replace the last light.
  function reflect(frame, colour) {
    if (!frame || !fx.full()) return;
    frame.querySelector('.coast-reflection')?.remove();
    const light = document.createElement('i');
    light.className = 'coast-reflection';
    light.setAttribute('aria-hidden', 'true');
    if (colour) light.style.setProperty('--paint', colour);
    frame.append(light);
    const run = fx.play(light, [
      {opacity:0, transform:'scaleX(.12)'},
      {opacity:1, transform:'scaleX(.72)', offset:.33},
      {opacity:0, transform:'scaleX(1)'}
    ], {id:'coast-reflection', duration:690, easing:'cubic-bezier(.3,.62,.37,1)'});
    const remove = () => light.remove();
    if (run) run.finished.then(remove, remove);
    else remove();
  }

  // Match actual part labels across cars, preserving the order of the first
  // build. A dash means this sheet doesn't list a choice for that part.
  function buildSheet(table, cards) {
    const rows = new Map();
    const head = table.createTHead().insertRow();
    function header(row, title, scope) {
      const cell = document.createElement('th');
      cell.scope = scope;
      cell.textContent = title;
      row.append(cell);
    }
    header(head, text('Parts'), 'col');
    cards.forEach((card, i) => {
      header(head, card.querySelector('h4').textContent, 'col');
      for (const dt of card.querySelectorAll('.street-details dt')) {
        const name = dt.textContent;
        if (!rows.has(name)) rows.set(name, Array(cards.length).fill('—'));
        rows.get(name)[i] = dt.nextElementSibling.textContent;
      }
    });
    const body = table.createTBody();
    for (const [label, values] of rows) {
      const row = body.insertRow();
      header(row, label, 'row');
      for (const value of values) row.insertCell().textContent = value;
    }
  }

  function openGallery(grid, first) {
    if (document.querySelector('dialog[open]')) return;
    const cards = [...grid.querySelectorAll('.street-card')];
    const titles = cards.map(card => card.querySelector('h4').textContent);
    const pane = `<div class="cb-pane">
      <div class="cb-picker"><select></select>
        <button class="btn small cb-jump" type="button"><svg class="icon" aria-hidden="true"><use href="#i-list"/></svg></button></div>
      <p class="cb-model"></p>
      <button class="cb-photo" type="button"><img draggable="false" alt=""><span data-coast-zoom aria-hidden="true"></span><b dir="ltr"></b></button>
      <p class="cb-caption"></p>
    </div>`;
    const dialog = document.createElement('dialog');
    dialog.className = 'coast-builds';
    dialog.setAttribute('data-no-i18n', '');
    dialog.setAttribute('aria-labelledby', 'cb-title');
    dialog.innerHTML = `<header><h2 id="cb-title"><svg class="icon" aria-hidden="true"><use href="#i-sparkles"/></svg></h2>
      <button type="button" class="btn small quiet" autofocus></button></header>
      <div class="cb-body"><div class="cb-views">${pane}${pane}</div>
      <div class="cb-tools">
        <button type="button" class="btn small cb-prev"><svg class="icon" aria-hidden="true"><use href="#i-chevron-right"/></svg></button>
        <button type="button" class="btn small cb-compare">
          <svg class="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true"><rect x="2" y="4" width="8" height="16" rx="2"/><rect x="14" y="4" width="8" height="16" rx="2"/></svg>
        </button>
        <button type="button" class="btn small cb-next"><svg class="icon" aria-hidden="true"><use href="#i-chevron-right"/></svg></button>
      </div>
      <p role="status" class="vh"></p>
      <table></table></div>`;
    const find = selector => dialog.querySelector(selector);
    const close = find('header button'), toggle = find('.cb-compare');
    find('h2').append(grid.closest('.street-collection').querySelector('.street-hero h3').textContent);
    close.textContent = text('Close');
    close.onclick = () => dialog.close();
    toggle.append(text('Compare'));
    const index = [cards.indexOf(first)];
    let comparing = false;
    const panes = [...dialog.querySelectorAll('.cb-pane')].map((view, i) => {
      const select = view.querySelector('select');
      select.setAttribute('aria-label', text('Vehicle') + ' ' + (i + 1));
      titles.forEach((title, n) => select.add(new Option(title, n)));
      select.onchange = () => show(i, select.selectedIndex);
      const jump = view.querySelector('.cb-jump');
      jump.title = text('Show it in its list');
      jump.onclick = () => {
        dialog.close();
        const card = cards[index[i]];
        if (!card.isConnected) return;
        card.querySelector('.street-details summary').focus({preventScroll:true});
        card.scrollIntoView({block:'center', behavior:'instant'});
        reflect(card.querySelector('.street-photo'));
      };
      const load = fx.lens(view.querySelector('.cb-photo'), delta => step(i, delta * direction()));
      return {view, select, load};
    });
    function show(i, n, shift = 0) {
      index[i] = n;
      const {view, select, load} = panes[i], card = cards[n];
      select.selectedIndex = n;
      const model = card.querySelector('.street-model');
      view.querySelector('.cb-model').textContent = [...model.childNodes].map(node => node.textContent.trim()).filter(Boolean).join(' · ');
      view.querySelector('.cb-caption').textContent = card.querySelector('.street-photo small').textContent;
      view.querySelector('.cb-jump').setAttribute('aria-label', text('Show it in its list') + ' · ' + titles[n]);
      view.querySelector('.cb-photo b').textContent = (n + 1) + ' / ' + cards.length;
      load(card.querySelector('.street-photo img'));
      for (const [side, pane] of panes.entries()) {
        for (const option of pane.select.options) option.disabled = comparing && option.index === index[1 - side];
      }
      // In compare mode the first choice stays put as the arrows browse the second.
      const pair = comparing ? index.map(k => cards[k]) : [card];
      const table = find('table');
      table.replaceChildren();
      buildSheet(table, pair);
      find('[role=status]').textContent = pair.map(c => c.querySelector('h4').textContent).join(' · ');
      if (dialog.open) {
        fx.play(view.querySelector('.cb-photo img'), [
          {opacity:.64, translate:fx.full() ? `${shift * direction() * 22}px` : 'none'},
          {opacity:1, translate:'none'}
        ], {id:'coast-build-photo', duration:255});
        fx.play(view.querySelector('.cb-caption'), [{opacity:.45}, {opacity:1}],
          {id:'coast-build-caption', duration:290});
      }
    }
    function step(i, delta) {
      if (cards.length <= (comparing ? 2 : 1)) return;
      const next = n => (n + delta + cards.length) % cards.length;
      let n = next(index[i]);
      if (comparing && n === index[1 - i]) n = next(n);
      show(i, n, delta);
    }
    function compare(on) {
      comparing = on;
      dialog.classList.toggle('is-pair', on);
      toggle.setAttribute('aria-pressed', String(on));
      panes[1].view.hidden = !on;
      find('.cb-tools').hidden = cards.length < 2;
      find('.cb-prev').hidden = find('.cb-next').hidden = on && cards.length === 2;
      if (on) show(1, (index[0] + 1) % cards.length);
      else show(0, index[0]);
    }
    toggle.onclick = () => compare(!comparing);
    for (const [delta, selector, label] of [[-1,'.cb-prev','Previous'], [1,'.cb-next','Next']]) {
      const button = find(selector);
      button.setAttribute('aria-label', text(label));
      button.onclick = () => step(comparing ? 1 : 0, delta);
    }
    dialog.addEventListener('keydown', event => {
      if (event.defaultPrevented || event.target.matches('select') || event.altKey || event.metaKey || event.ctrlKey) return;
      if (event.key !== 'ArrowLeft' && event.key !== 'ArrowRight') return;
      event.preventDefault();
      step(comparing ? 1 : 0, direction() * (event.key === 'ArrowLeft' ? -1 : 1));
    });
    dialog.addEventListener('close', () => dialog.remove(), {once:true});
    compare(false);
    document.body.append(dialog);
    dialog.showModal();
    reflect(find('.cb-photo'));
  }

  // gaRender replaces the immediate children of main, including after the
  // asynchronous collection load. Don't follow typing or viewer mutations.
  function addGallery() {
    const grid = main.querySelector('#ga-stage .street-grid');
    if (!grid || grid.querySelector('.cb-open')) return;
    for (const card of grid.querySelectorAll('.street-card')) {
      const button = document.createElement('button');
      button.type = 'button';
      button.className = 'cb-open';
      button.setAttribute('aria-haspopup', 'dialog');
      button.setAttribute('aria-label', text('Preview') + ' · ' + card.querySelector('h4').textContent);
      button.innerHTML = zoomIcon;
      button.onclick = () => openGallery(grid, card);
      card.querySelector('.street-photo').append(button);
    }
  }
  if (typeof window.HTMLDialogElement?.prototype.showModal === 'function') {
    addGallery();
    new MutationObserver(addGallery).observe(main, {childList:true});
  }

  // Only explicit view changes start motion. Never animate the live canvas,
  // the sticky garage rail, or an update triggered by an async model load.
  const sections = {
    'ga-gfilter':'#ga-mine-body .ga-vcard, #ga-mine-body .ga3-free',
    'ga-cls':'#ga-models .ga-card, #ga-models .ga-list > li',
    'ga-view':'#ga-models .ga-card, #ga-models .ga-list > li',
    'street-filter':'.street-grid .street-card'
  };
  fx.after(Object.keys(sections).map(act => `#ga-stage [data-act="${act}"]`).join(','), button => {
    if (!fx.enabled() || button.matches('[aria-pressed=true]')) return;
    return () => {
      const cards = main.querySelectorAll(sections[button.dataset.act]);
      if (fx.full() && button.dataset.act === 'ga-gfilter') {
        fx.play(main.querySelector('.ga3-gcard.is-on .ga3-gcard-bar > span'),
          [{scale:'0 1'}, {scale:'1 1'}], {id:'coast-bay-meter', duration:390});
      }
      const count = fx.full() ? 6 : 3;
      [...cards].slice(0, count).forEach((card, i) => {
        const timing = {delay:i * 24, fill:'backwards'};
        fx.play(card, [{opacity:.52}, {opacity:1}], {id:'coast-garage-card', duration:230, ...timing});
        if (fx.full()) fx.play(card.querySelector('img,.ga3-free-ic'),
          [{translate:`${direction() * 14}px`, scale:'.96'}, {translate:'none', scale:'1'}],
          {id:'coast-bay-arrive', duration:340, ...timing});
      });
    };
  });
  fx.after('#ga-stage [data-act="ga-customize"][aria-expanded=false]', button => () => {
    const panel = document.getElementById(button.getAttribute('aria-controls'));
    fx.play(panel, [{opacity:.55}, {opacity:1}],
      {id:'coast-car-options', duration:255});
    reflect(panel?.closest('.ga-vcard')?.querySelector('.ga-vcard-media'));
  });

  const browse = ['st-cat','st-car','st-open','st-close-list','st-chopen','st-chclose',
    'st-light','st-hand','st-mg-from','st-mg-cat','pm-tab','ge-car','ge-open','st-enter'];
  fx.after(browse.map(act => `#ga-stage [data-act="${act}"]`).join(','), button => {
    if (!fx.enabled() || button.matches('[aria-pressed=true],[aria-selected=true]')) return;
    const car = button.matches('[data-car],[data-act="st-enter"]');
    const current = button.parentElement.querySelector(':scope > .is-on');
    const back = button.matches('.st-back') || (current?.compareDocumentPosition(button) & Node.DOCUMENT_POSITION_PRECEDING);
    return () => {
      const studio = main.querySelector('#ga-stage .ge');
      if (!studio || studio.contains(button)) return;
      const list = studio.querySelector('.st-list,.mm-pane');
      fx.play(list, [{opacity:.56}, {opacity:1}], {id:'coast-studio-list', duration:230});
      if (!fx.full()) return;
      const distance = (back ? -8 : 8) * direction();
      const enter = [{translate:`${distance}px`, opacity:.4}, {translate:'none', opacity:1}];
      if (car) {
        fx.play(studio.querySelector('.st-title,.mm-carsw-n'), enter, {id:'coast-studio-title', duration:300});
        fx.play(studio.querySelector('.st-car.is-on img,.ge-card.is-on img'), enter,
          {id:'coast-studio-choice', duration:350});
        reflect(studio.querySelector('.st-view,.ge-view'));
      } else {
        fx.play(studio.querySelector('.st-ph h3') || studio.querySelector('.st-rail-b.is-on .st-rail-t,.mm-tab.is-on span'),
          enter, {id:'coast-studio-choice', duration:250});
      }
      // Only labels travel. Rows, the scroll container and search stay put.
      if (list && !list.scrollTop) {
        const labels = list.querySelectorAll('.st-row-n,.st-gh,.st-opt-n,.mm-card h4');
        for (let i = 0; i < Math.min(labels.length, 6); i++) {
          fx.play(labels[i], enter, {id:'coast-part-label', duration:260, delay:i * 18, fill:'backwards'});
        }
      }
    };
  });

  // Hover can temporarily preview a colour. Acknowledge only an actual pick
  // that the newly rendered inspector marks as selected.
  const choices = '#ga-stage :is(.st-swb,.st-swo,.gp-sw,.st-opt,.pm-tile,[data-act="ge-finish"])';
  fx.after(choices, button => {
    if (!fx.enabled() || button.matches('.is-on,[aria-checked=true]')) return;
    const keys = Object.keys(button.dataset);
    return () => {
      const options = main.querySelectorAll(choices + ':is(.is-on,[aria-checked=true])');
      const pick = [...options].find(option => keys.every(key => option.dataset[key] === button.dataset[key]));
      if (!pick) return;
      fx.play(pick, [{opacity:.5}, {opacity:1}], {id:'coast-part-pick', duration:210});
      if (!fx.full()) return;
      fx.play(pick.querySelector('.st-check,img'), [
        {scale:'.6', rotate:'-12deg'}, {scale:'1.13', rotate:'3deg', offset:.58}, {scale:'1', rotate:'0deg'}
      ], {id:'coast-part-check', duration:330});
      const paint = (pick.querySelector('.st-swd') || pick).style.getPropertyValue('--sw');
      if (paint || pick.dataset.act === 'ge-finish') {
        reflect(main.querySelector('#ga-stage :is(.st-view,.gp-stage-wrap)'), paint);
      }
    };
  });
})();
