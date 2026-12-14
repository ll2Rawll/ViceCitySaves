/* ViceCitySaves • feedback for deliberate actions. Keep save logic in the editor. */
(() => {
  'use strict';
  const root = document.documentElement;
  const reduced = matchMedia('(prefers-reduced-motion: reduce)');
  const pref = 'vicecitysaves:motion';
  const modes = ['full','subtle','off'];
  const active = new Set(), hooks = [];
  const launcher = document.getElementById('coast-motion');
  const popup = document.getElementById('coast-options');
  const choices = Array.from(popup.querySelectorAll('[data-coast-mode]'));
  const words = {
    en:['Motion','Full','Subtle','Off','Reduced motion is on in your device settings.'],
    de:['Bewegung','Voll','Dezent','Aus','Dein Gerät reduziert Bewegungen.'],
    es:['Animaciones','Todas','Suaves','No','Tu dispositivo tiene activado el movimiento reducido.'],
    fr:['Animations','Toutes','Discrètes','Sans','La réduction des animations est activée sur votre appareil.'],
    it:['Animazioni','Tutte','Ridotte','No','Il dispositivo limita le animazioni.'],
    pt:['Animações','Todas','Suaves','Não','Seu dispositivo está com movimento reduzido.'],
    nl:['Beweging','Volledig','Subtiel','Uit','Je apparaat beperkt beweging.'],
    ar:['الحركة','كاملة','خفيفة','إيقاف','تقليل الحركة مفعّل على جهازك.'],
    ja:['アニメーション','すべて','控えめ','オフ','端末で視差効果が抑えられています。'],
    ko:['동작','전체','은은하게','끄기','기기 설정에서 동작 줄이기가 켜져 있습니다.'],
    pl:['Animacje','Pełne','Subtelne','Wył.','Urządzenie ogranicza ruch.'],
    ru:['Анимация','Полная','Лёгкая','Выкл.','На устройстве включено уменьшение движения.'],
    tr:['Hareket','Tam','Hafif','Kapalı','Cihazda azaltılmış hareket açık.'],
    'zh-CN':['动态效果','完整','轻微','关闭','设备已开启减少动态效果。'],
    'zh-TW':['動態效果','完整','輕微','關閉','裝置已開啟減少動態效果。']
  };
  const locale = () => words[root.lang] || words[root.lang.split('-')[0]] || words.en;
  const enabled = () => root.dataset.motion !== 'off' && !reduced.matches;
  const full = () => root.dataset.motion === 'full' && !reduced.matches;
  let preference = 'full';
  try {
    const old = localStorage.getItem(pref);
    if (modes.includes(old)) preference = old;
  } catch { /* Private session. */ }

  function play(element, frames, options = {}) {
    if (!enabled() || !element?.isConnected || !element.animate || document.hidden) return null;
    const opts = {duration:230, easing:'cubic-bezier(.2,.8,.24,1)', ...options};
    if (!full()) { opts.duration *= .65; opts.delay = 0; }
    if (opts.id) for (const prior of active) {
      if (prior.id === opts.id && prior.effect?.target === element) prior.cancel();
    }
    try {
      const animation = element.animate(frames, opts);
      active.add(animation);
      const release = () => active.delete(animation);
      animation.addEventListener('finish', release, {once:true});
      animation.addEventListener('cancel', release, {once:true});
      return animation;
    } catch { return null; }
  }
  function after(selector, setup) { hooks.push([selector, setup]); }
  // Scope the gestures to one picture. Percentages survive orientation changes.
  // At 2×, moving the picture by up to half its width keeps it inside the lens.
  function lens(button, step) {
    const text = s => window.SGI18N?.tr(s) ?? s;
    const img = button.querySelector('img');
    let zoomed, drag, moved, centerZoom, x, y;
    const limit = n => Math.max(-50, Math.min(50, n));
    function pan(dx, dy) {
      x = limit(dx);
      y = limit(dy);
      img.style.transform = zoomed ? `translate(${x}%, ${y}%) scale(2)` : '';
    }
    function zoom(on, dx = 0, dy = 0) {
      zoomed = on;
      button.setAttribute('aria-label', text(on ? 'Zoom out' : 'Zoom in') + ' · ' + img.alt);
      button.classList.toggle('is-zoomed', on);
      pan(dx, dy);
    }
    button.addEventListener('pointerdown', event => {
      if (!event.isPrimary || event.button !== 0) return;
      moved = false;
      centerZoom = !!event.target.closest?.('[data-coast-zoom]');
      drag = { id:event.pointerId, left:event.clientX, top:event.clientY, x, y,
        width:button.clientWidth, height:button.clientHeight };
      button.setPointerCapture(event.pointerId);
    });
    button.addEventListener('pointermove', event => {
      if (drag?.id !== event.pointerId) return;
      const dx = event.clientX - drag.left, dy = event.clientY - drag.top;
      if (!moved && Math.hypot(dx, dy) < 7) return;
      moved = true;
      if (!zoomed) return;
      button.classList.add('is-dragging');
      pan(drag.x + 100 * dx / drag.width, drag.y + 100 * dy / drag.height);
    });
    button.addEventListener('pointerup', event => {
      if (drag?.id !== event.pointerId) return;
      const dx = event.clientX - drag.left, dy = event.clientY - drag.top;
      if (!zoomed && Math.abs(dx) > Math.max(38, Math.abs(dy) * 1.5)) {
        moved = true;
        step(dx < 0 ? 1 : -1);
      }
    });
    button.addEventListener('lostpointercapture', () => {
      drag = null;
      button.classList.remove('is-dragging');
    });
    button.addEventListener('click', event => {
      if (event.detail && moved) return;
      if (zoomed || !event.detail || centerZoom) return zoom(!zoomed);
      const rect = button.getBoundingClientRect();
      zoom(true, 50 - 100 * (event.clientX - rect.left) / rect.width,
        50 - 100 * (event.clientY - rect.top) / rect.height);
    });
    button.addEventListener('keydown', event => {
      if (!zoomed || event.altKey || event.ctrlKey || event.metaKey) return;
      const delta = {ArrowRight:[-15,0], ArrowLeft:[15,0], ArrowDown:[0,-15], ArrowUp:[0,15]}[event.key];
      if (!delta) return;
      event.preventDefault();
      pan(x + delta[0], y + delta[1]);
    });
    return source => {
      img.alt = source.alt;
      img.src = source.src;
      zoom(false);
    };
  }

  window.CoastFX = Object.freeze({enabled, full, play, after, lens});
  document.addEventListener('click', event => {
    if (!event.isTrusted || event.button !== 0 || !event.target.closest) return;
    const jobs = [];
    for (const [selector, setup] of hooks) {
      const button = event.target.closest(selector);
      if (!button || button.disabled || button.getAttribute('aria-disabled') === 'true') continue;
      const next = setup(button, event);
      if (typeof next === 'function') jobs.push(next);
    }
    if (jobs.length) requestAnimationFrame(() => { for (const run of jobs) run(); });
  }, true);
  function position() {
    if (popup.hidden) return;
    const r = launcher.getBoundingClientRect();
    popup.style.left = Math.max(9, Math.min(innerWidth - popup.offsetWidth - 9, r.left + r.width / 2 - popup.offsetWidth / 2)) + 'px';
    popup.style.top = Math.max(7, Math.min(innerHeight - popup.offsetHeight - 7, r.bottom + 10)) + 'px';
  }
  function reflect() {
    const mode = reduced.matches ? 'off' : preference;
    const labels = locale();
    if (root.dataset.motion !== mode) {
      for (const animation of active) animation.cancel();
      active.clear();
      // Changing preferences must not replay the launch or navigation sequence.
      if (root.dataset.motion) {
        document.querySelector('.coast-hero.coast-intro')?.classList.remove('coast-intro');
        document.getElementById('main')?.classList.remove('is-entering');
      }
      root.dataset.motion = mode;
    }
    launcher.title = labels[0] + ' · ' + labels[modes.indexOf(mode)+1];
    launcher.setAttribute('aria-label', launcher.title);
    popup.querySelector('h2').textContent = labels[0];
    for (const [i, choice] of choices.entries()) {
      choice.setAttribute('aria-pressed', String(preference === choice.dataset.coastMode));
      choice.querySelector('span').textContent = labels[i+1];
    }
    const hint = popup.querySelector('p');
    hint.hidden = !reduced.matches;
    hint.textContent = labels[4];
    position();
  }
  reflect();
  new MutationObserver(reflect).observe(root,{attributes:true,attributeFilter:['lang']});
  reduced.addEventListener('change', reflect);
  addEventListener('storage', e => {
    if (e.key === pref || e.key === null) { preference = modes.includes(e.newValue) ? e.newValue : 'full'; reflect(); }
  });
  let openedAt = 0;
  function dismiss(restore) {
    popup.hidden = true;
    launcher.setAttribute('aria-expanded','false');
    if (restore) launcher.focus({preventScroll:true});
  }
  launcher.addEventListener('click', () => {
    if (!popup.hidden) { dismiss(true); return; }
    openedAt = scrollY;
    popup.hidden = false;
    launcher.setAttribute('aria-expanded','true');
    position();
    choices[modes.indexOf(preference)].focus({preventScroll:true});
    play(popup,[{opacity:.35,transform:'translateY(-6px) scale(.97)'},{opacity:1,transform:'none'}]);
  });
  popup.addEventListener('click', event => {
    const option = event.target.closest('[data-coast-mode]');
    if (!option) return;
    preference = option.dataset.coastMode;
    try { localStorage.setItem(pref, preference); } catch { /* Session only. */ }
    reflect();
    dismiss(true);
    play(launcher.querySelector('.icon'), [{transform:'translateX(-4px)'},{transform:'translateX(2px)'},{transform:'none'}]);
  });
  popup.addEventListener('keydown', e => {
    if (!['ArrowRight','ArrowLeft','Home','End'].includes(e.key)) return;
    e.preventDefault();
    const delta = (e.key === 'ArrowRight') !== (root.dir === 'rtl') ? 1 : -1;
    const next = e.key === 'Home' ? 0 : e.key === 'End' ? 2 : (choices.indexOf(document.activeElement) + delta + 3) % 3;
    choices[next].focus();
  });
  document.addEventListener('keydown', e => {
    if (popup.hidden || e.key !== 'Escape') return;
    e.preventDefault(); e.stopPropagation(); dismiss(true);
  }, true);
  for (const event of ['pointerdown','focusin']) document.addEventListener(event, e => {
    if (!popup.hidden && !popup.contains(e.target) && !launcher.contains(e.target)) dismiss(false);
  }, true);
  addEventListener('resize',position);
  // Focusing a button above the viewport can deliver a queued scroll event
  // after the click. Dismiss only for a change since the menu was opened.
  addEventListener('scroll', () => {
    if (!popup.hidden && scrollY !== openedAt) dismiss(popup.contains(document.activeElement));
  }, {passive:true});

})();

/* ViceCitySaves • local interface feedback. No media downloads or save state. */
(() => {
  'use strict';
  const toggle = document.getElementById('coast-sound');
  if (!toggle) return;
  const key = 'vicecitysaves:interface-sound';
  const Audio = window.AudioContext || window.webkitAudioContext;

  const labels = {
    en: ['Interface sounds','Mute interface sounds','Enable interface sounds'],
    ar: ['أصوات الواجهة','كتم أصوات الواجهة','تشغيل أصوات الواجهة'],
    de: ['Oberflächentöne','Töne ausschalten','Töne einschalten'],
    es: ['Sonidos de la interfaz','Silenciar sonidos','Activar sonidos'],
    fr: ['Sons de l’interface','Couper les sons','Activer les sons'],
    it: ['Suoni dell’interfaccia','Disattiva suoni','Attiva suoni'],
    ja: ['操作音','操作音をオフ','操作音をオン'],
    ko: ['인터페이스 소리','소리 끄기','소리 켜기'],
    nl: ['Interfacegeluiden','Geluiden uitzetten','Geluiden aanzetten'],
    pl: ['Dźwięki interfejsu','Wyłącz dźwięki','Włącz dźwięki'],
    pt: ['Sons da interface','Desativar sons','Ativar sons'],
    ru: ['Звуки интерфейса','Выключить звуки','Включить звуки'],
    tr: ['Arayüz sesleri','Sesleri kapat','Sesleri aç'],
    'zh-CN': ['界面音效','关闭音效','开启音效'],
    'zh-TW': ['介面音效','關閉音效','開啟音效']
  };
  const voices = new Set();
  let audio, output, grain, enabled = true, sequence = 0, next = 0, savedUntil = 0;
  try { enabled = localStorage.getItem(key) !== 'off'; } catch { /* private session */ }
  function silence() {
    ++sequence;
    next = savedUntil = 0;
    if (!output || audio.state === 'closed') return;
    const now = audio.currentTime;
    output.gain.setTargetAtTime(0, now, .002);
    // Stop even the scheduled back half of the save cue. Unmuting must never replay it.
    for (const source of voices) source.stop(now + (audio.state === 'running' ? .012 : 0));
  }
  function reflect() {
    const code = document.documentElement.lang;
    const label = labels[code] || labels[code.split('-')[0]] || labels.en;
    toggle.hidden = !Audio;
    toggle.setAttribute('aria-label', label[0]);
    toggle.setAttribute('aria-pressed', String(enabled));
    toggle.title = label[enabled ? 1 : 2];
    if (!enabled) silence();
  }
  reflect();
  new MutationObserver(reflect).observe(document.documentElement, {attributes:true, attributeFilter:['lang']});
  addEventListener('storage', event => {
    if (event.key === key || event.key === null) { enabled = event.newValue !== 'off'; reflect(); }
  });
  document.addEventListener('visibilitychange', () => { if (document.hidden) silence(); });
  addEventListener('pagehide', silence);

  // A single short stereo texture per device. Roll off the hiss and keep most
  // of the signal in the centre so the brush sounds similar on a mono speaker.
  function texture() {
    const buffer = audio.createBuffer(2, Math.ceil(audio.sampleRate * .55), audio.sampleRate);
    const left = buffer.getChannelData(0), right = buffer.getChannelData(1);
    let mid = 0, side = 0;
    for (let i = 0; i < left.length; i++) {
      mid = .7 * mid + .3 * (2 * Math.random() - 1);
      side = .7 * side + .1 * (2 * Math.random() - 1);
      left[i] = mid + side;
      right[i] = mid - side;
    }
    return buffer;
  }
  function strike(source, start, attack, length, peak, filter) {
    const level = audio.createGain(), end = start + length;
    level.gain.setValueAtTime(0, start);
    level.gain.linearRampToValueAtTime(peak, start + attack);
    level.gain.exponentialRampToValueAtTime(peak * .002, end - .004);
    level.gain.linearRampToValueAtTime(0, end);
    if (filter) source.connect(filter).connect(level);
    else source.connect(level);
    level.connect(output);
    source.onended = () => {
      voices.delete(source);
      source.disconnect();
      filter?.disconnect();
      level.disconnect();
    };
    source.start(start);
    source.stop(end);
    voices.add(source);
  }
  function body(start, hz, peak, length, attack = .003) {
    const source = audio.createOscillator();
    source.frequency.value = hz;
    strike(source, start, attack, length, peak);
  }
  function brush(start, from, to, peak, length, attack = .002) {
    const source = audio.createBufferSource(), filter = audio.createBiquadFilter();
    source.buffer = grain;
    source.playbackRate.value = .94 + Math.random() * .12;
    filter.type = 'bandpass';
    filter.frequency.setValueAtTime(from, start);
    filter.frequency.exponentialRampToValueAtTime(to, start + length * .65);
    strike(source, start, attack, length, peak, filter);
  }
  function play(kind, t) {
    // Two fixed resonances make a felt key press. Only the air moves in pitch.
    if (kind === 'saved') {
      // A low open fifth, then a breath into the check mark at 300 ms.
      body(t, 146.83, .033, .22, .007);
      body(t + .012, 220, .015, .26, .015);
      brush(t, 660, 1680, .019, .48, .265);
      brush(t + .285, 2000, 910, .045, .082);
      body(t + .285, 293.66, .021, .32, .007);
      body(t + .298, 369.99, .010, .28, .013);
      body(t + .314, 554.37, .006, .24, .018);
    } else if (kind === 'scene') {
      body(t, 146.83, .025, .19);
      body(t + .022, 220, .011, .24, .026);
      brush(t, 740, 1850, .027, .35, .053);
    } else if (kind === 'open') {
      body(t, 174, .029, .11);
      body(t + .005, 411, .009, .061);
      brush(t, 1070, 1900, .049, .119, .005);
    } else {
      const closing = kind === 'close';
      body(t, closing ? 156 : 208, .025, .075);
      body(t, closing ? 375 : 523, .008, .036);
      brush(t, closing ? 1040 : 1680, 820, .044, .053);
    }
  }
  async function cue(kind) {
    if (!Audio || !enabled || document.hidden) return;
    const now = performance.now();
    if (kind === 'saved') {
      if (audio?.state !== 'running' || now < savedUntil) return;
      savedUntil = now + 650;
    } else if (kind !== 'unlock' && now < next) return;
    const id = ++sequence;
    try {
      if (!audio || audio.state === 'closed') {
        audio = new Audio({latencyHint:'interactive'});
        output = audio.createGain();
        output.connect(audio.destination);
        grain = texture();
      }
      // A blocked resume can resolve on a much later gesture. Discard that
      // request, but allow for a cold device taking time to open synchronously.
      if (audio.state !== 'running') {
        const requested = performance.now();
        await audio.resume();
        if (id !== sequence || document.hidden || performance.now() - requested > 200) return;
      }
      if (kind === 'unlock') return;
      next = Math.max(savedUntil, performance.now() + 125);
      output.gain.setTargetAtTime(1, audio.currentTime, .002);
      play(kind, audio.currentTime + .004);
    } catch { /* A blocked audio device must never interfere with editing. */ }
  }
  document.addEventListener('vc-save-confirmed', () => cue('saved'));
  toggle.addEventListener('click', event => {
    enabled = !enabled;
    try { localStorage.setItem(key, enabled ? 'on' : 'off'); } catch { /* session only */ }
    reflect();
    if (event.isTrusted && enabled) cue('open');
  });
  // Delegation in capture phase keeps this independent of panel replacement.
  document.addEventListener('click', event => {
    if (!event.isTrusted || event.button !== 0) return;
    const control = event.target.closest?.('button,summary');
    if (!control || control.disabled || control.matches('[aria-disabled=true],[aria-selected=true],[aria-current=step],.current')) return;
    if (control.matches('[data-act=save],[data-act=save-all],[data-act=save-all-but-auto],[data-act=local-return],[data-act=oe-save],[data-act=sv3-ask-yes]')) {
      // Unlock on the gesture, but wait for a confirmed write before sounding.
      cue('unlock');
    } else if (control.matches('[data-coast-scene]')) {
      if (!control.matches('[aria-pressed=true]')) cue('scene');
    } else if (control.matches('[role=tab],[data-act=tab],[data-find-topic]')) {
      cue('tap');
    } else if (control.matches('#coast-motion,.step,[data-act=go],[data-act=open-local-pick],[data-sgpm-choice],[data-vc-connect],[data-act=find-open],[data-vc-feature],[data-vc-capabilities],#ap-pill,#cv-pill')) {
      cue(control.matches('[aria-expanded=true]') ? 'close' : 'open');
    } else if (control.matches('.qa > summary,.caps > summary,.other-save > summary,.vc-connection-sheet > summary')) {
      cue(control.parentElement.open ? 'close' : 'open');
    }
  }, true);
})();

/* Keep the current destination visible while an editor replaces its tab list.
   Only the outline travels. Form fields, previews and the hit target stay put. */
(() => {
  'use strict';
  const fx = window.CoastFX;
  const tabs = '.step,.round[role=tab],.ga-tab[role=tab]';
  const visible = r => r?.width && r.height && r.top >= 0 && r.left >= 0 &&
    r.bottom <= innerHeight && r.right <= innerWidth;
  let moving;
  function follow(from, target) {
    moving?.remove();
    if (!fx.full() || !visible(from)) return;
    const to = target.getBoundingClientRect();
    const dx = from.left - to.left, dy = from.top - to.top;
    if (!visible(to) || Math.hypot(dx,dy) > 490 || Math.min(Math.abs(dx),Math.abs(dy)) > 25) return;
    const line = document.createElement('i');
    line.className = 'coast-tracer';
    // A sliver of reflected light leads the turn, even in a horizontal tab strip.
    line.style.setProperty('--travel-angle', Math.atan2(-dy, -dx) + 'rad');
    line.setAttribute('aria-hidden','true');
    Object.assign(line.style, {width:to.width+'px', height:to.height+'px', left:to.left+'px',
      top:to.top+'px', borderRadius:getComputedStyle(target).borderRadius});
    document.body.append(line);
    moving = line;
    const horizontal = Math.abs(dx) > Math.abs(dy);
    // Keep the leading edge sharp. Stretch only along the axis of travel.
    const stretch = Math.min(Math.hypot(dx,dy) * .12, 24);
    const w = horizontal ? to.width + stretch : to.width;
    const h = horizontal ? to.height : to.height + stretch;
    function at(progress, width, height) {
      const x = dx * (1 - progress) + (from.width - width) / 2 * (1 - progress) + (to.width - width) / 2 * progress;
      const y = dy * (1 - progress) + (from.height - height) / 2 * (1 - progress) + (to.height - height) / 2 * progress;
      return 'translate(' + x + 'px,' + y + 'px) scale(' + width/to.width + ',' + height/to.height + ')';
    }
    const anim = fx.play(line, [
      {transform:at(0,from.width,from.height), opacity:.22},
      {transform:at(.5,w,h), opacity:.86, offset:.43},
      {transform:'none', opacity:.8, offset:.85}, {transform:'none',opacity:0}
    ], {duration:420,id:'coast-travel',easing:'cubic-bezier(.26,.65,.24,1)'});
    const clear = () => { line.remove(); if (moving === line) moving = null; };
    if (anim) anim.finished.then(clear, clear);
    else clear();
  }
  fx.after(tabs, button => {
    if (!fx.enabled()) return;
    const step = button.matches('.step');
    const active = step ? document.querySelector('.step.current')
      : button.closest('[role=tablist]')?.querySelector('[aria-selected=true]');
    if (active === button) return;
    const old = fx.full() && active?.getBoundingClientRect();
    return () => {
      const current = step ? document.querySelector('.step.current') : document.getElementById(button.id);
      if (!current || (step ? current.dataset.view !== button.dataset.view : !current.matches('[aria-selected=true]'))) return;
      follow(old,current);
      if (fx.full()) fx.play(current.querySelector('.icon,.n'), [
        {scale:'.75'}, {scale:'1.12',offset:.52}, {scale:'1'}
      ], {duration:290,id:'coast-select'});
      const pane = document.getElementById(current.getAttribute('aria-controls'));
      if (pane) fx.play(pane, [{opacity:.68},{opacity:1}], {duration:205,id:'coast-panel'});
    };
  });
  const reveal = el => fx.play(el, [{opacity:.5},{opacity:1}], {id:'coast-results',duration:180});
  fx.after('[data-find-topic]', () => () => {
    const list = document.getElementById('find-list');
    if (!fx.full()) return reveal(list);
    list?.querySelectorAll('[role=option]:nth-child(-n+6)').forEach((row, index) => {
      fx.play(row, [{opacity:.45, translate:'0 5px'}, {opacity:1, translate:'none'}],
        {id:'coast-results',duration:230,delay:index*22,fill:'backwards'});
    });
  });
  document.addEventListener('keydown', event => {
    if (!event.isTrusted || event.target.id !== 'find-q' ||
        !['ArrowDown','ArrowUp'].includes(event.key) || !fx.enabled()) return;
    const before = event.target.getAttribute('aria-activedescendant');
    requestAnimationFrame(() => {
      const id = event.target.getAttribute('aria-activedescendant');
      if (!id || id === before) return;
      const option = document.getElementById(id);
      if (!option || !option.closest('dialog[open]')) return;
      if (fx.full()) fx.play(option.querySelector('.icon'), [
        {translate:'0 '+(event.key === 'ArrowDown' ? '-6px' : '6px')}, {translate:'none'}
      ], {duration:200,id:'coast-find-icon'});
      reveal(option);
    });
  }, true);
})();
