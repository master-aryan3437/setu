"""Reproduce stale voice approval without submitting any case."""
from pathlib import Path
import os,sys
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parent/'.setutest'))
from playwright.sync_api import sync_playwright
with sync_playwright() as pw:
 b=pw.chromium.launch(channel='chrome',headless=True)
 p=b.new_page()
 p.set_default_timeout(8000)
 p.goto('http://127.0.0.1:'+os.environ['SETU_QA_PORT'])
 p.get_by_role('button',name='New complaint').first.click()
 q=p.locator
 text='त्याने मला धमकी दिली नाही.'
 p.route('**/api/voice',lambda r:r.fulfill(json=dict(engine='v6',language='mr',segments=[dict(text=text,words=[],start=0,end=2)])))
 p.route('**/api/extract',lambda r:r.fulfill(json=dict(fields={},warnings=[],sources={},text=text,language='mr')))
 q('#voiceEngine').select_option('v6')
 q('#voiceLang').select_option('mr')
 q('#voiceFile').set_input_files(P.parent/'SETU-Voice-Engine/example.wav')
 q('#voiceConsent').check()
 q('#voiceRun').click()
 q('.polarity').select_option('yes')
 q('.denialCount').fill('1')
 q('#voiceDraft section input[type=checkbox]').first.check()
 q('#voiceVerified').check()
 q('#voiceApply').click()
 q('#applyFir').click()
 q('[name=district]').select_option(label='Pune')
 q('#fiction').check()
 q('[name=voiceReviewed]').check()
 def valid():return q('#complaint').evaluate("f=>f.checkValidity()&&!f.dataset.pending")
 assert valid()
 q('#voiceClear').click()
 if q('[name=voiceReviewed]').is_enabled():q('[name=voiceReviewed]').check()
 print('Discarded recording still submittable:',valid())
 assert not valid()
 q('#clearVoiceFields').click()
 assert not q('[name=statement]').input_value() and not q('[name=voiceReviewed]').count()
 b.close()
