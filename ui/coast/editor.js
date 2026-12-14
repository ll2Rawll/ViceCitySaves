// ViceCitySaves • Editor shortcuts and feedback. GPL-3.0 + NOTICE.
(() => {
  'use strict';
  const main = document.getElementById('main'), tray = document.getElementById('pending');
  const fx = window.CoastFX;
  if (!main || !tray || !fx) return;

  // Only local tool ids, in the order chosen. Never store a file or a label.
  const key = 'vicecitysaves:favorite-tools';
  let favorites = new Set();
  try {
    const ids = JSON.parse(localStorage.getItem(key));
    if (Array.isArray(ids)) favorites = new Set(ids.filter(id => typeof id === 'string'));
  } catch { /* Session only when storage is unavailable. */ }

  const star = '<svg class="icon" aria-hidden="true"><use href="#i-wanted"/></svg>';
  const fade = [{opacity:.55}, {opacity:1}];
  const rise = [{opacity:.4, transform:'translateY(9px)'}, {opacity:1, transform:'none'}];
  const glide = 'cubic-bezier(.22,.72,.16,1)';
  function reveal(el, id, delay = 0) {
    fx.play(el, fx.full() ? rise : fade, {id, duration:320, delay, fill:'backwards'});
  }
  function pop(el) {
    fx.play(el, fx.full()
      ? [{transform:'scale(.76)'}, {transform:'scale(1.14)', offset:.52}, {transform:'scale(1)'}]
      : [{opacity:.54}, {opacity:1}], {id:'coast-edit-pick', duration:270});
  }

  // Use only the ordinary task and tool buttons. The separate experimental
  // character choice stays with its warning. Every shortcut goes through
  // the same tab handler as its source, including the Wardrobe subtab.
  function addFavorites(hub) {
    const heading = hub.querySelector('.hub-h');
    const sources = hub.querySelectorAll('.task[data-act=tab],.tool-row .chip-btn[data-act=tab]');
    const tools = new Map([...sources].map(source => [source.dataset.tab, source]));
    const controls = document.createElement('div');
    controls.className = 'coast-hub-controls';
    controls.innerHTML = `
      <button class="coast-fav-toggle" type="button" id="coast-fav-toggle"
              aria-expanded="false" aria-controls="coast-fav-picker">
        ${star}<span>Favourites</span><svg class="icon" aria-hidden="true"><use href="#i-chevron-down"/></svg>
      </button>
      <div id="coast-fav-picker" role="group" aria-labelledby="coast-fav-label" hidden>
        <p id="coast-fav-label">Add to or remove from favourites</p>
        <div class="coast-fav-options"></div>
        <button type="button" class="btn small"><svg class="icon" aria-hidden="true"><use href="#i-check"/></svg>Done</button>
      </div>
      <div class="coast-shortcuts" role="group" aria-labelledby="coast-fav-toggle"></div>`;
    heading.before(controls);
    controls.prepend(heading);
    const toggle = controls.querySelector('.coast-fav-toggle');
    const picker = controls.querySelector('#coast-fav-picker');
    const options = controls.querySelector('.coast-fav-options');
    const links = controls.querySelector('.coast-shortcuts');

    function toolButton(source) {
      const button = document.createElement('button');
      button.type = 'button';
      const label = document.createElement('span');
      label.dataset.noI18n = '';
      button.append(source.querySelector('.icon').cloneNode(true), label);
      return button;
    }
    // Labels are already translated by the page. Skip the changing count tags.
    function refreshNames() {
      for (const button of controls.querySelectorAll('[data-favorite],[data-tab]')) {
        const source = tools.get(button.dataset.favorite || button.dataset.tab);
        const label = source.querySelector('.task-t, .chip-btn > span:not(.tag)');
        button.querySelector('span').textContent = label.firstChild.textContent.trim();
      }
    }
    function refreshLinks() {
      links.replaceChildren();
      for (const id of favorites) {
        const source = tools.get(id);
        if (!source || source.disabled) continue;
        const link = toolButton(source);
        link.id = 'coast-open-' + id;
        link.dataset.act = 'tab';
        link.dataset.tab = id;
        if (source.dataset.sub) link.dataset.sub = source.dataset.sub;
        links.append(link);
      }
      refreshNames();
    }
    function expand(open) {
      if (open && !options.childElementCount) {
        for (const [id, source] of tools) {
          if (source.disabled) continue;
          const button = toolButton(source);
          button.dataset.favorite = id;
          button.setAttribute('aria-pressed', String(favorites.has(id)));
          button.insertAdjacentHTML('beforeend', '<svg class="icon" aria-hidden="true"><use href="#i-check"/></svg>');
          options.append(button);
        }
        refreshNames();
      }
      picker.hidden = !open;
      links.hidden = open;
      toggle.setAttribute('aria-expanded', String(open));
      if (!open) {
        refreshLinks();
        toggle.focus();
      }
      if (open || links.childElementCount) {
        fx.play(open ? picker : links, fade, {id:'coast-fav-show', duration:230});
        if (fx.full()) (open ? options : links).querySelectorAll('button:nth-child(-n+8) .icon:first-child')
          .forEach((icon,i) => reveal(icon, 'coast-fav-icon', i * 22));
      }
    }
    toggle.addEventListener('click', () => expand(picker.hidden));
    picker.querySelector('.btn').addEventListener('click', () => expand(false));
    controls.addEventListener('keydown', event => {
      if (event.key !== 'Escape' || picker.hidden) return;
      event.preventDefault();
      event.stopPropagation();
      expand(false);
    });
    options.addEventListener('click', event => {
      const button = event.target.closest('button[data-favorite]');
      if (!button) return;
      const id = button.dataset.favorite;
      if (!favorites.delete(id)) favorites.add(id);
      button.setAttribute('aria-pressed', String(favorites.has(id)));
      try { localStorage.setItem(key, JSON.stringify([...favorites])); } catch { /* Session only. */ }
      pop(button.firstElementChild);
    });
    // Let the page translator finish the new source labels in this mutation
    // batch. Populate shortcuts before paint, including on a localized return.
    if (favorites.size) queueMicrotask(refreshLinks);
    return refreshNames;
  }

  // The directory stays clickable throughout. Cascade from the task the user
  // just returned to, or in reading order on first entry.
  function directory(hub) {
    if (!fx.full()) return fx.play(hub, fade, {id:'coast-edit-home'});
    const tasks = [...hub.querySelectorAll('.task')];
    const start = Math.max(0, tasks.indexOf(document.activeElement));
    hub.querySelectorAll('.pa-av').forEach((face,i) => reveal(face, 'coast-edit-face', i * 38));
    tasks.forEach((task,i) => {
      const delay = 35 * Math.abs(i - start);
      if (!task.matches(':focus')) fx.play(task, [{opacity:.22}, {opacity:1}],
        {id:'coast-task', duration:380, delay, fill:'backwards'});
      fx.play(task.querySelector('.task-ic'), [
        {translate:'0 12px', rotate:'-14deg', scale:'.64'},
        {translate:'0 -2px', rotate:'3deg', scale:'1.08', offset:.61},
        {translate:'none', rotate:'none', scale:'1'}
      ], {id:'coast-task-icon', duration:460, easing:glide, delay, fill:'backwards'});
    });
  }

  // A background read replaces the portraits once. Continue the camera move
  // on their replacements at the same time instead of restarting it.
  let started;
  const levels = new MutationObserver(([record]) => portraits(record.target));
  function portraits(panel) {
    const elapsed = performance.now() - started;
    if (!panel.querySelector('.overview + [role=status]')) levels.disconnect();
    if (!fx.full() || document.hidden) return;
    if (elapsed < 900) {
      panel.querySelectorAll('.char-art').forEach((art,i) => {
        const delay = i * 85 - elapsed;
        fx.play(art.querySelector('img'), [{opacity:.55, scale:'1.23'}, {opacity:1, scale:'1'}],
          {id:'coast-edit-portrait', duration:800, easing:glide, delay, fill:'backwards'});
        reveal(art.querySelector('.char-name'), 'coast-edit-name', delay + 120);
      });
      reveal(panel.querySelector('.bank-face'), 'coast-edit-bank', 185 - elapsed);
    }
    // One inherited dash per dial draws the coloured arcs and their cores in
    // sync. Never light the temporary dials while the levels are unknown.
    panel.querySelectorAll('.ring:not(.is-pending) .ring-dial svg').forEach((arc,i) => fx.play(arc, [
      {opacity:.35, strokeDasharray:'0 60', transform:'rotate(-20deg)'},
      {opacity:1, strokeDasharray:'60 60', transform:'none'}
    ], {id:'coast-edit-level', duration:510, easing:glide, delay:i * 46, fill:'backwards'}));
  }

  let refreshNames, onBoard = false;
  function mount() {
    levels.disconnect();
    const hub = main.querySelector('.coast-directory .hub');
    if (hub && !hub.querySelector('.coast-hub-controls')) {
      refreshNames = addFavorites(hub);
      if (!onBoard && fx.enabled() && !document.hidden) {
        directory(hub);
        const panel = document.getElementById('panel');
        started = performance.now();
        levels.observe(panel, {childList:true});
        portraits(panel);
      }
    } else if (!hub) {
      refreshNames = null;
      for (const tab of main.querySelectorAll('[data-edit-nav] .round')) {
        if (favorites.has(tab.dataset.tab) && !tab.querySelector('.coast-fav-mark')) {
          tab.insertAdjacentHTML('beforeend', star);
          tab.lastElementChild.classList.add('coast-fav-mark');
        }
      }
    }
    onBoard = !!hub;
  }
  new MutationObserver(mount).observe(main, {childList:true});
  new MutationObserver(() => refreshNames?.()).observe(document.documentElement, {attributes:true, attributeFilter:['lang']});
  mount();

  // Review can replace its own trigger. Restore an existing keyboard position
  // only if the replacement has left focus on the body.
  fx.after('#pending [data-act=review],#pending [data-act=pending-more]', button => {
    const review = button.dataset.act === 'review', focused = document.activeElement === button;
    const opening = button.getAttribute('aria-expanded') === 'false';
    return () => {
      if (tray.hidden) return;
      const current = tray.querySelector(review ? '[data-act=review]' : '[data-act=pending-more]');
      if (!current || current.getAttribute('aria-expanded') !== String(opening)) return;
      if (focused && document.activeElement === document.body) current.focus({preventScroll:true});
      if (!fx.enabled()) return;
      if (!review && fx.full()) fx.play(current.querySelector('.icon'), [
        {transform:opening ? 'none' : 'rotate(180deg)'}, {transform:opening ? 'rotate(180deg)' : 'none'}
      ], {id:'coast-more-chevron', duration:240});
      if (!opening) return;
      const details = tray.querySelector(review ? '.review' : '#pending-tools');
      fx.play(details, fade, {id:'coast-edit-details', duration:220});
      if (!review || !fx.full() || !details) return;
      // Lead with the label and old value, then settle the new value. Never
      // start an animation per item across a potentially huge bulk edit.
      for (let i = 0; i < Math.min(6, details.children.length); i++) {
        const row = details.children[i];
        fx.play(row, [{opacity:.56, translate:'0 -6px'}, {opacity:1, translate:'none'}],
          {id:'coast-edit-row', duration:310, delay:i * 32, fill:'backwards'});
        const value = row.querySelector('strong');
        if (value) fx.play(value, [
          {opacity:.3, translate:document.dir === 'rtl' ? '8px' : '-8px'},
          {opacity:1, translate:'none'}
        ], {id:'coast-edit-value', duration:310, delay:95 + i * 32, fill:'backwards'});
      }
    };
  });

  // Run a single glint along the top edge. Keep it inside the replaced summary
  // so a subsequent edit, discard or error cannot leave a stale cue behind.
  function glint(summary) {
    const edge = document.createElement('span');
    const line = document.createElement('i');
    edge.className = 'coast-edit-glint';
    edge.setAttribute('aria-hidden', 'true');
    edge.append(line);
    summary.append(edge);
    const anim = fx.play(line, [
      {transform:'translateX(-100%)', opacity:0},
      {opacity:1, offset:.23}, {opacity:.92, offset:.7},
      {transform:'translateX(220%)', opacity:0}
    ], {id:'coast-edit-glint', duration:640, easing:'cubic-bezier(.32,.06,.26,1)'});
    const clear = () => edge.remove();
    if (anim) anim.finished.then(clear, clear);
    else clear();
  }

  // Only direct tray replacements. The app owns arrival and dismissal. Cue
  // changes in draft size, leaving all inputs and save controls still.
  let previous, asking = false;
  new MutationObserver(() => {
    if (tray.hidden) { previous = undefined; asking = false; return; }
    const title = tray.querySelector('#pending-title');
    if (!title) return;
    const count = tray.querySelector('[data-act=save]') ? title.textContent.match(/\d[\d,]*/)?.[0] || 'dirty' : 'saved';
    const prompt = tray.querySelector('.sv3-ask');
    const before = previous, newPrompt = prompt && !asking;
    previous = count;
    asking = !!prompt;
    if (!fx.enabled() || document.hidden) return;
    if (newPrompt) pop(prompt.querySelector('.risk svg'));
    if (before === count || (before === undefined && count === 'saved')) return;
    if (fx.full()) glint(title.parentElement);
    if (before !== undefined) reveal(title, 'coast-edit-count');
    if (!fx.full() || count === 'saved') return;
    const tag = main.querySelector('[data-edit-nav] .round[aria-selected=true] .tag:not(:empty)');
    if (tag) pop(tag);
    const field = document.activeElement?.closest('.mg3-card,.cell,.pp3-item');
    const check = field?.closest('.mg3-card:has(.cell.changed)')?.querySelector('.mg3-wait .icon');
    if (check) pop(check);
    else if (field?.matches('.changed')) reveal(field.querySelector('.was:not(:empty)'), 'coast-edit-was');
  }).observe(tray, {childList:true, attributes:true, attributeFilter:['hidden']});
})();
