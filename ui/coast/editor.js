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
  const appear = [{opacity:.52, transform:'translateY(-5px)'}, {opacity:1, transform:'none'}];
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
      if (open || links.childElementCount) fx.play(open ? picker : links, appear, {id:'coast-fav-show', duration:210});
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

  // The overview may be replaced once as the character data arrives.
  // Reveal the actual level arcs, never the temporary empty dials.
  const levels = new MutationObserver(([record]) => revealLevels(record.target));
  function revealLevels(panel) {
    const arcs = panel.querySelectorAll('.ring:not(.is-pending) .ring-dial svg');
    if (!arcs.length) return;
    levels.disconnect();
    if (!fx.full()) return;
    arcs.forEach((arc, i) => fx.play(arc, [
      {opacity:.2, transform:'rotate(-32deg) scale(.86)'},
      {opacity:1, transform:'none'}
    ], {id:'coast-edit-level', duration:400, delay:i * 32, fill:'backwards'}));
  }

  let refreshNames, onBoard = false;
  function mount() {
    levels.disconnect();
    const hub = main.querySelector('.coast-directory .hub');
    if (hub && !hub.querySelector('.coast-hub-controls')) {
      refreshNames = addFavorites(hub);
      if (!onBoard && fx.full()) {
        hub.querySelectorAll('.task-ic').forEach((icon, i) => fx.play(icon, [
          {opacity:.32, transform:'translateY(5px) scale(.86)'}, {opacity:1, transform:'none'}
        ], {id:'coast-task-icon', duration:320, delay:i * 24, fill:'backwards'}));
        const panel = document.getElementById('panel');
        levels.observe(panel, {childList:true});
        revealLevels(panel);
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
      if (!review) fx.play(current.querySelector('.icon'), [
        {transform:opening ? 'none' : 'rotate(180deg)'}, {transform:opening ? 'rotate(180deg)' : 'none'}
      ], {id:'coast-more-chevron', duration:240});
      if (opening) fx.play(tray.querySelector(review ? '.review' : '#pending-tools'), appear,
        {id:'coast-edit-details', duration:220});
    };
  });

  // Observe only direct replacements, never fields, warnings or live logs.
  // The app animates first arrival and dismissal. Subsequent count or state
  // changes cue the title, leaving the save controls completely still.
  let previous;
  new MutationObserver(() => {
    if (tray.hidden) { previous = undefined; return; }
    const title = tray.querySelector('#pending-title');
    if (!title) return;
    const count = tray.querySelector('[data-act=save]') ? title.textContent.match(/\d[\d,]*/)?.[0] || 'dirty' : 'saved';
    const changed = previous !== undefined && previous !== count;
    previous = count;
    if (!changed || !fx.enabled()) return;
    fx.play(title, [{opacity:.6, transform:'translateY(3px)'}, {opacity:1, transform:'none'}],
      {id:'coast-edit-count', duration:245});
    const tag = main.querySelector('[data-edit-nav] .round[aria-selected=true] .tag:not(:empty)');
    if (tag && fx.full()) pop(tag);
  }).observe(tray, {childList:true, attributes:true, attributeFilter:['hidden']});
})();
