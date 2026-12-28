"""Score frozen predictions. Only this evaluation layer reads the hidden scenarios."""
from simulate import load,save,P
from collections import Counter,defaultdict
import itertools,csv
def sets(edges):
    pending=[]
    for e in edges:
        a=set(e)
        for b in list(pending):
            if a&b:
                a.update(b);pending.remove(b)
        pending.append(a)
    return pending
def evaluate():
    total=defaultdict(Counter);cases=[];summaries=[]
    for n in map(str,range(1,5)):
        l=load('links'+n);truth=load('truth'+n)
        groups=truth['groups']
        rings=[set(v['agencies']) for v in groups.values() if v['kind']=='network']
        target={p for g in rings for p in itertools.combinations(sorted(g),2)}
        types={a:v['kind'] for v in groups.values() for a in v['agencies']}
        for method,pairs in l['sets'].items():
            guesses=set(map(tuple,pairs))
            components=sets(pairs)
            touched={a for p in guesses for a in p}
            c=Counter(tp=len(guesses&target),fp=len(guesses-target),fn=len(target-guesses),networks=len(rings),detected=sum(any(set(p)<=g for p in guesses) for g in rings),exact=sum(g in components for g in rings),clusters=len(components),mixed=sum(not any(group<=g for g in rings) for group in components))
            for k in ['routine','busy','denial','isolated','network','legitimate']:
                ag={a for a,v in types.items() if v==k or (k=='legitimate' and v in ['routine','busy','denial'])}
                c[k+'_agencies']=len(ag);c[k+'_flagged']=len(ag&touched)
            total[method].update(c)
            summaries.append(dict(world=n,method=method,**c))
        predicted=set(map(tuple,l['sets']['review']))
        lookup={(v['a'],v['b']):v for v in l['details']}
        for a,b in sorted(set(lookup)|target):
            key=(a,b)
            row=lookup.get(key,dict(a=a,b=b,tokens=[],support=[],gate=False))
            outcome=('detected' if key in target else 'false link') if key in predicted else ('missed' if key in target else 'held back')
            if outcome=='held back' and not row['gate'] and not (types[a]==types[b]=='busy'):continue
            cases.append(dict(world=n,**row,types=[types[a],types[b]],outcome=outcome))
    for method,c in total.items():
        c['precision']=c['tp']/max(1,c['tp']+c['fp'])
        c['recall']=c['tp']/(c['tp']+c['fn'])
        c['f1']=2*c['tp']/(2*c['tp']+c['fp']+c['fn'])
        print(method,dict(c))
    save('metrics',dict(total=total,worlds=summaries))
    save('audit',cases)
    with (P/'audit.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f)
        w.writerow(['world','agency_a','agency_b','simulation_a','simulation_b','outcome','structure_pass','resources','support_reports'])
        for a in cases:w.writerow([a['world'],a['a'],a['b'],*a['types'],a['outcome'],a['gate'],' | '.join(t[1] for t in a['tokens']),' | '.join(a['support'])])
if __name__=='__main__':evaluate()
