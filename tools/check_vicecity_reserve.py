"""Real browser import/edit/save/export check with a synthetic Premium save, never player data.
Run against an EMPTY local service: .venv/bin/python tools/check_vicecity_reserve.py
"""
import argparse
import json
import sys
import tempfile
from pathlib import Path
from urllib.request import urlopen

from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tests'))
from test_vicecity_reserve import premium
from test_money_pending import ledger_pending, item_of
from test_xboxsave import jsav_like
import money as M
import synth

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
    sections = synth.sections(premium())
    original = jsav_like([(k, v) for k, v in sections.items() if k != M.SEC_LEDGER], [(M.SEC_LEDGER, sections[M.SEC_LEDGER])])
    source = Path(tmp) / 'SARC0001'
    source.write_bytes(original)
    browser = pw.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
    page = browser.new_page(viewport={'width': 1440, 'height': 1050})
    errors = []
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.goto(args.url)
    page.locator('.vc-intro [data-act="open-local-pick"]').click()
    page.locator('[data-local-open]').set_input_files(str(source))
    page.locator('#task-money').click()
    total = page.locator('#vc-reserve-total')
    expect(total).to_have_value('2,000,000')
    # Invalid entries never stage an edit; custom amounts get a complete, exact preview.
    for value in ['', '-1', '50000001', '1.5', 'abc']:
        total.fill(value)
        expect(page.locator('[data-act="reserve-apply"]')).to_be_disabled()
    total.fill('7,350,000')
    expect(page.locator('.vc-reserve-receipt')).to_contain_text('$1,350,000')
    expect(page.locator('.vc-reserve-receipt')).to_contain_text('6 payments × $1,000,000')
    total.press('Enter')
    expect(page.locator('#pending')).to_contain_text('1 change not saved yet')
    expect(page.locator('[data-edit="money"][data-label="BuckMe pending"]')).to_have_count(0)
    page.locator('[data-act="reserve-undo"]').click()
    expect(total).to_have_value('2,000,000')
    expect(page.locator('[data-edit="money"][data-label="Bank account"]')).to_be_visible()
    page.locator('[data-act="reserve-preset"][data-total="50000000"]').click()
    expect(page.locator('.vc-reserve-receipt')).to_contain_text('48 payments × $1,000,000')
    page.locator('[data-act="reserve-apply"]').click()
    for width in [1440, 1024, 768, 600, 390, 320]:
        page.set_viewport_size({'width': width, 'height': 1050 if width > 650 else 844})
        page.locator('.vc-reserve').scroll_into_view_if_needed()
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), f'Overflow at {width}'
        assert page.locator('.vc-reserve').evaluate('(e) => e.scrollWidth <= e.clientWidth'), f'Reserve overflow at {width}'
        if width in [1440, 390]:
            # Component capture: hide floating app chrome only while taking this screenshot.
            page.locator('.vc-reserve').screenshot(path=str(outdir / f'buckme-reserve-{width}.png'),
                style='#pending, #route, [data-edit-nav] { visibility:hidden !important; }')
    page.emulate_media(reduced_motion='reduce')
    page.set_viewport_size({'width': 390, 'height': 844})
    page.locator('[data-act="save"]').click()
    expect(page.locator('#pending')).to_contain_text('Edits saved on this computer', timeout=15000)
    page.reload()
    # The saved atomic request survives reload; changing it still starts from the original save.
    page.locator('[data-act="tab"][data-tab="money"]').first.click()
    expect(total).to_have_value('50,000,000')
    page.set_viewport_size({'width': 1440, 'height': 1050})
    page.locator('[data-act="tab"][data-tab="overview"]').click()
    with page.expect_download() as download:
        page.locator('[data-act="local-export"]').first.click()
    exported = Path(tmp) / 'exported.dat'
    download.value.save_as(str(exported))
    result = exported.read_bytes()
    assert item_of(result, 'bank')['value'] == item_of(result, 'bank')['max'] == 2000000
    assert item_of(result, 'pending')['value'] == 48000000
    active = [e for e in ledger_pending(result) if M._is_pending_active(e)]
    assert len(active) == 48 and all(e[M.K_DELTA] == 1000000 for e in active)
    assert M.scan(result)['stats'][10:12] == [50000000, 50000000]
    assert source.read_bytes() == original
    page.locator('[data-act="local-close"]').click()
    expect(page.locator('.vc-stage')).to_be_visible()
    assert not errors, errors
    browser.close()
print('PASS: invalid/custom amounts, undo, $50m selection, six widths, reduced motion, mobile save, reload, export parsed as $2m + 48 × $1m; original untouched; no JS errors.')
