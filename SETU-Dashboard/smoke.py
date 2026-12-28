from pathlib import Path
import json,urllib.request as req
P=Path(__file__).parent
url='http://127.0.0.1:8767'
def get(path):return json.load(req.urlopen(url+path,timeout=30))
print(get('/api/status'),flush=True)
s=json.loads((P/'seed.json').read_text(encoding='utf8'))
r=next(v for v in s['rows'] if v['id']=='SIM-FA32E972424')
d={**r['person'],**r['incident'],'district':'Pune','language':'en','statement':'They forced me to keep working to clear the advance.','synthetic':True}
d={k:str(v) if v is not None and k!='synthetic' else v for k,v in d.items()}
(P/'example.json').write_text(json.dumps(d,ensure_ascii=False),encoding='utf8')
out=json.load(req.urlopen(req.Request(url+'/api/analyse',data=json.dumps(d).encode(),headers={'Origin':url,'Content-Type':'application/json'}),timeout=100))
rid=out['rows'][-1]['id']
print(rid,[(k,[(x[2],x[3]) for x in v if rid in x[:2]]) for k,v in out['matches'].items()],out['screen'][rid],len(out['rows']))
assert out['rows'][-1]['district']=='Pune'
assert all(any(rid in x[:2] for x in v) for v in out['matches'].values())
assert any(v['review'] and r['incident']['agency'] in [v['a'],v['b']] for v in out['links'])
(P/'example_result.json').write_text(json.dumps(out,ensure_ascii=False,separators=(',',':')),encoding='utf8')
