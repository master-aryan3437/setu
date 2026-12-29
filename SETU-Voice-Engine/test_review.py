"""Browser regression for incorrect, missing and uncertain polarity. Mock ASR only."""
from pathlib import Path
import sys,json,os
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parent/'.setutest'))
from playwright.sync_api import sync_playwright
from review import annotate,cues,places
from score import distance
assert distance('abc','ac')==1 and distance([],['x'])==1
assert places('पुने')==[['पुने','पुणे']]
assert not cues('Nobodyx') and cues('नाही.') and cues('नहीं।')
with sync_playwright() as pw:
 b=pw.chromium.launch(channel='chrome',headless=True)
 page=b.new_page()
 page.set_default_timeout(8000)
 errors=[]
 page.on('pageerror',lambda e:errors.append(str(e)))
 page.goto('http://127.0.0.1:'+os.environ.get('SETU_PORT','8777'))
 assert page.evaluate("voiceLoop('वावावावावावावावा') && !voiceLoop('मी काम केले नाही')")
 assert page.evaluate("voiceReferences('पाटील','पाटिल').length===1 && voiceReferences('पाटील','पाटील').length===0")
 q=page.locator
 page.get_by_role('button',name='New complaint').first.click()
 q('#voiceEngine').select_option('small2')
 page.route('**/api/voice',lambda route:route.fulfill(json=reply))
 rows=json.loads((P/'benchmark/cases.json').read_text('utf8'))
 for lang in ['hi','mr']:
    for negative in [0,1]:
        correct=next(r for r in rows if r['id']==lang+'0'+str(negative))
        wrong=next(r for r in rows if r['id']==lang+'0'+str(1-negative))
        reply=dict(language=lang,engine='small2',uncertain=False,segments=[annotate(dict(text=wrong['reference'],start=0,end=2,words=[]))])
        q('#voiceFile').set_input_files(P/'benchmark'/(correct['id']+'.wav'))
        q('#voiceConsent').check()
        q('#voiceRun').click()
        choice=q('.polarity')
        check=q('#voiceDraft section input')
        choice.select_option('unsure')
        assert check.is_disabled()
        answer='yes' if negative else 'no'
        choice.select_option(answer)
        assert check.is_disabled()
        q('#voiceVerified').check()
        q('#voiceApply').click()
        assert 'review' in q('#voiceInfo').inner_text()
        q('#voiceDraft textarea').fill(correct['reference'])
        assert choice.input_value()=='' and not q('#voiceVerified').is_checked()
        choice.select_option(answer)
        assert check.is_enabled()
        check.check()
        q('#voiceEngine').select_option('v1')
        assert q('#voiceDraft textarea').count()==0
        q('#voiceEngine').select_option('small2')
        print(correct['id'],'passed')
 assert not errors,errors
 b.close()
