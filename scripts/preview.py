#!/usr/bin/env python3
"""Read-only UI preview, never a personal-save hosting service.
Run engine/main.py --port 3001 --no-browser on loopback first, with no active save.
Then run scripts/preview.py. All writes and nonessential API reads are refused.
The engine's Host/Origin and local-only protections remain unchanged.
"""
import argparse
import http.client
import json
from pathlib import PurePosixPath
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit

parser = argparse.ArgumentParser()
parser.add_argument('--port', type=int, default=3000)
parser.add_argument('--backend-port', type=int, default=3001)
args = parser.parse_args()

class Preview(BaseHTTPRequestHandler):
    def do_GET(self):
        path = urlsplit(self.path).path
        safe_api = path in ('/api/state', '/api/platform/status')
        translation = path.startswith('/i18n/') and PurePosixPath(path).parent == PurePosixPath('/i18n') and PurePosixPath(path).suffix == '.json'
        static = not path.startswith('/api/') and (path in ('/', '/index.html') or PurePosixPath(path).suffix.lower() in {'.js','.mjs','.css','.svg','.png','.jpg','.jpeg','.webp','.woff2','.ico'})
        if not (safe_api or static or translation):
            return self.deny()
        conn = http.client.HTTPConnection('127.0.0.1', args.backend_port, timeout=15)
        try:
            conn.request('GET', self.path, headers={'Host':f'127.0.0.1:{args.backend_port}'})
            response = conn.getresponse()
            data = response.read()
            if path == '/api/state' and response.status == 200:
                state = json.loads(data)
                # A preview must never expose an active personal session.
                if state.get('localEdit') or state.get('console') or state.get('slots') or state.get('hasSession') or state.get('garlic', {}).get('signedIn'):
                    return self.deny()
            if path in ('/', '/index.html'):
                data = data.replace(b'data-product="vicecitysaves"', b'data-product="vicecitysaves" data-preview="true"')
            self.send_response(response.status)
            for key,value in response.getheaders():
                if key.lower() in ('content-type','content-security-policy','x-content-type-options','referrer-policy'):
                    self.send_header(key,value)
            self.send_header('Content-Length',str(len(data)))
            self.send_header('Cache-Control','no-store')
            self.end_headers()
            self.wfile.write(data)
        except (OSError, http.client.HTTPException):
            self.send_error(502,'Start the local preview backend first.')
        finally:
            conn.close()

    def deny(self):
        data=b'{"error":"preview_read_only","detail":"This is a visual preview. Run ViceCitySaves locally to use save and console operations."}'
        self.send_response(403)
        self.send_header('Content-Type','application/json')
        self.send_header('Content-Length',str(len(data)))
        self.end_headers()
        self.wfile.write(data)
    do_POST=do_PUT=do_PATCH=do_DELETE=deny
    def log_message(self,*args):
        pass

print(f'ViceCitySaves read-only preview on port {args.port}',flush=True)
ThreadingHTTPServer(('0.0.0.0',args.port),Preview).serve_forever()
