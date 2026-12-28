"""Self-contained synthetic worlds. Truth and observations are written separately."""
from pathlib import Path
import sys,json,random
from datetime import date,timedelta
P=Path(__file__).resolve().parent
sys.path.insert(0,str(P.parent/'SETU-Matching'))
from generate import districts,first,last,marks,sectors
def save(k,d):(P/(k+'.json')).write_text(json.dumps(d,ensure_ascii=False,indent=1),encoding='utf8')
def load(k):return json.loads((P/(k+'.json')).read_text(encoding='utf8'))
def world(seed):
    r=random.Random(seed)
    pick=r.choice
    def token(kind):return kind+'-'+f'{r.getrandbits(44):011X}'
    def yes(p):return r.random()<p
    def seen(x,p):return None if yes(p) else x
    banks={}
    for s in (P/'quotes.txt').read_text(encoding='utf8').splitlines():
        if s.startswith('@'):cat=s[1:];banks[cat]=[]
        else:banks[cat].append(s.split('|'))
    groups=['network']*12+['routine']*6+['busy']*6+['denial']*6+['isolated']*6
    r.shuffle(groups)
    truth={'groups':{},'reports':{}};rows=[]
    pools={k:[token(k) for _ in range(n)] for k,n in [('vehicle',20),('worksite',22),('recruiter',30),('pickup',14)]}
    for typ in groups:
        gid=token('group')
        agencies=[token('AG') for _ in range(pick([2,2,3]))]
        truth['groups'][gid]=dict(kind=typ,agencies=agencies)
        # Every group can reuse sites, vehicles and recruiters. Some resources serve multiple groups.
        shared={k:pick(pool) if yes(.42) else token(k) for k,pool in pools.items()}
        if typ=='busy':shared={k:pick(pool[:4]) for k,pool in pools.items()}
        sector=pick(sectors)
        start=date(2026,1,1)+timedelta(days=r.randrange(160))
        zone=r.sample(districts,5)
        for ai,ag in enumerate(agencies):
            local={k:pick(pool) for k,pool in pools.items()}
            for trip in range(3 if typ=='busy' else 2):
                origin,destination,other=r.sample(zone,3)
                when=start+timedelta(days=trip*28+r.randrange(19))
                eid=token('episode')
                resources={k:shared[k] if yes(.76) else local[k] for k in shared}
                for worker in range(2):
                    pid=token('worker')
                    given,sur,rel=pick(first),pick(last),pick(first)
                    age=r.randrange(21,49);mark=pick(marks);contact=token('HOUSE')
                    # Network status is planted at the group level before observing quotes.
                    # Isolated harm is confined to one journey at one agency.
                    if typ=='network':cat=r.choices(['coercion','concern','ambiguous','routine'],[.54,.24,.10,.12])[0]
                    elif typ=='isolated' and ai==0 and trip==0:cat='coercion'
                    elif typ=='denial':cat=pick(['ambiguous','ambiguous','routine'])
                    else:cat='ambiguous' if yes(.12) else 'routine'
                    # Occasional unrelated complaint reported to an agency.
                    if yes(.045):cat=pick(['coercion','concern'])
                    quote=pick(banks[cat])
                    for copy in range(1+int(yes(.32))):
                        j=r.randrange(3)
                        def spell(s):
                            name=s.split('/')[1 if j and yes(.8) else pick([0,2])]
                            if name.isascii() and len(name)>4 and yes(.12):name=name[:2]+name[3:]
                            return name
                        pers=dict(given=spell(given),surname=seen(spell(sur),.13),relative=seen(spell(rel),.25),age=seen(age+pick([0,0,0,1,-1]),.14),mark=seen(mark,.53),home=seen(origin,.15),contact=seen(contact,.4))
                        event=dict(origin=seen(origin,.15),destination=seen(destination,.15),date=seen((when+timedelta(days=pick([0,0,1,-1]))).isoformat(),.07),agency=seen(ag,.1),sector=seen(sector,.1))
                        for k,v in resources.items():event[k]=seen(v if yes(.96) else pick(pools[k]),.25)
                        rid=token('SIM')
                        rows.append(dict(id=rid,synthetic=True,district=[origin,destination,other][worker+copy],person=pers,incident=event,language=['en','mr','hi'][j],statement=quote[j]))
                        truth['reports'][rid]=dict(person=pid,event=eid,agency=ag,group=gid)
    r.shuffle(rows)
    return rows,truth
if __name__=='__main__':
    for n in range(1,5):
        d,t=world(612300+n);print(n,len(d))
        save('world'+str(n),d);save('truth'+str(n),t)
