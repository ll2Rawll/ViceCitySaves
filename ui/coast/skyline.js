/* The panorama is still artwork. A matching viewBox places reflections on the
   water, the taillights and the skyline in all three illustrations. */
(() => {
  'use strict';
  const fx = window.CoastFX;
  const main = document.getElementById('main');
  if (!main || !fx) return;
  const root = document.documentElement;
  const key = 'vicecitysaves:waterfront';
  const paths = {daybreak:'coast/daybreak.webp', sunset:'coast/bay.webp', midnight:'coast/midnight.webp'};
  const scenes = Object.keys(paths);
  const names = {
    en:['Waterfront lighting','Daybreak','Sunset','Midnight'],
    ar:['إضاءة الواجهة البحرية','الفجر','الغروب','منتصف الليل'],
    de:['Licht am Ufer','Morgen','Abend','Nacht'],
    es:['Luz de la bahía','Amanecer','Ocaso','Medianoche'],
    fr:['Lumière de la baie','Aube','Couchant','Minuit'],
    it:['Luce sulla baia','Alba','Tramonto','Mezzanotte'],
    ja:['湾の風景','夜明け','夕暮れ','真夜中'],
    ko:['해안 조명','새벽','일몰','한밤중'],
    nl:['Licht aan de baai','Dageraad','Avond','Middernacht'],
    pl:['Światło nad zatoką','Świt','Zmierzch','Północ'],
    pt:['Luz da baía','Amanhecer','Pôr do sol','Meia-noite'],
    ru:['Освещение залива','Рассвет','Закат','Полночь'],
    tr:['Kıyı ışığı','Şafak','Gün batımı','Gece yarısı'],
    'zh-CN':['滨海灯光','黎明','日落','午夜'],
    'zh-TW':['海灣燈光','黎明','日落','午夜']
  };
  const icons = [
    'M7 17a5 5 0 0 1 10 0M2 17h20M6 21h12M3 8l2 2M21 8l-2 2M12 8V2m-3 3 3-3 3 3',
    'M7 16a5 5 0 0 1 10 0M2 16h20M5 20h14M3 7l2 2M21 7l-2 2M12 7V3',
    'M20.7 14A9 9 0 0 1 10 3.3 9 9 0 1 0 20.7 14ZM18 2v6M15 5h6'
  ];
  let selected = 'sunset', panel, pic, group, light, hold, version = 0, last = -Infinity;
  try { const stored = localStorage.getItem(key); if (scenes.includes(stored)) selected = stored; } catch {}
  root.dataset.scene = selected;
  const localize = () => {
    if (!group) return;
    const dict = names[root.lang] || names[root.lang.split('-')[0]] || names.en;
    group.setAttribute('aria-label', dict[0]);
    for (const [i, button] of Array.from(group.querySelectorAll('button')).entries()) {
      button.title = dict[i+1];
      button.setAttribute('aria-label', dict[i+1]);
      button.setAttribute('aria-pressed', String(button.dataset.coastScene === selected));
    }
    group.querySelector('span').textContent = dict[1 + scenes.indexOf(selected)];
  };
  // object-fit: cover is anchored at 88% 63%. Mirror the light layer with the picture.
  function align() {
    if (!light?.isConnected) return;
    const w = pic.clientWidth, h = pic.clientHeight;
    const width = Math.max(w, 3*h), height = width/3;
    light.style.width = width + 'px';
    light.style.height = height + 'px';
    light.style.left = pic.offsetLeft + (w-width)*(root.dir === 'rtl' ? .12 : .88) + 'px';
    light.style.top = pic.offsetTop + (h-height)*.63 + 'px';
  }
  const resize = new ResizeObserver(align);
  function illuminate(force) {
    if (!fx.full() || !light?.isConnected || document.hidden || (!force && performance.now() - last < 2100)) return;
    last = performance.now();
    const pulse = (node, peak, duration, delay) => fx.play(node, [
      {opacity:0}, {opacity:peak,offset:.36}, {opacity:0}
    ], {duration, delay, id:'coast-light', easing:'ease-in-out'});
    pulse(light.querySelector('.shore-brake'), .88, 1000, 50);
    pulse(light.querySelector('.shore-wash'), .75, 1240, 130);
    // The first reveal and lighting changes get a moving reflection. On
    // pointer entry keep just the small glints, with the artwork stationary.
    if (force) {
      fx.play(light.querySelector('.shore-reflection'), [
        {transform:'translateX(0)', opacity:0},
        {opacity:.84, offset:.32},
        {opacity:.62, offset:.73},
        {transform:'translateX(675px)', opacity:0}
      ], {id:'coast-reflection', duration:1100, delay:240, easing:'cubic-bezier(.3,.05,.22,1)'});
    }
    for (const [i, glint] of light.querySelectorAll('.shore-glint').entries()) {
      pulse(glint, .94, 560 + (i%3)*150, 110 + (i*89)%710);
    }
    if (selected === 'midnight') {
      fx.play(light.querySelector('.shore-star'),[
        {opacity:0,transform:'translate(0,0)'}, {opacity:.98,offset:.2},
        {opacity:0, transform:'translate(-220px,70px)'}
      ], {duration:860, delay:150, easing:'ease-out', id:'coast-star'});
    } else {
      fx.play(light.querySelector('.shore-ray'), [
        {opacity:0,transform:'translateX(-24px)'}, {opacity:.78,offset:.4},
        {opacity:0,transform:'translateX(70px)'}
      ], {duration:1240, id:'coast-ray'});
    }
  }
  function lighting() {
    const ripples = [[462,194],[414,210],[495,201],[487,216],[541,190],[446,200],[507,196],[533,211],[1014,192],[1030,199]];
    const stars = [[660,89],[820,89],[554,131],[628,117],[772,113],[707,110],[720,166],[855,219],[955,215]];
    return `<svg class="coast-lights" aria-hidden="true" viewBox="0 0 1086 362" preserveAspectRatio="none">
      <defs>
        <radialGradient id="coast-tail"><stop stop-color="#ffc2a6"/><stop offset=".23" stop-color="#ff4333"/><stop offset="1" stop-color="#ff071f" stop-opacity="0"/></radialGradient>
        <radialGradient id="coast-sun"><stop stop-color="#fffcce"/><stop offset="1" stop-color="#ffac62" stop-opacity="0"/></radialGradient>
        <linearGradient id="coast-streak" y1="1" y2="0" x2="1"><stop stop-color="#fff"/><stop offset="1" stop-color="#90d3ff" stop-opacity="0"/></linearGradient>
        <!-- The same body panels, glass and wheel wells line up in each painting. -->
        <clipPath id="coast-coachwork">
          <path d="M548 238 552 212 Q553 209 557 208 L681 171 Q699 164 752 164 Q837 159 888 177 L935 198 956 205 Q971 208 982 220 L997 234 999 261 986 266 Q989 219 972 219 Q962 218 956 245 L949 271 880 285 Q876 216 854 218 Q836 218 830 250 L814 279 771 279 752 256 574 256 590 274 568 273 548 253 546 240Z"/>
        </clipPath>
        <linearGradient id="coast-pearl">
          <stop stop-color="#ffc29a" stop-opacity="0"/>
          <stop offset=".5" stop-color="#fff1d5" stop-opacity=".26"/>
          <stop offset=".55" stop-color="#fff" stop-opacity=".6"/>
          <stop offset=".57" stop-color="#fff" stop-opacity=".08"/>
          <stop offset=".68" stop-color="#b4fdff" stop-opacity=".25"/>
          <stop offset="1" stop-color="#8eefff" stop-opacity="0"/>
        </linearGradient>
      </defs>
      <g clip-path="url(#coast-coachwork)" style="opacity:1">
        <g class="shore-reflection" opacity="0">
          <path fill="url(#coast-pearl)" transform="skewX(-24)" d="M450 150h150v145H450Z"/>
        </g>
      </g>
      <g fill="url(#coast-tail)" class="shore-brake"><ellipse cx="590" cy="226" rx="68" ry="19"/><ellipse cx="732" cy="226" rx="68" ry="19"/></g>
      <g fill="url(#coast-tail)" class="shore-wash"><ellipse cx="569" cy="338" rx="64" ry="21"/><ellipse cx="718" cy="338" rx="65" ry="22"/></g>
      <g class="shore-ray" fill="url(#coast-sun)"><ellipse cx="780" cy="168" rx="140" ry="3"/><ellipse cx="780" cy="168" rx="24" ry="19"/></g>
      <path class="shore-star" d="M685 26 787 -7 688 28z" fill="url(#coast-streak)"/>
      ${ripples.map(([x,y],i) => `<ellipse class="shore-glint" cx="${x}" cy="${y}" rx="${3 + i%6}" ry=".8" fill="url(#coast-sun)"/>`).join('')}
      ${stars.map(([x,y]) => `<g class="shore-glint" transform="translate(${x} ${y})"><path d="M-6 0-1-.6 0-5 1-.6 6 0 1 .6 0 5-1 .6Z" fill="#fff7ce"/><circle r="7" fill="url(#coast-sun)"/></g>`).join('')}
    </svg>`;
  }
  async function change(scene, remember, transition) {
    if (!panel || !scenes.includes(scene)) return;
    const request = ++version;
    const target = paths[scene];
    if (pic.getAttribute('src') !== target) {
      // Start the wipe only after the new image is ready. Multiple fast
      // selections cannot let an older decode replace the most recent choice.
      const next = new Image();
      next.src = target;
      try { await next.decode(); } catch {
        if (request === version) { selected = scenes.find(s => paths[s] === pic.getAttribute('src')) || 'sunset'; root.dataset.scene = selected; localize(); }
        return;
      }
      if (request !== version || !panel?.isConnected) return;
      hold?.remove();
      if (transition && fx.enabled()) {
        hold = pic.cloneNode(false);
        hold.className = 'coast-previous';
        hold.setAttribute('aria-hidden','true');
        pic.after(hold);
        const old = hold;
        const animation = fx.play(old,fx.full() ? [
          {clipPath:'polygon(-20% 0,120% 0,100% 100%,-40% 100%)',opacity:1},
          {clipPath:'polygon(120% 0,120% 0,100% 100%,100% 100%)',opacity:.48}
        ] : [{opacity:1},{opacity:0}],{duration:fx.full()?690:310, easing:'cubic-bezier(.45,.05,.16,1)',id:'coast-scene'});
        const clear = () => { old.remove(); if (hold === old) hold = null; };
        if (animation) animation.finished.then(clear, clear);
        else clear();
      }
      pic.src = target;
    }
    const was = selected;
    selected = scene;
    root.dataset.scene = scene;
    localize();
    if (remember) try { localStorage.setItem(key, selected); } catch {}
    if (transition && was !== scene) {
      fx.play(group.querySelector('[aria-pressed=true] svg'), fx.full() ? [
        {opacity:.55,transform:'translateY(6px) rotate(-16deg) scale(.8)'},
        {opacity:1,transform:'translateY(-1px) rotate(4deg)',offset:.63},
        {transform:'none'}
      ] : [{opacity:.55},{opacity:1}], {duration:360, id:'coast-scene-icon'});
      fx.play(group.querySelector('span'), [{opacity:.2},{opacity:1}], {duration:280});
      illuminate(true);
    } else if (!transition && panel.classList.contains('coast-intro') && fx.full()) {
      // Don't paint the highlights over an empty panel on a cold launch.
      try { await pic.decode(); } catch { return; }
      if (request === version && panel?.isConnected) illuminate(true);
    }
  }
  function mount() {
    const next = main.querySelector('.coast-hero');
    if (next === panel) return;
    version++;
    resize.disconnect();
    panel = next;
    group = light = pic = hold = null;
    if (!panel) return;
    pic = panel.querySelector('.coast-bay');
    if (!pic) return;
    panel.insertAdjacentHTML('beforeend', lighting() +
      `<div class="coast-scenes" role="group" data-no-i18n><span aria-hidden="true"></span>${scenes.map((name,i) =>
        `<button type="button" data-coast-scene="${name}"><svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="${icons[i]}"/></svg></button>`).join('')}</div>`);
    light = panel.querySelector('.coast-lights');
    group = panel.querySelector('.coast-scenes');
    localize();
    group.addEventListener('click', e => {
      const button = e.target.closest('[data-coast-scene]');
      if (button) change(button.dataset.coastScene, true, true);
    });
    panel.addEventListener('pointerenter', e => { if (e.pointerType === 'mouse') illuminate(false); });
    resize.observe(pic);
    change(selected, false, false);
  }
  new MutationObserver(mount).observe(main,{childList:true});
  new MutationObserver(() => { localize(); align(); }).observe(root,{attributes:true,attributeFilter:['lang','dir']});
  addEventListener('storage', event => {
    if (event.key !== key && event.key !== null) return;
    const next = scenes.includes(event.newValue) ? event.newValue : 'sunset';
    if (panel) change(next, false, false);
    else root.dataset.scene = selected = next;
  });
  mount();
})();
