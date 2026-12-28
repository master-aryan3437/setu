"""Primary queue requires at least two distinct supporting source buckets per side, regardless of resources."""
from safeguard import *
def primary(v):
    return v['review'] and min(v['source_counts'])>=2
if __name__=='__main__':
    from graph import build as baseline,scores
    from generate import sectors
    alt=bank(P/'alternate.txt')
    ref={s:(k,j) for k,g in bank(OLD/'quotes.txt').items() for row in g for j,s in enumerate(row)}
    scores.update(load('alternate_scores'))
    for num in range(37,61):
        n=str(num)
        d,t=world(8119450+num)
        if num>=45:
            rng=random.Random(7313+num);chosen={}
            for r in d:
                k,j=ref[r['statement']]
                key=t['reports'][r['id']]['person']
                r['statement']=chosen.setdefault(key,rng.choice(alt[k]))[j]
        if num>=53:
            noise=random.Random(75333+num)
            for row in d:
                roll=noise.random()
                if roll<.30:row['incident']['sector']=None
                elif roll<.55:row['incident']['sector']=noise.choice(sectors)
        save('world'+n,d);save('truth'+n,t)
        links,g=baseline(d)
        save('graph'+n,nx.node_link_data(g,edges='edges'));save('links'+n,links)
        build(n)
