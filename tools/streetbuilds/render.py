"""Render the actual saved builds with the app's own garage3d + Showroom.
Usage: python tools/streetbuilds/render.py <assets-directory> [--fetch] [--inspect-only]
The directory must contain Save Garage's manifest.json. --fetch downloads only
assembly files referenced by it, from the existing published 3D asset service.
No generated artwork or invented livery textures are substituted.
"""
import argparse
import base64
from concurrent.futures import ThreadPoolExecutor
import hashlib
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
import json
from pathlib import Path
import subprocess
import sys
import threading
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'engine'))
import streetbuilds

ASSEMBLIES = r"""
import fs from 'node:fs';
import {readGarage, closestConfig, modsFromWords, assemble, mergeAssembly, hasModel} from './ui/garage3d.js';
const input = JSON.parse(fs.readFileSync(0,'utf8'));
const G = readGarage(JSON.parse(fs.readFileSync(input.manifest)), 'http://127.0.0.1:8931/assets/');
const jobs = input.builds.map(b => {
  const v=G[b.model], n=closestConfig(v,b.car.words), mods=modsFromWords(v,n,b.car.words);
  const geometry=b.parts.filter(p=>!b.merges?.some(m=>m.part===p.part) && /^[0-9a-f]{8}$/.test(p.part) && ['rims','splitter','skirt_splitter','spoiler','diffuser','bonnet'].includes(p.slot));
  for(const p of geometry) if(!hasModel(v,p.part)) throw new Error(`${b.id}: no geometry for ${p.name}`);
  const merges=b.merges || [];
  for (const m of merges) if (!b.car.words.includes(m.part) || G[m.from]?.mods[m.part]?.slot !== m.slot || !hasModel(G[m.from],m.part)) throw new Error(`${b.id}: invalid wheel donor`);
  const a=mergeAssembly(assemble(v,n,'web',{mods}),v,n,mods,merges,G,'web');
  return {id:b.id,h:b.model,n,mods,merges,files:a.files.map(f=>f.src.url.split('/assets/')[1]),paint:a.paint,
    geometry:geometry.map(p=>({slot:p.slot,part:p.part,name:p.name})),missing:a.missing,
    liveryShown:!!(b.mods.livery && hasModel(v,b.mods.livery))};
});
process.stdout.write(JSON.stringify(jobs));
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('assets', type=Path)
    parser.add_argument('--fetch', action='store_true')
    parser.add_argument('--inspect-only', action='store_true')
    parser.add_argument('--family', choices=['cars','BMX'], default='cars')
    parser.add_argument('--out', type=Path, default=ROOT/'ui/assets/street-builds')
    args = parser.parse_args()
    assets = args.assets.resolve()
    manifest = assets/'manifest.json'
    builds = [b for b in streetbuilds.catalogue()['builds'] if (b.get('family') == 'BMX') == (args.family == 'BMX')]
    result = subprocess.run(['node','--input-type=module','-e',ASSEMBLIES], input=json.dumps({'manifest':str(manifest),'builds':builds}),
                            cwd=ROOT, text=True, capture_output=True, check=True)
    jobs = json.loads(result.stdout)
    evidence = {'manifestSha256':hashlib.sha256(manifest.read_bytes()).hexdigest(),
                'source':'https://savegarage.dev/assets3d/manifest.json',
                'views':[{k:v for k,v in j.items() if k not in ('mods','files')} for j in jobs]}
    evidence_path = ROOT/('tools/bmxbuilds/model-evidence.json' if args.family == 'BMX' else 'tools/streetbuilds/model-evidence.json')
    evidence_path.write_text(json.dumps(evidence,indent=2)+'\n')
    print(f'{len(jobs)} assemblies: selected geometry and donor tyre parts verified against the manifest.',flush=True)
    if args.inspect_only:
        return
    def fetch(rel):
        target=(assets/rel).resolve()
        if not target.is_relative_to(assets): raise ValueError('Invalid asset path')
        if not target.is_file() and args.fetch:
            target.parent.mkdir(parents=True,exist_ok=True)
            subprocess.run(['curl','-fsSL','--retry','2','--max-time','60','https://savegarage.dev/assets3d/'+rel,'-o',str(target)],check=True)
        if not target.is_file():raise FileNotFoundError(target)
    with ThreadPoolExecutor(max_workers=8) as pool:
        list(pool.map(fetch,{f for j in jobs for f in j['files']}))
    class Handler(SimpleHTTPRequestHandler):
        def translate_path(self,path):
            path=urlsplit(path).path
            root=assets if path.startswith('/assets/') else ROOT
            rel=path[len('/assets/'):] if root==assets else path.lstrip('/') or 'tools/carpics/render.html'
            target=(root/rel).resolve()
            return str(target if target.is_relative_to(root) else root/'not-found')
        def log_message(self,*args): pass
    server=ThreadingHTTPServer(('127.0.0.1',8931),Handler)
    threading.Thread(target=server.serve_forever,daemon=True).start()
    from playwright.sync_api import sync_playwright
    try:
        args.out.mkdir(parents=True,exist_ok=True)
        with sync_playwright() as p:
            browser=p.chromium.launch(executable_path='/usr/bin/chromium',headless=True,
                                     args=['--no-sandbox','--use-angle=swiftshader','--enable-unsafe-swiftshader'])
            page=browser.new_page(viewport={'width':1280,'height':720});page.set_default_timeout(180000)
            page.goto('http://127.0.0.1:8931/');page.wait_for_function('Boolean(window.init && window.shot)')
            page.evaluate("init('/assets/')")
            for job in jobs:
                shot=page.evaluate('(j)=>shot(j)',job)
                (args.out/(job['id']+'.webp')).write_bytes(base64.b64decode(shot['big'].split(',')[-1]))
                print(job['id'], 'rendered',flush=True)
            browser.close()
    finally:
        server.shutdown()

if __name__=='__main__': main()
