"""Deterministic Canvas film renderer. Real app imagery; supplied audio 0–30s.

python tools/trailer/render.py --audio /absolute/path/to/audio --review
python tools/trailer/render.py --audio /absolute/path/to/audio
"""
import argparse
import base64
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import subprocess
import threading
import time
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[2]
WORK=ROOT/'build_out/trailer'
DEST=ROOT/'website/assets/trailer'


def images():
    result={'city':'/ui/art/texture-night-city-1600.webp'}
    for path in (WORK/'captures').glob('*.png'):
        result[path.stem]='/'+str(path.relative_to(ROOT))
    for model in ('cheetah2','emerus','furia','vitello'):
        path=WORK/'models'/f'{model}.webp'
        if not path.is_file():path=ROOT/'ui/assets/street-builds'/f'{model}.webp'
        result['car-'+model]='/'+str(path.relative_to(ROOT))
    for name in ('j-ah-toxic-grid','l-ah-toxic-grid','j-ah-antler-unit','l-ah-bunny-business','j-ah-vice-vandal','l-ah-horned-enforcer'):
        result[name]='/ui/assets/afterhours/'+name+'.webp'
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--audio',type=Path,required=True)
    parser.add_argument('--review',action='store_true')
    parser.add_argument('--draft',action='store_true')
    args=parser.parse_args()
    assert args.audio.is_file()
    WORK.mkdir(parents=True,exist_ok=True);DEST.mkdir(parents=True,exist_ok=True)
    class Handler(SimpleHTTPRequestHandler):
        def log_message(self,*args):pass
    server=ThreadingHTTPServer(('127.0.0.1',0),partial(Handler,directory=str(ROOT)))
    threading.Thread(target=server.serve_forever,daemon=True).start()
    errors=[];encoder=None
    try:
        with sync_playwright() as p:
            browser=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--disable-gpu'])
            page=browser.new_page();page.on('pageerror',lambda e:errors.append(str(e)))
            page.goto(f'http://127.0.0.1:{server.server_port}/tools/trailer/compositor.html')
            print(page.evaluate('cfg=>init(cfg)',{'images':images()}),flush=True)
            if args.review:
                for t in (1.9,5.7,8.7,9.7,11.8,15.1,18.3,20.4,22.7,25.8,28.7):
                    data=page.evaluate('t=>draw(t)',t)
                    (WORK/f'review-{t:04.1f}.jpg').write_bytes(base64.b64decode(data.split(',')[1]))
                browser.close();assert not errors,errors;return
            fps=15 if args.draft else 60
            path=WORK/'draft.mp4' if args.draft else DEST/'vicecitysaves-after-hours-1440p.mp4'
            cmd=['ffmpeg','-y','-hide_banner','-loglevel','warning','-f','image2pipe','-framerate',str(fps),'-vcodec','mjpeg','-i','pipe:0','-i',str(args.audio),'-map','0:v:0','-map','1:a:0','-t','30','-af','atrim=start=0:end=30,asetpts=PTS-STARTPTS','-c:v','libx264','-preset','fast','-crf','20','-threads','4','-pix_fmt','yuv420p','-c:a','aac','-b:a','192k','-ar','44100','-movflags','+faststart','-metadata','title=ViceCitySaves — After Hours','-metadata','comment=Current development build. Actual app captures use synthetic saves.']
            scale='scale=480:854:' if args.draft else 'scale='
            cmd+=['-vf',scale+'in_range=pc:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709',
                  '-color_range','tv','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709']
            cmd.append(str(path))
            with (WORK/'encode.log').open('w') as log:
                encoder=subprocess.Popen(cmd,stdin=subprocess.PIPE,stderr=log)
                start=time.monotonic()
                for i in range(30*fps):
                    data=page.evaluate('t=>draw(t)',i/fps)
                    encoder.stdin.write(base64.b64decode(data.split(',')[1]))
                    if i%fps==0:print(f'{i//fps:02d}/30 seconds rendered; elapsed {time.monotonic()-start:.1f}s',flush=True)
                encoder.stdin.close()
                code=encoder.wait(timeout=120)
                assert code==0,(WORK/'encode.log').read_text()[-3000:]
            browser.close();assert not errors,errors
            (WORK/'render-report.json').write_text(json.dumps({'fps':fps,'frames':fps*30,'duration':30,'file':str(path.relative_to(ROOT)),'browser_errors':errors,'images':images()},indent=2)+'\n')
            print('Wrote',path,path.stat().st_size,'bytes',flush=True)
    finally:
        if encoder and encoder.poll() is None:encoder.kill()
        server.shutdown()


if __name__=='__main__':main()
