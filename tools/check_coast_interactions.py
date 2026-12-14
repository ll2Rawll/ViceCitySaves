"""Browser regression for motion and preview-only controls on an empty local editor.

Start a temporary service with a clean SAVEGARAGE_DATA directory. Never point
this test at a live session. No accounts, game data or external models required.
"""
import argparse
import json
import os
import re
import sys
import tempfile
from pathlib import Path
from urllib.parse import urlparse
from urllib.request import urlopen

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / name) for name in ('engine', 'tests', 'tools')]
import check_modshop
import money
import synth
import test_charlooks_157
from test_platforms import money_jsav
from test_xboxsave import jsav_like


def wardrobe_sample():
    sections = synth.sections(money_jsav())
    for key, value in synth.sections(test_charlooks_157.save()).items():
        if key != money.SEC_STAT:
            sections[key] = value
    ledger = sections.pop(money.SEC_LEDGER)
    return jsav_like(list(sections.items()), [(money.SEC_LEDGER, ledger)])


def check_lens(page, selector):
    button = page.locator(selector).first
    button.locator('[data-coast-zoom]').last.click()
    expect(button).to_have_class(re.compile(r'\bis-zoomed\b'))
    image = button.locator('img')
    assert image.evaluate("img => img.style.transform") == 'translate(0%, 0%) scale(2)'
    button.press('ArrowRight')
    assert image.evaluate("img => img.style.transform").startswith('translate(-15%')
    button.press('Enter')


def check(page, url, source, wardrobe):
    loc = page.locator
    page.route('https://**/*', lambda route: route.abort())
    page.route('**/api/models3d', lambda route: route.fulfill(json={'assets': {'base': ''}}))
    page.add_init_script("""
        window.coastRuns = [];
        const animate = Element.prototype.animate;
        Element.prototype.animate = function (...args) {
            const animation = animate.apply(this, args);
            if (animation.id?.startsWith('coast-')) coastRuns.push(animation.id);
            return animation;
        };
    """)
    page.goto(url)
    loc('[data-act="open-local-pick"]:visible').first.click()
    loc('[data-local-open]').set_input_files(str(source))
    expect(loc('#coast-fav-toggle')).to_be_visible()
    loc('#coast-fav-toggle').press('Enter')
    loc('[data-favorite=garage]').press('Space')
    loc('#coast-fav-picker .btn').click()
    loc('#coast-open-garage').press('Enter')
    if loc('[data-act=sv3-drop]').count():
        loc('[data-act=sv3-drop]').first.click()
    expect(loc('#ga-exp')).to_be_attached()
    loc('#ga-tab-builds').click()
    expect(loc('.cb-open')).to_have_count(26)
    loc('.cb-open').first.press('Enter')
    loc('.cb-compare').click()
    expect(loc('.cb-pane:visible')).to_have_count(2)
    check_lens(page, '.cb-photo')
    page.keyboard.press('ArrowRight')
    expect(loc('.cb-pane select').first).to_have_value('0')
    expect(loc('.cb-pane select').last).to_have_value('2')
    assert loc('.coast-builds tbody tr').count() > 1
    page.keyboard.press('Escape')
    expect(loc('.cb-open').first).to_be_focused()
    expect(loc('[data-act=street-choose]').first).to_be_disabled()

    loc('#tab-stats').press('Enter')
    expect(loc('#panel')).to_have_attribute('aria-labelledby', 'tab-stats')
    loc('[data-tab=overview]').first.click()
    loc('[data-act=local-close]').click()
    loc('[data-act="open-local-pick"]:visible').first.click()
    loc('[data-local-open]').set_input_files(str(wardrobe))
    expect(loc('#coast-open-garage')).to_be_visible()
    loc('[data-act=tab][data-tab=wardrobe]').first.click()
    if loc('[data-act=sv3-drop]').count():
        loc('[data-act=sv3-drop]').first.click()
    loc('#wd-tab-outfits').click()
    loc('[data-act=wd-ofview][data-v=afterhours]').click()
    for character in ('jason', 'lucia'):
        loc(f'.wd3-who-card[data-who={character}]').click()
        expect(loc('.coast-inspect')).to_have_count(20)
        loc('.coast-inspect').first.press('Enter')
        loc('.coast-compare').click()
        expect(loc('.coast-looks figure:visible')).to_have_count(2)
        check_lens(page, '.coast-look-art')
        page.keyboard.press('ArrowLeft')
        labels = loc('.ah-card h5').all_text_contents()
        expect(loc('.coast-looks figure:visible b')).to_have_text([labels[0], labels[-1]])
        page.keyboard.press('Escape')
        expect(loc('.coast-inspect').first).to_be_focused()
        expect(loc('.ah-card.is-selected,.ah-card.is-added')).to_have_count(0)

    page.wait_for_function("coastRuns.includes('coast-panel') && coastRuns.includes('coast-travel')")
    page.emulate_media(reduced_motion='reduce')
    expect(loc('html')).to_have_attribute('data-motion', 'off')
    expect(loc('.coast-tracer')).to_have_count(0)
    page.evaluate('coastRuns.length = 0')
    loc('#tab-garage').click()
    loc('#tab-money').click()
    expect(loc('#panel')).to_have_attribute('aria-labelledby', 'tab-money')
    page.evaluate('new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)))')
    assert page.evaluate('coastRuns') == []
    expect(loc('#pending')).to_be_hidden()
    loc('[data-tab=overview]').first.click()
    expect(loc('#coast-open-garage')).to_be_visible()
    loc('[data-act=local-close]').click()


def check_picker_during_detection(browser, url, source):
    """Finish the VODKA probe while the system file chooser owns the original input."""
    for use_ps5 in (False, True):
        with browser.new_context(reduced_motion='reduce') as context:
            page = context.new_page()
            page.set_default_timeout(10000)
            pending = []

            def windows_state(route):
                state = route.fetch().json()
                state['xboxCloud'] = {'supported': True}
                route.fulfill(json=state)

            page.route('https://**/*', lambda route: route.abort())
            page.route('**/api/state*', windows_state)
            page.route('**/api/vodka/status', lambda route: pending.append(route))
            page.goto(url)
            if use_ps5:
                page.locator('[data-sgpm-choice="playstation"]').click()
                page.locator('.vc-open-save[data-act="open-local-pick"]').click()
            else:
                page.locator('.sgpm-local[data-act="open-local-pick"]').click()
            with page.expect_file_chooser() as prompt:
                page.locator('input[data-local-open]').first.evaluate('input => input.click()')
            chooser = prompt.value
            assert len(pending) == 1
            pending.pop().fulfill(json={'supported': True, 'folders': [], 'running': False})
            expect(page.locator('[data-act="vodka-pick"]')).to_have_count(1)
            if not use_ps5:
                expect(page.locator('.sgpm-vodka .tf-machine')).to_be_visible()
            assert chooser.element.evaluate('input => input.isConnected')
            chooser.set_files(str(source))
            expect(page.locator('#task-money')).to_be_visible()
            with page.expect_response('**/api/local-close') as closed:
                page.locator('[data-act=local-close]').click()
            assert closed.value.ok
            page.unroute_all(behavior='wait')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--url', default='http://localhost:3001')
    url = parser.parse_args().url.rstrip('/')
    assert urlparse(url).hostname in {'127.0.0.1', 'localhost', '::1'}
    with urlopen(url + '/api/state') as response:
        state = json.load(response)
    assert not any(state.get(k) for k in ('slots', 'hasSession', 'localEdit', 'console')), 'Use an empty service'
    with tempfile.TemporaryDirectory() as tmp, sync_playwright() as pw:
        source = Path(tmp) / 'SARC0001'
        wardrobe = Path(tmp) / "SARC0002"
        original = check_modshop.fixture()
        looks = wardrobe_sample()
        wardrobe.write_bytes(looks)
        source.write_bytes(original)
        browser = pw.chromium.launch(executable_path=os.environ.get('SG_CHROMIUM', '/usr/bin/chromium'))
        check_picker_during_detection(browser, url, source)
        page = browser.new_page(viewport={'width': 1440, 'height': 990}, reduced_motion='no-preference')
        page.set_default_timeout(10000)
        errors = []
        page.on('pageerror', lambda e: errors.append(str(e)))
        check(page, url, source, wardrobe)
        assert not errors, errors
        assert source.read_bytes() == original and wardrobe.read_bytes() == looks
        browser.close()
    print('PASS: file picker during VODKA detection, favourites, tab motion, car and outfit comparisons, zoom, focus, reduced motion and intact source.')


if __name__ == '__main__':
    main()
