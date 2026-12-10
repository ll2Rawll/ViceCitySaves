"""Layout regression checks using synthetic data and simulated console states.
Requires an empty local app. No console or account connections are made.
"""
import argparse
import copy
import json
import sys
import tempfile
from pathlib import Path
from urllib.request import urlopen
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tests'))
from test_platforms import money_jsav

parser = argparse.ArgumentParser()
parser.add_argument('--url', default='http://localhost:3001')
args = parser.parse_args()
with urlopen(args.url + '/api/state') as response:
    base = json.load(response)
assert not any(base.get(k) for k in ['localEdit', 'console', 'slots', 'hasSession'])
out = ROOT / 'screenshots'
out.mkdir(exist_ok=True)

def geometry(page, name):
    for width in [1440, 1024, 768, 390, 320]:
        page.set_viewport_size({'width':width, 'height':1000})
        page.wait_for_timeout(100)
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), (name, width)
        assert page.locator('main').inner_text().strip(), name
    page.set_viewport_size({'width':1440, 'height':1000})

with sync_playwright() as pw, tempfile.TemporaryDirectory() as tmp:
    browser = pw.chromium.launch(executable_path='/usr/bin/chromium')
    errors = []
    page = browser.new_page(viewport={'width':1440, 'height':1000})
    page.on('pageerror', lambda e: errors.append(str(e)))
    source = Path(tmp) / 'SARC0001'
    source.write_bytes(money_jsav())
    page.goto(args.url)
    page.locator('.vc-intro [data-act="open-local-pick"]').click()
    page.locator('[data-local-open]').set_input_files(str(source))
    page.locator('#task-money').click()
    tabs = page.locator('.sections [data-tab]').evaluate_all('(els)=>els.map(e=>e.dataset.tab)')
    page.locator('#tab-money').focus()
    page.keyboard.press('ArrowDown')
    expect(page.locator('#tab-ammo')).to_be_focused()
    page.keyboard.press('End')
    expect(page.locator('.sections [role=tab]').last).to_be_focused()
    for tab in tabs:
        page.locator(f'#tab-{tab}').click()
        expect(page.locator(f'#tab-{tab}')).to_have_attribute('aria-selected','true')
        expect(page.locator('#panel')).to_have_attribute('aria-labelledby', f'tab-{tab}')
        page.wait_for_timeout(300)
        geometry(page, tab)
        print('Checked editor:', tab, flush=True)
    page.locator('[data-tab="overview"]').click()
    page.locator('[data-act="local-close"]').click()
    for view in ['help','credits']:
        page.locator(f'.foot [data-view="{view}"]').first.click()
        expect(page.locator('body')).to_have_attribute('data-vc-view',view)
        geometry(page, view)
    page.goto(args.url + '/#usage')
    expect(page.locator('body')).to_have_attribute('data-vc-view','usage')
    geometry(page, 'usage')
    page.close()
    # Render PS5 transfer steps from bounded mock state, never invoking their actions.
    scenarios = {
      'signin': {'console':{'host':'192.0.2.1','name':'Layout fixture'}, 'garlic':{'signedIn':False}},
      'pair': {'console':{'host':'192.0.2.1','name':'Layout fixture'}, 'garlic':{'signedIn':True}},
      'download': {'console':{'host':'192.0.2.1','name':'Layout fixture'}, 'garlic':{'signedIn':True}, 'paired':True},
      'send': {'console':{'host':'192.0.2.1','name':'Layout fixture'}, 'garlic':{'signedIn':True}, 'paired':True, 'hasSession':True, 'job':{'kind':'upload','status':'done'}},
      'platform': {'xboxCloud':{'supported':True}},
    }
    for name, patch in scenarios.items():
        context = browser.new_context(viewport={'width':1440,'height':1000})
        state = copy.deepcopy(base)
        for key, value in patch.items():
            if isinstance(value, dict): state[key] = {**(state.get(key) or {}), **value}
            else: state[key] = value
        context.route('**/api/state', lambda route: route.fulfill(json=state))
        # These are rendering checks, so all writes and external traffic are blocked.
        context.route('**/*', lambda route: route.abort() if route.request.method != 'GET' or not route.request.url.startswith(args.url) else route.fallback())
        page = context.new_page()
        page.on('pageerror', lambda e: errors.append(str(e)))
        page.goto(args.url)
        if name == 'send': page.locator('.step[data-view="send"]').click()
        expect(page.locator('main h1')).to_be_visible()
        expect(page.locator('body')).to_have_attribute('data-vc-view', 'connect' if name == 'platform' else name)
        geometry(page, name)
        page.screenshot(path=str(out/f'studio-{name}.png'),full_page=True)
        if name == 'platform':
            page.locator('[data-sgpm-choice="xbox"]').click()
            expect(page.locator('body')).to_have_attribute('data-vc-view','xbox-connect')
            geometry(page, 'xbox-connect')
            page.locator('[data-xbox-ack]').check()
            for step in ['signin','download','operations','send']:
                page.locator(f'.step[data-xbox-go="{step}"]').click()
                expect(page.locator('body')).to_have_attribute('data-vc-view', 'xbox-' + step)
                geometry(page, 'xbox-' + step)
        print('Checked workflow:', name, flush=True)
        context.close()
    assert not errors, errors
    browser.close()
print(f'PASS: {len(tabs)} editor sections, Help, Credits, PS5 transfer pages, platform choice and Xbox transfer pages at five widths; no JS errors.')
