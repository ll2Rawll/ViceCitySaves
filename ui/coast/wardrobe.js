// Coast wardrobe. Only the catalogue's own controls can select or stage a look.
(() => {
  'use strict';
  const main = document.getElementById('main');
  const fx = window.CoastFX;
  if (!main || !fx) return;
  const rtl = () => document.documentElement.dir === 'rtl' ? -1 : 1;
  const tr = text => window.SGI18N?.tr(text) || text;

  // After Hours. Add an inspect button on top of each local still, outside the
  // card's action row. The app replaces main's children on a collection change.
  function mountLooks() {
    const collection = document.getElementById('wd-stage')?.querySelector('.ah-collection');
    if (!collection) return;
    for (const art of collection.querySelectorAll('.ah-card > .ah-art')) {
      if (art.querySelector('.coast-inspect')) continue;
      const button = document.createElement('button');
      button.type = 'button';
      button.className = 'coast-inspect';
      button.setAttribute('aria-haspopup', 'dialog');
      button.innerHTML = '<span class="vh">Preview</span> <span class="vh" data-no-i18n></span><svg class="icon" aria-hidden="true"><use href="#i-zoom"/></svg>';
      button.querySelector('[data-no-i18n]').textContent = art.parentElement.querySelector('h5').textContent;
      button.addEventListener('click', () => openLooks(collection, button));
      art.append(button);
    }
  }
  if (window.HTMLDialogElement?.prototype.showModal) {
    new MutationObserver(mountLooks).observe(main, {childList: true});
    mountLooks();
  }

  // Keep both looks aligned during the wipe. The lit edge follows the crop.
  // Never duplicate the lens, its accessible name or its pointer target.
  function changeLook(art, direction) {
    const image = art.querySelector('img');
    art.querySelector('.coast-last-look')?.remove();
    if (!fx.full() || !direction || art.matches('.is-zoomed') || !image.complete || !image.naturalWidth) return;
    const previous = document.createElement('span');
    previous.className = 'coast-last-look';
    previous.setAttribute('aria-hidden', 'true');
    previous.style.setProperty('--still', 'url(' + JSON.stringify(image.currentSrc) + ')');
    image.after(previous);
    const timing = {duration: 445, easing: 'cubic-bezier(.44,.04,.18,1)'};
    const wipe = fx.play(previous, [
      {clipPath: 'inset(0 0 0 0)'},
      {clipPath: direction > 0 ? 'inset(0 100% 0 0)' : 'inset(0 0 0 100%)'}
    ], {...timing, id: 'coast-look-wipe'});
    const clear = () => previous.remove();
    if (!wipe) return clear();
    wipe.finished.then(clear, clear);
    fx.play(previous, [
      {transform: 'scaleX(' + direction + ')'},
      {transform: 'translateX(' + (-100 * direction) + '%) scaleX(' + direction + ')'}
    ], {...timing, id: 'coast-look-edge', pseudoElement: '::after'});
    return true;
  }

  function revealLook(figure, direction, wiping = false) {
    if (!fx.enabled()) return;
    const full = fx.full();
    if (!wiping) fx.play(figure.querySelector('img'), [
      full ? {opacity: .55, translate: direction * 26 + 'px 8px', scale: '1.045'} : {opacity: .7},
      {opacity: 1, translate: 'none', scale: 'none'}
    ], {id: 'coast-look-slide', duration: full ? 440 : 220});
    fx.play(figure.querySelector('figcaption'), [
      {opacity: .58, translate: full ? '0 7px' : 'none'},
      {opacity: 1, translate: 'none'}
    ], {id: 'coast-look-title', duration: 310, delay: 55, fill: 'backwards'});
  }

  // Read only the current character's visible collection. A pinned still and
  // a separate cursor let the user compare any two looks without touching 3D.
  function openLooks(collection, opener) {
    const cards = [...collection.querySelectorAll('.ah-card')];
    const source = opener.closest('.ah-card');
    const id = source.dataset.mdid;
    const index = cards.indexOf(source);
    if (index < 0 || document.querySelector('dialog[open]')) return;
    const dialog = document.createElement('dialog');
    dialog.className = 'dialog coast-looks';
    dialog.setAttribute('aria-labelledby', 'coast-looks-title');
    dialog.innerHTML = `
      <div class="coast-looks-body">
        <header>
          <h2 id="coast-looks-title" data-no-i18n><svg class="icon" aria-hidden="true"><use href="#i-hanger"/></svg>After Hours</h2>
          <span class="coast-looks-who" data-no-i18n></span>
          <button type="button" class="btn small quiet" autofocus>Close</button>
        </header>
        <div class="coast-looks-stage"></div>
        <div class="coast-looks-tools">
          <span class="vh" role="status" data-no-i18n></span>
          <button type="button" class="btn small" aria-label="Previous"><svg class="icon icon--flip" aria-hidden="true"><use href="#i-arrow-right"/></svg></button>
          <button type="button" class="btn small coast-compare" aria-pressed="false">
            <svg class="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true"><rect x="2" y="4" width="8" height="16" rx="2"/><rect x="14" y="4" width="8" height="16" rx="2"/></svg>
            <span>Compare looks</span>
          </button>
          <button type="button" class="btn small" aria-label="Next"><svg class="icon icon--flip" aria-hidden="true"><use href="#i-arrow-right"/></svg></button>
        </div>
      </div>`;
    dialog.querySelector('.coast-looks-who').textContent = main.querySelector('.wd3-who-card.is-on .wd-who-nm')?.textContent || '';
    const stage = dialog.querySelector('.coast-looks-stage');
    const [close, prev, compare, next] = dialog.querySelectorAll('button');
    const names = cards.map(card => card.querySelector('h5').textContent);
    const status = dialog.querySelector('[role=status]');
    let comparing = false;
    const panes = [0, 1].map(side => {
      const figure = document.createElement('figure');
      figure.innerHTML = `
        <button type="button" class="coast-look-art">
          <img alt="" draggable="false">
          <span data-coast-zoom class="coast-look-index"><bdi dir="ltr"></bdi></span>
          <svg class="icon" aria-hidden="true" data-coast-zoom><use href="#i-plus"/><use href="#i-minus"/></svg>
        </button>
        <figcaption><span></span>
          <label><b data-no-i18n></b><svg class="icon" aria-hidden="true"><use href="#i-chevron-down"/></svg><select></select></label>
          <p dir="auto"></p>
        </figcaption>`;
      stage.append(figure);
      figure.hidden = side === 1;
      const select = figure.querySelector('select');
      select.setAttribute('aria-label', tr('Look') + ' ' + (side + 1));
      names.forEach((name, i) => select.add(new Option(name, i)));
      select.addEventListener('change', () => show(side, select.selectedIndex));
      const load = fx.lens(figure.querySelector('button'), step => move(step * rtl(), side));
      return {figure, select, load, position: -1};
    });

    function show(side, position, step = 0) {
      const {figure, select, load, position: before} = panes[side];
      const card = cards[position];
      const direction = (step || Math.sign(position - before)) * rtl();
      const wiping = dialog.open && changeLook(figure.querySelector('button'), before < 0 ? 0 : direction);
      panes[side].position = position;
      select.selectedIndex = position;
      load(card.querySelector('.ah-art img'));
      figure.querySelector('bdi').textContent = card.querySelector('.ah-number').textContent + ' / ' + cards.length;
      figure.querySelector('figcaption span').textContent = card.querySelector('.ah-theme').textContent;
      figure.querySelector('b').textContent = names[position];
      figure.querySelector('p').textContent = card.querySelector('.ah-card-body > p').textContent;
      for (const [i, pane] of panes.entries()) {
        for (const option of pane.select.options) option.disabled = comparing && option.index === panes[1 - i].position;
      }
      status.textContent = comparing ? panes.map(pane => names[pane.position]).join(' · ') : names[position];
      if (dialog.open && position !== before) revealLook(figure, direction, wiping);
    }

    function move(step, side = comparing ? 1 : 0) {
      if (cards.length <= (comparing ? 2 : 1)) return;
      const advance = i => (i + step + cards.length) % cards.length;
      let i = advance(panes[side].position);
      if (comparing && i === panes[1 - side].position) i = advance(i);
      show(side, i, step);
    }
    prev.disabled = next.disabled = compare.disabled = cards.length < 2;
    prev.addEventListener('click', () => move(-1));
    next.addEventListener('click', () => move(1));
    compare.addEventListener('click', () => {
      const pinned = panes[0].figure.querySelector('button');
      pinned.querySelector('.coast-last-look')?.remove();
      comparing = !comparing;
      compare.setAttribute('aria-pressed', String(comparing));
      panes[1].figure.hidden = !comparing;
      prev.disabled = next.disabled = comparing && cards.length === 2;
      if (comparing) {
        panes[1].position = -1;
        show(1, (panes[0].position + 1) % cards.length, 1);
      } else show(0, panes[0].position);
      // Move only the still. Both panes, captions and lens controls stay live.
      if (fx.full() && !pinned.matches('.is-zoomed')) fx.play(pinned.querySelector('img'), [
        {translate: (comparing ? 9 : -18) * rtl() + '%'}, {translate: 'none'}
      ], {id: 'coast-look-slide', duration: 425});
    });
    dialog.addEventListener('keydown', e => {
      if (e.defaultPrevented || e.target.matches('select') || e.altKey || e.ctrlKey || e.metaKey || e.shiftKey) return;
      if (e.key !== 'ArrowRight' && e.key !== 'ArrowLeft') return;
      e.preventDefault();
      move((e.key === 'ArrowRight' ? 1 : -1) * rtl());
    });
    close.addEventListener('click', () => dialog.close());
    dialog.addEventListener('click', e => { if (e.target === dialog) dialog.close(); });
    dialog.addEventListener('close', () => {
      dialog.remove();
      const back = opener.isConnected ? opener : main.querySelector(`.ah-card[data-mdid="${CSS.escape(id)}"] .coast-inspect`);
      if (document.activeElement === document.body) back?.focus({preventScroll: true});
    });
    show(0, index);
    document.body.append(dialog);
    dialog.showModal();
    revealLook(panes[0].figure, 0);
  }

  // Renders caused by a poll, typing or viewer updates never start motion.
  function mark(element, delay = 0) {
    if (!element || !fx.enabled()) return;
    fx.play(element, [
      {opacity: .55, scale: fx.full() ? '.78' : '1'},
      ...(fx.full() ? [{opacity: 1, scale: '1.08', offset: .65}] : []),
      {opacity: 1, scale: '1'}
    ], {id: 'coast-wear', duration: 295, delay, fill: 'backwards'});
  }
  fx.after('.wd3-who-card, .w3e-whob, .ns-who-card', button => {
    if (!fx.enabled() || button.matches('[aria-pressed=true]')) return;
    const {who, act} = button.dataset;
    return () => {
      const current = main.querySelector(`[data-act="${act}"][data-who="${CSS.escape(who)}"][aria-pressed=true]`);
      if (!current) return;
      const photo = current.querySelector('.wd-who-bg');
      if (photo && fx.full()) fx.play(photo, [
        {opacity: .5, scale: '1.14', translate: 16 * rtl() + 'px'},
        {scale: '1', translate: 'none'}
      ], {id: 'coast-portrait', duration: 570});
      if (fx.full()) fx.play(current, [
        {opacity: 0, translate: -90 * rtl() + '%'},
        {opacity: .85, offset: .38},
        {opacity: 0, translate: 90 * rtl() + '%'}
      ], {id: 'coast-portrait-light', pseudoElement: '::before', duration: 550, easing: 'cubic-bezier(.33,0,.18,1)'});
      mark(current.querySelector('.wd-who-av, .ns-who-av, img:not(.wd-who-bg)'));
      mark(current.querySelector('.wd3-who-on, .ns-who-on, .w3e-whob > .icon'), 95);
    };
  });
  const clothes = '#wd-items :is(.gg3-pic, .wd-item > .pic)';
  const outfits = '#wd-stage :is(.ah-art img, .of-card-media, .of-srow-main, .of-sgroup-name, .of-slot-held)';
  const filters = {
    'wd-cat': ['cat', clothes],
    'wd-view': ['value', clothes],
    'wd-ofview': ['v', outfits],
    'wd-offilter': ['filter', outfits],
    'w3e-cat': ['k', '#wd-stage .w3e-tile .w3e-tpic'],
    'ns-f': ['f', '.ns-pick .ns-card .pa-av']
  };
  fx.after(Object.keys(filters).map(act => `[data-act="${act}"]`).join(','), button => {
    if (!fx.enabled() || button.matches('[aria-pressed=true]')) return;
    const {act} = button.dataset;
    const [field, items] = filters[act];
    const selected = `[data-act="${act}"][data-${field}="${CSS.escape(button.dataset[field])}"][aria-pressed=true]`;
    return () => {
      if (!fx.enabled() || !main.querySelector(selected)) return;
      const full = fx.full();
      const targets = [...main.querySelectorAll(items)].slice(0, full ? 8 : 3);
      targets.forEach((el, i) => fx.play(el, [
        {opacity: .48, translate: full ? 7 * rtl() + 'px 12px' : 'none', scale: full ? '.965' : 'none'},
        {translate: 'none', scale: 'none'}
      ], {id: 'coast-rack', duration: full ? 390 : 245, delay: i * 28, fill: 'backwards'}));
    };
  });
  // Compare the actual catalogue before and after the click. A bulk pick only
  // marks rows that changed, with a bounded stagger for the first screen.
  fx.after('.ah-collection :is([data-act=of-mdtoggle], [data-act=of-mdselectall], [data-act=of-mdclear])', button => {
    if (!fx.enabled()) return;
    const collection = button.closest('.ah-collection');
    const picked = new Set([...collection.querySelectorAll('.is-selected')].map(el => el.dataset.mdid));
    const who = button.dataset.who;
    return () => {
      if (!fx.enabled() || !main.querySelector(`.wd3-who-card.is-on[data-who="${CSS.escape(who)}"]`)) return;
      let delay = 0;
      for (const card of main.querySelectorAll('.ah-card:not(.is-added)')) {
        const on = card.classList.contains('is-selected');
        if (on === picked.has(card.dataset.mdid)) continue;
        mark(card.querySelector('.ah-number'), delay);
        if (fx.full()) fx.play(card.querySelector('.ah-card-actions'), [
          {scale: '0 1'}, {scale: '1 1'}
        ], {id: 'coast-outfit-line', pseudoElement: '::before', duration: 360, delay,
          direction: on ? 'normal' : 'reverse', fill: 'backwards'});
        delay += 34;
        if (delay >= 204) break;
      }
    };
  });
  fx.after('.ns-card [data-act=ns-use], .w3e-slot', button => {
    if (!fx.enabled() || button.matches('[aria-pressed=true]')) return;
    const {act, id, slot} = button.dataset;
    return () => {
      if (act === 'ns-use') mark(main.querySelector(`.ns-card.is-picked[data-nsid="${CSS.escape(id)}"] .pa-av`));
      if (act === 'oe-pick') mark(main.querySelector(`.w3e-slot.is-on[data-slot="${CSS.escape(slot)}"] .w3e-mos`));
    };
  });
  fx.after('#wd-stage .gg3-wtile input[data-wd-item], #wd-stage .of-card input[data-of]', input => {
    if (!fx.enabled() || !input.checked) return;
    const item = input.dataset.wdItem;
    return () => {
      if (item) mark(main.querySelector(`.gg3-wtile input[data-wd-item="${CSS.escape(item)}"]:checked + .gg3-chip`));
      else mark(document.getElementById(input.id)?.closest('.of-card')?.querySelector('.of-card-media'));
    };
  });
})();
