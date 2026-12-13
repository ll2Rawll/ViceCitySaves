"""Read-only Coast UI checks. Start an empty local app, then run:
.venv/bin/python tools/check_vicecity_ui.py --url http://localhost:3001
Requires playwright and installed Chromium. Does not connect to consoles or change saves.
"""
from itertools import combinations
from pathlib import Path
import argparse
import shutil
from playwright.sync_api import sync_playwright, expect


def expect_scene(page, scene):
    image = 'bay' if scene == 'sunset' else scene
    expect(page.locator('html')).to_have_attribute('data-scene', scene)
    expect(page.locator('[data-coast-scene][aria-pressed=true]')).to_have_attribute('data-coast-scene', scene)
    art = page.locator('img.coast-bay:not(.coast-previous)')
    expect(art).to_have_attribute('src', f'coast/{image}.webp')
    art.evaluate('img => img.decode()')


def choose_motion(page, mode, key):
    motion = page.locator('#coast-motion')
    page.evaluate('coastEffects.length = 0')
    motion.press('Enter')
    expect(motion).to_have_attribute('aria-expanded', 'true')
    expect(page.locator('[data-coast-mode][aria-pressed=true]')).to_be_focused()
    duration = page.evaluate("coastEffects.find(a => a.name === 'coast-options')?.duration || 0")
    page.keyboard.press(key)
    option = page.locator(f'[data-coast-mode="{mode}"]')
    expect(option).to_be_focused()
    page.keyboard.press('Enter')
    expect(page.locator('html')).to_have_attribute('data-motion', mode)
    expect(option).to_have_attribute('aria-pressed', 'true')
    expect(option).to_be_hidden()
    expect(motion).to_be_focused()
    return duration


def check_motion(page):
    root = page.locator('html')
    motion = page.locator('#coast-motion')
    expect(root).to_have_attribute('data-motion', 'full')
    expect_scene(page, 'sunset')
    page.locator('[data-coast-scene=midnight]').click()
    expect_scene(page, 'midnight')
    assert page.evaluate("coastEffects.some(a => a.name === 'coast-scene')")

    full = choose_motion(page, 'subtle', 'ArrowRight')
    expect(page.locator('.coast-previous')).to_have_count(0)
    page.reload()
    expect(root).to_have_attribute('data-motion', 'subtle')
    expect_scene(page, 'midnight')
    # A live OS override must win without overwriting the user's preference.
    page.emulate_media(reduced_motion='reduce')
    expect(root).to_have_attribute('data-motion', 'off')
    page.reload()
    expect(root).to_have_attribute('data-motion', 'off')
    motion.press('Enter')
    expect(page.locator('#coast-reduced')).to_be_visible()
    page.keyboard.press('Escape')
    expect(motion).to_be_focused()
    page.locator('[data-coast-scene=daybreak]').press('Enter')
    expect_scene(page, 'daybreak')
    assert page.evaluate('coastEffects') == []
    page.emulate_media(reduced_motion='no-preference')
    expect(root).to_have_attribute('data-motion', 'subtle')

    subtle = choose_motion(page, 'off', 'End')
    assert 0 < subtle < full, (subtle, full)
    page.reload()
    expect(root).to_have_attribute('data-motion', 'off')
    assert page.evaluate("getComputedStyle(document.documentElement).getPropertyValue('--sg-motion').trim()") == '0'
    expect_scene(page, 'daybreak')
    page.locator('[data-coast-scene=sunset]').click()
    expect_scene(page, 'sunset')
    page.locator('[data-vc-feature=garage]').click()
    expect(page.locator('.vc-feature-dialog')).to_be_visible()
    page.keyboard.press('Escape')
    expect(page.locator('[data-vc-feature=garage]')).to_be_focused()
    assert page.evaluate('coastEffects') == []
    off = choose_motion(page, 'full', 'Home')
    assert off == 0


parser = argparse.ArgumentParser()
parser.add_argument('--url', default='http://localhost:3001')
parser.add_argument('--out', type=Path, default=Path(__file__).resolve().parents[1] / 'screenshots')
args = parser.parse_args()
out = args.out
out.mkdir(parents=True, exist_ok=True)
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=shutil.which('chromium'), args=['--no-sandbox'])
    page = browser.new_page(viewport={'width':1440, 'height':1100}, reduced_motion='no-preference')
    errors = []
    page.on('pageerror', lambda e: errors.append(str(e)))
    # Returning users of v1 also get the requested dark redesign.
    page.add_init_script("localStorage.setItem('vicecitysaves-appearance','light')")
    page.add_init_script("""
        // Record even short effects that finish between Playwright assertions.
        window.coastEffects = [];
        const animate = Element.prototype.animate;
        Element.prototype.animate = function(...args) {
          const animation = animate.apply(this, args);
          coastEffects.push({name: this.id || animation.id, duration: animation.effect.getTiming().duration});
          return animation;
        };
        document.addEventListener('animationstart', event => {
          if (event.animationName.startsWith('coast-') && event.target.getAnimations()
              .some(a => a.animationName === event.animationName && a.effect.getTiming().duration > 1)) {
            coastEffects.push({name: event.animationName});
          }
        }, true);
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
        controls = ['.brand', '#find-pill', '#coast-sound', '#coast-motion', '#cv-pill',
                    '#ap-pill', '#help-pill', '#support-pill', '#vip-pill', '.lang']
        boxes = [page.locator(s).bounding_box() for s in controls]
        assert all(boxes), (width, boxes)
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
    expect(page.locator('#find-list')).to_contain_text('Garage')
    assert page.evaluate('coastNotes') == 2
    page.keyboard.press('Escape')
    page.keyboard.press('Escape')
    speaker.click()
    page.reload()
    expect(speaker).to_have_attribute('aria-pressed', 'false')
    page.locator('#find-pill').click()
    page.keyboard.press('Escape')
    page.keyboard.press('Escape')
    page.set_viewport_size({'width': 320, 'height': 844})
    page.locator('#coast-motion').click()
    expect(page.locator('#coast-options')).to_be_in_viewport(ratio=1)
    page.keyboard.press('Escape')
    page.set_viewport_size({'width': 1440, 'height': 1100})
    assert page.evaluate('coastNotes') == 0
    speaker.click()
    assert page.evaluate('coastNotes') == 2
    # A queued scroll from bringing the toolbar into view can arrive after
    # the menu opens. A subsequent actual change of scroll position closes it.
    page.locator('#coast-motion').click()
    page.evaluate("window.dispatchEvent(new Event('scroll'))")
    expect(page.locator('#coast-options')).to_be_visible()
    page.evaluate("scrollBy({top:80, behavior:'instant'})")
    expect(page.locator('#coast-options')).to_be_hidden()
    page.evaluate("scrollTo({top:0, behavior:'instant'})")
    check_motion(page)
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
    for topic in ['Garage', 'Wardrobe and gear', 'Money', 'World', 'Completion']:
        page.locator(f'[data-find-topic="{topic}"]').click()
        expect(page.locator('#find-q')).to_have_value(topic)
        expect(page.locator('#find-q')).to_be_focused()
        expect(page.locator('#find-list [aria-selected=true]')).to_contain_text(topic)
    page.keyboard.press('ArrowDown')
    expect(page.locator('#find-q')).to_be_focused()
    expect(page.locator('#find-q')).to_have_attribute('aria-activedescendant', 'find-o1')
    expect(page.locator('#find-o1')).to_have_attribute('aria-selected', 'true')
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
    expect(page.locator('html')).to_have_attribute('data-motion', 'off')
    assert page.evaluate('coastEffects') == []
    # Missing browser APIs should not disable scene selection or the picker.
    page.add_init_script("window.AudioContext = window.webkitAudioContext = undefined")
    page.reload()
    expect(speaker).to_be_hidden()
    page.evaluate('delete Element.prototype.animate')
    page.emulate_media(reduced_motion='no-preference')
    expect(page.locator('html')).to_have_attribute('data-motion', 'full')
    page.locator('[data-coast-scene=daybreak]').click()
    expect_scene(page, 'daybreak')
    page.locator('.vc-open-save').click()
    expect(page.locator('[data-local-open]')).to_be_attached()
    assert not errors, errors
    browser.close()
print('PASS: six widths; header and dock geometry; dark default; seven capability dialogs; progressive connection; keyboard search; Help; Credits; real picker; sound, mute persistence and fallback; all scenes and motion modes; live reduced motion; no JS exceptions.')
