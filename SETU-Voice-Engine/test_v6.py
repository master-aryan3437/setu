from pathlib import Path
import sys,json,os
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parent/'.setutest'))
from playwright.sync_api import sync_playwright
from natural_rules import evaluate
from hybrid_voice import compare
with sync_playwright() as pw:
 b=pw.chromium.launch(channel='chrome',headless=True)
 page=b.new_page()
 errors=[]
 page.on('pageerror',lambda e:errors.append(str(e)))
 page.goto('http://127.0.0.1:'+os.environ.get('SETU_PORT','8780'))
 page.get_by_role('button',name='New complaint').first.click()
 q=page.locator
 q('#voiceEngine').select_option('v6')
 q('#voiceLang').select_option('mr')
 q('#voiceFile').set_input_files(P/'benchmark/mr21.wav')
 q('#voiceConsent').check()
 with page.expect_response('**/api/voice',timeout=300000) as resp:q('#voiceRun').click()
 d=resp.value.json()
 assert d.get('engine')=='v6' and 'filtered' in d['segments'][0],d
 print('Four readings returned',flush=True)
 section=q('#voiceDraft section').first
 check=section.locator('input[type=checkbox]').first
 choice=section.locator('.polarity')
 count=section.locator('.denialCount')
 choice.select_option('yes')
 assert check.is_disabled()
 count.fill('2')
 assert check.is_disabled()
 count.fill('1')
 check.check()
 if q('.resolved').count():q('.resolved').check()
 q('#voiceVerified').check()
 with page.expect_response('**/api/extract',timeout=90000) as ex:q('#voiceApply').click()
 assert ex.value.status==200
 q('#applyFir').click()
 assert q('[name=voiceEngine]').input_value()=='v6'
 section.locator('textarea').fill('मला परवानगी नाय पण मी जात नाई')
 assert not check.is_checked() and not q('#voiceVerified').is_checked()
 choice.select_option('yes')
 count.fill('1');assert check.is_disabled()
 count.fill('2');assert check.is_enabled()
 choice.select_option('unsure');assert check.is_disabled()
 assert not errors,errors
 print('Editable transfer, mismatch, re-review and hold passed')
 b.close()

