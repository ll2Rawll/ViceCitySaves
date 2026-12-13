"""Synthetic browser save/export test. Requires an empty loopback app service."""
import argparse
import json
import sys
import tempfile
from pathlib import Path
from urllib.request import urlopen

from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'engine'), str(ROOT / 'tests'), str(ROOT / 'tools')]
from check_vicecity_vehicles import fixture
from test_vicecity_vehicles import free_spot, raw_record
from test_vehicle_underglow import assert_glow
import garage as g
import garagearmed


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--url', default='http://localhost:3001')
    args = parser.parse_args()
    state = json.load(urlopen(args.url + '/api/state'))
    assert not any(state.get(k) for k in ('localEdit', 'hasSession', 'slots', 'console')), 'Use an empty service'
    assert not state.get('garlic', {}).get('signedIn'), 'Use a signed-out service'
    original = fixture()
    # Give a real additional garage so all three test vehicles have room.
    prop = next(p['id'] for p in g.read(original)['properties'] if p['kind'] == 'garage' and not p['owned'])
    original, _ = g.apply(original, {'properties': {'give': [prop]}})
    original, _ = g.apply(original, {'add': [{'model': '43779c54', 'spot': free_spot(original)}]})
    bmx = next(c for c in g.read(original)['vehicles'] if c['model'] == '43779c54')
    outdir = ROOT / 'screenshots'
    outdir.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp, sync_playwright() as pw:
        src = Path(tmp) / 'SARC0001'
        src.write_bytes(original)
        browser = pw.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
        page = browser.new_page(viewport={'width': 1440, 'height': 1050})
        errors = []
        page.on('pageerror', lambda e: errors.append(str(e)))
        page.on('dialog', lambda d: d.accept())
        # Underglow must remain usable without a 3D asset service.
        page.route('**/api/models3d', lambda r: r.fulfill(json={'assets': {'base': ''}}))
        page.goto(args.url)
        page.locator('.vc-intro [data-act="open-local-pick"]').click()
        page.locator('[data-local-open]').set_input_files(str(src))
        page.locator('[data-act="tab"][data-tab="garage"]').first.click()
        if page.locator('[data-act="sv3-drop"]').count():
            page.locator('[data-act="sv3-drop"]').click()
        page.locator('#ga-tab-merge').click()
        page.locator(f'[data-act="st-car"][data-car="v:{bmx["key"]}"]').click()
        lights = page.locator('[data-act="st-cat"][data-cat="lights"]')
        done = page.get_by_role('button', name='Done', exact=True)
        lights.click()
        box = page.locator('[data-ga-glow]')
        expect(box).to_be_disabled()
        done.click()
        page.locator('#ga-exp').focus()
        page.locator('#ga-exp').press('Space')
        page.locator('#ga-tab-merge').click()
        lights.click()
        expect(box).to_be_enabled()
        box.check()
        expect(page.locator('.ga-underglow')).to_contain_text('Will add purple underglow')
        # Undo-all in the Mod shop must include the new control.
        page.locator('[data-act="st-cat"][data-cat="car"]').click()
        page.locator('[data-act="ge-reset"]').click()
        lights.click()
        expect(box).not_to_be_checked()
        box.check()
        done.click()
        expect(page.locator('#pending')).to_contain_text('not saved yet')
        page.locator('#ga-tab-military').click()
        expect(page.locator('.vc-military-card')).to_have_count(8)
        page.locator('.vc-military-card [data-id="2189d250"]').click()
        page.locator('[data-ga-armed]').check()
        page.locator('[data-ga-glow-add]').check()
        for width in [1440, 768, 390, 320]:
            page.set_viewport_size({'width': width, 'height': 1050 if width > 650 else 844})
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), f'Overflow at {width}'
            assert page.locator('.ga-underglow').evaluate('(e) => e.scrollWidth <= e.clientWidth'), f'Glow overflow at {width}'
            if width == 390:
                page.locator('.ga-underglow').screenshot(path=str(outdir / 'purple-underglow-mobile.png'))
        page.set_viewport_size({'width': 1440, 'height': 1050})
        page.locator('#ga-tab-add').click()
        page.locator('#ga-q').fill('Sanchez')
        page.locator('#ga-models [data-act="ga-add"][data-id="2ef89e46"]').click()
        # Pending APC and Sanchez both have the independent lighting option.
        boxes = page.locator('[data-ga-glow-add]')
        expect(boxes).to_have_count(2)
        for control in boxes.all():
            control.check()
        page.locator('[data-act="save"]').click()
        expect(page.locator('#pending')).to_contain_text('Edits saved on this computer', timeout=20000)
        page.reload(wait_until='domcontentloaded')
        if not page.locator('[data-act="local-export"]').count():
            page.locator('[data-act="tab"][data-tab="overview"]').first.click()
        with page.expect_download() as download:
            page.locator('[data-act="local-export"]').first.click()
        dest = Path(tmp) / 'exported' / 'SARC0001'
        dest.parent.mkdir()
        download.value.save_as(str(dest))
        result = dest.read_bytes()
        cars = g.read(result)['vehicles']
        assert len(cars) == 4
        for model in ('43779c54', '2189d250', '2ef89e46'):
            car = next(c for c in cars if c['model'] == model)
            assert_glow(result, car)
        apc = next(c for c in cars if c['model'] == '2189d250')
        assert apc['slotModel']
        assert set(garagearmed.ARMED[0x2189d250]['weapons']) <= set(g.record_words(raw_record(result, apc['key'])))
        # A saved session retains its original + staged adds. Check the restored add
        # option, then open the exported file to edit the now-existing APC.
        page.locator('[data-act="tab"][data-tab="garage"]').first.click()
        page.locator('#ga-tab-military').click()
        expect(page.locator('[data-ga-glow-add]')).to_be_checked()
        if not page.locator('[data-act="local-close"]').count():
            page.locator('[data-act="tab"][data-tab="overview"]').first.click()
        page.locator('[data-act="local-close"]').click()
        page.locator('.vc-intro [data-act="open-local-pick"]').click()
        page.locator('[data-local-open]').set_input_files(str(dest))
        page.locator('[data-act="tab"][data-tab="garage"]').first.click()
        page.locator('#ga-tab-merge').click()
        page.locator(f'[data-act="st-car"][data-car="v:{apc["key"]}"]').click()
        lights.click()
        expect(page.locator('[data-ga-glow]')).to_be_checked()
        expect(page.locator('[data-ga-glow]')).to_be_enabled()
        page.locator('[data-ga-glow]').uncheck()
        done.click()
        page.locator('[data-act="save"]').click()
        expect(page.locator('#pending')).to_contain_text('Edits saved on this computer', timeout=20000)
        if not page.locator('[data-act="local-export"]').count():
            page.locator('[data-act="tab"][data-tab="overview"]').first.click()
        with page.expect_download() as download:
            page.locator('[data-act="local-export"]').first.click()
        download.value.save_as(str(dest))
        removed = dest.read_bytes()
        apc2 = next(c for c in g.read(removed)['vehicles'] if c['model'] == '2189d250')
        assert_glow(removed, apc2, False)
        assert apc2['slotModel'] == apc['slotModel']
        assert set(garagearmed.ARMED[0x2189d250]['weapons']) <= set(g.record_words(raw_record(removed, apc2['key'])))
        assert src.read_bytes() == original
        if not page.locator('[data-act="local-close"]').count():
            page.locator('[data-act="tab"][data-tab="overview"]').first.click()
        page.locator('[data-act="local-close"]').click()
        expect(page.locator('.vc-stage')).to_be_visible()
        assert not errors, errors
        browser.close()
    print('PASS: existing BMX, new Sanchez and Armed APC; experimental gate, undo, four widths, no 3D assets, save/reload/export and remove glow; original unchanged; no JS errors.')


if __name__ == '__main__':
    main()
