"""Synthetic end-to-end custom build selection, undo, save/reload/export and layout.
Requires an empty loopback service. --assets optionally uses downloaded genuine
Save Garage assets for the live WebGL check, not replacement/mock geometry.
"""
import argparse, json,sys,tempfile
from pathlib import Path
from urllib.request import urlopen
from playwright.sync_api import sync_playwright,expect
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'engine'),str(ROOT/'tests'),str(ROOT/'tools')]
from check_vicecity_vehicles import fixture
import garage as g
import vehicleshare as vs
import streetbuilds


def main():
 p=argparse.ArgumentParser();p.add_argument('--url',default='http://localhost:3001');p.add_argument('--assets',type=Path);p.add_argument('--family',choices=['cars','BMX'],default='cars');args=p.parse_args()
 state=json.load(urlopen(args.url+'/api/state'));assert not any(state.get(k) for k in ('localEdit','hasSession','slots','console')), 'Use empty service'
 catalogue=streetbuilds.catalogue()['builds'];builds=[b for b in catalogue if (b.get('family')=='BMX')==(args.family=='BMX')]; picks=(0,5) if args.family=='BMX' else (0,16);errors=[];requests=[]
 with tempfile.TemporaryDirectory() as tmp,sync_playwright() as pw:
  src=Path(tmp)/'SARC0001'; original=fixture();src.write_bytes(original)
  browser=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--use-angle=swiftshader','--enable-unsafe-swiftshader'])
  page=browser.new_page(viewport={'width':1440,'height':1100});page.on('pageerror',lambda e:errors.append(str(e)));page.on('dialog',lambda d:d.accept());page.on('requestfinished',lambda r:requests.append(r.url))
  if args.assets:
   assets=args.assets.resolve()
   def asset(route):
    rel=route.request.url.split('/assets3d/',1)[-1].split('?',1)[0];f=assets/rel
    if f.is_file():route.fulfill(path=f,content_type='application/json' if f.suffix=='.json' else 'model/gltf-binary',headers={'Access-Control-Allow-Origin':'*'})
    else:route.continue_()
   page.route('https://savegarage.dev/assets3d/**',asset)
  # Offline catalogue recovery must not trap the whole garage view.
  page.route('**/api/garage/builds',lambda r:r.fulfill(status=503,json={'error':'unavailable'}))
  page.goto(args.url);page.locator('.vc-intro [data-act="open-local-pick"]').click();page.locator('[data-local-open]').set_input_files(str(src))
  page.locator('[data-act="tab"][data-tab="garage"]').first.click()
  if page.locator('[data-act="sv3-drop"]').count():page.locator('[data-act="sv3-drop"]').click()
  page.locator('#ga-tab-builds').click();expect(page.locator('[data-act="street-retry"]')).to_be_visible()
  page.unroute('**/api/garage/builds');page.locator('[data-act="street-retry"]').click();expect(page.locator('.street-card')).to_have_count(len(catalogue))
  expect(page.locator('[data-act="street-choose"]').first).to_be_disabled()
  page.locator('[data-filter="Supercars"]').click();expect(page.locator('.street-card')).to_have_count(9)
  page.locator('[data-filter="Sports"]').click();expect(page.locator('.street-card')).to_have_count(11)
  page.locator('[data-filter="All"]').click();expect(page.locator('.street-card')).to_have_count(len(catalogue))
  page.locator('[data-filter="BMX"]').click();expect(page.locator('.street-card')).to_have_count(6)
  if args.family=='cars':page.locator('[data-filter="All"]').click()
  page.locator('.street-details summary').first.click();expect(page.locator('.street-details').first).to_contain_text('Donor rims may not replace' if args.family=='BMX' else 'Engine Upgrade Stage 4')
  page.locator('.street-details summary').first.click()
  out=ROOT/'screenshots';out.mkdir(exist_ok=True)
  for width in (1440,1024,768,600,390,320):
   page.set_viewport_size({'width':width,'height':1100 if width>650 else 844})
   assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'),f'Overflow {width}'
   if width in (1440,390):
    page.locator('.street-hero').evaluate('(e)=>scrollTo(0,e.getBoundingClientRect().top+scrollY-20)')
    page.screenshot(path=str(out/f'{args.family}-builds-{width}.png'),full_page=False)
  page.set_viewport_size({'width':1440,'height':1100})
  if args.assets:
   page.locator('[data-act="street-preview"]').first.click();expect(page.locator('.m3d')).to_be_visible(timeout=60000)
   expect(page.locator('[data-m3d="left"]')).to_be_enabled(timeout=60000)
   expect(page.locator('[data-m3d-config]')).to_have_count(0)
   expect(page.locator('#m3d-sub')).to_contain_text('Fit study' if args.family=='BMX' else 'Livery and finish textures are unavailable')
   if args.family=='BMX':
    manifest=json.loads((assets/'manifest.json').read_text())
    for merge in builds[0]['merges']:
     donor=manifest['vehicles'][merge['from']]
     for piece in donor['mods'][merge['part']]['pieces']:
      entry=donor['pieces'][piece];paths=[entry['file'],entry.get('hd',{}).get('file','__missing__')]
      assert any(any(path in url for path in paths) for url in requests),merge
    page.locator('.m3d-canvas').screenshot(path=str(out/'bmx-live-preview.png'))
   page.locator('[data-m3d="right"]').click();page.locator('[data-m3d="close"]').click()
  page.locator('#ga-exp').focus();page.locator('#ga-exp').press('Space');expect(page.locator('#ga-exp')).to_be_checked()
  for i in picks:
   build=builds[i]
   page.locator(f'[data-act="street-choose"][data-build="{build["id"]}"]').click()
   expect(page.locator('.vsh-card')).to_contain_text(build['title'])
   expect(page.locator('[data-act="vsh-add"]')).to_be_enabled(timeout=15000)
   assert page.locator('[data-vsh="target"]').input_value().startswith('s:')
   page.locator('[data-act="vsh-add"]').click()
   if i==0:
    page.locator('[data-act="vsh-undo"]').click()
    expect(page.locator('[data-act="vsh-undo"]')).to_have_count(0)
    page.locator('#ga-tab-builds').click();page.locator(f'[data-act="street-choose"][data-build="{build["id"]}"]').click()
    expect(page.locator('[data-act="vsh-add"]')).to_be_enabled(timeout=15000);page.locator('[data-act="vsh-add"]').click()
   page.locator('#ga-tab-builds').click()
  page.locator('[data-act="save"]').click();expect(page.locator('#pending')).to_contain_text('Edits saved on this computer',timeout=15000)
  page.reload();expect(page.locator('[data-act="local-export"]').first).to_be_visible()
  with page.expect_download() as downloaded:page.locator('[data-act="local-export"]').first.click()
  dst=Path(tmp)/'result.dat';downloaded.value.save_as(str(dst));result=dst.read_bytes();cars=g.read(result)['vehicles'];assert len(cars)==3
  for i in picks:
   b=builds[i];clean,=vs.read({'code':b['code']})
   assert any(vs.export(result,c['key'])['car']==clean for c in cars if c['model']==b['model'])
  assert src.read_bytes()==original
  page.locator('[data-act="local-close"]').click();expect(page.locator('.vc-stage')).to_be_visible()
  assert not errors,errors
  browser.close()
 print(f'PASS: {len(catalogue)} builds, {args.family} additions, filtering, retry, Experimental gate, six widths, selected-build preview, destination trial, undo, two additions, save/reload/export and unchanged original. No gameplay claims.')

if __name__=='__main__':main()
