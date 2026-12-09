/* ViceCitySaves download site. No tracking, remote scripts or save uploads. */
(() => {
  'use strict';
  const root = document.documentElement;
  const reduced = window.matchMedia('(prefers-reduced-motion: reduce)');
  const motionButton = document.querySelector('.motion-toggle');
  let userPaused = false;
  try { userPaused = localStorage.getItem('vcs-site-motion') === 'paused'; } catch (_) { /* Private mode keeps the session preference. */ }
  let motionPaused = reduced.matches || userPaused;
  const updateMotion = () => {
    motionPaused = reduced.matches || userPaused;
    root.classList.toggle('motion-paused', motionPaused);
    motionButton.setAttribute('aria-pressed', String(motionPaused));
    const label = reduced.matches ? 'Reduced motion enabled by your device' : motionPaused ? 'Resume decorative motion' : 'Pause decorative motion';
    motionButton.querySelector('.motion-label').textContent = label;
    motionButton.querySelector('.motion-icon').textContent = motionPaused ? '▷' : 'Ⅱ';
    motionButton.title = label;
    motionButton.disabled = reduced.matches;
  };
  motionButton.hidden = false;
  motionButton.addEventListener('click', () => {
    userPaused = !userPaused;
    try { localStorage.setItem('vcs-site-motion', userPaused ? 'paused' : 'playing'); } catch (_) { /* Storage is optional. */ }
    updateMotion();
  });
  reduced.addEventListener('change', updateMotion);
  updateMotion();

  const activateTab = (group, tab, focus = false) => {
    group.querySelectorAll('[role=tab]').forEach(item => {
      const active = item === tab;
      item.setAttribute('aria-selected', String(active));
      item.tabIndex = active ? 0 : -1;
      document.getElementById(item.getAttribute('aria-controls')).hidden = !active;
    });
    if (focus) tab.focus();
    const status = document.getElementById('copy-status');
    if (group.dataset.tabs === 'os') {
      status.textContent = '';
      const sourceSetup = tab.id !== 'os-tab-windows';
      document.getElementById('copy-commands').hidden = !sourceSetup;
      document.querySelector('.install-instruction').hidden = !sourceSetup;
      document.querySelector('.launch-note').textContent = sourceSetup ? 'Opens at 127.0.0.1:7283' : 'Opens as a desktop app';
    }
  };
  document.querySelectorAll('[data-tabs]').forEach(group => {
    const tabs = [...group.querySelectorAll('[role=tab]')];
    tabs.forEach((tab, index) => {
      tab.addEventListener('click', () => activateTab(group, tab));
      tab.addEventListener('keydown', event => {
        let next;
        if (event.key === 'ArrowRight' || event.key === 'ArrowDown') next = (index + 1) % tabs.length;
        if (event.key === 'ArrowLeft' || event.key === 'ArrowUp') next = (index + tabs.length - 1) % tabs.length;
        if (event.key === 'Home') next = 0;
        if (event.key === 'End') next = tabs.length - 1;
        if (next === undefined) return;
        event.preventDefault();
        activateTab(group, tabs[next], true);
      });
    });
  });
  const platform = navigator.userAgentData?.platform || navigator.platform || '';
  const os = /Mac/i.test(platform) ? 'macos' : /Linux/i.test(platform) && !/Android/i.test(navigator.userAgent) ? 'linux' : 'windows';
  activateTab(document.querySelector('[data-tabs=os]'), document.getElementById(`os-tab-${os}`));

  const amount = document.getElementById('reserve-amount');
  const total = document.getElementById('reserve-total');
  const checking = document.getElementById('checking-amount');
  const pending = document.getElementById('pending-amount');
  const dots = document.querySelector('.payment-dots');
  const currency = new Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD', maximumFractionDigits: 0 });
  for (let i = 0; i < 48; i++) dots.appendChild(document.createElement('i'));
  const updateReserve = () => {
    const dollars = Math.round(Number(amount.value) * 1000000);
    const payments = Math.max(0, Math.ceil((dollars - 2000000) / 1000000));
    const available = dollars - payments * 1000000;
    total.value = currency.format(dollars);
    checking.textContent = currency.format(available);
    pending.replaceChildren(document.createTextNode(`${payments} `));
    const units = document.createElement('small');
    units.textContent = '× $1M';
    pending.appendChild(units);
    amount.setAttribute('aria-valuetext', `${currency.format(dollars)} total: ${currency.format(available)} in checking, ${payments} pending payments of one million dollars`);
    amount.style.setProperty('--range-fill', `${Number(amount.value) * 2}%`);
    [...dots.children].forEach((dot, index) => dot.classList.toggle('active', index < payments));
  };
  amount.addEventListener('input', updateReserve);
  updateReserve();

  const copyButton = document.getElementById('copy-commands');
  const copyStatus = document.getElementById('copy-status');
  copyButton.addEventListener('click', async () => {
    const code = document.querySelector('.os-panel:not([hidden]) code');
    if (!code) return;
    try {
      if (!navigator.clipboard?.writeText) throw new Error('Clipboard unavailable');
      await navigator.clipboard.writeText(code.textContent);
      copyStatus.textContent = 'Commands copied. Paste them in your terminal.';
    } catch (_) {
      const range = document.createRange();
      range.selectNodeContents(code);
      window.getSelection().removeAllRanges();
      window.getSelection().addRange(range);
      copyStatus.textContent = 'Commands selected. Use your device’s copy command.';
    }
  });

  // Only visible, decorative artwork moves. One frame per pointer update; no idle loop.
  const hero = document.querySelector('.hero');
  const art = document.querySelector('.hero-art');
  const finePointer = window.matchMedia('(pointer:fine) and (min-width:901px)');
  let frame = 0;
  let pointerX = 0;
  let pointerY = 0;
  hero.addEventListener('pointermove', event => {
    if (motionPaused || !finePointer.matches) return;
    const bounds = hero.getBoundingClientRect();
    pointerX = ((event.clientX - bounds.left) / bounds.width - .5) * 10;
    pointerY = ((event.clientY - bounds.top) / bounds.height - .5) * 6;
    if (frame) return;
    frame = requestAnimationFrame(() => {
      art.style.transform = `translate3d(${pointerX}px,${pointerY}px,0) rotate(-3deg)`;
      frame = 0;
    });
  }, { passive: true });
  hero.addEventListener('pointerleave', () => {
    if (frame) cancelAnimationFrame(frame);
    frame = 0;
    art.style.transform = '';
  }, { passive: true });
  if ('IntersectionObserver' in window && !motionPaused) {
    const observer = new IntersectionObserver(entries => {
      for (const entry of entries) if (entry.isIntersecting) {
        entry.target.classList.add('is-visible');
        observer.unobserve(entry.target);
      }
    }, { threshold: .08 });
    document.querySelectorAll('.section-heading,.reserve-copy,.download-title,.faq').forEach(section => {
      section.classList.add('reveal-ready');
      observer.observe(section);
    });
  }
})();
