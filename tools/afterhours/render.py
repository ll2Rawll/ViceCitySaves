"""Render the curated collection with the app's real models.

python tools/afterhours/render.py <manifest.json> <asset-cache> [--ids id,id]
Needs Playwright and Chromium. Only absent assets are downloaded from the
project's public model host. Outputs ui/assets/afterhours and an audit manifest.
"""
import argparse
import base64
from concurrent.futures import ThreadPoolExecutor
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import subprocess
import sys
import threading

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'engine'))
from afterhourslooks import LOOKS


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('manifest', type=Path)
    parser.add_argument('cache', type=Path)
    parser.add_argument('--ids', default='')
    args = parser.parse_args()
    cache = args.cache.resolve()
    m = json.loads(args.manifest.read_text())
    ids = set(args.ids.split(',')) if args.ids else None
    jobs, files = [], set()
    for look in LOOKS:
        if ids and look['id'] not in ids:
            continue
        who = look['who']
        base = m['characters'][who]['base']
        garments = []
        for g, _ in look['kits']:
            candidates = [m['garments'][i] for i in m['garments_by_item'].get(who + ':' + g, [])]
            match = next((x for x in candidates if x.get('file') and x['character'] == who), None)
            if not match:
                raise ValueError(f"Missing model: {look['id']} {g}")
            garments.append(match)
        files.update([base['file']] + [g['file'] for g in garments])
        jobs.append(dict(id=look['id'], base=base, garments=garments))

    def fetch(rel):
        if '..' in Path(rel).parts or Path(rel).is_absolute():
            raise ValueError('Invalid model path')
        path = cache / rel
        if not path.exists():
            path.parent.mkdir(parents=True, exist_ok=True)
            subprocess.run(['curl', '-fsSL', '--retry', '2', '--max-time', '60',
                            'https://savegarage.dev/assets3d/' + rel, '-o', str(path)], check=True)
        return path.stat().st_size

    with ThreadPoolExecutor(max_workers=10) as pool:
        sizes = list(pool.map(fetch, sorted(files)))
    print(f'Loaded {len(files)} model files ({sum(sizes) // 1048576} MB)', flush=True)

    class Handler(SimpleHTTPRequestHandler):
        def translate_path(self, path):
            if path.startswith('/assets/'):
                return str(cache / path[8:])
            if path == '/':
                return str(ROOT / 'tools/afterhours/render.html')
            return super().translate_path(path)

        def log_message(self, *args):
            pass

    server = ThreadingHTTPServer(('127.0.0.1', 0), partial(Handler, directory=str(ROOT)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    out = ROOT / 'ui/assets/afterhours'
    out.mkdir(parents=True, exist_ok=True)
    from playwright.sync_api import sync_playwright
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(executable_path='/usr/bin/chromium', headless=True,
                args=['--no-sandbox', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'])
            page = browser.new_page(viewport={'width': 480, 'height': 600})
            page.set_default_timeout(120000)
            page.goto(f'http://127.0.0.1:{server.server_port}/')
            page.wait_for_function('Boolean(window.shot)')
            for job in jobs:
                data = page.evaluate('j => shot(j)', job)
                (out / (job['id'] + '.webp')).write_bytes(base64.b64decode(data.split(',')[1]))
                print(job['id'], flush=True)
            browser.close()
    finally:
        server.shutdown()
    # A reproducible inventory of the actual assets used, not evidence of game tests.
    index = out / 'models.json'
    inventory = json.loads(index.read_text()) if ids and index.exists() else {}
    inventory.update({j['id']: [g['file'] for g in j['garments']] for j in jobs})
    index.write_text(json.dumps(inventory, indent=2) + '\n')


if __name__ == '__main__':
    main()
