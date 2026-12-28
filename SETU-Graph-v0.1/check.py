"""Counterfactual diagnostic only. Exclude a misclassified denial from support, leave the graph benchmark untouched."""
from simulate import load,save
import itertools
from datetime import date
from collections import Counter
bad='No one kept us inside after the shift ended.'
summary=Counter()
for w in ['1','2','3','4']:
    g=load('graph'+w)
    reports={v['id']:v for v in g['nodes'] if v['kind']=='report'}
    agencies={e['source']:e['target'].split(':',1)[1] for e in g['edges'] if e['kind']=='agency'}
    for v in reports.values():summary['occurrences']+=int(v['statement']==bad)
    for c in load('audit'):
        if c['world']!=w or not c['support']:continue
        pool=[v for k,v in reports.items() if agencies.get(k) in (c['a'],c['b']) and v['statement']!=bad and v['assertion'] in ['AFFIRMED','MIXED'] and set(v['labels'])-{'ASSISTANCE_REQUEST'}]
        def qualifies(group):
            if len({a['person'] for a in group})<3 or len({a['district'] for a in group})<2:return False
            for u,v in itertools.combinations(group,2):
                if any(not a['date'] or not set(a['labels'])&{'DEBT_COERCION','FORCED_WORK','MOVEMENT_RESTRICTION','THREAT','PHYSICAL_ABUSE'} for a in [u,v]):continue
                if u['incident']==v['incident'] or agencies[u['id']]==agencies[v['id']]:continue
                if 5<=abs((date.fromisoformat(u['date'])-date.fromisoformat(v['date'])).days)<=120:return True
            return False
        if any(qualifies(t) for t in itertools.combinations(pool,3)):
            summary[c['outcome']]+=1
            summary['with_legitimate']+=int(any(k in ['routine','busy','denial'] for k in c['types']))
        else:summary['removed_'+c['outcome']]+=1
print(summary);save('diagnostic',summary)
