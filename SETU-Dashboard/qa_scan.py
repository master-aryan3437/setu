from qa_cases import *
import sys,json,urllib.request,os,base64
sys.path.insert(0,str(P.parent/'.setutest'))
from playwright.sync_api import sync_playwright
url='http://127.0.0.1:'+os.environ.get('SETU_QA_PORT','8871')
assert not url.endswith(':8765')
results={}
def parse(path,lang,ocr):
    d=dict(kind=path.suffix[1:],language=lang,force=ocr,data=base64.b64encode(path.read_bytes()).decode(),synthetic=True)
    req=urllib.request.Request(url+'/api/extract',data=json.dumps(d).encode(),headers={'Content-Type':'application/json','Origin':url})
    return json.load(urllib.request.urlopen(req,timeout=120))
for lang in ['en','mr','hi']:
    path=P/'FIR-samples'/(lang+'.pdf')
    original=parse(path,lang,False)['fields']
    sample=parse(path,lang,True)
    check=sample['fields']
    bad={k:[v,check.get(k)] for k,v in original.items() if check.get(k)!=v}
    results[lang]={'total':len(original),'different_or_missing':bad,'extra':sorted(set(check)-set(original)),'warning':any('OCR' in s for s in sample['warnings'])}
    conflicts=sample.get('ocrConflicts',{})
    results[lang]['withheld']=sorted(conflicts)
    assert all(k not in check and any('OCR conflict for '+k in w for w in sample['warnings']) for k in conflicts)
    assert not set(bad)-set(conflicts),bad
    print(lang,results[lang],flush=True)
    assert results[lang]['warning']
    (Q/'scans.json').write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf8')
with sync_playwright() as pw:
 b=pw.chromium.launch(channel='chrome',headless=True)
 page=b.new_page(viewport=dict(width=390,height=844))
 page.goto(url);page.get_by_text('Live · local').first.wait_for(timeout=90000)
 def click(s):page.get_by_role('button',name=s,exact=True).first.click()
 click('Menu');click('New complaint')
 page.locator('#firFile').set_input_files(str(P/'FIR-samples/mr.png'))
 page.locator('#firLanguage').select_option('mr')
 page.locator('#firSafe').check()
 click('Extract details')
 page.locator('#applyFir').wait_for(timeout=90000)
 assert 'OCR used' in page.locator('#firPreview').inner_text()
 assert 'No exact register match' in page.locator('#firPreview').inner_text()
 click('Apply to editable form')
 page.locator('#fiction').check()
 assert not page.locator('#complaint').evaluate('f=>f.checkValidity()')
 page.locator('#ocrChecked').check()
 assert page.locator('#complaint').evaluate('f=>f.checkValidity()')
 print('PASS mandatory scan review')
 print('mobile OCR width',page.evaluate('document.documentElement.scrollWidth'))
 page.goto((P/'SETU.html').as_uri())
 page.set_viewport_size(dict(width=1360,height=960))
 for sample in ['Pune','Nanded','Pune']:
    click('New complaint');click('Load '+sample+' example')
    page.locator('#fiction').check();click('Run sample replay')
    main=page.locator('main').inner_text()
    assert ('1 new agency proposal ' in main) if sample=='Nanded' else ('Person matches · 1' in main and 'Journey matches · 2' in main)
    click('Overview')
    assert page.locator('.tile').first.locator('b').inner_text()=='482'
 print('PASS PNG warnings and offline replay isolation')
 b.close()
