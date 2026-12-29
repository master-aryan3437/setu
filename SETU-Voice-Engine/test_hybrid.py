from pathlib import Path
import sys,os
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parent/'.setutest'))
from playwright.sync_api import sync_playwright
with sync_playwright() as pw:
 b=pw.chromium.launch(channel='chrome',headless=True)
 page=b.new_page()
 page.set_default_timeout(25000)
 errors=[]
 page.on('pageerror',lambda e:errors.append(str(e)))
 page.goto((P/'benchmark/compare.html').as_uri())
 q=page.locator
 assert q('article strong').count()==168
 page.goto('http://127.0.0.1:'+os.environ.get('SETU_PORT','8778'))
 page.get_by_role('button',name='New complaint').first.click()
 for lang in ['mr','hi']:
    q('#voiceEngine').select_option('hybrid')
    q('#voiceLang').select_option(lang)
    q('#voiceFile').set_input_files(P/'benchmark'/(lang+'21.wav'))
    q('#voiceConsent').check()
    with page.expect_response('**/api/voice',timeout=360000) as res:q('#voiceRun').click()
    r=res.value.json()
    print(lang,r,flush=True)
    assert r['engine']=='hybrid' and r['segments'][0]['cues']
    q('.polarity').select_option('no')
    assert q('#voiceDraft section input').first.is_disabled()
    q('.polarity').select_option('yes')
    q('#voiceDraft section input').first.check()
    q('#voiceVerified').check()
    if lang=='mr':
        assert q('.resolved').count()==1
        q('#voiceApply').click()
        assert 'review' in q('#voiceInfo').inner_text()
        q('.resolved').check()
        q('#voiceVerified').check()
    with page.expect_response('**/api/extract',timeout=90000) as ex:q('#voiceApply').click()
    assert ex.value.status==200,ex.value.json()
    q('#applyFir').click()
    assert q('[name=voiceEngine]').input_value()=='hybrid'
 assert not errors,errors
 print('Both dashboard transfers passed')
 b.close()
