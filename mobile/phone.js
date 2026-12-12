'use strict';
const $ = (id) => document.getElementById(id),
  text = (id, value) => {
    $(id).textContent = value;
  };
let engine,
  seq = 0,
  pending = new Map(),
  current = null,
  frame,
  db,
  hasKeys = false,
  working = false,
  saving = false,
  noticeTimer;
const memory = new Map(),
  photos = new Map();
const busy = (message, hint = '') => {
  working = !!message;
  $('wait').hidden = !message;
  text('task', message || '');
  text('subtask', hint);
};
function notice(msg) {
  clearTimeout(noticeTimer);
  text('notice', msg);
  $('notice').hidden = false;
  noticeTimer = setTimeout(() => ($('notice').hidden = true), 6500);
}
const errors = {
  invalid_file: 'The editor couldn’t open that file. Choose a supported story save or backup.',
  xbox_keys_missing: 'This file needs the matching format keys. Choose your key file and try again.',
  bad_keys: 'The format keys didn’t match. Choose the original key file.',
  boot_failed: 'The editor could not start. Check your internet connection, refresh and try again.',
  too_big: 'Choose a file smaller than 64 MB.',
  lost: 'The other tab changed this copy. Export your edits, then reopen it from My saves.',
  invalid_recovery_file: 'That file does not contain a supported story save.',
  setup_failed: 'The selected save could not apply all these options. Try a different combination.',
};
const friendly = (e) => errors[e.message] || (/key/i.test(e.message) ? errors.bad_keys : errors.invalid_file);
function dismiss() {
  if ($('sheet').open) $('sheet').close();
}
async function run(message, fn) {
  if (working || saving) return;
  dismiss();
  $('notice').hidden = true;
  busy(
    message,
    engine ? 'Keep this page open.' : 'The first start downloads the editor. Your file stays on this device.',
  );
  try {
    await fn();
  } catch (e) {
    notice(friendly(e));
  } finally {
    busy('');
  }
}
function rpc(op, opts = {}, bytes, template) {
  if (!engine) {
    engine = new Worker('worker.js');
    engine.onmessage = ({ data: { id, meta, files } }) => {
      const task = pending.get(id);
      if (!task) return;
      pending.delete(id);
      if (meta.error) task.reject(new Error(meta.error));
      else task.resolve([meta, ...files]);
    };
    engine.onerror = () => {
      for (const task of pending.values()) task.reject(new Error('boot_failed'));
      pending.clear();
      engine.terminate();
      engine = null;
      hasKeys = false;
    };
  }
  return new Promise((resolve, reject) => {
    const id = ++seq;
    pending.set(id, { resolve, reject });
    engine.postMessage({ id, op, opts, bytes, template });
  });
}
const id = () =>
  Array.from(crypto.getRandomValues(new Uint8Array(16)), (x) => x.toString(16).padStart(2, '0')).join('');
const local = () =>
  new Promise((resolve, reject) => {
    const req = indexedDB.open('vicecitysaves-mobile-v1', 2);
    req.onupgradeneeded = () => {
      if (!req.result.objectStoreNames.contains('saves'))
        req.result.createObjectStore('saves', { keyPath: 'id' });
      req.result.createObjectStore('photos');
    };
    req.onsuccess = () => resolve(req.result);
    req.onerror = () => reject(req.error);
  });
// A local image path in the desktop manifest would otherwise turn into a network
// request. Use a per-session URL for each validated screenshot and keep its Blob locally.
function photoStore(op, key, blob) {
  if (!db) return Promise.reject(Error('storage'));
  return new Promise((resolve, reject) => {
    const tx = db.transaction('photos', op === 'read' ? 'readonly' : 'readwrite');
    const store = tx.objectStore('photos');
    tx.oncomplete = () => resolve();
    tx.onabort = () => reject(tx.error);
    if (op === 'read')
      store.openCursor().onsuccess = (e) => {
        const c = e.target.result;
        if (c) {
          photos.set(c.key, URL.createObjectURL(c.value));
          c.continue();
        }
      };
    else if (blob) store.put(blob, key);
    else store.delete(key);
  });
}
async function photoReply(method, path, body, reply) {
  if (method === 'POST') {
    const remove = path.endsWith('/remove');
    const decoder = new TextDecoder();
    const key = (
      remove ? JSON.parse(decoder.decode(body)).key : new URL(path, location.href).searchParams.get('key')
    )
      .trim()
      .toLowerCase();
    let blob = null;
    if (!remove) {
      const name = JSON.parse(decoder.decode(reply)).items[key].split('?')[0];
      const type = { png: 'image/png', jpg: 'image/jpeg', jpeg: 'image/jpeg', webp: 'image/webp' }[
        name.split('.').pop()
      ];
      if (!type) throw Error('bad_image');
      blob = new Blob([body], { type });
    }
    if (photos.has(key)) URL.revokeObjectURL(photos.get(key));
    if (blob) photos.set(key, URL.createObjectURL(blob));
    else photos.delete(key);
    try {
      await photoStore('write', key, blob);
    } catch {
      notice('Photo change only available in this tab.');
    }
  }
  return new TextEncoder().encode(JSON.stringify({ items: Object.fromEntries(photos) }));
}
function request(op, key, rev) {
  return new Promise((resolve, reject) => {
    if (!db) {
      resolve(null);
      return;
    }
    const tx = db.transaction('saves', op === 'get' || op === 'list' ? 'readonly' : 'readwrite');
    const store = tx.objectStore('saves');
    let result = [],
      conflict = false;
    tx.oncomplete = () => resolve(result);
    tx.onabort = () => reject(conflict ? new Error('lost') : tx.error || new Error('storage'));
    if (op === 'list') {
      store.openCursor().onsuccess = (e) => {
        const cursor = e.target.result;
        if (cursor) {
          const { id, label, name, changed, rev } = cursor.value;
          result.push({ id, label, name, changed, rev });
          cursor.continue();
        }
      };
    } else if (op === 'get') {
      store.get(key).onsuccess = (e) => {
        result = e.target.result;
      };
    } else if (op === 'delete') store.delete(key);
    else if (op === 'put') {
      if (rev === undefined) store.add(key);
      else
        store.get(key.id).onsuccess = (e) => {
          if (e.target.result?.rev !== rev) {
            conflict = true;
            tx.abort();
            return;
          }
          store.put(key);
        };
    }
  });
}
function storageWarning() {
  text('storage', 'Some saves are only in this tab. Export them now. Closing this page may erase them.');
}
async function persist(item, rev) {
  try {
    if (!db) throw Error('storage');
    await request('put', item, rev);
    memory.delete(item.id);
    return true;
  } catch (e) {
    if (e.message === 'lost') {
      item.id = id();
      item.label = item.label.slice(0, 24) + ' copy';
      notice('Another tab changed this save. Kept your changes separately.');
      return persist(item);
    }
    memory.set(item.id, item);
    storageWarning();
    notice('This browser could not store the save. Export a copy before closing.');
    return false;
  }
}
async function get(key) {
  const item = memory.get(key) || (await request('get', key));
  if (!item) throw Error('lost');
  return item;
}
function el(tag, cls, content) {
  const node = document.createElement(tag);
  if (cls) node.className = cls;
  if (content !== undefined) node.textContent = content;
  return node;
}
function action(caption, fn, cls = '') {
  const b = el('button', cls, caption);
  b.type = 'button';
  b.onclick = fn;
  return b;
}
function sheet(title, ...parts) {
  text('sheetTitle', title);
  $('sheetContent').replaceChildren(...parts);
  if (!$('sheet').open) $('sheet').showModal();
}
const para = (msg) => el('p', '', msg);
const field = (caption, input) => {
  const label = el('label', '', caption);
  label.append(input);
  return label;
};
function nameInput(value) {
  const input = el('input');
  input.type = 'text';
  input.value = value;
  input.maxLength = 32;
  input.autocomplete = 'off';
  return input;
}
async function list() {
  const all = new Map(((await request('list')) || []).map((x) => [x.id, x]));
  for (const [k, x] of memory) all.set(k, x);
  const cards = $('cards');
  cards.replaceChildren();
  if (!all.size) cards.append(el('p', 'empty', 'Open the starter or import a save to begin.'));
  for (const item of [...all.values()].sort((a, b) => b.changed - a.changed)) {
    const card = el('article', 'card'),
      info = el('span', 'info');
    const date = new Date(item.changed).toLocaleString(undefined, {
      month: 'short',
      day: 'numeric',
      hour: 'numeric',
      minute: '2-digit',
    });
    info.append(
      el('b', '', item.label),
      el('small', '', item.name + ' · ' + (memory.has(item.id) ? 'This tab only' : date)),
    );
    const open = action('', () => run('Opening your save', async () => edit(await get(item.id))), 'open');
    open.append(el('span', 'mark', item.name === 'memory.dat' ? 'A' : item.name.slice(-2)), info);
    const more = action(
      '•••',
      async () => {
        try {
          options(await get(item.id));
        } catch (e) {
          notice(friendly(e));
        }
      },
      'more',
    );
    more.setAttribute('aria-label', 'Options for ' + item.label);
    card.append(open, more);
    cards.append(card);
  }
}
function download(blob, name) {
  const url = URL.createObjectURL(blob),
    a = el('a');
  a.href = url;
  a.download = name;
  a.rel = 'noopener';
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 60000);
}
function readyFile(name, bytes) {
  const file = new File([bytes], name, {
    type: name.endsWith('.zip') ? 'application/zip' : 'application/octet-stream',
  });
  const buttons = [action('Download file', () => download(file, name), 'primary')];
  if (navigator.canShare?.({ files: [file] })) {
    buttons.unshift(
      action('Share or save to Files', async () => {
        try {
          await navigator.share({ files: [file] });
        } catch (e) {
          if (e.name !== 'AbortError') notice('Sharing is unavailable. Use Download file.');
        }
      }),
    );
  }
  sheet(
    'Export copy',
    para(name + ' · ' + (file.size / 1048576).toFixed(2) + ' MB'),
    ...buttons,
    para('This is a local file. Keep it private. Exporting does not update Xbox cloud saves.'),
  );
}
function exportMenu(item) {
  const base = item.name === 'memory.dat' ? 'memory.dat' : item.name + '.jsav';
  sheet(
    'Export',
    para('Only edits you applied with Save edits are included.'),
    action('Decrypted save · ' + base, () => readyFile(base, item.data), 'primary'),
    action('Send to Xbox', () => xboxPhone.open(item)),
    action('Xbox slot ZIP', () => xboxExport(item)),
    action('Original decrypted save', () => readyFile(base, item.original)),
    para(
      'A decrypted copy contains your story data. Xbox ZIPs require format keys and a separate transfer step on Windows.',
    ),
  );
}
async function loadKey(file) {
  if (!file || file.size > 1024 * 1024) throw Error('bad_keys');
  await rpc('keys', {}, new Uint8Array(await file.arrayBuffer()));
  hasKeys = true;
}
function needKey(after) {
  const pick = el('input');
  pick.type = 'file';
  pick.hidden = true;
  pick.onchange = () => {
    const file = pick.files[0];
    if (file)
      run('Checking format keys', async () => {
        await loadKey(file);
        await after();
      });
  };
  sheet(
    'Format keys required',
    para(
      'Select a supported key file. It stays in this tab’s memory and is cleared on refresh. No passwords are needed.',
    ),
    pick,
    action('Choose format keys', () => pick.click(), 'primary'),
  );
}
async function xboxExport(item) {
  if (!hasKeys) {
    needKey(() => xboxExport(item));
    return;
  }
  const target = el('select');
  for (let i = 0; i < 15; i++)
    target.add(new Option('Manual save ' + (i + 1), 'SARC' + String(i).padStart(4, '0')));
  if (/^SARC00(0[0-9]|1[0-4])$/.test(item.slot)) target.value = item.slot;
  sheet(
    'Xbox slot ZIP',
    para('Choose a manual slot for the exported copy. The console and cloud are unchanged.'),
    field('Slot', target),
    action(
      'Build and verify ZIP',
      () =>
        run('Verifying Xbox copy', async () => {
          const [, zip] = await rpc(
            'export',
            { slot: target.value, label: item.label, retitle: item.setup ? item.label : '' },
            item.data,
            item.template,
          );
          readyFile(target.value + '-ViceCitySaves.zip', zip);
        }),
      'primary',
    ),
  );
}
function dirty() {
  return !!frame?.contentWindow?.vcsHasChanges?.();
}
function options(item) {
  const title = nameInput(item.label);
  sheet(
    'Save options',
    field('Library name', title),
    action('Rename', () =>
      run('Updating name', async () => {
        if (!title.value.trim()) return;
        const old = item.rev;
        item.label = title.value.trim();
        item.rev = id();
        await persist(item, old);
        if (item === current) text('title', item.label);
        else await list();
      }),
    ),
    action('Create story setup', () => setup(item), 'primary'),
    action('Send to Xbox', () => xboxPhone.open(item)),
    action('Export a copy', () => exportMenu(item)),
    action('Restore original to My saves', () =>
      run('Restoring a separate copy', async () => {
        const original = {
          ...item,
          id: id(),
          rev: id(),
          label: item.label.slice(0, 21) + ' · Original',
          changed: Date.now(),
          data: item.original,
        };
        await persist(original);
        await list();
        notice('Original restored to My saves. The edited copy is unchanged.');
      }),
    ),
    ...(item === current
      ? []
      : [
          action(
            'Delete from this browser',
            () => {
              if (confirm('Delete ' + item.label + ' from this browser? Export a backup first.')) {
                run('Removing save', async () => {
                  if (!memory.has(item.id)) await request('delete', item.id);
                  memory.delete(item.id);
                  await list();
                });
              }
            },
            'danger',
          ),
        ]),
  );
}
function setup(item) {
  const name = nameInput('Night Drive');
  name.maxLength = 28;
  const time = el('select');
  time.add(new Option('Keep current time', ''));
  for (let h = 0; h < 24; h++) time.add(new Option(String(h).padStart(2, '0') + ':00', h));
  const boxes = {},
    lines = [];
  for (const [key, label] of Object.entries({
    fuel: 'Refuel supported vehicles',
    looks: 'Cal and Mandy looks (experimental)',
    codes: 'Unlock 61 phone codes',
    early: 'Allow early use (may expose later menus)',
  })) {
    const l = el('label'),
      input = el('input');
    input.type = 'checkbox';
    boxes[key] = input;
    l.append(input, label);
    lines.push(l);
  }
  lines[3].hidden = true;
  boxes.codes.onchange = () => {
    lines[3].hidden = !boxes.codes.checked;
    boxes.early.checked = false;
  };
  sheet(
    'New story setup',
    para(
      'Create a separate snapshot of the last saved version. Activating cheats can disable saving and achievements for that session.',
    ),
    field('Name', name),
    field('Time of day', time),
    ...lines,
    action(
      'Create copy',
      () => {
        if (!name.value.trim()) {
          name.focus();
          return;
        }
        const options = { hour: time.value === '' ? null : Number(time.value) };
        for (const k of Object.keys(boxes)) options[k] = boxes[k].checked;
        run('Creating a separate save', async () => {
          let data;
          try {
            [, data] = await rpc('setup', options, item.data);
          } catch {
            throw Error('setup_failed');
          }
          const copy = {
            ...item,
            data,
            original: data,
            setup: true,
            id: id(),
            rev: id(),
            label: name.value.trim(),
            changed: Date.now(),
          };
          await persist(copy);
          await list();
          notice('New copy saved in My saves. Your current save is unchanged.');
        });
      },
      'primary',
    ),
  );
}
async function edit(item) {
  await rpc('open', { name: item.name, label: item.label, id: item.id }, item.data);
  current = item;
  text('title', item.label);
  text('status', memory.has(item.id) ? 'Tab only · Export now' : 'Saved on this device');
  $('library').hidden = true;
  $('workspace').hidden = false;
  frame = el('iframe');
  frame.title = 'ViceCitySaves editor';
  frame.src = 'editor/';
  $('screen').replaceChildren(frame);
  window.scrollTo(0, 0);
}
async function extract(name, bytes, slot, starter, title) {
  const [meta, data, template] = await rpc('extract', { name, index: slot.id }, bytes);
  const label = starter ? 'After Hours' : title || meta.title || meta.name;
  const item = {
    id: id(),
    rev: id(),
    label,
    data,
    original: data,
    template: template.byteLength ? template : null,
    name: meta.name,
    slot: meta.slot,
    changed: Date.now(),
  };
  await persist(item);
  await edit(item);
}
async function loadFile(name, bytes, starter = false, title = '') {
  const [info] = await rpc('inspect', { name }, bytes);
  const slots = info.saves.filter((x) => x.supported);
  if (!slots.length) throw Error('invalid_file');
  const choose = (slot) => {
    const go = () => extract(name, bytes, slot, starter, title);
    if (slot.encrypted && !hasKeys) {
      needKey(go);
      return;
    }
    return go();
  };
  if (slots.length === 1) return choose(slots[0]);
  sheet(
    'Choose a story slot',
    para('Import one slot at a time. Your original archive stays intact.'),
    ...slots.map((s) =>
      action((s.title || s.name) + ' · ' + s.slot, () => run('Reading story slot', () => choose(s))),
    ),
  );
}
const safeToLeave = () => !dirty() || confirm('You have unsaved edits. Leave without applying them?');
async function api(path, opts) {
  const method = (opts.method || 'GET').toUpperCase(),
    base = path.split('?')[0];
  const change = method === 'POST' && ['/api/patch', '/api/patch-many', '/api/restore'].includes(base);
  const item = current;
  if (!item) throw Error('closed');
  if (change) {
    saving = true;
    text('status', 'Saving…');
  }
  try {
    const body = opts.body == null ? null : new Uint8Array(await new Response(opts.body).arrayBuffer());
    const [result, reply, saved] = await rpc(
      'api',
      { path, method, mime: new Headers(opts.headers).get('Content-Type') },
      body,
    );
    if (saved) {
      const old = item.rev;
      item.data = saved;
      item.rev = id();
      item.changed = Date.now();
      if (!(await persist(item, old))) text('status', 'Tab only · Export now');
      else text('status', 'Saved on this device');
    } else if (change) text('status', 'Check your edits');
    if (result.status === 200 && (base === '/api/outfit-art' || base === '/api/outfit-art/remove')) {
      return { ...result, body: await photoReply(method, path, body, reply) };
    }
    return { ...result, body: reply };
  } finally {
    if (change) saving = false;
  }
}
window.VCSPhone = Object.freeze({ api, download });
$('close').onclick = dismiss;
$('notice').onclick = () => {
  $('notice').hidden = true;
};
$('back').onclick = () => {
  if (saving || working || !safeToLeave()) return;
  run('Opening My saves', async () => {
    frame.remove();
    frame = null;
    current = null;
    $('workspace').hidden = true;
    $('library').hidden = false;
    await rpc('close');
    await list();
  });
};
$('more').onclick = () => {
  if (!saving) options(current);
};
$('export').onclick = () => {
  if (saving) return;
  if (!dirty() || confirm('Unsaved changes will be left out. Export the last saved version?'))
    exportMenu(current);
};
$('start').onclick = () =>
  run('Opening After Hours', async () => {
    const res = await fetch('starter.jsav');
    if (!res.ok) throw Error('boot_failed');
    await loadFile('SARC0002.jsav', new Uint8Array(await res.arrayBuffer()), true);
  });
$('import').onclick = () => $('pick').click();
$('pick').onchange = () => {
  const f = $('pick').files[0];
  $('pick').value = '';
  if (f)
    run('Checking your save', async () => {
      if (f.size > 64 * 1024 * 1024) throw Error('too_big');
      await loadFile(f.name, new Uint8Array(await f.arrayBuffer()));
    });
};
$('keyBtn').onclick = () => $('keyPick').click();
$('keyPick').onchange = () => {
  const file = $('keyPick').files[0];
  $('keyPick').value = '';
  if (file)
    run('Checking format keys', async () => {
      await loadKey(file);
      notice('Keys loaded for this tab.');
    });
};
window.addEventListener('beforeunload', (e) => {
  if (saving || dirty()) {
    e.preventDefault();
    e.returnValue = '';
  }
});
(async () => {
  busy('Opening your library');
  try {
    db = await local();
    await photoStore('read');
  } catch {
    storageWarning();
  }
  try {
    await list();
  } catch {
    db = null;
    storageWarning();
    await list();
  }
  busy('');
})();
