/* ViceCitySaves • local interface feedback. No media downloads or save state. */
(() => {
  'use strict';
  const toggle = document.getElementById('coast-sound');
  if (!toggle) return;
  const key = 'vicecitysaves:interface-sound';
  const Audio = window.AudioContext || window.webkitAudioContext;
  const reduced = matchMedia('(prefers-reduced-motion: reduce)');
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
  let audio, output, enabled = true, last = -Infinity;
  try { enabled = localStorage.getItem(key) !== 'off'; } catch { /* private session */ }
  function reflect() {
    const code = document.documentElement.lang;
    const label = labels[code] || labels[code.split('-')[0]] || labels.en;
    toggle.hidden = !Audio;
    toggle.setAttribute('aria-label', label[0]);
    toggle.setAttribute('aria-pressed', String(enabled));
    toggle.title = label[enabled ? 1 : 2];
    if (output) output.gain.setTargetAtTime(enabled ? 1 : 0, audio.currentTime, .004);
  }
  reflect();
  new MutationObserver(reflect).observe(document.documentElement, {attributes:true, attributeFilter:['lang']});
  addEventListener('storage', event => {
    if (event.key === key) { enabled = event.newValue !== 'off'; reflect(); }
  });
  // A short, very quiet falling note. A second harmonic softens the attack.
  // No soundtrack, startup sound, hover, typing or feedback from background tasks.
  function cue(hz, force = false) {
    if (!Audio || !enabled || document.hidden || (!force && performance.now() - last < 110)) return;
    try {
      if (!audio || audio.state === 'closed') {
        audio = new Audio({latencyHint:'interactive'});
        output = audio.createGain();
        output.connect(audio.destination);
      }
      if (audio.state === 'suspended') audio.resume().catch(() => {});
      last = performance.now();
      const now = audio.currentTime;
      for (const partial of [1,2]) {
        const osc = audio.createOscillator(), level = audio.createGain();
        const end = now + .092 / partial;
        osc.frequency.setValueAtTime(hz * partial, now);
        osc.frequency.exponentialRampToValueAtTime(hz * partial * .8, end);
        level.gain.setValueAtTime(0, now);
        level.gain.linearRampToValueAtTime(partial === 1 ? .024 : .005, now + .006);
        level.gain.exponentialRampToValueAtTime(.00001, end);
        osc.connect(level).connect(output);
        osc.start(now);
        osc.stop(end);
        osc.onended = () => { osc.disconnect(); level.disconnect(); };
      }
    } catch { /* A blocked audio device must never interfere with editing. */ }
  }
  toggle.addEventListener('click', event => {
    enabled = !enabled;
    try { localStorage.setItem(key, enabled ? 'on' : 'off'); } catch { /* session only */ }
    reflect();
    if (event.isTrusted && enabled) cue(622, true);
  });
  // Delegation in capture phase keeps this independent of panel replacement.
  // Animate only the newly selected panel. An engine poll cannot retrigger it.
  document.addEventListener('click', event => {
    if (!event.isTrusted || event.button !== 0) return;
    const control = event.target.closest?.('button,summary');
    if (!control || control.disabled || control.matches('[aria-selected=true],[aria-current=step],.current')) return;
    if (control.matches('[role=tab]')) {
      cue(466);
      const panel = control.getAttribute('aria-controls'), id = control.id;
      if (panel && id && !reduced.matches) requestAnimationFrame(() => {
        if (document.getElementById(id)?.getAttribute('aria-selected') !== 'true') return;
        document.getElementById(panel)?.animate?.([{opacity:.66},{opacity:1}], {duration:175,easing:'ease-out'});
      });
    } else if (control.matches('.step,[data-act=go],[data-act=open-local-pick],[data-sgpm-choice],[data-vc-connect],[data-act=find-open],[data-vc-feature],[data-vc-capabilities],#ap-pill,#cv-pill')) {
      cue(554);
    } else if (control.matches('.qa > summary,.caps > summary,.other-save > summary,.vc-connection-sheet > summary')) {
      cue(control.parentElement.open ? 311 : 392);
    }
  }, true);
})();
