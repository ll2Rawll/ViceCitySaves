"""Render interface sounds in Chromium without a server, player files or a sound device.

Run .venv/bin/python tools/check_coast_audio.py with Playwright and Chromium installed.
"""
from math import log10
from pathlib import Path
import shutil

from playwright.sync_api import sync_playwright

SCRIPT = Path(__file__).resolve().parents[1] / 'ui/coast/coast.js'
CONTROLS = """<!doctype html><html lang=en>
<button id=coast-motion></button><div hidden id=coast-options><h2></h2><p></p></div>
<button id=coast-sound>Sound</button><button id=open data-act=find-open>Open</button>
<button id=tab role=tab>Tab</button><button id=scene data-coast-scene=midnight>Scene</button>
<details class=qa open><summary id=close>Close</summary></details><button id=save data-act=save>Save</button>
<input type=search><button id=disabled aria-disabled=true role=tab>Disabled</button>
"""
# Run the actual graph in a real Web Audio renderer with a frozen clock until startRendering.
OFFLINE = """
  window.AudioContext = class extends OfflineAudioContext {
    constructor() { super(2, 48000, 48000); window.mix = this; }
    get state() { return 'running'; }
  };
  window.starts = 0;
  for (const type of [OscillatorNode, AudioBufferSourceNode]) {
    const start = type.prototype.start;
    type.prototype.start = function(...args) { starts++; return start.apply(this, args); };
  }
"""
PEAKS = """
  async () => {
    const rendered = await mix.startRendering();
    const channels = [rendered.getChannelData(0), rendered.getChannelData(1)];
    function peak(from, to) {
      let level = 0;
      for (const ch of channels)
        for (const s of ch.subarray(from * 48000, to * 48000)) level = Math.max(level, Math.abs(s));
      return level;
    }
    return [peak(0, 1), peak(.28, .34), peak(.63, 1), peak(.02, 1)];
  }
"""
SAVE = "document.dispatchEvent(new CustomEvent('vc-save-confirmed'))"


def fresh(page):
    page.goto('http://feedback.test/')
    page.add_script_tag(path=SCRIPT)


def check(page):
    page.route('http://feedback.test/', lambda route: route.fulfill(content_type='text/html', body=CONTROLS))
    page.add_init_script(OFFLINE)
    for kind in ['open', 'tab', 'scene', 'close', 'save']:
        fresh(page)
        page.locator('#' + kind).press('Enter')
        if kind == 'save':
            assert page.evaluate('!!window.mix && starts === 0'), 'save gesture must unlock silently'
            page.evaluate(SAVE)
            count = page.evaluate('starts')
            page.evaluate(SAVE)
            assert page.evaluate('starts') == count
        peak, check_mark, tail, _ = page.evaluate(PEAKS)
        assert .01 < peak < .065 and tail == 0, (kind, peak, tail)
        if kind == 'save':
            assert check_mark > .01
        print(f'{kind:>6}  {20 * log10(peak):.1f} dBFS peak')

    fresh(page)
    page.locator('#open').hover()
    page.locator('#disabled').press('Enter')
    page.locator('input').press_sequentially('garage')
    page.evaluate("document.querySelector('#tab').click()")
    page.evaluate(SAVE)
    assert not page.evaluate('!!window.mix'), 'no audio before a trusted action'
    page.locator('#save').click()
    page.evaluate(SAVE)
    page.locator('#coast-sound').click()
    assert page.evaluate(PEAKS)[3] == 0, 'mute must stop the pending check chord'
    fresh(page)
    page.locator('#open').click()
    page.locator('#save').click()
    page.evaluate(SAVE)
    assert not page.evaluate('!!window.mix'), 'muted after reload'
    page.locator('#coast-sound').click()
    assert page.evaluate('starts > 0'), 'trusted unmute previews the sound'
    page.evaluate("""Object.defineProperty(document, 'hidden', {value:true});
                     document.dispatchEvent(new Event('visibilitychange'));""")
    page.evaluate(SAVE)
    assert page.evaluate(PEAKS)[3] == 0, 'hidden pages must remain silent'


if __name__ == '__main__':
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=shutil.which('chromium'), args=['--no-sandbox'])
        page = browser.new_page()
        errors = []
        page.on('pageerror', lambda e: errors.append(str(e)))
        check(page)
        assert not errors, errors
        browser.close()
    print('PASS: levels, check timing, decay, duplicate suppression, trusted gestures, mute and visibility.')
