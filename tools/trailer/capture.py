"""Capture the real editor with synthetic fixtures for the public trailer.

Requires an empty, signed-out loopback service at port 3001. Never opens a
player save. Captures and demo containers stay in ignored build_out/.
"""
import json
from pathlib import Path
import sys
from urllib.request import urlopen
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT/'engine'), str(ROOT/'tests'), str(ROOT/'tools')]
from check_vicecity_vehicles import fixture
from test_platforms import money_jsav
from test_xboxsave import jsav_like
import test_outfits as outfits_fixture
import synth
import money

OUT = ROOT/'build_out/trailer/captures'
OUT.mkdir(parents=True, exist_ok=True)
URL = 'http://127.0.0.1:3001'


def main():
    state = json.load(urlopen(URL+'/api/state'))
    assert not any(state.get(k) for k in ('localEdit','console','slots','hasSession'))
    assert not state.get('garlic',{}).get('signedIn')
    errors = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path='/usr/bin/chromium', args=['--no-sandbox'])
        page = browser.new_page(viewport={'width':1280,'height':960}, device_scale_factor=2)
        page.on('pageerror', lambda e: errors.append(str(e)))
        page.on('dialog', lambda d:d.accept())
        page.goto(URL)
        expect(page.locator('.vc-stage')).to_be_visible()

        def shot(name):
            page.evaluate('document.fonts.ready')
            page.locator('img').evaluate_all("els=>Promise.all(els.filter(i=>i.complete||i.getBoundingClientRect().top<innerHeight).map(i=>{i.loading='eager';return i.decode().catch(()=>{})}))")
            page.screenshot(path=str(OUT/(name+'.png')))
            print('captured', name, flush=True)

        def open_demo(name, data):
            path = OUT/name/'SARC0001'; path.parent.mkdir(exist_ok=True); path.write_bytes(data)
            page.locator('.vc-intro [data-act="open-local-pick"]').click()
            page.locator('[data-local-open]').set_input_files(str(path))
            expect(page.locator('#task-money')).to_be_visible()

        def close_demo():
            if page.get_by_role('button',name='All tasks',exact=True).count():
                page.get_by_role('button',name='All tasks',exact=True).click()
            page.locator('[data-act="local-close"]').click()
            expect(page.locator('.vc-stage')).to_be_visible()

        shot('home')
        open_demo('garage-demo', fixture())
        shot('workspace')
        page.locator('[data-act="tab"][data-tab="garage"]').first.click()
        if page.locator('[data-act="sv3-drop"]').count():
            page.locator('[data-act="sv3-drop"]').click()
        page.locator('#ga-tab-builds').click()
        expect(page.locator('.street-card')).to_have_count(26)
        page.locator('.street-hero').evaluate('(e)=>scrollTo(0,e.getBoundingClientRect().top+scrollY-24)')
        shot('builds')
        page.locator('#ga-exp').focus(); page.locator('#ga-exp').press('Space')
        page.locator('[data-act="street-choose"][data-build="emerus"]').click()
        expect(page.locator('[data-act="vsh-add"]')).to_be_enabled(timeout=20000)
        shot('garage-review')
        page.locator('[data-act="vsh-add"]').click()
        page.locator('#pending').scroll_into_view_if_needed()
        shot('pending')
        page.locator('[data-act="save"]').click()
        expect(page.locator('#pending')).to_contain_text('Edits saved on this computer',timeout=20000)
        shot('saved')
        page.locator('[data-act="tab"][data-tab="overview"]').first.click()
        page.evaluate('scrollTo(0,0)'); shot('export')
        close_demo()

        open_demo('money-demo', money_jsav())
        page.locator('#task-money').click()
        page.locator('[data-edit="money"][data-label="Cash, Lucia"]').evaluate("e=>e.scrollIntoView({block:'center'})")
        shot('money-before')
        page.get_by_role('region',name='Cash, Lucia',exact=True).screenshot(path=str(OUT/'cash-before.png'))
        field=page.locator('[data-edit="money"][data-label="Cash, Lucia"]')
        field.fill('12500'); field.press('Tab')
        expect(page.locator('#pending')).to_contain_text('1 change not saved yet')
        field.evaluate("e=>e.scrollIntoView({block:'center'})")
        shot('money-after')
        page.get_by_role('region',name='Cash, Lucia',exact=True).screenshot(path=str(OUT/'cash-after.png'))
        page.locator('[data-act="save"]').click()
        expect(page.locator('#pending')).to_contain_text('Edits saved on this computer',timeout=20000)
        close_demo()

        clothing=synth.sections(outfits_fixture.save())
        bank=synth.sections(money_jsav())
        clothing[money.SEC_STAT]=bank[money.SEC_STAT]
        demo=jsav_like(list(clothing.items()), [(money.SEC_LEDGER,bank[money.SEC_LEDGER])])
        money.scan(demo)
        open_demo('outfit-demo', demo)
        page.locator('[data-act="tab"][data-tab="wardrobe"]').first.click()
        page.locator('[data-act="wd-sub"][data-sub="outfits"]').click()
        page.locator('[data-act="wd-ofview"][data-v="afterhours"]').click()
        expect(page.locator('.ah-card')).to_have_count(20)
        page.locator('.ah-heading').evaluate('(e)=>scrollTo(0,e.getBoundingClientRect().top+scrollY-24)')
        shot('outfits')
        close_demo()
        browser.close()
    assert not errors, errors
    (OUT/'capture-report.json').write_text(json.dumps({'synthetic_only':True,'browser_errors':errors},indent=2)+'\n')


if __name__=='__main__':
    main()
