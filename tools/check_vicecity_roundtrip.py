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
    page.emulate_media(reduced_motion='reduce')
    errors = []
    page.on('pageerror', lambda error: errors.append(str(error)))
    page.goto(args.url)
    expect(page.locator('.vc-stage')).to_be_visible()
    page.locator('.vc-intro [data-act="open-local-pick"]').click()
    page.locator('[data-local-open]').set_input_files(str(source))
    page.wait_for_selector('#task-money')
    if page.locator('[data-act="sv3-drop"]').count():
        page.locator('[data-act="sv3-drop"]').click()
    page.evaluate('scrollTo(0,0)')
    page.screenshot(path=str(ROOT/'screenshots/after-hours-editor.png'),full_page=True)
    page.locator('#task-money').click()
    field = page.locator('[data-edit="money"][data-label="Cash, Lucia"]')
    expect(field).to_have_value('500')
    field.fill('725')
    field.press('Tab')
    page.locator('[data-act="pending-more"]').click()
    expect(page.locator('#pending-tools')).to_be_visible()
    page.locator('#pending [data-act="discard"]').click()
    expect(page.locator('#pending')).to_be_hidden()
    expect(field).to_have_value('500')
    field.fill('750')
    field.press('Tab')
    expect(page.locator('#pending')).to_contain_text('1 change not saved yet')
    expect(page.locator('#pending-tools')).to_be_hidden()
    page.locator('[data-act="review"]').click()
    expect(page.locator('#pending .review')).to_contain_text('Cash, Lucia')
    expect(page.locator('#pending .review')).to_contain_text('750')
    page.locator('[data-act="review"]').click()
    more = page.locator('[data-act="pending-more"]')
    more.focus()
    more.press('Enter')
    expect(more).to_have_attribute('aria-expanded', 'true')
    expect(page.locator('#pending-tools')).to_contain_text('Saving keeps an edited copy')
    page.locator('#pending [data-act="discard"]').focus()
    page.keyboard.press('Escape')
    expect(more).to_be_focused()
    expect(page.locator('#pending-tools')).to_be_hidden()
    # Short windows must leave the editor usable with its save controls visible.
    for width, height in [(1440,900),(1024,720),(768,720),(390,844),(320,640)]:
        page.set_viewport_size({'width':width,'height':height})
        page.evaluate('scrollTo(0,0)')
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), width
        expect(page.locator('#pending [data-act="save"]')).to_be_in_viewport()
        expect(page.locator('#pending [data-act="review"]')).to_be_in_viewport()
        bar = page.locator('#pending').bounding_box()
        assert bar['height'] < height * .22, (width, bar)
        if width < 1100:
            route = page.locator('#route')
            dock = route.bounding_box()
            if width <= 620:
                # The six steps wrap into the document header at this breakpoint.
                assert route.evaluate("el => getComputedStyle(el).position") == 'static'
                assert dock['y'] + dock['height'] <= bar['y'] + 1, (width, bar, dock)
            else:
                assert bar['y'] + bar['height'] <= dock['y'] + 1, (width, bar, dock)
                assert dock['height'] < height * .1, (width, dock)
        if width <= 980:
            assert page.locator('.edit-nav').bounding_box()['height'] < height * .2, width
        page.screenshot(path=str(ROOT/f'screenshots/compact-editor-{width}.png'))
    page.set_viewport_size({'width':1440,'height':1050})
    page.evaluate('scrollTo(0,0)')
    page.screenshot(path=str(ROOT/'screenshots/after-hours-money.png'),full_page=True)
    page.set_viewport_size({'width':390,'height':844})
    page.wait_for_timeout(250)
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), 'Mobile editor overflow'
    expect(page.locator('[data-act="save"]')).to_be_enabled()
    page.locator('[data-act="save"]').click()
    expect(page.locator('#pending')).to_contain_text('Edits saved on this computer',timeout=15000)
    for width in [390,320]:
        page.set_viewport_size({'width':width,'height':844})
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), width
        expect(page.locator('#pending [data-act="local-export"]')).to_be_in_viewport()
        expect(page.locator('#pending [data-act="local-return"]')).to_be_in_viewport()
    # A completed job must not add an old "saved" badge beneath a fresh unsaved edit.
    field.fill('800')
    field.press('Tab')
    expect(page.locator('#pending')).to_contain_text('1 change not saved yet')
    expect(page.locator('#pending .job-line')).to_have_count(0)
    more.click()
    page.locator('#pending [data-act="discard"]').click()
    expect(field).to_have_value('750')
    expect(page.locator('#pending-tools')).to_be_hidden()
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
    assert not errors, errors
print('PASS: import, compact layout at five widths, keyboard More/Escape, discard, review, mobile save/export, parsed cash=750 and bank=15000, original unchanged, close; no browser errors.')
