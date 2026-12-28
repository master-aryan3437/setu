from pathlib import Path
import sys,subprocess,hashlib,json,random
P=Path(__file__).resolve().parent
OLD=P.parent/'SETU-Graph-v0.1'
sys.path.insert(0,str(OLD))
from simulate import world
def save(k,d):(P/(k+'.json')).write_text(json.dumps(d,ensure_ascii=False),encoding='utf8')
def load(k):return json.loads((P/(k+'.json')).read_text(encoding='utf8'))
def bank(path):
    sets={}
    for s in path.read_text(encoding='utf8').splitlines():
        if s.startswith('@'):kind=s[1:];sets[kind]=[]
        else:sets[kind].append(s.split('|'))
    return sets
if __name__=='__main__':
    from graph import build,nx,scores
    root=P.parent/'SETU-Evidence-Engine-V1.0'
    alt=bank(P/'alternate.txt')
    ref={s:(k,j) for k,g in bank(OLD/'quotes.txt').items() for row in g for j,s in enumerate(row)}
    texts=[t for g in alt.values() for row in g for t in row]
    assert set(texts).isdisjoint(ref)
    if not (P/'alternate_scores.json').exists():
        assert hashlib.sha256((root/'sha256.txt').read_bytes()).hexdigest()=='95071195b1ce160deb8c5922118a61d2d070592416e4a390a1aa8177bad23eb7'
        result=json.loads(subprocess.check_output([sys.executable,str(root/'evidence.py')],input=json.dumps(texts).encode()))
        save('alternate_scores',dict(zip(texts,result)))
    extra=load('alternate_scores');assert set(extra)==set(texts)
    scores.update(extra)
    for n in range(5,25):
        if (P/('graph'+str(n)+'.json')).exists() and (P/('links'+str(n)+'.json')).exists():continue
        d,t=world((973150 if n<13 else 5418670)+n)
        if 9<=n<=12 or n>=17:
            rng=random.Random(889+n)
            chosen={}
            for r in d:
                k,j=ref[r['statement']]
                key=t['reports'][r['id']]['person']
                r['statement']=chosen.setdefault(key,rng.choice(alt[k]))[j]
        if n>=21:
            noise=random.Random(110011+n)
            from generate import sectors
            for row in d:
                roll=noise.random()
                if roll<.30:row['incident']['sector']=None
                elif roll<.55:row['incident']['sector']=noise.choice(sectors)
        save('world'+str(n),d);save('truth'+str(n),t)
        links,g=build(d)
        save('graph'+str(n),nx.node_link_data(g,edges='edges'));save('links'+str(n),links)
        print('Baseline ready',n,len(d),flush=True)
