from network import *
import csv
def evaluate():
    totals={};audit=[];worlds={}
    for group,ids in [('original',range(1,5)),('fresh',range(5,9)),('wording',range(9,13)),('heldout',range(13,17)),('alternate',range(17,21)),('noise',range(21,25))]:
        group_sum=defaultdict(Counter)
        for n in map(str,ids):
            v2=load('v2links'+n);v1=get('links',n)
            truth=get('truth',n)['groups']
            types={a:r['kind'] for r in truth.values() for a in r['agencies']}
            rings=[set(r['agencies']) for r in truth.values() if r['kind']=='network']
            target={e for g in rings for e in itertools.combinations(sorted(g),2)}
            pred={'v1':set(map(tuple,v1['sets']['review'])),'v2':set(map(tuple,v2['proposals']))}
            worlds[n]={}
            for tag,guesses in pred.items():
                h=nx.Graph();h.add_edges_from(guesses)
                clusters=list(nx.connected_components(h))
                c=Counter(reports=v2['reports'],networks=len(rings),detected=sum(any(set(p)<=r for p in guesses) for r in rings),exact=sum(r in clusters for r in rings),mixed=sum(not any(g<=r for r in rings) for g in clusters),clusters=len(clusters),tp=len(guesses&target),fp=len(guesses-target),fn=len(target-guesses))
                for k in ['routine','busy','denial','isolated','network','legitimate']:
                    ag={a for a,v in types.items() if v==k or (k=='legitimate' and v in ['routine','busy','denial'])}
                    c[k+'_agencies']=len(ag);c[k+'_flagged']=len(ag&set(h))
                worlds[n][tag]=dict(c);group_sum[tag].update(c)
            lookup={(v['a'],v['b']):v for v in v2['details']}
            for pair in sorted(target|pred['v1']|pred['v2']):
                a,b=pair;info=lookup.get(pair,{})
                audit.append(dict(dataset=group,world=n,a=a,b=b,kind_a=types[a],kind_b=types[b],expected=pair in target,v1=pair in pred['v1'],v2=pair in pred['v2'],score=info.get('score',0),reason=info.get('reason','No shared resource'),reports=' | '.join(info.get('support',[]))))
        for k,v in group_sum.items():
            v.update({'precision':v['tp']/max(1,v['tp']+v['fp']),'recall':v['tp']/(v['tp']+v['fn']),'f1':2*v['tp']/(2*v['tp']+v['fp']+v['fn'])})
            print(group,k,*[v[t] for t in ['detected','exact','mixed','tp','fp','fn','legitimate_flagged','isolated_flagged']],round(v['precision'],3))
        totals[group]=group_sum
    old=json.loads((OLD/'metrics.json').read_text())['total']['review']
    assert all(old[k]==totals['original']['v1'][k] for k in old)
    save('metrics',dict(total=totals,worlds=worlds))
    with (P/'audit.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(audit[0]));w.writeheader();w.writerows(audit)
if __name__=='__main__':evaluate()
