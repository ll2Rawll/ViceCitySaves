"""Render four existing builds at 1600x900 using the app's real Showroom.

Usage: .venv/bin/python tools/trailer/model_stills.py research_cars/assets
Uses the existing assembly generator; no invented geometry or livery artwork.
"""
import argparse,base64,json,runpy,subprocess,sys,threading
from pathlib import Path
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'engine'))
import streetbuilds

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('assets',type=Path);args=p.parse_args();assets=args.assets.resolve()
    assemblies=runpy.run_path(str(ROOT/'tools/streetbuilds/render.py'))['ASSEMBLIES']
    builds=[b for b in streetbuilds.catalogue()['builds'] if b['id'] in ('cheetah2','emerus','furia','vitello')]
    result=subprocess.run(['node','--input-type=module','-e',assemblies],input=json.dumps({'manifest':str(assets/'manifest.json'),'builds':builds}),cwd=ROOT,text=True,capture_output=True,check=True)
    jobs=json.loads(result.stdout)
    html=(ROOT/'tools/carpics/render.html').read_text().replace('1280','1600').replace('720','900').replace('big: enc(out[0], 0.86)','big: enc(big, 0.96)')
    class Handler(SimpleHTTPRequestHandler):
        def do_GET(self):
            if self.path=='/':
                data=html.encode();self.send_response(200);self.send_header('Content-Type','text/html');self.send_header('Content-Length',str(len(data)));self.end_headers();self.wfile.write(data)
            else:super().do_GET()
        def translate_path(self,path):
            path=urlsplit(path).path;root=assets if path.startswith('/assets/') else ROOT;rel=path[8:] if root==assets else path.lstrip('/');target=(root/rel).resolve()
            return str(target if target.is_relative_to(root) else root/'not-found')
        def log_message(self,*args):pass
    server=ThreadingHTTPServer(('127.0.0.1',0),Handler);threading.Thread(target=server.serve_forever,daemon=True).start()
    out=ROOT/'build_out/trailer/models';out.mkdir(exist_ok=True,parents=True)
    try:
        with sync_playwright() as p:
            browser=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--use-angle=swiftshader','--enable-unsafe-swiftshader'])
            page=browser.new_page(viewport={'width':1600,'height':900});page.set_default_timeout(180000);page.goto(f'http://127.0.0.1:{server.server_port}/');page.wait_for_function('Boolean(window.init&&window.shot)');page.evaluate("init('/assets/')")
            for job in jobs:
                shot=page.evaluate('j=>shot(j)',job);(out/(job['id']+'.webp')).write_bytes(base64.b64decode(shot['big'].split(',')[1]));print('rendered',job['id'],flush=True)
            browser.close()
    finally:server.shutdown()

if __name__=='__main__':main()
