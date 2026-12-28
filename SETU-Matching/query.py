"""Find reviewable cross-district links to one fictional test report."""
from match import *
import sys
rows=read('test')
models=json.loads((P/'models.json').read_text())
rid=sys.argv[1] if len(sys.argv)>1 else rows[0]['id']
a=next((r for r in rows if r['id']==rid),None)
if not a:raise SystemExit('Use an ID from data/test.jsonl')
pairs=[]
for b in rows:
    if b['district']==a['district']:continue
    links=compare(a,b,models)
    if any(v['review'] for v in links.values()):pairs.append(dict(id=b['id'],district=b['district'],**links))
print(json.dumps(dict(query=rid,district=a['district'],candidates=sorted(pairs,key=lambda row:max(row[k]['score'] for k in keys),reverse=True)),indent=2))
