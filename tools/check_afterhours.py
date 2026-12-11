"""Synthetic browser regression for both 20-look After Hours collections.
Requires an empty local service at http://localhost:3001. No private save is used.
"""
import sys,tempfile,json
from pathlib import Path
from urllib.request import urlopen
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'engine'),str(ROOT/'tests')]
import test_outfits as T
from test_platforms import money_jsav
from test_xboxsave import jsav_like
import synth
import money as M
def fixture():
 sections=synth.sections(money_jsav());sections.update({k:v for k,v in synth.sections(T.save()).items() if k != M.SEC_STAT})
 return jsav_like([(h,b) for h,b in sections.items() if h!=M.SEC_LEDGER],[(M.SEC_LEDGER,sections[M.SEC_LEDGER])])
from playwright.sync_api import sync_playwright,expect
base='http://localhost:3001'
assert not json.load(urlopen(base+'/api/state'))['slots']
with tempfile.TemporaryDirectory() as d,sync_playwright() as pw:
 p=Path(d)/'SARC0001';p.write_bytes(fixture())
 b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox'])
 page=b.new_page(viewport={'width':1440,'height':1000});errors=[]
 page.on('pageerror',lambda e:errors.append(str(e)));page.on('dialog',lambda d:d.accept())
 page.goto(base);page.locator('.vc-intro [data-act="open-local-pick"]').click();page.locator('[data-local-open]').set_input_files(str(p))
 page.locator('[data-act="tab"][data-tab="wardrobe"]').first.click()
 if page.locator('[data-act="sv3-drop"]').count():page.locator('[data-act="sv3-drop"]').click()
 page.locator('#wd-tab-outfits').click();page.locator('[data-act="wd-ofview"][data-v="afterhours"]').click()
 for who in ['lucia','jason']:
  page.locator('[data-act="wd-who"][data-who="'+who+'"]').click()
  expect(page.locator('.ah-card')).to_have_count(20)
  expect(page.locator('[data-act="of-mdbatch"][data-all="true"]')).to_be_enabled()
  page.locator('[data-act="of-mdadd"]').first.click()
  expect(page.locator('.ah-card.is-added')).to_have_count(1)
  page.locator('.ah-toolbar [data-act="oe-undo"]').click()
  expect(page.locator('.ah-card.is-added')).to_have_count(0)
  page.locator('[data-act="of-mdbatch"][data-all="true"]').click()
  expect(page.locator('.ah-card.is-added')).to_have_count(10)
  page.locator('.ah-toolbar [data-act="oe-undo"]').click()
  expect(page.locator('.ah-card.is-added')).to_have_count(0)
 page.locator('[data-act="tab"][data-tab="overview"]').first.click();page.locator('[data-act="local-close"]').click()
 assert not errors,errors
 b.close()
print('PASS: 20 After Hours looks per character, individual add, add all ten free slots, batch undo; no JavaScript errors.')
