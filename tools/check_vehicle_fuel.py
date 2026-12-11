"""Real app refill/undo/review/reload/export test using a synthetic save."""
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
from test_vehicle_fuel import block, with_raw
from test_vicecity_vehicles import raw_record, free_spot
import featurelib as fl
import garage as g
import vehiclefuel as fuel


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--url', default='http://localhost:3001')
    args = parser.parse_args()
    state = json.load(urlopen(args.url + '/api/state'))
    assert not any(state.get(k) for k in ('localEdit', 'hasSession', 'slots', 'console')), 'Use an empty service'
    assert not state.get('garlic', {}).get('signedIn'), 'Use a signed-out service'
    original = fixture()
    key = g.read(original)['vehicles'][0]['key']
    original = with_raw(original, block(raw_record(original, key), .25, 64))
    prop = next(p['id'] for p in g.read(original)['properties'] if p['kind'] == 'garage' and not p['owned'])
    original, _ = g.apply(original, {'properties': {'give': [prop]}})
    original, _ = g.apply(original, {'add': [{'model': '43779c54', 'spot': free_spot(original)}]})
    with tempfile.TemporaryDirectory() as tmp, sync_playwright() as pw:
        source = Path(tmp) / 'SARC0001'
        source.write_bytes(original)
        browser = pw.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
        page = browser.new_page(viewport={'width': 1440, 'height': 1050})
        errors = []
        page.on('pageerror', lambda e: errors.append(str(e)))
        page.on('dialog', lambda d: d.accept())
        page.route('**/api/models3d', lambda r: r.fulfill(json={'assets': {'base': ''}}))
        page.goto(args.url)
        page.locator('.vc-intro [data-act="open-local-pick"]').click()
        page.locator('[data-local-open]').set_input_files(str(source))
        page.locator('[data-act="tab"][data-tab="garage"]').first.click()
        if page.locator('[data-act="sv3-drop"]').count():
            page.locator('[data-act="sv3-drop"]').click()
        page.locator('#ga-tab-mine').click()
        bar = page.locator('.ga-fuel-bar')
        button = page.locator('[data-act="ga-refuel"]')
        expect(bar).to_contain_text('1 ready to fill')
        expect(bar).to_contain_text('1 skipped')
        button.click()
        expect(button).to_have_text('Undo refill')
        expect(page.locator('#pending')).to_contain_text('not saved yet')
        button.click()
        expect(button).to_have_text('Fill all gas tanks')
        expect(button).to_have_attribute('aria-pressed', 'false')
        button.click()
        page.locator('[data-act="review"]').click()
        expect(page.locator('#pending')).to_contain_text('Fill all gas tanks')
        page.locator('[data-act="review"]').click()
        for width in (1440, 768, 390, 320):
            page.set_viewport_size({'width': width, 'height': 1050 if width > 650 else 844})
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), width
            assert bar.evaluate('e => e.scrollWidth <= e.clientWidth'), width
        page.set_viewport_size({'width': 1440, 'height': 1050})
        # A newly added motorcycle is included even though refill was selected first.
        page.locator('#ga-tab-add').click()
        page.locator('#ga-q').fill('Sanchez')
        page.locator('#ga-models [data-act="ga-add"][data-id="2ef89e46"]').click()
        page.locator('[data-act="save"]').click()
        expect(page.locator('#pending')).to_contain_text('Edits saved on this computer', timeout=20000)
        page.reload(wait_until='domcontentloaded')
        page.locator('[data-act="tab"][data-tab="garage"]').first.click()
        page.locator('#ga-tab-mine').click()
        expect(button).to_have_attribute('aria-pressed', 'true')
        expect(bar).to_contain_text('Fuel will be set to 100%')
        page.locator('[data-act="tab"][data-tab="overview"]').first.click()
        with page.expect_download() as download:
            page.locator('[data-act="local-export"]').first.click()
        dest = Path(tmp) / 'out' / 'SARC0001'
        dest.parent.mkdir()
        download.value.save_as(str(dest))
        result = dest.read_bytes()
        assert g.read(result)['fuel'] == {'ready': 0, 'full': 2, 'skipped': 1}
        before, after = raw_record(original, key), raw_record(result, key)
        off = fuel.inspect(before)[0]
        assert after == before[:off] + fuel.FULL + before[off + 4:]
        bmx = next(c for c in g.read(original)['vehicles'] if c['model'] == '43779c54')
        assert raw_record(original, bmx['key']) == raw_record(result, bmx['key'])
        assert source.read_bytes() == original
        page.locator('[data-act="local-close"]').click()
        page.locator('.vc-intro [data-act="open-local-pick"]').click()
        page.locator('[data-local-open]').set_input_files(str(dest))
        page.locator('[data-act="tab"][data-tab="garage"]').first.click()
        page.locator('#ga-tab-mine').click()
        expect(bar).to_contain_text('2 already full')
        expect(button).to_be_disabled()
        page.locator('[data-act="tab"][data-tab="overview"]').first.click()
        page.locator('[data-act="local-close"]').click()
        expect(page.locator('.vc-intro [data-act="open-local-pick"]')).to_be_visible()
        assert not errors, errors
        browser.close()
    print('PASS: refill, undo, review, 4 widths, add-after-refill, save/reload/export/reopen; depleted car and new bike full, bicycle untouched; no JavaScript errors.')


if __name__ == '__main__':
    main()
