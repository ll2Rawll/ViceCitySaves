"""Read-only UI smoke checks. Start the app separately with no active save, then run
.venv/bin/python tools/check_vicecity_ui.py. Requires playwright and Chromium.
Snapshots are written to ignored screenshots/. No console or external service is changed.
"""
from pathlib import Path
import argparse
import shutil
from playwright.sync_api import sync_playwright, expect

parser = argparse.ArgumentParser()
parser.add_argument('--url', default='http://localhost:3000')
args = parser.parse_args()
out = Path(__file__).resolve().parents[1] / 'screenshots'
out.mkdir(exist_ok=True)
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=shutil.which('chromium'), args=['--no-sandbox'])
    page = browser.new_page(viewport={'width':1440, 'height':1000})
    errors = []
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.goto(args.url)
    expect(page.locator('.vc-hero')).to_be_visible()
    for width in [1440, 1024, 768, 390, 320]:
        page.set_viewport_size({'width':width,'height':1000 if width>860 else 844})
        page.evaluate('scrollTo(0,0)')
        page.evaluate('() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)))')
        page.wait_for_timeout(200)
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), f'Overflow at {width}'
        expect(page.locator('[data-act="discover"]')).to_be_enabled()
        if width in [1440,390]:
            page.screenshot(path=str(out / ('desktop.png' if width==1440 else 'mobile.png')),full_page=True)
        # Header controls must not overlap at phone sizes.
        if width <= 860:
            boxes = [page.locator(s).bounding_box() for s in ['.brand','#find-pill','#help-pill','button[data-vc-theme]']]
            for a,b in zip(boxes,boxes[1:]):
                assert a['x']+a['width'] <= b['x']+1, (width,a,b)
    page.set_viewport_size({'width':1440,'height':1000})
    page.locator('button[data-vc-theme]').click()
    expect(page.locator('html')).to_have_attribute('data-vc-theme','dark')
    page.reload()
    expect(page.locator('html')).to_have_attribute('data-vc-theme','dark')
    page.wait_for_selector('.vc-hero')
    page.screenshot(path=str(out/'dark.png'),full_page=True)
    page.locator('button[data-vc-theme]').click()
    page.locator('[data-vc-capabilities]').click()
    expect(page.locator('.caps')).to_have_attribute('open','')
    page.locator('#find-pill').click()
    page.locator('#find-q').fill('garage')
    expect(page.locator('#find-list')).to_contain_text('Garage')
    page.keyboard.press('Escape')  # first Escape clears the query
    page.keyboard.press('Escape')  # second closes the search
    expect(page.locator('#find-dialog')).not_to_be_visible()
    page.locator('#help-pill').click()
    expect(page.locator('body')).to_have_attribute('data-vc-view','help')
    page.locator('.foot [data-view="credits"]').click()
    expect(page.locator('main')).to_contain_text('Based on Save Garage by NotHGM (https://github.com/NotHGM/save-garage)')
    expect(page.locator('.vc-attribution')).to_be_visible()
    page.locator('.step[data-view="connect"]').click()
    page.locator('[data-act="open-local-pick"]').first.click()
    expect(page.locator('[data-local-open]')).to_be_attached()
    expect(page.locator('[data-keep="localPick"]')).to_have_attribute('open','')
    page.emulate_media(reduced_motion='reduce')
    assert page.evaluate('getComputedStyle(document.documentElement).scrollBehavior') == 'auto'
    assert not errors, errors
    browser.close()
print('PASS: five viewport widths, header layout, theme persistence, capabilities, search, Help, Credits, local picker, reduced motion, no JS exceptions.')
