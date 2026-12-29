from pathlib import Path
import sys,os
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parent/'.setutest'))
from playwright.sync_api import sync_playwright
with sync_playwright() as pw:
 b=pw.chromium.launch(channel='chrome',headless=True,args=['--use-fake-device-for-media-stream','--use-fake-ui-for-media-stream','--use-file-for-fake-audio-capture='+str(P/'example.wav')])
 page=b.new_page()
 page.set_default_timeout(15000)
 page.on('pageerror',lambda e: print(str(e),flush=True))
 page.goto('http://127.0.0.1:'+os.environ.get('SETU_PORT','8777'))
 page.get_by_role('button',name='New complaint').first.click()
 q=page.locator
 q('#voiceEngine').select_option('small2')
 q('#voiceFile').set_input_files(P/'example.wav')
 q('#voiceRun').click()
 assert 'permission' in q('#voiceInfo').inner_text()
 q('#voiceConsent').check()
 with page.expect_response('**/api/voice',timeout=180000) as res:q('#voiceRun').click()
 result=res.value.json()
 print(result.get('error') or [s['text'] for s in result['segments']],flush=True)
 q('#voiceDraft section').nth(1).locator('button').first.click()
 for _ in range(100):
     if page.evaluate("document.querySelector('#voiceAudio').currentTime>2 && !document.querySelector('#voiceAudio').paused"):break
     page.wait_for_timeout(100)
 else:raise AssertionError("Audio playback stalled")
 print('playback',q('#voiceAudio').evaluate('a=>a.currentTime'),flush=True)
 q('#voiceApply').click()
 assert 'review' in q('#voiceInfo').inner_text()
 for section in q('#voiceDraft section').all():
    control=section.locator('.polarity')
    if control.count():
        expected='yes' if section.locator('textarea').evaluate('a=>voiceCues(a.value).length') else 'no'
        control.select_option('unsure')
        assert section.locator('input').is_disabled()
        control.select_option('no' if expected=='yes' else 'yes')
        assert section.locator('input').is_disabled()
        control.select_option(expected)
 for c in q('#voiceDraft input').all():c.check()
 a=q('#voiceDraft textarea').first
 a.fill(a.input_value()+' ')
 assert not q('#voiceVerified').is_checked()
 for section in q('#voiceDraft section').all():
    control=section.locator('.polarity')
    if control.count():
        expected='yes' if section.locator('textarea').evaluate('a=>voiceCues(a.value).length') else 'no'
        control.select_option('unsure')
        assert section.locator('input').is_disabled()
        control.select_option('no' if expected=='yes' else 'yes')
        assert section.locator('input').is_disabled()
        control.select_option(expected)
 for c in q('#voiceDraft input').all():c.check()
 with page.expect_response('**/api/extract',timeout=90000) as ex:q('#voiceApply').click()
 print('extraction',ex.value.status,q('#firMessage').inner_text(),flush=True)
 q('#applyFir').click()
 assert q('[name=voiceReviewed]').is_visible()
 print(q('[name=statement]').input_value(),flush=True)
 q('[name=district]').select_option(label='Pune')
 q('#fiction').check()
 assert not q('#complaint').evaluate('f=>f.checkValidity()')
 q('[name=voiceReviewed]').check()
 with page.expect_response('**/api/analyse',timeout=90000) as ar:q('#submit').click()
 assert ar.value.json()['rows'][-1]['voiceEngine']=='small2'
 print('analysis',ar.value.status,ar.value.json()['rows'][-1].get('voice'),flush=True)
 q('#sourceAudio').wait_for(state='attached')
 q('#sourceAudio').locator('..').locator('summary').click()
 q('#sourceAudio').locator('..').locator('button').nth(1).click()
 for _ in range(100):
     if page.evaluate("document.querySelector('#sourceAudio').currentTime>2 && !document.querySelector('#sourceAudio').paused"):break
     page.wait_for_timeout(100)
 else:raise AssertionError("Audio playback stalled")
 page.get_by_role('button',name='New complaint').first.click()
 q('#voiceEngine').select_option('small2')
 q('#voiceConsent').check()
 q('#voiceRecord').click()
 page.wait_for_timeout(8000)
 q('#voiceRecord').click()
 q('#voiceAudio').wait_for()
 with page.expect_response('**/api/voice',timeout=180000) as res:q('#voiceRun').click()
 assert res.value.status==200
 print('simulated microphone',res.value.status,res.value.json().get('error'),flush=True)
 b.close()
