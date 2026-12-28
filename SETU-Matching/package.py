from match import *
import hashlib,zipfile
def load(k):return json.loads((P/(k+'.json')).read_text(encoding='utf8'))
models=load('models');evidence=load('evidence');pairs=load('audit')
rows={r['id']:r for r in read('test')}
truth={v['id']:v for v in read('truth')}
for r in rows.values():
    e=evidence[r['statement']]
    r.update(assertion=e['assertion'],flags=e['high_recall']['review'])
for p in pairs:
    a,b=rows[p['left']],rows[p['right']]
    assert a['district']!=b['district']
    p['ordinary']=all(truth[r['id']]['ordinary_agency'] for r in (a,b)) and bool(a['incident']['agency']) and a['incident']['agency']==b['incident']['agency']
    for task,v in compare(a,b,models).items():assert p[task]==v
# Confirm that an agency or household alone never triggers either task.
blank={k:{v:None for v in keys[k]} for k in keys}
blank['incident']['agency']='SIM-DEMO';blank['person']['contact']='SIM-HOME'
assert not any(v['review'] for v in compare(dict(blank,district='Pune'),dict(blank,district='Thane'),models).values())
data=dict(rows=rows,pairs=pairs,limits={k:m['threshold'] for k,m in models.items()})
(P/'SETU-Review.html').write_text((P/'review.html').read_text(encoding='utf8').replace('DATA_HERE',json.dumps(data,ensure_ascii=False).replace('<','\\u003c')),encoding='utf8')
print('Audited',len(pairs),'pairs')
dest=P.parent/'SETU-Matching.zip'
files=sorted(f for f in P.rglob('*') if f.is_file() and f.suffix in ['.py','.json','.jsonl','.md','.html','.csv'])
(P/'sha256.txt').write_text(''.join(hashlib.sha256(f.read_bytes()).hexdigest()+'  '+f.relative_to(P).as_posix()+'\n' for f in files))
with zipfile.ZipFile(dest,'w',zipfile.ZIP_DEFLATED) as z:
    for f in files+[P/'sha256.txt']:z.write(f,f.relative_to(P.parent))
with zipfile.ZipFile(dest) as z:assert z.testzip() is None
print(dest.stat().st_size)
