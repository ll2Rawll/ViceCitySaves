#!/usr/bin/env python3
"""Render the real Xbox flow with synthetic delivery states; no account/network writes."""
import functools
import json
import re
import shutil
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'build_out' / 'xbox-delivery'

class Handler(SimpleHTTPRequestHandler):
    def log_message(self, *_args):
        pass


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    server = ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Handler, directory=str(ROOT / 'ui')))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = f'http://127.0.0.1:{server.server_port}/'
    document = (ROOT / 'ui/index.html').read_text('utf-8')
    # Keep the installed visual shell and all real CSS. The delivery bridge below
    # supplies only test data; no engine server or Xbox service is present.
    document = re.sub(r'<script\b[^>]*>.*?</script>', '', document, flags=re.S)
    errors = []
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=shutil.which('chromium'), headless=True)
        page = browser.new_page(viewport={'width': 1440, 'height': 1000}, reduced_motion='reduce')
        page.on('pageerror', lambda err: errors.append(str(err)))
        page.route(url, lambda route: route.fulfill(body=document, content_type='text/html'))
        page.goto(url, wait_until='networkidle')
        page.evaluate("window.SGPlatformChoice={getPlatform:()=> 'xbox'}")
        page.add_script_tag(url=url+'xbox-download.js')
        page.evaluate('''() => {
          const F=window.SGXboxFlow;
          window.calls=[];
          window.cloud={connected:true,keys:true,batch:'synthetic',pending:0,sent:true,canRestore:true,
            transfer:{id:'a'.repeat(32),status:'finalize_pending',releaseConfirmed:false,
              saves:[{slot:'SARC0003',title:'The End of the Road'}]}};
          window.renderDelivery=(status,job={})=>{
            cloud.transfer.status=status;
            F.update({xboxCloud:cloud,job});F.go('send');
            F.renderInto(document.querySelector('#main'));
            F.renderRoute(document.querySelector('#route'));
          };
          F.bind({refresh:()=>F.renderInto(document.querySelector('#main')),hasDrafts:()=>false,
            request:async(path,body)=>{calls.push({path,body});return {};}});
          const ack=document.createElement('input');ack.type='checkbox';ack.setAttribute('data-xbox-ack','');
          ack.checked=true;document.body.append(ack);ack.dispatchEvent(new Event('change',{bubbles:true}));ack.remove();
          renderDelivery('finalize_pending');
        }''')
        widths = [390, 768, 1024, 1440, 1920]
        for width in widths:
            page.set_viewport_size({'width': width, 'height': 1000})
            for state in ('finalize_pending', 'verified', 'cloud_changed'):
                page.evaluate('(s)=>renderDelivery(s)', state)
                assert page.locator('text=Manual save 4').count() == 1
                page.wait_for_function('document.documentElement.scrollWidth<=innerWidth')
                if not page.evaluate('document.documentElement.scrollWidth<=innerWidth'):
                    page.screenshot(path=str(OUT/'overflow.png'),full_page=True)
                    overflow=page.evaluate("[...document.querySelectorAll('body *')].filter(e=>e.getBoundingClientRect().right>innerWidth+1).slice(0,12).map(e=>[e.tagName,e.className,e.getBoundingClientRect().right])")
                    raise AssertionError((width,state,overflow))
                check=page.get_by_role('button',name='Check cloud copy',exact=True)
                assert check.is_enabled()
                if state == 'finalize_pending':
                    assert page.get_by_role('button',name='Finish cloud handoff').count() == 1
                    assert page.get_by_role('button',name='Send to Xbox',exact=True).count() == 0
                if state == 'verified':
                    assert page.get_by_text('Cloud upload completed and verified after releasing the upload lock.').count() == 1
                if width in (390,1440):
                    page.screenshot(path=str(OUT/f'{state}-{width}.png'),full_page=True)
        page.evaluate("renderDelivery('finalize_pending')")
        page.get_by_role('button',name='Check cloud copy',exact=True).click()
        page.wait_for_function('calls.length===1')
        assert page.evaluate('calls[0].path') == '/api/xbox-cloud/check'
        page.on('dialog',lambda dialog:dialog.dismiss())
        page.get_by_role('button',name='Finish cloud handoff').click()
        assert page.evaluate('calls.length') == 1
        assert not errors, errors
        browser.close()
    server.shutdown()
    report={'widths':widths,'states':['pending','verified','cloud_changed'],
            'readOnlyCheck':True,'cancelledFinishDoesNotSend':True,'browserErrors':errors,
            'physical_console_tested':False}
    (OUT/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report))

if __name__=='__main__':main()
