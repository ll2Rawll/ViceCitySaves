"""Exercise the real custom-ammo controls and save/export flow using synthetic data."""
import argparse
import json
import sys
import tempfile
from pathlib import Path
from urllib.request import urlopen

from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / name) for name in ('engine', 'tests')]
from test_custom_ammo import fixture, rows, change, assert_only_counts


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--url', default='http://localhost:3001')
    args = parser.parse_args()
    state = json.load(urlopen(args.url + '/api/state'))
    assert not any(state.get(k) for k in ('localEdit', 'console', 'slots', 'hasSession')), 'Use an empty service'
    with tempfile.TemporaryDirectory() as tmp, sync_playwright() as pw:
        original = fixture()
        source = Path(tmp) / 'SARC0001'
        source.write_bytes(original)
        browser = pw.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
        page = browser.new_page(viewport={'width': 1440, 'height': 1050}, reduced_motion='reduce')
        errors, patches = [], []
        page.on('pageerror', lambda e: errors.append(str(e)))
        page.on('dialog', lambda d: d.accept())
        page.on('request', lambda r: patches.append(r.post_data_json) if r.url.endswith('/api/patch') else None)
        page.goto(args.url)
        page.locator('.vc-intro [data-act="open-local-pick"]').click()
        page.locator('[data-local-open]').set_input_files(str(source))
        ammo_tab = page.locator('[data-act="tab"][data-tab="ammo"]').first
        ammo_tab.click()
        if page.locator('[data-act="sv3-drop"]').count():
            page.locator('[data-act="sv3-drop"]').click()
        lucia = page.locator('input[data-edit="ammo"][data-key="0:2"]')
        jason = page.locator('input[data-edit="ammo"][data-key="1:2"]')
        switch = page.locator('[data-ammo-custom="0:2"]')
        expect(lucia).to_have_attribute('max', '100')
        expect(switch).not_to_be_checked()
        switch.focus()
        switch.press('Space')
        expect(lucia).to_have_attribute('max', '9999')
        lucia.fill('4321')
        page.locator('[data-act="tab"][data-tab="money"]').first.click()
        ammo_tab.click()
        expect(switch).to_be_checked()
        expect(lucia).to_have_value('4321')
        for invalid in ('10000', '1.5', '0', '-1'):
            lucia.fill(invalid)
            expect(lucia).to_have_attribute('aria-invalid', 'true')
        lucia.fill('9999')
        expect(lucia).to_have_attribute('aria-invalid', 'false')
        switch.locator('..').click()
        expect(lucia).to_have_value('100')
        expect(lucia).to_have_attribute('max', '100')
        switch.locator('..').click()
        lucia.fill('9999')
        lucia.locator('xpath=ancestor::div[contains(@class,"field")]').get_by_role('button', name='Full', exact=True).click()
        expect(lucia).to_have_value('100')
        page.locator('[data-act="mg3-ammo-all"]').click()
        for inv, idx, full in ((0, 2, 100), (0, 3, 300), (1, 2, 100), (1, 3, 80)):
            expect(page.locator(f'input[data-edit="ammo"][data-key="{inv}:{idx}"]')).to_have_value(str(full))
        expect(page.locator('input[data-edit="ammo"][data-key="1:4"]')).to_have_value('2')
        lucia.fill('4321')
        page.locator('[data-ammo-custom="1:2"]').locator('..').click()
        jason.fill('9999')
        page.locator('[data-act="review"]').click()
        expect(page.locator('#pending')).to_contain_text('4,321')
        expect(page.locator('#pending')).to_contain_text('9,999')
        page.locator('[data-act="review"]').click()
        for width in (1440, 1024, 768, 390, 320):
            page.set_viewport_size({'width': width, 'height': 1050 if width > 650 else 844})
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), width
            assert page.locator('.mg3-ammo').evaluate_all('(cards) => cards.every(e => e.scrollWidth <= e.clientWidth)'), width
            if width in (1440, 390):
                (ROOT / 'screenshots').mkdir(exist_ok=True)
                page.screenshot(path=str(ROOT / 'screenshots' / f'custom-ammo-{width}.png'), full_page=True)
        page.set_viewport_size({'width': 1440, 'height': 1050})
        page.locator('[data-act="save"]').click()
        expect(page.locator('#pending')).to_contain_text('Edits saved on this computer', timeout=20000)
        assert [ch['newValue'] for ch in patches[-1]['ammo'] if ch.get('custom') and ch['newValue'] > 300] == [4321, 9999]
        page.reload(wait_until='domcontentloaded')
        ammo_tab.click()
        expect(lucia).to_have_value('4321')
        expect(switch).to_be_checked()
        expect(jason).to_have_value('9999')
        expect(page.locator('[data-ammo-custom="1:2"]')).to_be_checked()
        page.locator('[data-act="tab"][data-tab="overview"]').first.click()
        with page.expect_download() as download:
            page.locator('[data-act="local-export"]').first.click()
        dest = Path(tmp) / 'exported' / 'SARC0001'
        dest.parent.mkdir()
        download.value.save_as(str(dest))
        result = dest.read_bytes()
        assert_only_counts(original, result, patches[-1]['ammo'])
        assert source.read_bytes() == original
        page.locator('[data-act="local-close"]').click()
        page.locator('.vc-intro [data-act="open-local-pick"]').click()
        page.locator('[data-local-open]').set_input_files(str(dest))
        ammo_tab.click()
        expect(lucia).to_have_value('4321')
        expect(switch).to_be_checked()
        expect(lucia).to_have_attribute('max', '9999')
        expect(jason).to_have_value('9999')
        # An above-cap baseline can be brought back to Full without leaving custom amounts behind.
        switch.locator('..').click()
        expect(lucia).to_have_value('100')
        page.locator('[data-act="save"]').click()
        expect(page.locator('#pending')).to_contain_text('Edits saved on this computer', timeout=20000)
        assert patches[-1]['ammo'][0]['newValue'] == 100 and not patches[-1]['ammo'][0].get('custom')
        page.locator('[data-act="tab"][data-tab="overview"]').first.click()
        page.locator('[data-act="local-close"]').click()
        expect(page.locator('.vc-intro [data-act="open-local-pick"]')).to_be_visible()
        assert not errors, errors
        browser.close()
    print('PASS: custom switches, validation, normal refill, review, 5 widths, save/reload/export/reopen, return to Full; original and unrelated values preserved; no JS errors. Gameplay clamping is not bypassed.')


if __name__ == '__main__':
    main()
