"""Browser import/military-add/save/export with synthetic data. Requires an empty local service."""
import argparse
import json
import sys
import tempfile
from pathlib import Path
from urllib.request import urlopen

from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tests'))
from test_vicecity_vehicles import empty_garage, free_spot, raw_record, BANSHEE
from test_platforms import money_jsav
from test_xboxsave import jsav_like
import synth
import featurelib as fl
import garage as G
import garagearmed
import money as M


def fixture():
    b = empty_garage()
    b, _ = G.apply(b, {'add': [{'model': BANSHEE, 'spot': free_spot(b)}]})
    sections = synth.sections(b)
    money_sections = synth.sections(money_jsav())
    stats = json.loads(sections[M.SEC_STAT])
    root = stats[fl.CODE][fl.key(M.SEC_STAT)]
    base_index = len(root['$0x50983a95'])
    root['$0x50983a95'].append(M.STAT_CHECKING)
    root['$0x97232209'] = {key: {'$content': kind, '$data': [value]} for key, kind, value in (
        ('$0x92f37a48', 'int_array', base_index), ('$0x4d20ff5b', 'int_array', 0),
        ('$0x46be9d78', 'int_array', 0), ('$0x450ce2f0', 'int64_array', 0))}
    sections[M.SEC_STAT] = json.dumps(stats, separators=(',', ':')).encode()
    return jsav_like(list(sections.items()), [(M.SEC_LEDGER, money_sections[M.SEC_LEDGER])])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--url', default='http://localhost:3001')
    args = parser.parse_args()
    with urlopen(args.url + '/api/state') as response:
        state = json.load(response)
    assert not any(state.get(k) for k in ['localEdit', 'console', 'slots', 'hasSession']), 'Use an empty service'
    assert not state.get('garlic', {}).get('signedIn'), 'Use a signed-out service'
    outdir = ROOT / 'screenshots'
    outdir.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp, sync_playwright() as pw:
        original = fixture()
        source = Path(tmp) / 'SARC0001'
        source.write_bytes(original)
        browser = pw.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'])
        page = browser.new_page(viewport={'width': 1440, 'height': 1050})
        page.add_init_script("localStorage.setItem('sg.studio.hd', '0'); localStorage.setItem('sg-3d-quality', 'simple')")
        errors = []
        page.on('pageerror', lambda e: errors.append(str(e)))
        page.on('dialog', lambda d: d.accept())  # confirmations concern only this synthetic test file
        page.goto(args.url)
        page.locator('.vc-intro [data-act="open-local-pick"]').click()
        page.locator('[data-local-open]').set_input_files(str(source))
        page.locator('[data-act="tab"][data-tab="garage"]').first.click()
        if page.locator('[data-act="sv3-drop"]').count():
            page.locator('[data-act="sv3-drop"]').click()
        page.locator('#ga-tab-military').click()
        expect(page.locator('.vc-military-card')).to_have_count(8)
        expect(page.locator('.vc-military-card [data-id="2189d250"]')).to_be_disabled()
        page.locator('#ga-exp').focus()
        page.locator('#ga-exp').press('Space')
        expect(page.locator('#ga-exp')).to_be_checked()
        page.locator('.vc-military-card [data-id="2189d250"]').click()
        page.locator('[data-ga-armed]').check()
        expect(page.locator('#pending')).to_contain_text('not saved yet')
        for width in [1440, 1024, 768, 600, 390, 320]:
            page.set_viewport_size({'width': width, 'height': 1050 if width > 650 else 844})
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), f'Overflow at {width}'
            assert page.locator('.vc-military').evaluate('(e) => e.scrollWidth <= e.clientWidth'), f'Motor pool overflow at {width}'
            if width in [1440, 390]:
                page.locator('.vc-military').screenshot(path=str(outdir / f'military-garage-{width}.png'),
                    style='#pending, #route, [data-edit-nav] { visibility:hidden !important; }')
        page.set_viewport_size({'width': 1440, 'height': 1050})
        page.locator('#ga-tab-merge').click()
        page.locator('[data-act="st-cat"][data-cat="more"]').click()
        page.locator('[data-act="st-exit"][data-to="merge"]').click()
        page.locator('[data-act="pm-tab"][data-tab="wheels"]').click()
        expect(page.locator('.vc-wheel-guide')).to_contain_text('does not write suspension height')
        # Real hosted catalogue, no mocked game assets. Exact hashes verified in its Marshall entry.
        marshall = page.get_by_role('button', name='Browse Marshall wheel parts', exact=True)
        expect(marshall).to_be_enabled(timeout=60000)
        marshall.click()
        expect(page.locator('[data-pm-slot="85be39be"] option[value="d651eac4"]')).to_be_disabled()
        expect(page.locator('[data-pm-slot="5fbd8e4d"] option[value="08eee0a0"]')).to_be_disabled()
        expect(page.locator('[data-act="pm-pick"][data-part="d651eac4"]')).to_be_disabled()
        page.locator('[data-act="pm-pickcar"]').click()
        expect(page.locator('[data-act="pm-tab"][data-tab="wheels"]')).to_have_attribute('aria-selected', 'true')
        marshall.click()
        expect(page.locator('.ge-cams [data-do="left"]')).to_be_enabled(timeout=60000)
        page.locator('.ge-cams [data-do="reset"]').click()
        page.locator('.ge-cams [data-do="out"]').click()
        page.locator('.ge-cams [data-do="out"]').click()
        for width in [1440, 1024, 768, 600, 390, 320]:
            page.set_viewport_size({'width': width, 'height': 1050 if width > 650 else 844})
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), f'Wheel overflow at {width}'
            if width in [1440, 390]:
                page.locator('.ge-grid').screenshot(path=str(outdir / f'wheel-workbench-{width}.png'),
                    style='#pending, #route, [data-edit-nav] { visibility:hidden !important; } .ge-pick, .ge-main, .ge-view { position:static !important; }')
        page.set_viewport_size({'width': 390, 'height': 844})
        page.emulate_media(reduced_motion='reduce')
        page.locator('[data-act="save"]').click()
        expect(page.locator('#pending')).to_contain_text('Edits saved on this computer', timeout=15000)
        page.reload(wait_until='domcontentloaded')
        expect(page.locator('[data-act="local-export"]').first).to_be_visible()
        with page.expect_download() as download:
            page.locator('[data-act="local-export"]').first.click()
        exported = Path(tmp) / 'exported.dat'
        download.value.save_as(str(exported))
        result = exported.read_bytes()
        cars = G.read(result)['vehicles']
        assert len(cars) == 2
        apc, = [c for c in cars if c['model'] == '2189d250']
        raw = raw_record(result, apc['key'])
        assert apc.get('slotModel') and G._record_model(raw) == 0x2189d250
        assert set(garagearmed.ARMED[0x2189d250]['weapons']) <= set(G.record_words(raw))
        banshee, = [c for c in cars if c['model'] == BANSHEE]
        assert not {'d651eac4', '08eee0a0'} & set(banshee['mods']['words'])
        assert {'65930fdf', 'e00aa295'} <= set(banshee['mods']['words'])
        assert source.read_bytes() == original
        # A separate page with 3D disabled checks the honest unavailable-data fallback.
        offline = browser.new_page()
        offline.on('pageerror', lambda e: errors.append(str(e)))
        offline.route('**/api/models3d', lambda r: r.fulfill(json={'assets': {'base': ''}}))
        offline.goto(args.url)
        offline.locator('[data-act="tab"][data-tab="garage"]').first.click()
        offline.locator('#ga-tab-merge').click()
        offline.locator('[data-act="st-cat"][data-cat="more"]').click()
        offline.locator('[data-act="st-exit"][data-to="merge"]').click()
        offline.locator('[data-act="pm-tab"][data-tab="wheels"]').click()
        expect(offline.locator('.mm-empty')).to_contain_text('no wheel parts can be selected')
        offline.close()
        page.locator('[data-act="local-close"]').click()
        expect(page.locator('.vc-stage')).to_be_visible()
        assert not errors, errors
        browser.close()
    print('PASS: eight models, Experimental gate, armed APC and blocked unsupported Marshall wheel selection, both panels at six widths, mobile save, reload and export; original untouched; no JS errors. Not an in-game fitment test.')


if __name__ == '__main__':
    main()
