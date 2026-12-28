"""Separate sensitivity experiment. The locked model is unchanged."""
from network import *
from prepare import bank
from simulate import world
import random
def keep(v):
    return bool(v['review'] and (v['resource']>=1.8 or min(v['source_counts'])>=2))
def make():
    from graph import build as baseline,scores
    from generate import sectors
    alt=bank(P/'alternate.txt')
    ref={s:(k,j) for k,g in bank(OLD/'quotes.txt').items() for row in g for j,s in enumerate(row)}
    scores.update(load('alternate_scores'))
    for num in range(25,37):
        n=str(num)
        d,t=world(736450+num)
        if num>=29:
            rng=random.Random(1789+num);chosen={}
            for r in d:
                k,j=ref[r['statement']]
                key=t['reports'][r['id']]['person']
                r['statement']=chosen.setdefault(key,rng.choice(alt[k]))[j]
        if num>=33:
            noise=random.Random(78331+num)
            for row in d:
                roll=noise.random()
                if roll<.30:row['incident']['sector']=None
                elif roll<.55:row['incident']['sector']=noise.choice(sectors)
        save('world'+n,d);save('truth'+n,t)
        links,g=baseline(d)
        save('graph'+n,nx.node_link_data(g,edges='edges'));save('links'+n,links)
        build(n)
if __name__=='__main__':make()
