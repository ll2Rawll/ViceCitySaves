"""Real app Studio coverage, layout, undo/redo and export on synthetic vehicles."""
import argparse
import json
import sys
import tempfile
from pathlib import Path
from urllib.request import urlopen

from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / name) for name in ('engine', 'tests', 'tools')]
from check_vicecity_vehicles import fixture as base_fixture
from test_vicecity_vehicles import free_spot, raw_record, BANSHEE
from test_vehicle_fuel import block, with_raw
from test_vehicle_underglow import assert_glow
import garage as g


def fixture():
    b = base_fixture()
    first = g.read(b)['vehicles'][0]
    b = with_raw(b, block(raw_record(b, first['key']), .25, 64))
    for model in ('2ef89e46', '2189d250'):
        b, _ = g.apply(b, {'experimental': True, 'add': [{'model': model, 'spot': free_spot(b)}]})
    return b


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--url', default='http://localhost:3001')
    p.add_argument('--assets', type=Path)
    args = p.parse_args()
    state = json.load(urlopen(args.url + '/api/state'))
    assert not any(state.get(k) for k in ('slots', 'hasSession', 'localEdit', 'console')), 'Use an empty service'
    with tempfile.TemporaryDirectory() as tmp, sync_playwright() as pw:
        original = fixture()
        source = Path(tmp) / 'SARC0001'
        source.write_bytes(original)
        browser = pw.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'])
        page = browser.new_page(viewport={'width': 1440, 'height': 1000}, reduced_motion='reduce')
        errors, edits = [], []
        page.on('pageerror', lambda e: errors.append(str(e)))
        page.on('dialog', lambda d: d.accept())
        page.on('request', lambda r: edits.append(r.post_data_json) if r.url.endswith('/api/patch') else None)
        if args.assets:
            # Use the cached geometry, configurations and part lists for the three cars. The full
            # 3D manifest includes thousands of unrelated outfits and can time out over CDP.
            manifest = json.loads((args.assets / 'manifest.json').read_bytes())
            fixture_manifest = {
                'format': manifest['format'], 'mod_slots': manifest['mod_slots'],
                'vehicles': {key: manifest['vehicles'][key] for key in (BANSHEE, '2ef89e46', '2189d250')},
            }

            for vehicle in fixture_manifest['vehicles'].values():
                # Model caches may contain only the parts needed for a specific configuration.
                vehicle['pieces'] = {k: v for k, v in vehicle['pieces'].items() if (args.assets / v['file']).is_file()}
            page.add_init_script("localStorage.setItem('sg.studio.hd', '0'); localStorage.setItem('sg-3d-quality', 'simple')")

            def asset(route):
                rel = route.request.url.split('/assets3d/', 1)[-1].split('?', 1)[0]
                path = args.assets.resolve() / rel
                if rel == 'manifest.json':
                    route.fulfill(json=fixture_manifest, headers={'Access-Control-Allow-Origin': '*'})
                elif path.is_file():
                    route.fulfill(path=path, content_type='application/json' if path.suffix == '.json' else 'model/gltf-binary', headers={'Access-Control-Allow-Origin': '*'})
                else:
                    # Optional assets such as thumbnails and HD tiers are absent in smaller caches.
                    route.fulfill(status=404, headers={'Access-Control-Allow-Origin': '*'})
            page.route('https://savegarage.dev/assets3d/**', asset)
        page.goto(args.url)
        page.locator('.vc-intro [data-act="open-local-pick"]').click()
        page.locator('[data-local-open]').set_input_files(str(source))
        garage_tab = page.locator('[data-act="tab"][data-tab="garage"]').first
        garage_tab.click()
        if page.locator('[data-act="sv3-drop"]').count():
            page.locator('[data-act="sv3-drop"]').click()
        expect(page.locator('#ga-tab-builds')).to_be_visible()
        expect(page.locator('#ga-tab-military')).to_be_visible()
        expect(page.locator('#ga-tab-trunks')).to_be_visible()
        page.locator('#ga-exp').focus()
        page.locator('#ga-exp').press('Space')
        page.locator('[data-act="ga-refuel"]').click()
        page.locator('#ga-tab-merge').click()
        expect(page.locator('.st')).to_be_visible()
        expect(page.locator('.st-car')).to_have_count(3)
        expect(page.locator('[data-act="ge-3d"][data-do="left"]')).to_be_enabled(timeout=90000)
        canvas = page.locator('.st-stage .m3d-canvas')
        expect(canvas).to_be_visible()
        page.locator('[data-act="ge-3d"][data-do="left"]').click()
        page.locator('[data-act="ge-3d"][data-do="reset"]').click()
        page.locator('[data-act="st-tips-ok"]').click()
        expect(page.locator('[data-st-gq]')).to_be_visible()
        expect(page.locator('.st-save[data-act="save"]')).to_be_enabled()
        # Every original and new section remains available in the compact layout.
        expected = ['view', 'car', 'presets', 'paint', 'wheels', 'body', 'lights', 'interior', 'plate', 'trunk', 'merge', 'more']
        assert page.locator('.st-rail-b').evaluate_all('(es) => es.map(e => e.dataset.cat)') == expected
        slots = set()
        for category in expected:
            page.locator(f'.st-rail-b[data-act="st-cat"][data-cat="{category}"]').click()
            expect(page.locator(f'.st-rail-b[data-act="st-cat"][data-cat="{category}"]')).to_have_attribute('aria-pressed', 'true')
            if category == 'view':
                expect(page.locator('.st-view-card')).to_be_visible()
            slots.update(page.locator('.st-row[data-slot]').evaluate_all('(es) => es.map(e => e.dataset.slot)'))
        assert {'spoiler', 'bonnet', 'livery', 'rims', 'light_tint_front'} <= slots, slots
        page.locator('[data-act="st-cat"][data-cat="car"]').click()
        settings = page.locator('.vc-view-settings')
        settings.locator('summary').click()
        settings.locator('[data-cat="view"]').click()
        expect(page.locator('.st-view-card select').first).to_be_visible()
        page.locator('[data-act="st-cat"][data-cat="body"]').click()
        page.locator('[data-act="st-open"][data-slot="spoiler"]').click()
        choices = page.locator('[data-act="st-pick"]:not(.is-on):not(:disabled)')
        expect(choices.first).to_be_enabled()
        choices.first.click()
        expect(page.locator('[data-act="st-undo"]').first).to_be_enabled()
        page.locator('[data-act="st-undo"]').first.click()
        expect(page.locator('[data-act="st-redo"]')).to_be_enabled()
        page.locator('[data-act="st-redo"]').click()
        search = page.locator('[data-st-owned-q]')
        search.fill('no matching vehicle')
        expect(page.locator('[data-st-empty]')).to_be_visible()
        search.fill('Sanchez')
        expect(page.locator('.st-car:visible')).to_have_count(1)
        page.locator('.st-car:visible').click()
        page.locator('[data-act="st-cat"][data-cat="lights"]').click()
        glow = page.locator('[data-ga-glow]')
        glow.check()
        expect(glow).to_be_checked()
        page.locator('[data-act="st-undo"]').first.click()
        expect(glow).not_to_be_checked()
        page.locator('[data-act="st-redo"]').click()
        expect(glow).to_be_checked()
        # The HQ import and Discover panels use the second renderer, including on a machine
        # without an HQ pack. A round trip must retain the filter, staged edits and undo stack.
        page.locator('.st-top [data-act="st-hq-open"]').click()
        expect(page.locator('[data-st-imp] [role="dialog"]')).to_be_visible()
        page.locator('[data-st-imp] [data-act="st-hq-close"]').first.click()
        page.locator('.st-gbar [data-cat="discover"]').click()
        if page.locator('[data-st-ask]').is_visible():
            page.locator('[data-st-ask] [data-act="st-hq-later"]').first.click()
        expect(page.locator('.st-rail-b[data-cat="discover"]')).to_have_attribute('aria-pressed', 'true')
        expect(search).to_have_value('Sanchez')
        expect(page.locator('.st-car:visible')).to_have_count(1)
        page.locator('.st-rail-b[data-cat="lights"]').click()
        expect(glow).to_be_checked()
        page.locator('[data-act="st-undo"]').first.click()
        expect(glow).not_to_be_checked()
        page.locator('[data-act="st-redo"]').click()
        expect(glow).to_be_checked()
        search.fill('APC')
        page.locator('.st-car:visible').click()
        page.locator('[data-act="st-cat"][data-cat="lights"]').click()
        page.locator('[data-ga-glow]').check()
        if args.assets and not (args.assets / 'garage' / '2189d250' / 'body.glb').is_file():
            # When a model cannot load, the last car must not be displayed under the new label.
            expect(page.locator('.st-msg.is-err')).to_be_visible(timeout=30000)
            expect(canvas).to_be_hidden()
        search.fill('')
        expect(page.locator('.st-car:visible')).to_have_count(3)
        for width, height in ((1920, 1080), (1440, 900), (1280, 720), (1024, 768), (768, 1024), (390, 844), (320, 740)):
            page.set_viewport_size({'width': width, 'height': height})
            # The live WebGL canvas resizes on the next animation frame.
            page.evaluate('new Promise(done => requestAnimationFrame(() => requestAnimationFrame(() => done(true))))')
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), width
            for selector in ('.st', '.st-top', '.st-strip', '.st-panel'):
                scroll, client = page.locator(selector).evaluate('e => [e.scrollWidth, e.clientWidth]')
                assert scroll <= client + 1, (width, selector, scroll, client)
            expect(page.get_by_role('button', name='Done', exact=True)).to_be_in_viewport()
            expect(page.locator('[data-ga-glow]')).to_be_visible()
            if width in (1440, 390):
                page.screenshot(path=str(ROOT / 'screenshots' / f'modshop-{width}.png'))
        page.set_viewport_size({'width': 1440, 'height': 1000})
        page.get_by_role('button', name='Done', exact=True).click()
        expect(page.locator('.st')).to_have_count(0)
        page.locator('[data-act="review"]').click()
        expect(page.locator('#pending')).to_contain_text('Purple underglow')
        expect(page.locator('#pending')).to_contain_text('Fill all gas tanks')
        page.locator('[data-act="review"]').click()
        page.locator('[data-act="save"]').click()
        expect(page.locator('#pending')).to_contain_text('Edits saved on this computer', timeout=30000)
        assert edits[-1]['garage']['refuelAll'] is True and len(edits[-1]['garage']['underglow']) == 2
        assert edits[-1]['garage']['mods']
        page.reload(wait_until='domcontentloaded')
        garage_tab.click()
        page.locator('#ga-tab-merge').click()
        expect(page.locator('.st')).to_be_visible()
        page.get_by_role('button', name='Done', exact=True).click()
        page.locator('[data-act="tab"][data-tab="overview"]').first.click()
        with page.expect_download() as download:
            page.locator('[data-act="local-export"]').first.click()
        out = Path(tmp) / 'exported' / 'SARC0001'
        out.parent.mkdir()
        download.value.save_as(str(out))
        result = out.read_bytes()
        cars = g.read(result)
        assert cars['fuel'] == {'ready': 0, 'full': 3, 'skipped': 0}
        for model in ('2ef89e46', '2189d250'):
            assert_glow(result, next(c for c in cars['vehicles'] if c['model'] == model))
        assert source.read_bytes() == original
        page.locator('[data-act="local-close"]').click()
        expect(page.locator('.vc-intro [data-act="open-local-pick"]')).to_be_visible()
        assert not errors, errors
        browser.close()
    print('PASS: twelve Studio sections, HQ import dialog and Discover, real 3D view, parts, search, underglow on bike/military, undo/redo, seven sizes, save/reload/export; fuel full and original unchanged.')


if __name__ == '__main__':
    main()
