/* Confirmation artwork is local and independent of the save service. One
   postcard at a time, including when a second job finishes during the exit. */
(() => {
  'use strict';

  // The headline already says "Edits saved". Keep the destination explicit,
  // especially for an Xbox save that has not yet been sent to the cloud.
  const local = {
    en:'On this computer', de:'Auf diesem Computer', es:'En este equipo', fr:'Sur cet ordinateur',
    it:'Su questo computer', nl:'Op deze computer', pt:'Neste computador', ar:'على هذا الكمبيوتر',
    ja:'このコンピューターに保存', ko:'이 컴퓨터에 저장됨', pl:'Na tym komputerze',
    ru:'На этом компьютере', tr:'Bu bilgisayarda', 'zh-CN':'在此电脑上', 'zh-TW':'在這台電腦上'
  };
  // Reuse the same feathered frond at different angles to draw the fan.
  const waterfront = `
  <svg class="vm-bay" aria-hidden="true" viewBox="0 0 340 152" preserveAspectRatio="xMaxYMid slice">
   <defs>
    <linearGradient id="vm-dusk" x2="0" y2="1">
      <stop stop-color="var(--vm-sky)"/><stop offset=".31" stop-color="var(--vm-haze)"/>
      <stop offset=".54" stop-color="var(--vm-coral)"/><stop offset=".68" stop-color="var(--vm-glow)"/>
      <stop offset=".69" stop-color="#803d81"/><stop offset="1" stop-color="#131544"/>
    </linearGradient>
    <linearGradient id="vm-sun" x2="0" y2="1">
      <stop stop-color="#fffbc0"/><stop offset=".65" stop-color="#ffbe59"/><stop offset="1" stop-color="#ff8653"/>
    </linearGradient>
    <radialGradient id="vm-radiance">
      <stop stop-color="#ffad58" stop-opacity=".93"/><stop offset="1" stop-color="#ff815e" stop-opacity="0"/>
    </radialGradient>
    <pattern id="vm-windows" width="5" height="8" patternUnits="userSpaceOnUse">
      <path fill="#ffd398" d="M0 0h2v1H0zm0 6h1v1H0z"/><path fill="#ec7389" d="M3 2h1v3H3z"/>
    </pattern>
    <path id="vm-towers" d="M48 106V78h7V67h13v15h8V56h4v-3h6v3h4v39h6V72h14v9h5V48h4v-6h6v6h3v46h6V65l11-2v31h8V79h6v-4h6v20h8v-6h4v-3h8v11h9v-4h15v9h17V89h4v-7h9v15h7V70h6v-3h4v5h5V55h5v-4h5v4h4v42h6V74h12v23h5V79h23v27Z"/>
    <path id="vm-frond" d="M0 0Q-20-20-55 2Q-42-3-37-3L-44 2L-32-3L-39 4L-27-2L-33 5L-21-2L-26 4L-16-1L-21 5L-11 0L-15 4L-6 0L-9 3Z"/>
    <g id="vm-palm">
      <path d="M2-1Q-2 60 33 135H19Q-7 52-1-1Z"/>
      <use href="#vm-frond" transform="rotate(-74) scale(.74 .9)"/>
      <use href="#vm-frond" transform="rotate(-45) scale(.9 1.1)"/>
      <use href="#vm-frond" transform="rotate(-18) scale(1.18 1.3)"/>
      <use href="#vm-frond" transform="rotate(12) scale(1.04 1.3)"/>
      <use href="#vm-frond" transform="rotate(34) scale(.86)"/>
      <use href="#vm-frond" transform="scale(-1.03 1.3) rotate(18)"/>
      <use href="#vm-frond" transform="scale(-1.09 1.1) rotate(-10)"/>
      <use href="#vm-frond" transform="scale(-1.1 1.4) rotate(-38)"/>
      <use href="#vm-frond" transform="scale(-.95 1.2) rotate(-62)"/>
    </g>
   </defs>
   <path fill="url(#vm-dusk)" d="M0 0h340v152H0z"/>
   <g class="vm-solar">
    <circle cx="214" cy="74" r="88" fill="url(#vm-radiance)"/>
    <circle cx="214" cy="74" r="37" fill="url(#vm-sun)"/>
    <path stroke="var(--vm-coral)" stroke-width="1.5" d="M177 78h74m-36 5h34m-69 0h28m-27 6h66m-62 6h59"/>
   </g>
   <g fill="#ffe0e2" opacity=".85">
    <circle cx="131" cy="18" r=".85"/><circle cx="176" cy="27" r="1.2"/><circle cx="160" cy="13" r=".65"/>
    <circle cx="218" cy="14" r=".8"/><circle cx="244" cy="23" r=".6"/><circle cx="95" cy="36" r="1"/>
   </g>
   <path fill="var(--vm-coral)" opacity=".72" d="M0 39l80-5 29 2 57-1-26 4-40 1-25 4zm94 12 48-5 27 2 21-1-22 3-57 3zm128 12 31-4 9 1 53-3 6 6z"/>
   <g class="vm-flock" fill="none" stroke="#362042" stroke-width="1.25" stroke-linecap="round">
    <path d="M184 37q5-1 8 2 1-4 7-6m-36 0q4-1 6 1 1-3 5-4m-3 17q3-1 5 1 2-3 5-4"/>
   </g>
   <g class="vm-town">
    <path fill="#a0436a" d="M45 104V76h18V61h18v24h22V56h10v31h11V72h18v-9h9v23h19V77h10v14h9V81h7v14h16v4h15V83h14V61h9v28h11V40h9v41h10V62h24v43Z"/>
    <use href="#vm-towers" fill="#251948"/><use href="#vm-towers" fill="url(#vm-windows)" opacity=".78"/>
    <path fill="none" stroke="#ff9f95" stroke-width="1.5" d="M85 59v20m41-30v17m17 0v6m17 5h4m87-5h4m10-16v19"/>
    <path fill="none" stroke="#98e8ff" stroke-width="1" d="M78 58v25m31-10H96m21-23v28m2-33h5m12 22v17m112 2V73m20-19v13"/>
    <path fill="#151638" d="M0 108V92l90-6 10 9 36-5 38 10 8-1 18 4h50l40-11h50v15z"/>
   </g>
   <path stroke="#ffa4a3" stroke-width="1.4" d="M140 105h43m2 0h44m5 0h32"/>
   <g class="vm-water" stroke-linecap="round" fill="none">
    <path stroke="#fc6e9e" d="M88 109h41m7 0h12m5 1h30m-66 6h26m-54 7h48m21-2h6m-16-6h18m11 3h41m8-4h29m-109 17h42m46-4h31m-77 9h10m18-3h23m-145 8h70"/>
    <path stroke="#ffac83" stroke-width="1.6" d="M173 108h63m-43 4h38m-35 6h16m7-3h21m-59 8h31m-13 6h23m5-4h9m-51 9h22m-8 5h31m-50 7h23"/>
    <path stroke="#fff6ad" stroke-width="1.4" d="M202 108h23m-27 3h21m-12 4h17m-16 6h11m-16 5h12m-4 6h8m-11 11h8"/>
   </g>
   <g fill="#191132"><use href="#vm-palm" transform="translate(321 72) scale(-.65 .72)"/></g>
   <g class="vm-foreground" fill="#0c0e28">
    <use href="#vm-palm" transform="translate(284 30) rotate(-6) scale(1.04 1.08)"/>
    <path d="M223 152l62-14 13-15-4 8 8-4-6 8 24-7 20-26v50z"/>
   </g>
  </svg>`;

  const seal = `
  <svg class="vm-seal" aria-hidden="true" viewBox="0 0 96 96" fill="none">
    <defs>
      <linearGradient id="vm-mint" x1="0" y1="0" x2=".85" y2="1">
        <stop stop-color="#e8fff3"/><stop offset=".52" stop-color="#70f9dd"/><stop offset="1" stop-color="#19c6b0"/>
      </linearGradient>
    </defs>
    <circle class="vm-echo" cx="48" cy="48" r="36" stroke="#6ffff0"/>
    <circle class="vm-disc" cx="48" cy="48" r="35" fill="#113841" stroke="#61fddd" stroke-opacity=".33"/>
    <circle class="vm-orbit" cx="48" cy="48" r="35" pathLength="100" stroke="url(#vm-mint)" stroke-width="2" stroke-dasharray="82 18" stroke-linecap="round" transform="rotate(-19 48 48)"/>
    <path class="vm-tick" d="M31 48.5 43 61 69 33" stroke="url(#vm-mint)" stroke-width="8" stroke-linecap="round" stroke-linejoin="round" pathLength="1"/>
    <path class="vm-star" fill="#fffdd6" d="M76 12q0 11 11 11-11 0-11 11 0-11-11-11 11 0 11-11Z"/>
    <path class="vm-star tiny" fill="#65ffe0" d="M15 61q0 6 6 6-6 0-6 6 0-6-6-6 6 0 6-6Z"/>
  </svg>`;
  const device = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" aria-hidden="true"><rect x="2" y="4" width="20" height="14" rx="2.5"/><path d="M12 18v3m-4 0h8"/></svg>';

  window.ViceCityMoment = (title, message) => {
    const card = document.createElement('div');
    card.className = 'vm-card';
    const here = message === 'Edits saved on this computer';
    const lang = document.documentElement.lang;
    const place = local[lang] || local[lang.split('-')[0]];
    // The editor translates the original messages on insertion. The shorter
    // destination line already uses the current language.
    card.innerHTML = `<div class="vm-surface">${waterfront}<div class="vm-dusk"></div>
      <div class="vm-copy"><strong></strong><div class="vm-info">${here ? device : ''}<span></span></div></div>
      <i aria-hidden="true" class="vm-glint"></i></div>${seal}`;
    card.querySelector('strong').textContent = title;
    const sub = card.querySelector('.vm-info span');
    if (here && place) sub.setAttribute('data-no-i18n', '');
    sub.textContent = here && place ? place : message;
    return card;
  };
})();
