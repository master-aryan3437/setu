"""Only preview existing synthetic narratives, no case submissions."""
from pathlib import Path
import urllib.request,os,json,base64
P=Path(__file__).parent
url='http://127.0.0.1:'+os.environ.get('SETU_QA_PORT','8765')
def state():return json.load(urllib.request.urlopen(url+'/api/state'))
start=state()
cases=json.loads((P/'fir_v3/final_audit.json').read_text(encoding='utf8'))
output=[]
for i,r in enumerate(cases,1):
    body=dict(kind='txt',engine='v3',language=r['lang'][:2],synthetic=True,data=base64.b64encode(r['text'].encode()).decode())
    req=urllib.request.Request(url+'/api/extract',data=json.dumps(body).encode(),headers={'Origin':url,'Content-Type':'application/json'})
    draft=json.load(urllib.request.urlopen(req,timeout=90))
    ent=draft['entities']
    assert 'recruiter' not in draft['fields']
    edges={(ent[e['source']]['value'],e['role'],ent[e['target']]['value']) for e in draft['edges'] if e['role']=='recruiter'}
    gold={tuple(a) for a in r['gold'] if a[1]=='recruiter'}
    output.append(dict(case=i,lang=r['lang'],group=r['group'],correct=len(edges&gold),false_links=len(edges-gold),missed=len(gold-edges)))
summary={k:sum(row[k] for row in output) for k in ('correct','false_links','missed')}
print(len(cases),summary)
(P/'validation/roles.json').write_text(json.dumps(dict(summary=summary,rows=output),indent=2))
assert start==state()
print('Preview only, register unchanged',len(start['rows']))
