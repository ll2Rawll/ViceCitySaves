"""UI round trip on the upstream synthetic money fixture. Use an EMPTY local service.
.venv/bin/python tools/check_vicecity_roundtrip.py --url http://localhost:3001
No player files, keys, accounts or consoles are used. Creates a synthetic local history entry.
"""
import argparse
import sys
import tempfile
import json
from urllib.request import urlopen
from pathlib import Path
from playwright.sync_api import sync_playwright, expect
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'tests'))
from test_platforms import money_jsav
import money
parser = argparse.ArgumentParser()
parser.add_argument('--url',default='http://localhost:3001')
args = parser.parse_args()
with urlopen(args.url.rstrip('/')+'/api/state') as response:
    state = json.load(response)
assert not any(state.get(key) for key in ['localEdit','console','slots','hasSession']), 'Use an empty local service'
assert not state.get('garlic',{}).get('signedIn'), 'Use a signed-out local service'
(ROOT/'screenshots').mkdir(exist_ok=True)
with tempfile.TemporaryDirectory() as tmp, sync_playwright() as p:
    source = Path(tmp)/'SARC0001'
    source.write_bytes(money_jsav())
    original = source.read_bytes()
    browser = p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
    page = browser.new_page(viewport={'width':1440,'height':1050})
    page.goto(args.url)
    expect(page.locator('.vc-stage')).to_be_visible()
    page.locator('.vc-intro [data-act="open-local-pick"]').click()
    page.locator('[data-local-open]').set_input_files(str(source))
    page.wait_for_selector('#task-money')
    page.evaluate('scrollTo(0,0)')
    page.screenshot(path=str(ROOT/'screenshots/after-hours-editor.png'),full_page=True)
    page.locator('#task-money').click()
    field = page.locator('[data-edit="money"][data-label="Cash, Lucia"]')
    expect(field).to_have_value('500')
    field.fill('750')
    field.press('Tab')
    expect(page.locator('#pending')).to_contain_text('1 change not saved yet')
    page.evaluate('scrollTo(0,0)')
    page.screenshot(path=str(ROOT/'screenshots/after-hours-money.png'),full_page=True)
    page.set_viewport_size({'width':390,'height':844})
    page.wait_for_timeout(250)
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), 'Mobile editor overflow'
    expect(page.locator('[data-act="save"]')).to_be_enabled()
    page.locator('[data-act="save"]').click()
    expect(page.locator('#pending')).to_contain_text('Edits saved on this computer',timeout=15000)
    page.set_viewport_size({'width':1440,'height':1050})
    page.locator('[data-act="tab"][data-tab="overview"]').click()
    with page.expect_download() as export:
        page.locator('[data-act="local-export"]').first.click()
    target=Path(tmp)/'export.dat'
    export.value.save_as(str(target))
    items=money.scan(target.read_bytes())['items']
    assert next(x['value'] for x in items if x['kind']=='cash') == 750
    assert next(x['value'] for x in items if x['kind']=='bank') == 15000
    assert source.read_bytes() == original
    page.locator('[data-act="local-close"]').click()
    expect(page.locator('.vc-stage')).to_be_visible()
    browser.close()
print('PASS: real UI import, edit, pending review, mobile save, export, parsed cash=750 and bank=15000, original fixture unchanged, close.')
