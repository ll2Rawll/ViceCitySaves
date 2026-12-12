// The Windows guest owns authentication. Never collect a Microsoft login, expose
// a generic proxy, or persist the short-lived pairing secret in browser storage.
const xboxPhone = (() => {
  let link = null;
  const messages = {
    pair_required:
      'Pairing expired or the private code was already used. Start a new session in your own Windows guest.',
    forbidden:
      'The private Windows host rejected this phone. Check that both devices use the same Tailscale account.',
    account_changed: 'The Xbox account changed. Disconnect and start again under your own gamertag.',
    unchanged: 'This slot already contains the same save. No upload was needed.',
    review_required: 'The confirmation expired or the file changed. Review the save again.',
    invalid_save: 'The Windows host could not validate this story save. Nothing was sent to Xbox.',
    handoff_pending:
      'The upload may have reached Xbox. Use Finish cloud handoff in ViceCitySaves on Windows before sending again.',
    workspace_changed: 'The Windows copy changed. Start a new session with a fresh download.',
    check_windows:
      'Check the latest transfer in ViceCitySaves on Windows. Verify the cloud copy before trying another send.',
    offline:
      'Couldn’t reach your Windows session. Check Tailscale, HTTPS, the pairing line and local network access.',
  };
  const slotName = (name) => (name === 'SARC0015' ? 'Autosave' : 'Manual ' + (Number(name.slice(4)) + 1));
  const slotText = (s) =>
    slotName(s.slot) +
    ' · ' +
    (s.title || s.slot) +
    (s.savedAt ? ' · ' + new Date(s.savedAt).toLocaleString() : '');
  const setup = () => {
    const a = el('a', '', 'How to set up a private Windows host');
    a.href = 'xbox.html';
    a.target = '_blank';
    a.rel = 'noopener noreferrer';
    return a;
  };
  function refresh() {
    text('cloudTitle', link ? link.tag : 'Xbox saves');
    text(
      'cloudSub',
      link
        ? link.started
          ? 'Check transfer status'
          : 'Choose a story slot'
        : 'Requires a private Windows session',
    );
    text('cloudAction', link ? 'Open' : 'Pair');
    $('sendXbox').hidden = !link;
    text('sendXbox', link?.started ? 'Status' : 'Send');
  }
  async function request(target, op, body = new Uint8Array(0)) {
    const response = await fetch('https://' + target.name + ':8443/v1/' + op, {
      method: 'POST',
      mode: 'cors',
      credentials: 'omit',
      cache: 'no-store',
      redirect: 'error',
      referrerPolicy: 'no-referrer',
      signal: AbortSignal.timeout(90000),
      headers: { Authorization: 'Bearer ' + target.token, 'Content-Type': 'application/octet-stream' },
      body,
    });
    if (response.ok && op === 'read') {
      if (Number(response.headers.get('Content-Length')) > 32 * 1024 * 1024) throw Error('invalid_save');
      const data = new Uint8Array(await response.arrayBuffer());
      if (data.length > 32 * 1024 * 1024 || new TextDecoder().decode(data.subarray(0, 4)) !== 'JSAV')
        throw Error('invalid_save');
      return data;
    }
    const meta = await response.json();
    if (!response.ok) throw Error(meta.error || 'offline');
    return meta;
  }
  function disconnect() {
    const old = link;
    link = null;
    refresh();
    dismiss();
    if (old) request(old, 'close').catch(() => {});
  }
  function fail(e) {
    const code = e.message;
    if (link?.started) {
      sheet(
        'Check transfer',
        para(
          'The connection was interrupted. The transfer may still be running. Check the Windows host before starting another session.',
        ),
        action('Check status', () => status(), 'primary'),
        action('Disconnect phone', disconnect),
      );
      return;
    }
    if (['pair_required', 'account_changed', 'forbidden'].includes(code)) disconnect();
    sheet(
      'Xbox connection',
      para(messages[code] || messages.offline),
      setup(),
      action(link ? 'Disconnect' : 'Try pairing again', link ? disconnect : () => pair(current)),
    );
  }
  async function task(title, fn) {
    if (working || saving) return;
    dismiss();
    busy(title, 'Keep this page and the Windows host open.');
    try {
      await fn();
    } catch (e) {
      fail(e);
    } finally {
      busy('');
    }
  }
  function pair(item) {
    const input = el('input');
    input.type = 'password';
    input.autocomplete = 'off';
    input.autocapitalize = 'off';
    input.spellcheck = false;
    input.maxLength = 170;
    input.placeholder = 'Paste private pairing line';
    const note = para(
      'Use the line shown in your own Windows session. Never paste a Microsoft password or a code from someone else.',
    );
    const connect = action(
      'Pair this phone',
      () => {
        const match = input.value
          .trim()
          .match(/^([a-z0-9-]{1,63}\.[a-z0-9-]{1,63}\.ts\.net)\s+([A-Za-z0-9_-]{24})$/);
        if (!match) {
          note.textContent = 'Paste the host name and private code together from ViceCitySaves on Windows.';
          input.focus();
          return;
        }
        const name = match[1],
          token = match[2];
        input.value = '';
        task('Checking Xbox account', async () => {
          const result = await request({ name, token }, 'pair');
          if (!result.tag || !result.token || !result.saves?.some((s) => s.slot === result.target))
            throw Error('offline');
          link = { name, tag: result.tag, token: result.token, target: result.target, saves: result.saves };
          refresh();
          connected(item);
        });
      },
      'primary',
    );
    sheet(
      'Pair Xbox',
      para(
        'Sign in to the Xbox app in your private Windows session first. Connect your phone to the same Tailscale account.',
      ),
      setup(),
      field('Private pairing line', input),
      note,
      connect,
    );
  }
  function connected(item) {
    const acct = para(
      'Check your gamertag before continuing. This session can replace only ' +
        slotName(link.target) +
        ' (' +
        link.target +
        ').',
    );
    const sub = para(link.name);
    if (item) {
      sheet(
        link.tag,
        acct,
        sub,
        action('Review ' + item.label, () => review(item), 'primary'),
        action('Wrong account? Disconnect', disconnect),
      );
    } else {
      const pick = el('select');
      for (const s of link.saves) pick.add(new Option(slotText(s), s.slot));
      sheet(
        link.tag,
        acct,
        sub,
        field('Download a story save', pick),
        action(
          'Open a local copy',
          () =>
            task('Downloading your Xbox save', async () => {
              const slot = pick.value,
                title = link.saves.find((s) => s.slot === slot).title;
              const data = await request(link, 'read', slot);
              await loadFile(slot + '.jsav', data, false, title);
            }),
          'primary',
        ),
        para('You can also open an existing file in My saves. Pairing ends after 30 minutes or one send.'),
        action('Disconnect', disconnect),
      );
    }
  }
  async function digest(data) {
    const bytes = new Uint8Array(await crypto.subtle.digest('SHA-256', data));
    return Array.from(bytes, (b) => b.toString(16).padStart(2, '0')).join('');
  }
  function review(item) {
    if (item === current && dirty()) {
      sheet('Save edits first', para('Apply or discard pending changes in the editor before sending to Xbox.'));
      return;
    }
    task('Checking the destination', async () => {
      const bytes = item.data.slice(),
        revision = item.rev;
      const r = await request(link, 'review', await digest(bytes));
      const dest = r.saves.find((x) => x.slot === link.target);
      if (!dest || r.tag !== link.tag || r.target !== link.target) throw Error('account_changed');
      const label = el('label', 'confirm-xbox'),
        check = el('input');
      check.type = 'checkbox';
      label.append(check, 'I quit the game and verified this is my own spare slot.');
      const send = action(
        'Replace ' + link.target + ' on Xbox',
        () => {
          if (!check.checked || send.disabled || saving || working) return;
          if (revision !== item.rev || (item === current && dirty())) {
            fail(Error('review_required'));
            return;
          }
          send.disabled = true;
          const prefix = new TextEncoder().encode(r.review + ' ' + link.target + '\n');
          const body = new Uint8Array(prefix.length + bytes.length);
          body.set(prefix);
          body.set(bytes, prefix.length);
          link.started = true;
          refresh();
          task('Sending to your Windows host', async () => {
            try {
              await request(link, 'send', body);
            } catch (e) {
              if (e.message === 'review_required') {
                link.started = false;
                refresh();
                throw e;
              }
              // A lost HTTP response does not mean the send failed. Only poll.
            }
            await follow();
          });
        },
        'primary',
      );
      send.disabled = true;
      check.onchange = () => (send.disabled = !check.checked);
      sheet(
        'Review Xbox transfer',
        el('strong', '', r.tag + ' · ' + link.target),
        para(slotText(dest)),
        para(
          'Replace that save with “' +
            item.label +
            '” (' +
            (bytes.length / 1048576).toFixed(2) +
            ' MB). Your decrypted copy goes to ' +
            link.name +
            '. The host keeps a backup and verifies the cloud copy.',
        ),
        label,
        send,
        action('Cancel', dismiss),
      );
    });
  }
  async function follow() {
    const stop = Date.now() + 5 * 60 * 1000;
    while (Date.now() < stop) {
      const result = await request(link, 'status');
      if (result.state === 'verified' && result.slot === link.target && result.verifiedAt) {
        const dest = link.tag + ' · ' + result.slot;
        disconnect();
        sheet(
          'Xbox cloud verified',
          el('strong', '', dest),
          para(
            'The host checked the uploaded file after releasing the cloud lock. Launch the game, let it sync and load ' +
              slotName(result.slot) +
              ' to confirm it on the console.',
          ),
          action('Done', dismiss, 'primary'),
        );
        return;
      }
      if (result.state === 'stopped') {
        disconnect();
        sheet(
          'Transfer stopped',
          para(messages[result.error] || messages.check_windows),
          action('Close', dismiss),
        );
        return;
      }
      if (result.state !== 'sending') throw Error('check_windows');
      text('task', result.stage || 'Checking the cloud copy');
      await new Promise((resolve) => setTimeout(resolve, 1500));
    }
    throw Error('check_windows');
  }
  function status() {
    task('Checking transfer', follow);
  }
  function open(item = null) {
    if (saving || working) return;
    if (link?.started) return status();
    if (!link) return pair(item);
    connected(item);
  }
  $('cloud').onclick = () => open();
  $('sendXbox').onclick = () => open(current);
  refresh();
  return { open };
})();
