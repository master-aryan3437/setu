from qa_cases import *
import os,time,sys,urllib.request,urllib.error,base64,json,html
sys.path[:0]=[str(P.parent/'.setutest'),str(P/'vendor')]
from playwright.sync_api import sync_playwright
import pypdfium2 as pdf
url='http://127.0.0.1:'+os.environ.get('SETU_QA_PORT','8871')
assert not url.endswith(':8765')
def state():return json.load(urllib.request.urlopen(url+'/api/state'))
def post(route,d):
    req=urllib.request.Request(url+'/api/'+route,data=json.dumps(d,ensure_ascii=False).encode(),headers={'Content-Type':'application/json','Origin':url})
    try:
        with urllib.request.urlopen(req,timeout=110) as res:return res.status,json.load(res)
    except urllib.error.HTTPError as e:return e.code,json.load(e)
def filePayload(text,kind='txt',engine='rules'):
    b=text.encode() if isinstance(text,str) else text
    return dict(synthetic=True,data=base64.b64encode(b).decode(),kind=kind,engine=engine,language='auto')
checks={};runs=[]
def check(k,condition):
    checks[k]=bool(condition)
    print('PASS' if condition else 'FAIL',k,flush=True)
    (Q/'live.json').write_text(json.dumps(dict(checks=checks,submissions=runs),ensure_ascii=False,indent=1),encoding='utf8')
seed=state()
assert len(seed['rows'])==481
demo=dict(synthetic=True,language='en',district='Pune',statement='Synthetic test.')
for name,patch in [('no consent',dict(synthetic=False)),('invalid district',dict(district='Atlantis')),('blank text',dict(statement='   ')),('bad age',dict(age='17')),('invalid date',dict(date='2026-02-30')),('missing note',dict(recruitment='Pune')),('unpaired note',dict(recruitmentNote='A test')),('long text',dict(statement='a'*1201))]:
    check(name,post('analyse',{**demo,**patch})[0]==400)
for name,payload in [('bad PDF',filePayload(b'not a PDF','pdf')),('empty file',filePayload('')),('wrong format',filePayload('file','pptx')),('ambiguous subjects',filePayload('Missing person: Mina Rao\nMissing person: Asha Sen')),('underage',filePayload('Age: १६')),('invalid UTF-8',filePayload(b'\xff\xff'))]:
    check(name,post('extract',payload)[0]==400)
check('no write on rejection',len(state()['rows'])==481)
with sync_playwright() as pw:
    browser=pw.chromium.launch(channel='chrome',headless=True)
    p=browser.new_page(viewport=dict(width=1390,height=960));p.set_default_timeout(15000)
    errors=[];p.on('pageerror',lambda e:errors.append(str(e)))
    p.set_content('<meta charset="utf-8"><article style="font:18px/1.65 Arial;white-space:pre-wrap;margin:48px">'+html.escape(reports['en'])+'</article>')
    p.pdf(path=str(C/'en.pdf'),format='A4')
    p.goto(url)
    p.get_by_text('Live · local').first.wait_for(timeout=90000)
    def click(t):p.get_by_role('button',name=t,exact=True).first.click()
    def upload(path,engine='rules',lang='auto'):
        click('New complaint')
        p.locator('#firFile').set_input_files(str(path))
        p.locator('#firEngine').select_option(engine)
        p.locator('#firLanguage').select_option(lang)
        p.locator('#firSafe').check()
        with p.expect_response('**/api/extract',timeout=100000) as response:p.locator('#readFir').click()
        r=response.value.json();assert response.value.ok,r
        p.locator('#applyFir').click()
        return r
    def submit(name):
        p.locator('#fiction').check();start=time.monotonic()
        with p.expect_response('**/api/analyse',timeout=110000) as response:p.locator('#submit').click()
        res=response.value;s=res.json();assert res.ok,s
        p.get_by_text('Exploitation evidence',exact=True).wait_for()
        row=s['rows'][-1];rid=row['id']
        hits={k:[a for a in v if rid in a[:2]] for k,v in s['matches'].items()}
        runs.append(dict(name=name,id=rid,seconds=round(time.monotonic()-start,2),screen=s['screen'][rid],matches=hits,proposals=sum(v['review'] for v in s['links'])))
        check(name+' state',len(s['rows'])==481+len(runs) and len({r['id'] for r in s['rows']})==len(s['rows']))
        print(runs[-1],flush=True)
        return row,hits,s
    upload(P/'FIR-samples/en.pdf')
    p.locator('#firFile').set_input_files(str(C/'mr.txt'))
    p.locator('#fiction').check();p.locator('#submit').click()
    check('stale import blocked','File not applied' in p.locator('#progress').inner_text() and len(state()['rows'])==481)
    for name in ['en','mr']:
        upload(P/('FIR-samples/'+name+'.pdf'))
        r,h,s=submit('demo-'+name)
        if name=='en':check('Pune expected pairs',len(h['person'])==1 and len(h['incident'])==2)
        else:check('Nanded secondary proposal',len([v for v in s['links'] if v['queue']=='secondary' and r['id'] in v['support']])==1 and runs[-1]['proposals']==22)
    for lang,ext,person,district,date,origin,destination in [('en','pdf','Asha Patil','Pune','2026-08-03','Satara','Nagpur'),('mr','txt','आशा पाटील','Nagpur','2026-08-03','Satara','Nagpur'),('hi','docx','मीना जोशी','Thane','2026-09-18','Pune','Thane')]:
        draft=upload(C/(lang+'.'+ext))
        f=draft['fields'];check(lang+' extraction',draft['language']==lang and f['given']+' '+f['surname']==person and f['district']==district and f['date']==date and f['origin']==origin and f['destination']==destination and f['statement']==reports[lang].splitlines()[-3].split(': ')[1])
        if lang=='en':
            p.locator('[name=recruitment]').select_option('Satara')
            p.locator('[name=recruitmentNote]').fill('Fictional QA meeting in Satara.')
        r,h,s=submit('new-'+lang)
        check(lang+' screen',s['screen'][r['id']]==('check wording' if lang=='hi' else 'strong'))
        if lang=='en':
            first=r['id'];click('Map report');click('Recruitment')
            check('recruitment source','Fictional QA meeting in Satara.' in p.locator('#geoDetail').inner_text())
        if lang=='mr':
            check('cross-script worker and journey',all(any(first in pair[:2] and pair[3]=='review' for pair in h[k]) for k in h))
            p.locator('#notes').fill('QA source check / मूळ कागदपत्र तपासा')
            p.locator('#decision').select_option(label='Needs corroboration');click('Save review')
            with p.expect_download() as d:click('Export JSON')
            check('JSON saved review',json.loads(d.value.path().read_text(encoding='utf8'))['savedReview']['decision']=='Needs corroboration')
            click('Investigation PDF')
            check('private note default','QA source check' not in p.locator('#briefLayer').inner_text())
            with p.expect_download(timeout=100000) as dl:click('Download PDF')
            path=Q/'Marathi-QA.pdf';dl.value.save_as(str(path))
            doc=pdf.PdfDocument(path);txt='\n'.join(pg.get_textpage().get_text_bounded() for pg in doc)
            check('PDF ids and privacy',first in txt and r['id'] in txt and 'QA source check' not in txt)
            doc[1].render(scale=1.1).to_pil().save(Q/'statement.png')
            doc.close();click('Close')
        if lang=='hi':
            check('shared recruiter without false link',not h['person'] and not h['incident'] and not any(v['review'] and 'AG-QA88991' in [v['a'],v['b']] for v in s['links']))
    row,h,s=None,None,None
    click('New complaint')
    p.locator('[name=statement]').fill('I paid for my own ticket. I chose to work at the warehouse and was free to leave. My full wages were paid.')
    p.locator('[name=district]').select_option('Latur')
    p.locator('[name=agency]').fill('AG-QA77445')
    row,h,s=submit('mixed')
    check('guarded mixed assertion',s['screen'][row['id']]=='check wording' and all(row['id'] not in v['support'] for v in s['links']))
    for lang,file,person in [('en','English','Rita Rao'),('mr','Marathi','रचना गायकवाड'),('hi','Hindi','पिंकी गुप्ता')]:
        draft=upload(P/'FIR-samples/V0.3'/f'{file}.txt','v3',lang)
        check(lang+' V3 review',draft['fields']['given']+' '+draft['fields']['surname']==person and 'recruiter' not in draft['fields'])
        p.locator('[name=district]').select_option('Jalgaon')
        p.locator('[name=statement]').fill({'en':'My neighbour suspects that wages were withheld, but I cannot verify this.','mr':'मुकादमाने पगार रोखला असावा, पण या माहितीची पुष्टी झालेली नाही.','hi':'सुना है कि मजदूरी रोकी गई है, लेकिन इसकी पुष्टि नहीं हुई है।'}[lang])
        r,h,s=submit('verified draft '+lang)
        check(lang+' uncertain withheld',s['screen'][r['id']]=='check wording')
    p.reload();p.get_by_text('Live · local').first.wait_for()
    click('Review log');check('notes persist on refresh','QA source check' in p.locator('main').inner_text())
    click('Investigation map');click('Reset map');click('Reports')
    check('map count',str(481+len(runs))+' reports' in p.locator('.geoStats').inner_text())
    check('persisted register',json.loads((P/('session-'+url.split(':')[-1]+'.json')).read_text(encoding='utf8'))==state())
    check('no browser errors',not errors)
    browser.close()
print('Summary',len(checks),[k for k,v in checks.items() if not v])
assert all(checks.values())
