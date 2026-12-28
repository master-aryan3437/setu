import json,sys,urllib.request
from pathlib import Path
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parent/'.setutest'))
from playwright.sync_api import sync_playwright
url='http://127.0.0.1:8765'
def count():return len(json.load(urllib.request.urlopen(url+'/api/state'))['rows'])
start=count()
cases=json.loads((P/'fir_v3/final_audit.json').read_text(encoding='utf8'))
samples=P/'FIR-samples'/'V0.3'
samples.mkdir(exist_ok=True)
with sync_playwright() as pw:
 b=pw.chromium.launch(channel='chrome',headless=True)
 page=b.new_page(viewport=dict(width=1360,height=960));page.goto(url)
 errors=[]
 page.on('pageerror',lambda e:errors.append(str(e)))
 page.get_by_text('Live · local').first.wait_for(timeout=60000)
 page.get_by_role('button',name='New complaint',exact=True).first.click()
 for i,name in [(0,'English'),(10,'Marathi'),(19,'Hindi'),(27,'Romanised-Marathi'),(31,'Romanised-Hindi'),(4,'Unconfirmed'),(13,'Denial'),(14,'Speculative'),(9,'OCR-noise'),(8,'Two-workers'),(0,'Long-report')]:
    r=cases[i];text=r['text']
    if name=='Long-report':text+='\n'+'Supporting paperwork was added to the file. '*115
    path=samples/(name+'.txt');path.write_text(text,encoding='utf8')
    page.locator('#firFile').set_input_files(str(path))
    page.locator('#firEngine').select_option('v3')
    page.locator('#firLanguage').select_option(r['lang'][:2])
    page.locator('#firSafe').check()
    with page.expect_response('**/api/extract',timeout=90000) as event:page.locator('#readFir').click()
    draft=event.value.json()
    print(name,event.value.status,draft.get('error'),draft.get('fields'),flush=True)
    assert event.value.status==200
    page.get_by_text('V0.3 · Proposed relationships').wait_for()
    recruiters=[draft['entities'][e['target']]['value'] for e in draft['edges'] if e['role']=='recruiter']
    if name=='Two-workers':
        assert not draft['edges']
        page.locator('summary').filter(has_text='Review one person').click()
        page.locator('#sourcePassage').evaluate("e=>e.setSelectionRange(0,e.value.indexOf('Missing worker Anita'))")
        with page.expect_response('**/api/extract') as ev:page.locator('#readSelection').click()
        print('excerpt',ev.value.json().get('fields'),flush=True)
        assert ev.value.json()['fields']['given']=='Meena'
    elif name=='Long-report':assert 'previous' not in draft
    elif i in [4,13,14,9]:assert not recruiters
    else:
        assert recruiters==[r['v3']['recruiter']]
        page.locator('#applyFir').click()
        assert not page.locator('[name=recruiter]').input_value()
    if name=='Denial':
        page.get_by_text('Compare V0.2',exact=False).click()
        page.get_by_text('V0.3 · Proposed relationships').evaluate('el=>el.scrollIntoView({block:"center"})')
        page.screenshot(path=str(P/'fir_v3/review.png'))
 b.close()
assert not errors,errors
assert count()==start
print('PASS unchanged',start)
