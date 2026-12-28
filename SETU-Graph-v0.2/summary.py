import hashlib
from queues import *
assert hashlib.sha256((P/'queues.py').read_bytes()).hexdigest()==(P/'queues.sha').read_text().strip().lower()
import csv,hashlib,zipfile
for row in load('lock'):
    assert hashlib.sha256((P/row['Path'].split(chr(92))[-1]).read_bytes()).hexdigest()==row['Hash'].lower()
assert hashlib.sha256((P/'safeguard.py').read_bytes()).hexdigest()==(P/'safeguard.sha').read_text().strip().lower()
totals=defaultdict(lambda:defaultdict(Counter))
agencies=defaultdict(list);audit=[];raw=load('metrics')
groups=['original','fresh','wording','heldout','alternate','noise','confirm1','confirm2','confirm3']
for num in range(1,61):
    n=str(num);pool=groups[(num-1)//4] if num<=36 else ['final1','final2','final3'][(num-37)//8];cohort='final' if num>36 else 'development' if num<=12 else 'locked' if num<=24 else 'confirm'
    data=load('v2links'+n);base=get('links',n)
    truth=get('truth',n)['groups']
    kinds={a:g['kind'] for g in truth.values() for a in g['agencies']}
    rings=[set(g['agencies']) for g in truth.values() if g['kind']=='network']
    gold={p for g in rings for p in itertools.combinations(sorted(g),2)}
    details={(r['a'],r['b']):r for r in data['details']}
    original=set(map(tuple,base['sets']['review']));new=set(map(tuple,data['proposals']))
    safe={k for k,v in details.items() if keep(v)}
    main={k for k,v in details.items() if primary(v)}
    assert main<=safe<=new
    for tag,edges in [('v1',original),('v2',new),('safe',safe),('primary',main)]:
        h=nx.Graph();h.add_edges_from(edges)
        comps=list(nx.connected_components(h))
        c=Counter(reports=data['reports'],detected=sum(any(set(e)<=r for e in edges) for r in rings),exact=sum(r in comps for r in rings),networks=len(rings),tp=len(edges&gold),fp=len(edges-gold),fn=len(gold-edges),mixed=sum(not any(g<=r for r in rings) for g in comps))
        for key in ['legitimate','isolated']:
            ids={a for a,v in kinds.items() if (key=='legitimate' and v in ['routine','busy','denial']) or v==key}
            c[key+'_agencies']=len(ids);c[key+'_flagged']=len(ids&set(h))
        if num<=24 and tag in ['v1','v2']:assert all(raw['worlds'][n][tag][k]==v for k,v in c.items())
        for key in [cohort,pool]:totals[key][tag].update(c)
    for r in load('v2graph'+n)['nodes']:
        if r['kind']=='report' and r.get('agency'):agencies[n+r['agency']].append(r)
    for a,b in sorted(gold|new|original):
        p=(a,b)
        v=details.get(p,dict(tokens=[],score=0,resource=0,community=False,context=0,evidence=0,support=[],reason='No shared resource'))
        assert not v['support'] or set(v['support'])<={r['id'] for k in p for r in agencies[n+k]}
        audit.append({'a':a,'b':b,'world':num,'set':pool,'cohort':cohort,'types':[kinds[a],kinds[b]],'true':p in gold,'old':p in original,'new':p in main,'extended':p in new,'safe':p in safe,'info':v})
for cohort,versions in totals.items():
    for tag,c in versions.items():
        c['precision']=c['tp']/max(1,c['tp']+c['fp'])
        c['recall']=c['tp']/(c['tp']+c['fn'])
        c['f1']=2*c['tp']/(2*c['tp']+c['fp']+c['fn'])
        if cohort in ['final','original']:print(cohort,tag,dict(c))
save('summary',totals)
with (P/'links_audit.csv').open('w',encoding='utf-8-sig',newline='') as stream:
    w=csv.writer(stream);w.writerow(['world','cohort','sample','left','right','left_type','right_type','true_link','v01','v02_primary','v02_including_secondary','exploratory_guard','reason','support'])
    for q in audit:w.writerow([q['world'],q['cohort'],q['set'],q['a'],q['b'],*q['types'],q['true'],q['old'],q['new'],q['extended'],q['safe'],q['info']['reason'],' | '.join(q['info']['support'])])
html=(P/'viewer.tpl').read_text(encoding='utf8').replace('DATA_HERE',json.dumps(dict(audit=audit,totals=totals,agencies=agencies),ensure_ascii=False).replace('<','\\u003c'))
(P/'SETU-Graph-v02.html').write_text(html,encoding='utf8')

