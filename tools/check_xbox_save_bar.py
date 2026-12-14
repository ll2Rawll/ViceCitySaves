#!/usr/bin/env python3
"""Real editor/save/send UI using synthetic Xbox storage; no account or external writes."""
import json
import shutil
import sys
import threading
from http.server import ThreadingHTTPServer
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from playwright.sync_api import sync_playwright, expect

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'tests'),str(ROOT/'engine')]
import test_xbox_save_153 as T
import xbox_cloud.controller as controller


def main():
    fixture=T.Base();fixture.setUp()
    server=None
    out=ROOT/'build_out'/'xbox-save-bar';out.mkdir(parents=True,exist_ok=True)
    try:
        slot,save=fixture.open()
        server=ThreadingHTTPServer(('127.0.0.1',0),T.app.H)
        threading.Thread(target=server.serve_forever,daemon=True).start()
        url=f'http://127.0.0.1:{server.server_port}'
        with patch.object(controller,'os',SimpleNamespace(name='nt')),sync_playwright() as p:
            browser=p.chromium.launch(executable_path=shutil.which('chromium'),headless=True)
            page=browser.new_page(viewport={'width':1440,'height':1000},reduced_motion='reduce')
            errors=[];page.on('pageerror',lambda err:errors.append(str(err)))
            page.add_init_script("localStorage.setItem('save-garage-platform','xbox')")
            page.add_init_script("""window.confirmations = [];
                document.addEventListener('vc-save-confirmed', () => {
                    const card = document.querySelector('#passed .vm-card');
                    window.confirmations.push({
                        heading: card.querySelector('strong').textContent,
                        place: card.querySelector('.vm-info').textContent,
                        visible: !card.parentNode.hidden,
                        motion: card.getAnimations({subtree:true}).map(a => a.animationName)
                    });
                });""")
            page.goto(url,wait_until='domcontentloaded')
            page.locator('[data-xbox-ack]').check()
            page.evaluate("window.SGXboxFlow.go('edit')")
            page.locator('[data-act="tab"][data-tab="money"]').first.click()
            page.locator('.change-save > summary').click()
            page.locator(f'[data-act="slot"][data-file="{slot["file"]}"]').click()
            amount=page.locator('input[data-edit="money"]').first
            expect(amount).to_be_visible()
            reminder=page.locator('.mg3-card:has(.cell.changed) .mg3-wait').first
            amount.fill('4321')
            expect(reminder).to_be_visible()
            bar=page.locator('#pending')
            send=bar.get_by_role('button',name='Send to Xbox',exact=True)
            expect(bar.get_by_role('button',name='Save edits to this save')).to_be_visible()
            expect(send).to_have_count(0)
            # A refused save must never turn into a send-ready bubble.
            page.route('**/api/patch',lambda route:route.fulfill(status=400,content_type='application/json',body='{"error":"bad_request","code":"bad_request"}'))
            bar.locator('[data-act="save"]').click()
            expect(bar.locator('.pb-line')).to_be_visible()
            expect(reminder).to_be_visible()
            expect(send).to_have_count(0)
            assert page.evaluate('confirmations') == [], 'A failed patch must never signal success'
            expect(page.locator('#passed')).to_be_hidden()
            page.unroute('**/api/patch')
            page.emulate_media(reduced_motion='no-preference')
            bar.locator('[data-act="save"]').click()
            expect(bar).to_contain_text('Edits saved on this computer',timeout=20000)
            expect(send).to_be_enabled()
            expect(reminder).to_be_hidden()
            first, = page.evaluate('confirmations')
            assert first['visible'] and first['heading'] == 'Edits saved'
            assert first['place'] == 'On this computer' and 'vm-draw' in first['motion']
            # The card cannot prevent sending the save, even while it is arriving.
            assert send.evaluate("""b => {
                const r = b.getBoundingClientRect();
                return b.contains(document.elementFromPoint(r.x+r.width/2, r.y+r.height/2));
            }""")
            page.keyboard.press('Escape')
            expect(page.locator('#passed')).to_be_hidden()
            page.emulate_media(reduced_motion='reduce')
            expect(page.locator('#main [data-xbox-action="send-edits"]')).to_have_count(0)
            expect(page.locator('.sgxb-editor-send')).to_have_count(0)
            for tab in ('overview','ammo','money'):
                page.locator(f'[data-act="tab"][data-tab="{tab}"]').first.click()
                expect(send).to_be_visible()
                expect(page.get_by_role('button',name='Send to Xbox',exact=True)).to_have_count(1)
            for width in (390,768,1024,1440,1920):
                page.set_viewport_size({'width':width,'height':1000})
                expect(send).to_be_visible()
                page.wait_for_timeout(250)
                assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'),width
                if width in (390,1440):page.screenshot(path=str(out/f'saved-{width}.png'),full_page=True)
            page.set_viewport_size({'width':1440,'height':1000})
            # Editing again returns the same bubble to Save edits.
            amount=page.locator('input[data-edit="money"]').first
            amount.fill('4322')
            expect(reminder).to_be_visible()
            expect(send).to_have_count(0)
            bar.locator('[data-act="save"]').click()
            expect(send).to_be_enabled(timeout=20000)
            expect(reminder).to_be_hidden()
            first, second = page.evaluate('confirmations')
            assert second['visible'] and second['motion'] == [] and second['place'] == first['place']
            # The existing confirmation and full upload/read-back path still run.
            page.once('dialog',lambda dialog:dialog.dismiss())
            send.click()
            assert fixture.c.storage.writes==[]
            expect(send).to_be_enabled()
            page.once('dialog',lambda dialog:dialog.accept())
            send.click()
            expect(page.get_by_text('Cloud upload completed and verified after releasing the upload lock.',exact=True)).to_be_visible(timeout=30000)
            assert fixture.c.storage.writes==[save['container']],fixture.c.storage.writes
            atom=next(a['atom'] for a in fixture.c.storage.entries[save['container']]['atoms'] if a['name']==T.X.BLOB_DATA)
            decoded,_=T.X.decode(fixture.c.storage.objects[atom],T.KEYS)
            assert any(x['kind']=='cash' and x['value']==4322 for x in T.app.money.scan(decoded)['items'])
            page.evaluate("window.SGXboxFlow.go('edit')")
            expect(bar.get_by_role('button',name='Send to Xbox',exact=True)).to_have_count(0)
            assert not errors,errors
            browser.close()
        report={'realSaveAndSyntheticCloudSend':True,'failedSaveHasNoSend':True,
                'oneButtonInSavedBubble':True,'noPageBottomButton':True,
                'editingAgainReturnsToSave':True,'cancelDoesNotUpload':True,
                'completedSendRemovesButton':True,'widths':[390,768,1024,1440,1920],
                'physical_console_tested':False}
        (out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
        print(json.dumps(report))
    finally:
        if server:server.shutdown();server.server_close()
        fixture.tearDown()

if __name__=='__main__':main()
