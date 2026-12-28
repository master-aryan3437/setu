from features import *
import hashlib,zipfile
models=load('selection')
limits={t:v['thresholds'].get('priority',v['thresholds']['standard']) for t,v in models.items()}
ev=json.loads((OLD/'evidence.json').read_text(encoding='utf8'))
rows={r['id']:r for r in baseline.read('test')}
for r in rows.values():
    e=ev[r['statement']]
    r.update(assertion=e['assertion'],flags=e['high_recall']['review'])
pairs=load('audit')
data=dict(rows=rows,pairs=pairs,limits=limits)
html=(OLD/'review.html').read_text(encoding='utf8')
html=html.replace('Cross-district review','Matching V0.2 · Cross-district review').replace('Compare identity and journey independently.','The default review uses standard person matching and priority incident matching. Compare the V0.1 and V0.2 decisions below.')
html=html.replace('<option value="all">','<option value="fixed">False links removed</option><option value="added">New true links</option><option value="lost">True links lost</option><option value="reserve">Secondary review</option><option value="all">')
html=html.replace('all:p=>true','fixed:p=>tasks.some(t=>p[t].old&&!p[t].review&&!p.truth[t]),added:p=>tasks.some(t=>!p[t].old&&p[t].review&&p.truth[t]),lost:p=>tasks.some(t=>p[t].old&&!p[t].review&&p.truth[t]),reserve:p=>tasks.some(t=>p[t].sensitive&&!p[t].review),all:p=>true')
html=html.replace("<strong>'+(a.review?'Review link':'Below review rule')","<small>V0.1 · '+(a.old?'Suggested':'Below rule')+' → V0.2</small> <strong>'+(a.review?'Review link':a.sensitive?'Secondary':'Below review rule')")
html=html.replace('Missing fields do not count as agreements.','The table summarizes direct field comparisons. V0.2 also uses route context and other reports. Secondary candidates fall below the default cutoff.')
html=html.replace('DATA_HERE',json.dumps(data,ensure_ascii=False).replace('<','\\u003c'))
(P/'SETU-Review-v02.html').write_text(html,encoding='utf8')
dest=P.parent/'SETU-Matching-v0.2.zip'
files=[f for f in P.iterdir() if f.suffix in ['.py','.html','.md','.json','.joblib','.csv','.txt'] and f.name!='sha256.txt']
files.extend(OLD/n for n in ['generate.py','match.py','models.json','metrics.json','review.html','evidence.json'])
files.extend((OLD/'data').glob('*.jsonl'))
(P/'sha256.txt').write_text(''.join(hashlib.sha256(f.read_bytes()).hexdigest()+'  '+f.relative_to(P.parent).as_posix()+'\n' for f in sorted(files)))
with zipfile.ZipFile(dest,'w',zipfile.ZIP_DEFLATED) as z:
    for f in files+[P/'sha256.txt']:z.write(f,f.relative_to(P.parent))
with zipfile.ZipFile(dest) as z:assert z.testzip() is None
print(dest.stat().st_size)
