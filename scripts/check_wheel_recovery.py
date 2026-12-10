#!/usr/bin/env python3
"""Exercise the real wheel-recovery UI with a synthetic affected save, offline."""
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request

from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tools'), str(ROOT / 'tests')]
from check_vicecity_vehicles import fixture
from test_vicecity_vehicles import affected_wheels_fixture
import garage
import featurelib as fl


def check():
    with tempfile.TemporaryDirectory(prefix='vcs-wheel-recovery-') as temporary:
        folder = Path(temporary)
        data = folder / 'ViceCitySaves'
        data.mkdir()
        (data / 'config.json').write_text(json.dumps({'autoUpdate': False, 'models3d': {'assetsBase': ''}}))
        with socket.socket() as sock:
            sock.bind(('127.0.0.1', 0))
            port = sock.getsockname()[1]
        url = f'http://127.0.0.1:{port}'
        env = dict(os.environ, SAVEGARAGE_DESKTOP='1', SAVEGARAGE_NO_BROWSER='1',
                   XDG_DATA_HOME=str(folder), LOCALAPPDATA=str(folder))
        with (folder / 'service.log').open('wb') as log:
            process = subprocess.Popen([sys.executable, str(ROOT / 'engine/main.py'), '--no-browser', '--port', str(port)], env=env, stdout=log, stderr=log)
            try:
                for _ in range(100):
                    try:
                        urllib.request.urlopen(url + '/api/state', timeout=1).close()
                        break
                    except OSError:
                        assert process.poll() is None, 'Service stopped.'
                        time.sleep(.1)
                original = affected_wheels_fixture(fixture())
                source = folder / 'SARC0001'
                source.write_bytes(original)
                with sync_playwright() as pw:
                    browser = pw.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
                    page = browser.new_page(viewport={'width': 1280, 'height': 900}, reduced_motion='reduce')
                    errors = []
                    page.on('pageerror', lambda e: errors.append(str(e)))
                    page.on('dialog', lambda d: d.accept())
                    page.goto(url)
                    page.locator('.vc-open-save[data-act="open-local-pick"]').click()
                    page.locator('input[data-local-open]').first.set_input_files(str(source))
                    page.locator('[data-act="tab"][data-tab="garage"]').first.click()
                    banner = page.locator('.vc-wheel-recovery')
                    expect(banner).to_contain_text('Banshee')
                    for width in [1280, 390]:
                        page.set_viewport_size({'width': width, 'height': 900})
                        page.wait_for_timeout(300)  # responsive navigation updates on resize
                        page.screenshot(path=str(ROOT / f'build_out/wheel-recovery-{width}.png'))
                        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), (width, page.evaluate("[...document.querySelectorAll('body *')].filter(e=>e.getBoundingClientRect().right>innerWidth+2).slice(0,8).map(e=>[e.tagName,e.className])"))
                    page.locator('[data-act="ga-wheel-repair"]').click()
                    expect(page.locator('#pending')).to_contain_text('not saved yet')
                    page.locator('[data-act="save"]').click()
                    expect(page.locator('#pending')).to_contain_text('Edits saved on this computer', timeout=20000)
                    page.reload()
                    with page.expect_download() as download:
                        page.locator('[data-act="local-export"]').first.click()
                    target = folder / 'repaired'
                    download.value.save_as(str(target))
                    result = target.read_bytes()
                    car, = garage.read(result)['vehicles']
                    assert car['mods']['wheelRepair'] is None
                    assert {'65930fdf', 'e00aa295'} <= set(car['mods']['words'])
                    before, after = fl.Save(original), fl.Save(result)
                    assert {e[0] for e, a, b in zip(before.ents, before.secs, after.secs) if a != b} == {garage.SEC_VEH}
                    assert source.read_bytes() == original
                    assert not errors, errors
                    browser.close()
                print('PASS: offline recovery UI, desktop/mobile layout, save/reload/export, original and unrelated sections preserved.')
            finally:
                process.terminate()
                process.wait(timeout=10)


if __name__ == '__main__':
    check()
