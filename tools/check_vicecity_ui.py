"""Read-only Coast UI checks. Start an empty local app, then run:
.venv/bin/python tools/check_vicecity_ui.py --url http://localhost:3001
Requires playwright and installed Chromium. Does not connect to consoles or change saves.
"""
from itertools import combinations
from pathlib import Path
import argparse
import shutil
from playwright.sync_api import sync_playwright, expect

parser = argparse.ArgumentParser()
parser.add_argument('--url', default='http://localhost:3001')
args = parser.parse_args()
out = Path(__file__).resolve().parents[1] / 'screenshots'
out.mkdir(exist_ok=True)
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=shutil.which('chromium'), args=['--no-sandbox'])
    page = browser.new_page(viewport={'width':1440, 'height':1100})
    errors = []
    page.on('pageerror', lambda e: errors.append(str(e)))
    # Returning users of v1 also get the requested dark redesign.
    page.add_init_script("localStorage.setItem('vicecitysaves-appearance','light')")
    page.add_init_script("""
        window.coastNotes = 0;
        const start = OscillatorNode.prototype.start;
        OscillatorNode.prototype.start = function(...args) {
          window.coastNotes++;
          return start.apply(this, args);
        };
    """)
    page.goto(args.url)
    expect(page.locator('.vc-stage')).to_be_visible()
    expect(page.locator('html')).to_have_attribute('data-vc-theme','dark')
    expect(page).to_have_title('ViceCitySaves — Save Studio')
    for width in [1440, 1024, 768, 600, 390, 320]:
        page.set_viewport_size({'width':width,'height':1100 if width>860 else 844})
        page.evaluate('scrollTo(0,0)')
        page.wait_for_timeout(250)
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), f'Overflow at {width}'
        boxes = [page.locator(s).bounding_box() for s in ['.brand','#find-pill','#coast-sound','#cv-pill','#ap-pill','#help-pill','#support-pill','#vip-pill','.lang']]
        for a,b in combinations(boxes, 2):
            assert any(a[axis]+a[dim] <= b[axis]+1 or b[axis]+b[dim] <= a[axis]+1
                       for axis,dim in [('x','width'), ('y','height')]), (width,a,b)
        dock = page.locator('.vc-home-dock').bounding_box()
        assert dock['x'] >= 0 and dock['x']+dock['width'] <= width
        assert dock['y'] >= 0 and dock['y']+dock['height'] <= page.viewport_size['height']
        if width in [1440,390]:
            page.screenshot(path=str(out / ('after-hours-local-desktop.png' if width==1440 else 'after-hours-local-mobile.png')),full_page=True)
    page.set_viewport_size({'width':1440,'height':1100})
    # Real, trusted gestures create Web Audio tones. A hover or idle refresh cannot.
    speaker = page.locator('#coast-sound')
    expect(speaker).to_have_attribute('aria-pressed', 'true')
    page.locator('#find-pill').hover()
    assert page.evaluate('coastNotes') == 0
    page.locator('#find-pill').click()
    page.locator('#find-q').fill('garage')
    assert page.evaluate('coastNotes') == 2
    page.keyboard.press('Escape')
    page.keyboard.press('Escape')
    speaker.click()
    page.reload()
    expect(speaker).to_have_attribute('aria-pressed', 'false')
    page.locator('#find-pill').click()
    page.keyboard.press('Escape')
    page.keyboard.press('Escape')
    assert page.evaluate('coastNotes') == 0
    speaker.click()
    assert page.evaluate('coastNotes') == 2
    # Details remain genuinely progressive and all seven capability dialogs work.
    expect(page.locator('#vc-connect')).not_to_be_visible()
    page.locator('.vc-intro [data-vc-connect]').click()
    expect(page.locator('#vc-connect')).to_be_visible()
    expect(page.locator('[data-act="discover"]')).to_be_enabled()
    page.locator('#vc-connect > summary').click()
    for feature in ['garage','wardrobe','world','money','weapons','completion','recovery']:
        page.locator(f'[data-vc-feature="{feature}"]').click()
        expect(page.locator('.vc-feature-dialog')).to_be_visible()
        assert page.locator('.vc-feature-dialog li').count() == 3
        page.keyboard.press('Escape')
        expect(page.locator('.vc-feature-dialog')).not_to_be_visible()
    page.locator('.vc-explore [data-vc-capabilities]').click()
    expect(page.locator('.caps')).to_have_attribute('open','')
    page.locator('#find-pill').click()
    page.locator('#find-q').fill('garage')
    expect(page.locator('#find-list')).to_contain_text('Garage')
    page.keyboard.press('Escape')
    page.keyboard.press('Escape')
    expect(page.locator('#find-dialog')).not_to_be_visible()
    page.locator('#help-pill').click()
    expect(page.locator('body')).to_have_attribute('data-vc-view','help')
    page.locator('.foot [data-view="credits"]').click()
    expect(page.locator('main')).to_contain_text('Based on Save Garage by NotHGM (https://github.com/NotHGM/save-garage)')
    expect(page.locator('.vc-attribution')).to_be_visible()
    page.locator('.step[data-view="connect"]').click()
    page.locator('[data-vc-feature="garage"]').click()
    page.locator('[data-vc-dialog-start]').click()
    expect(page.locator('[data-local-open]')).to_be_attached()
    expect(page.locator('[data-keep="localPick"]')).to_have_attribute('open','')
    page.emulate_media(reduced_motion='reduce')
    assert page.evaluate('getComputedStyle(document.documentElement).scrollBehavior') == 'auto'
    page.reload()
    expect(page.locator('.coast-hero')).to_be_visible()
    assert not page.evaluate("document.getAnimations().some(a => a.animationName?.startsWith('coast-') && a.effect.getTiming().duration > 1)")
    # A device without Web Audio should still open the same controls.
    page.add_init_script("window.AudioContext = window.webkitAudioContext = undefined")
    page.reload()
    expect(speaker).to_be_hidden()
    page.locator('.vc-open-save').click()
    expect(page.locator('[data-local-open]')).to_be_attached()
    assert not errors, errors
    browser.close()
print('PASS: six widths; header and dock geometry; dark default; seven capability dialogs; progressive connection; search; Help; Credits; real picker; sound, mute persistence and fallback; reduced motion; no JS exceptions.')
