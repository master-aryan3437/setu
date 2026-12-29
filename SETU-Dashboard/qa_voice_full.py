"""Run complete voice tests with an isolated ephemeral register, never a demo port."""
import qa_run as qa
import sys,json,os,subprocess,urllib.request,urllib.error,base64
from pathlib import Path
P=Path(__file__).resolve().parent
V=P.parent/'SETU-Voice-Engine'
sys.path[:0]=[str(P.parent/'.setutest'),str(P/'vendor')]
from playwright.sync_api import sync_playwright
import pypdfium2 as pdf
def reject(**kw):
    body=dict(synthetic=True,consent=True,language='mr',engine='v6',data='Zg==')
    body.update(kw)
    request=urllib.request.Request(qa.url+'voice',data=json.dumps(body).encode(),headers={'Content-Type':'application/json','Origin':qa.url[:-5]})
    try:urllib.request.urlopen(request)
    except urllib.error.HTTPError as e:assert e.code==400,e.code
    else:raise AssertionError(kw)
def regression(name):
    subprocess.run([sys.executable,'-X','utf8',str(name)],check=True,env=qa.env)
def main():
    result={}
    qa.start()
    seed=qa.read('state')
    assert len(seed['rows'])==481
    for kwargs in [dict(consent=False),dict(synthetic=False),dict(engine='bad'),dict(language='xx'),dict(data='?'),dict(data=''),{},dict(language='auto',data=base64.b64encode((V/'example.wav').read_bytes()).decode())]:
        reject(**kwargs)
    print('8 invalid intake checks passed')
    regression(P/'qa_voice_stale.py')
    regression(V/'test_review.py')
    assert seed==qa.read('state')
    with sync_playwright() as pw:
        browser=pw.chromium.launch(channel='chrome',headless=True)
        p=browser.new_page()
        p.set_default_timeout(30000)
        errors=[]
        p.on('requestfailed',lambda r: print('request failed',r.url[:65],r.failure,flush=True))
        p.on('pageerror',lambda e:errors.append(str(e)))
        p.goto(qa.url[:-5])
        def click(name):p.get_by_role('button',name=name,exact=True).first.click()
        q=p.locator
        for lang,district in [('hi','Nagpur'),('mr','Pune')]:
            click('New complaint')
            q('#voiceEngine').select_option('v6')
            q('#voiceLang').select_option(lang)
            q('#voiceFile').set_input_files(V/'benchmark'/(lang+'21.wav'))
            q('#voiceConsent').check()
            with p.expect_response('**/api/voice',timeout=600000) as response:q('#voiceRun').click()
            d=response.value.json()
            assert d.get('engine')=='v6' and d['language']==lang and len(d['segments'])==1,d
            segment=d['segments'][0]
            assert all(k in segment for k in ['text','alternative','unpadded','filtered','comparison'])
            print(lang,'transcribed',segment['text'])
            section=q('#voiceDraft section').first
            section.locator('button').first.click()
            for _ in range(100):
                if p.evaluate("document.querySelector('#voiceAudio').currentTime>0"):break
                p.wait_for_timeout(100)
            else:raise AssertionError("Audio playback stalled")
            ref=next(r['reference'] for r in json.loads((V/'benchmark/cases.json').read_text('utf8')) if r['id']==lang+'21')
            section.locator('textarea').fill(ref)
            check=section.locator('input[type=checkbox]').first
            choice=q('.polarity');choice.select_option('unsure');assert check.is_disabled()
            choice.select_option('yes')
            q('.denialCount').fill('2');assert check.is_disabled()
            q('.denialCount').fill('1');check.check()
            if q('.resolved').count():
                q('#voiceVerified').check();q('#voiceApply').click()
                assert 'review' in q('#voiceInfo').inner_text()
                q('.resolved').check()
            q('#voiceVerified').check()
            with p.expect_response('**/api/extract',timeout=120000) as ex:q('#voiceApply').click()
            assert ex.value.ok,ex.value.json()
            q('#applyFir').click()
            assert q('[name=statement]').input_value()==ref
            q('[name=district]').select_option(label=district)
            q('#fiction').check()
            assert not q('#complaint').evaluate('f=>f.checkValidity()')
            q('[name=voiceReviewed]').check()
            with p.expect_response('**/api/analyse',timeout=120000) as ar:q('#submit').click()
            s=ar.value.json()
            assert ar.value.ok,s.get('error')
            row=s['rows'][-1]
            assert row['statement']==ref and row['voiceEngine']=='v6' and row['voice'] and row['language']==lang
            assert row['id'] in s['screen'] and ref in s['scores']
            assert not s['scores'][ref]['high_recall']['review'],s['scores'][ref]
            q('#sourceAudio').wait_for(state='attached')
            click('Investigation PDF')
            assert 'V0.6 Hybrid' in q('#briefLayer').inner_text()
            with p.expect_download(timeout=120000) as dl:click('Download PDF')
            doc=pdf.PdfDocument(dl.value.path())
            text=' '.join(pg.get_textpage().get_text_bounded() for pg in doc)
            assert row['id'] in text and 'V0.6 Hybrid' in text and 'blob:' not in text
            doc.close();click('Close')
            click('Map report')
            assert not q('#sourceAudio').count()
            result[lang]=qa.invariants(s)
            print(lang,'PDF, evidence, map and graph passed')
        assert not errors,errors
        browser.close()
    regression(V/'test_voice.py')
    s=qa.read('state')
    assert len(s['rows'])==484
    result['after']=qa.invariants(s)
    qa.stop();qa.start()
    assert qa.read('state')==s
    print('PASS restart and full voice workflow',result)
if __name__=='__main__':
    # Keep the host available only while this unattended browser rehearsal runs.
    if sys.platform=='win32':
        import ctypes
        ctypes.windll.kernel32.SetThreadExecutionState(0x80000001)
    try:main()
    finally:
        if sys.platform=='win32':ctypes.windll.kernel32.SetThreadExecutionState(0x80000000)
        if hasattr(qa,'process'):qa.stop()
        if qa.session.exists():qa.session.unlink()
