import json,sys,urllib.request
from pathlib import Path
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parent/'.setutest'))
from playwright.sync_api import sync_playwright
url='http://127.0.0.1:8765'
def count():return len(json.load(urllib.request.urlopen(url+'/api/state'))['rows'])
start=count()
cases=json.loads((P/'fir_v2/audit.json').read_text(encoding='utf8'))
with sync_playwright() as pw:
 b=pw.chromium.launch(channel='chrome',headless=True)
 page=b.new_page(viewport=dict(width=1350,height=950));page.goto(url)
 page.on('pageerror',lambda e:print(e))
 page.get_by_text('Live · local').first.wait_for(timeout=60000)
 page.get_by_role('button',name='New complaint',exact=True).first.click()
 for lang,row in zip(['en','mr','hi'],cases[::30]):
    path=P/'FIR-samples'/('narrative-'+lang+'.txt')
    path.write_text(row['text'],encoding='utf8')
    page.locator('#firFile').set_input_files(str(path))
    page.locator('#firEngine').select_option('xlmr')
    page.locator('#firLanguage').select_option(lang)
    page.locator('#firSafe').check()
    with page.expect_response('**/api/extract') as event:page.locator('#readFir').click()
    draft=event.value.json()
    print(lang,event.value.status,draft.get('error'),draft.get('fields'),flush=True)
    assert draft['edges'] and len(draft['edges'])==len(row['relationships'])
    page.get_by_text('V0.2 · Proposed relationships').wait_for()
    page.get_by_text('Compare V0.1',exact=False).click()
    if lang=='mr':
        page.get_by_text('V0.2 · Proposed relationships').evaluate('el=>el.scrollIntoView({block:"center"})')
        page.screenshot(path=str(P/'fir_v2/narrative.png'))
    page.locator('#applyFir').click()
    fields=page.evaluate("Object.fromEntries(new FormData(document.querySelector('#complaint')))")
    assert fields['given']+' '+fields['surname']==row['expected']['subject']
    assert not fields['recruiter']
 b.close()
assert count()==start
print('PASS unchanged register',start)
