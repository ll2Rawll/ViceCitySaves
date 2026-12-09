from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import threading
import shutil
from playwright.sync_api import sync_playwright, expect
ROOT=Path(__file__).resolve().parents[2]
(ROOT/'screenshots').mkdir(exist_ok=True)
fragment=(ROOT/'design/night-service/study.html').read_text()
html='<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>ViceCitySaves — Night Service design study</title><style>body{margin:0;padding:0;background:#22241f;--foreground:#d1d2c8}button,input,select{font:inherit}</style>'+fragment+'</html>'
class StudyHandler(BaseHTTPRequestHandler):
 def do_GET(self):
  data=html.encode();self.send_response(200);self.send_header('Content-Type','text/html; charset=utf-8');self.send_header('Content-Length',str(len(data)));self.end_headers();self.wfile.write(data)
 def log_message(self,*args):pass
server=ThreadingHTTPServer(('127.0.0.1',0),StudyHandler)
threading.Thread(target=server.serve_forever,daemon=True).start()
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=shutil.which('chromium'),args=['--no-sandbox'])
 page=b.new_page(viewport={'width':1024,'height':1100},device_scale_factor=1)
 errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
 page.goto(f'http://127.0.0.1:{server.server_port}/');page.evaluate('document.fonts.ready')
 for w in [1440,1024,768,600,390,320]:
  page.set_viewport_size({'width':w,'height':1100})
  assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'),f'empty overflow {w}'
 page.set_viewport_size({'width':1024,'height':1000})
 page.screenshot(path=str(ROOT/'screenshots/night-service-empty.png'),full_page=True)
 page.locator('[data-ns-open]').click();page.wait_for_timeout(550)
 expect(page.locator('.ns-workspace')).to_be_visible()
 page.locator('#ns-cash-input').fill('750');page.locator('[data-ns-money-form] button').click()
 expect(page.locator('[data-ns-count]')).to_have_text('01')
 expect(page.locator('.ns-receipt-list')).to_contain_text('$500 → $750')
 page.wait_for_timeout(300);page.screenshot(path=str(ROOT/'screenshots/night-service-money.png'),full_page=True)
 page.locator('[data-ns-tab="cheats"]').click();page.locator('[data-ns-cheats]').click()
 page.locator('[data-ns-early]').check()
 expect(page.locator('[data-ns-count]')).to_have_text('03')
 page.locator('[data-ns-tab="garage"]').click();page.locator('#ns-finish').select_option('Oxblood');page.locator('[data-ns-add-finish]').click()
 expect(page.locator('[data-ns-count]')).to_have_text('04')
 page.locator('[data-ns-tab="money"]').click();page.locator('[data-ns-char="jason"]').click();page.locator('#ns-cash-input').fill('900');page.locator('[data-ns-money-form] button').click()
 expect(page.locator('[data-ns-count]')).to_have_text('05')
 for w in [1440,1024,768,600,390,320]:
  page.set_viewport_size({'width':w,'height':1100})
  assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'),f'loaded overflow {w}'
  for el in page.locator('button:visible,input:visible,select:visible').all():
   box=el.bounding_box();assert box['x']>=-1 and box['x']+box['width']<=w+1,(w,el.inner_text(),box)
 page.set_viewport_size({'width':390,'height':844});page.wait_for_timeout(300)
 page.screenshot(path=str(ROOT/'screenshots/night-service-mobile.png'),full_page=True)
 page.locator('[data-ns-save]').click();expect(page.locator('.ns-stamp')).to_be_visible();expect(page.locator('[data-ns-count]')).to_have_text('00')
 expect(page.locator('#ns-cash-input')).to_have_value('900')
 page.locator('[data-ns-char="lucia"]').click();expect(page.locator('#ns-cash-input')).to_have_value('750')
 page.locator('[data-ns-tab="cheats"]').click();expect(page.locator('[data-ns-cheats]')).to_be_disabled()
 page.locator('[data-ns-early]').uncheck();expect(page.locator('[data-ns-count]')).to_have_text('01');page.locator('[data-ns-discard]').click();expect(page.locator('[data-ns-early]')).to_be_checked()
 page.locator('[data-ns-help]').click();expect(page.locator('dialog')).to_be_visible();page.keyboard.press('Escape');expect(page.locator('dialog')).not_to_be_visible()
 page.set_viewport_size({'width':1024,'height':1000});page.emulate_media(reduced_motion='reduce')
 page.locator('[data-ns-tab="money"]').click()
 assert page.evaluate('document.getAnimations().length')==0
 page.emulate_media(reduced_motion='no-preference')
 page.locator('[data-ns-tab="garage"]').click();page.locator('[data-ns-tab="cheats"]').click();page.wait_for_timeout(350)
 assert page.evaluate('document.getAnimations().length')==0,'Animations remain at idle'
 page.locator('[data-ns-reset]').click();expect(page.locator('.ns-intake')).to_be_visible()
 page.locator('[data-ns-console]').click();expect(page.locator('dialog')).to_be_visible();page.locator('dialog button').click()
 assert not errors,errors
 print('PASS: six widths, empty/loaded states, five independent draft types, save, discard, dialogs, keyboard Escape, reduced motion, interruption, zero idle animations, no JS errors.')
 b.close()
server.shutdown();server.server_close()
