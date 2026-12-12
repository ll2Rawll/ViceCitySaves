/* ViceCitySaves / AFTER HOURS shell. All save mutations remain owned by app.js. GPL-3.0 + NOTICE. */
(() => {
  'use strict';
  const icon = name => `<svg class="icon" aria-hidden="true"><use href="#i-${name}"/></svg>`;
  // The redesign is intentionally dark, including for returning users of the old light default.
  document.documentElement.dataset.vcTheme = 'dark';
  document.querySelector('meta[name="theme-color"]').content = '#121514';
  document.querySelector('.vc-topbar').append(document.querySelector('#status'));
  // Match keyboard semantics to the responsive editor index.
  const syncToolIndex = () => {
    const list = document.querySelector('.vc-editor-layout .sections');
    if (list) list.setAttribute('aria-orientation', getComputedStyle(list).flexDirection === 'column' ? 'vertical' : 'horizontal');
  };
  new MutationObserver(syncToolIndex).observe(document.querySelector('main'), {childList:true, subtree:true});
  addEventListener('resize', syncToolIndex);
  syncToolIndex();
  const preview = document.documentElement.dataset.preview === 'true';
  if (preview) {
    const banner = document.createElement('div');
    banner.className = 'vc-preview-banner';
    banner.setAttribute('role', 'note');
    banner.textContent = 'DESIGN PREVIEW  /  Explore the studio. Run locally to edit your saves.';
    document.querySelector('.vc-topbar').after(banner);
    const lockPreview = () => document.querySelectorAll('[data-act="discover"], [data-act="signin"], [data-form="ip"] input, [data-form="ip"] button').forEach(control => { control.disabled = true; control.title = 'Available when running locally'; });
    new MutationObserver(lockPreview).observe(document.querySelector('main'), {childList:true, subtree:true});
    lockPreview();
  }
  const features = {
    garage: {icon:'car',label:'01 / THE STREETS',title:'Your dream garage.',copy:'Make room for the ride you’ve always wanted. Then make every detail yours.',items:['Add and remove vehicles in your owned garages','Customize plates, paint, parts and upgrades','Explore 3D previews and special vehicle looks'],note:'Garage capacity and vehicle compatibility checks stay in place. Experimental modifications are labeled in the editor.'},
    wardrobe: {icon:'shirt',label:'02 / THE LOOK',title:'Main character energy.',copy:'A fresh look for your next chapter. Dress Lucia and Jason your way.',items:['Unlock clothing and build saved outfits','Explore the 3D outfit editor','Change supported hair, tattoos and gear'],note:'Inventory and outfit-slot limits remain enforced. Experimental changes are clearly labeled.'},
    world: {icon:'world',label:'03 / THE POSSIBILITIES',title:'Set your own scene.',copy:'From character skills to the world around you, the small details change the whole story.',items:['Adjust supported health, armour and skills','Change time of day and map discovery','Explore the 2D and 3D teleport maps'],note:'Teleport and some world edits are experimental. The editor preserves the original warnings and tested status.'},
    money: {icon:'cash',label:'THE DETAILS / MONEY',title:'A little more freedom.',copy:'See and edit the money your save actually contains.',items:['Bank balance and Family Savings','Lucia’s and Jason’s cash','Spendability fixes and supported stash balances'],note:'Game limits, balance validation and previewed changes remain part of the actual editor.'},
    weapons: {icon:'gun',label:'THE DETAILS / WEAPONS',title:'Ready for anything.',copy:'Build your loadout around the way you play.',items:['Refill or set your ammo','Add missing weapons','Explore supported finishes, parts and consumables'],note:'Each character’s inventory and item limits are checked before changes are saved.'},
    completion: {icon:'checklist',label:'THE DETAILS / COMPLETION',title:'Leave no story behind.',copy:'Keep track of the city’s possibilities, one detail at a time.',items:['Completion checklist and collectibles','Activities, medals and challenges','Trophy progress and detailed stats'],note:'The game decides whether trophies unlock. Experimental progress edits keep their original labels.'},
    recovery: {icon:'restore',label:'THE DETAILS / RECOVERY',title:'Back on your feet.',copy:'Keep a way back when your story takes an unexpected turn.',items:['Preserved original saves and backup recovery','Supported wardrobe and stuck-progress repairs','Cloud-save checks and transfer troubleshooting'],note:'Always keep your original backups. Repair options explain what they change before you apply them.'}
  };
  let dialog, returnFocus;
  function openDialog(content, isPreview = false) {
    if (!dialog) {
      dialog = document.createElement('dialog');
      dialog.className = 'vc-feature-dialog';
      dialog.setAttribute('aria-labelledby', 'vc-dialog-title');
      document.body.append(dialog);
      dialog.addEventListener('click', event => {
        if (event.target === dialog || event.target.closest('[data-vc-dialog-close]')) dialog.close();
        if (event.target.closest('[data-vc-dialog-start]')) {
          dialog.close();
          document.querySelector('.vc-open-save')?.click();
        }
      });
      dialog.addEventListener('close', () => returnFocus?.focus({preventScroll:true}));
    }
    returnFocus = document.activeElement;
    dialog.innerHTML = `<button type="button" class="vc-dialog-close" data-vc-dialog-close aria-label="Close">${icon('x')}</button><span class="vc-dialog-icon">${icon(content.icon)}</span><span class="vc-eyebrow">${content.label}</span><h2 id="vc-dialog-title">${content.title}</h2><p>${content.copy}</p><ul>${content.items.map(item => `<li>${icon('check')}<span>${item}</span></li>`).join('')}</ul><p class="vc-dialog-note">${content.note}</p><button type="button" class="vc-open-save vc-dialog-action" ${isPreview ? 'data-vc-dialog-close' : 'data-vc-dialog-start'}>${icon(isPreview ? 'check' : 'upload')}<span>${isPreview ? 'Got it. Back to the studio.' : 'Open a save to get started'}</span>${icon('arrow-right')}</button>`;
    dialog.showModal();
  }
  document.addEventListener('click', event => {
    if (event.target.closest('[data-vc-home]')) { document.querySelector('#vc-welcome-h')?.scrollIntoView({behavior:matchMedia('(prefers-reduced-motion: reduce)').matches ? 'instant' : 'smooth',block:'center'}); }
    const feature = event.target.closest('[data-vc-feature]');
    if (feature && features[feature.dataset.vcFeature]) openDialog(features[feature.dataset.vcFeature]);
    if (event.target.closest('[data-vc-preview-open]')) openDialog({icon:'save',label:'YOUR PRIVATE SAVE STUDIO',title:'Make it personal.',copy:'Your save belongs on your computer. This preview lets you explore the new studio without uploading personal files.',items:['Download the ViceCitySaves source from this chat','Run it locally and choose Open a save','Use the same home network for PS5 transfers'],note:'The local app uses the original Save Garage engine. PS5, Xbox, VIctory and Whiplash support retains its existing requirements and experimental labels.'}, true);
    if (event.target.closest('[data-vc-connect]')) {
      const sheet = document.querySelector('#vc-connect');
      if (sheet) {
        sheet.open = true;
        sheet.querySelector('summary').focus({preventScroll:true});
        sheet.scrollIntoView({behavior:matchMedia('(prefers-reduced-motion: reduce)').matches ? 'instant' : 'smooth',block:'start'});
      }
    }
    if (event.target.closest('[data-vc-capabilities]')) {
      const caps = document.querySelector('.caps');
      if (!caps) return;
      caps.open = true;
      caps.querySelector('summary').focus({preventScroll:true});
      caps.scrollIntoView({behavior:matchMedia('(prefers-reduced-motion: reduce)').matches ? 'instant' : 'smooth',block:'start'});
    }
  });
})();
