"""Check the trailer's real playback, captions and mobile layout.

Defaults to a loopback server of website/. --url checks the public Pages URL.
"""
import argparse,json,re,threading
from functools import partial
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[2]


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--url');args=parser.parse_args()
    server=None
    if not args.url:
        class Handler(SimpleHTTPRequestHandler):
            def translate_path(self,path):
                if path.startswith('/ViceCitySaves/'):path='/'+path[len('/ViceCitySaves/'):]
                return super().translate_path(path)
            def log_message(self,*args):pass
            def do_GET(self):
                # Match GitHub Pages' byte-range behavior for video seeking.
                match=re.fullmatch(r'bytes=(\d+)-(\d*)',self.headers.get('Range',''))
                path=Path(self.translate_path(self.path))
                if match and path.suffix=='.mp4' and path.is_file():
                    size=path.stat().st_size;lo=int(match[1]);hi=min(int(match[2]) if match[2] else size-1,size-1)
                    if not 0<=lo<=hi<size:self.send_error(416);return
                    self.send_response(206);self.send_header('Content-Type','video/mp4');self.send_header('Accept-Ranges','bytes')
                    self.send_header('Content-Range',f'bytes {lo}-{hi}/{size}');self.send_header('Content-Length',str(hi-lo+1));self.end_headers()
                    try:
                        with path.open('rb') as f:
                            f.seek(lo);left=hi-lo+1
                            while left:
                                data=f.read(min(left,65536));self.wfile.write(data);left-=len(data)
                    except (BrokenPipeError,ConnectionResetError):pass
                else:super().do_GET()
        server=ThreadingHTTPServer(('127.0.0.1',0),partial(Handler,directory=str(ROOT/'website')))
        threading.Thread(target=server.serve_forever,daemon=True).start()
        url=f'http://127.0.0.1:{server.server_port}/ViceCitySaves/'
    else:url=args.url
    report={'url':url,'widths':[],'errors':[]}
    try:
        with sync_playwright() as p:
            browser=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
            page=browser.new_page(viewport={'width':1440,'height':1100},reduced_motion='reduce')
            page.on('pageerror',lambda e:report['errors'].append(str(e)))
            page.goto(url,wait_until='networkidle',timeout=60000)
            v=page.locator('#trailer-video')
            assert v.get_attribute('autoplay') is None and v.get_attribute('preload')=='none'
            assert v.evaluate('v=>v.paused')
            src=v.locator('source').get_attribute('src')
            assert src=='assets/trailer/vicecitysaves-impulse-1440p60.mp4'
            assert page.locator('.film-player a[download]').get_attribute('href')==src
            assert v.locator('a').get_attribute('href')==src
            assert v.evaluate('v=>{let p=new Image();p.src=v.poster;return p.decode().then(()=>p.naturalWidth/p.naturalHeight===16/9)}')
            for width in (320,390,768,1024,1440,1920):
                page.set_viewport_size({'width':width,'height':1100})
                assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'),f'Overflow at {width}'
                box=v.bounding_box();assert box['x']>=0 and box['x']+box['width']<=width
                assert abs(box['width']/box['height']-16/9)<.002
                if width>=1440:assert box['width']>800
                report['widths'].append(width)
            page.set_viewport_size({'width':1440,'height':1100})
            page.get_by_role('link',name='Watch the film',exact=True).click()
            v.evaluate('v=>v.play()')
            page.wait_for_function('document.querySelector("video").currentTime>.25',timeout=60000)
            v.evaluate('v=>v.pause()')
            meta=v.evaluate('v=>({width:v.videoWidth,height:v.videoHeight,duration:v.duration,error:v.error?.code||null})')
            assert meta['width']==2560 and meta['height']==1440 and abs(meta['duration']-48.0)<.03 and meta['error'] is None
            v.evaluate('v=>{v.textTracks[0].mode="hidden";v.currentTime=46.5}')
            page.wait_for_function('document.querySelector("video").textTracks[0].cues?.length===14')
            page.wait_for_function('Math.abs(document.querySelector("video").currentTime-46.5)<.1&&!document.querySelector("video").seeking')
            v.evaluate('v=>new Promise(resolve=>{v.requestVideoFrameCallback(()=>resolve());v.currentTime=46.6})')
            assert v.evaluate('v=>v.textTracks[0].activeCues[0].text.includes("ViceCitySaves for Windows")')
            report['playback']=meta;report['captions']=v.evaluate('v=>v.textTracks[0].cues.length')
            out=ROOT/'build_out/trailer';out.mkdir(exist_ok=True,parents=True)
            page.locator('#trailer').screenshot(path=str(out/'website-desktop.png'))
            page.set_viewport_size({'width':390,'height':844})
            page.locator('#trailer').screenshot(path=str(out/'website-mobile.png'))
            assert not report['errors'],report['errors']
            browser.close()
        (ROOT/'build_out/trailer'/('public-site-check.json' if args.url else 'site-check.json')).write_text(json.dumps(report,indent=2)+'\n')
        print(json.dumps(report,indent=2))
    finally:
        if server:server.shutdown()


if __name__=='__main__':main()
