from simulate import *
from collections import defaultdict
import zipfile,hashlib
cases=load('audit')
rows={};org=defaultdict(list);neighbors=defaultdict(list)
for w in ['1','2','3','4','original']:
    g=load('graph'+w)
    if w=='original':
        cases.extend(dict(r,world=w,outcome='unscored',types=['unknown','unknown']) for r in load('linksoriginal')['details'] if r['support'])
    for node in g['nodes']:
        if node['kind']=='report':
            assert node['id'] not in rows
            rows[node['id']]=node
    for e in g['edges']:
        a,b=e['source'],e['target']
        if e['kind']=='agency':
            agency=b.split(':',1)[1];rows[a]['agency']=agency;org[w+'|'+agency].append(a)
        if e['kind'].startswith('possible_'):
            for k,v in [(a,b),(b,a)]:neighbors[k].append(e['kind'].replace('_',' ')+' '+v+' ('+format(e['score'],'.3f')+')')
for q in cases:
    for k in ['a','b']:assert org[q['world']+'|'+q[k]]
    if q['support']:
        reports=[rows[r] for r in q['support']]
        assert {r['agency'] for r in reports}=={q['a'],q['b']}
        assert len({r['person'] for r in reports})==3
        assert len({r['district'] for r in reports})>=2
html=(P/'viewer.tpl').read_text(encoding='utf8').replace('PAYLOAD',json.dumps(dict(cases=cases,rows=rows,org=org,neighbors=neighbors),ensure_ascii=False).replace('<','\\u003c'))
(P/'SETU-Graph.html').write_text(html,encoding='utf8')
files=sorted(f for f in P.iterdir() if f.is_file() and f.name!='sha256.txt')
(P/'sha256.txt').write_text(''.join(hashlib.sha256(f.read_bytes()).hexdigest()+'  '+f.name+'\n' for f in files))
dest=P.parent/'SETU-Graph-v0.1.zip'
with zipfile.ZipFile(dest,'w',zipfile.ZIP_DEFLATED) as z:
    for f in files+[P/'sha256.txt']:z.write(f,f.relative_to(P.parent))
with zipfile.ZipFile(dest) as z:assert z.testzip() is None
print('verified',dest.stat().st_size)
