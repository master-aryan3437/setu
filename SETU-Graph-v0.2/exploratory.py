"""Evidence-weighted network review. This module never reads simulation membership."""
from prepare import P,OLD,save,load
import sys,itertools,json,re,math
from collections import defaultdict,Counter
from datetime import date
sys.path.insert(0,str(P.parent/'.xlrlibs'))
import networkx as nx
CORE={'DEBT_COERCION','FORCED_WORK','MOVEMENT_RESTRICTION','THREAT','PHYSICAL_ABUSE'}
OTHER={'DOCUMENT_RETENTION','DECEPTION','WAGE_WITHHOLDING','COMMUNICATION_RESTRICTION','ISOLATION','ABUSIVE_CONDITIONS'}
TYPES={'worksite':1.05,'recruiter':1.15,'vehicle':.90,'pickup':.65}
# Conservative passage-level check. Keep these passages visible for separate review.
deny=re.compile(r"\b(no one|nobody|at no point|never|did not|didn't|cannot confirm|cannot verify|unconfirmed|do not know|no confirmation)\b|(?:कोणीही|कुणीही|कोणी|कुणी).{0,40}(?:नाही|नव्हत)|(?:किसी ने|किसी ने भी).{0,45}नहीं|पुष्टी झालेली नाही|पुष्टि नहीं|माहीत नाही|पता नहीं",re.I)
def get(k,n):
    return json.loads(((OLD if n in ['1','2','3','4','original'] else P)/(k+n+'.json')).read_text(encoding='utf8'))
def bucket(v):
    if v['assertion'] not in ['AFFIRMED','MIXED'] or '?' in v['statement'] or deny.search(v['statement']):return 'check wording'
    labels=set(v['labels'])
    return 'strong' if labels&CORE else 'other' if labels&OTHER else 'no indicator'
def build(n):
    data=get('graph',n)
    g=nx.node_link_graph(data,edges='edges')
    # Reuse observed data and V0.2 match edges only. Discard all V0.1 network suggestions.
    g.remove_edges_from([(a,b,k) for a,b,k,d in g.edges(keys=True,data=True) if d['kind']=='review_link'])
    reports=defaultdict(list);users=defaultdict(set)
    obs={}
    for rid,v in g.nodes(data=True):
        if v['kind']!='report':continue
        v['screen']=bucket(v)
        v['id']=rid
        agency=next((g.nodes[x]['value'] for x in g.successors(rid) if g.nodes[x]['kind']=='agency'),None)
        if not agency:continue
        v['agency']=agency
        reports[agency].append(v)
        for x in g.successors(rid):
            if g.nodes[x]['kind'] in TYPES:users[g.nodes[x]['kind'],g.nodes[x]['value']].add(agency)
        obs[rid]=v
    shared=defaultdict(list)
    for (k,token),ags in users.items():
        # Inverse frequency relative to an exclusive two-agency resource.
        w=TYPES[k]*math.sqrt(2/len(ags))
        for pair in itertools.combinations(sorted(ags),2):shared[pair].append([k,token,len(ags),round(w,4)])
    candidates=nx.Graph()
    context={}
    for pair,resources in sorted(shared.items()):
        a,b=pair
        strength=sum(max([x[3] for x in resources if x[0]==k],default=0) for k in TYPES)
        both=reports[a]+reports[b]
        dates=[[date.fromisoformat(v['date']).toordinal() for v in reports[ag] if v['date']] for ag in pair]
        lag=min((abs(x-y) for x in dates[0] for y in dates[1]),default=999)
        co=len({v['district'] for v in reports[a]}&{v['district'] for v in reports[b]})
        context[pair]=[strength,lag,co]
        if lag<=120 and strength>=.48:
            candidates.add_edge(a,b,weight=strength**2*(1 if lag<=45 else .4)*(1+.15*min(2,co)))
    communities=nx.community.louvain_communities(candidates,weight='weight',seed=28,resolution=1.4) if candidates.number_of_edges() else []
    cid={a:i for i,c in enumerate(communities) for a in c}
    # Bound influence of copied reports. Prefer the stronger observation for each estimated source.
    def sources(ag):
        eligible=[v for v in reports[ag] if v['screen'] in ['strong','other']]
        chosen=[];people=set();copies=set()
        for v in sorted(eligible,key=lambda v:(v['screen']!='strong',not v['date'],v['id'])):
            sig=(v['incident'],re.sub(r'\W+','',v['statement'].casefold()))
            if v['person'] in people or sig in copies:continue
            people.add(v['person']);copies.add(sig);chosen.append(v)
        return chosen
    unique={a:sources(a) for a in reports}
    def gap(x,y):
        if not x['date'] or not y['date']:return None
        return abs((date.fromisoformat(x['date'])-date.fromisoformat(y['date'])).days)
    def repeat(x,y):
        d=gap(x,y)
        return d is not None and 5<=d<=120 and x['incident']!=y['incident'] and x['person']!=y['person']
    def corroboration(a,b):
        best=None
        for x,y in itertools.product(unique[a],unique[b]):
            if x['person']==y['person'] or x['screen']==y['screen']=='other':continue
            for z in unique[a]+unique[b]:
                trio=[x,y,z]
                if len({r['person'] for r in trio})!=3 or len({r['district'] for r in trio})<2:continue
                # A repeated episode on at least one side is stronger than several accounts of a single event.
                partner=x if z['agency']==a else y
                recurrent=repeat(partner,z)
                cross=repeat(x,y)
                strong=sum(r['screen']=='strong' for r in trio)
                if not recurrent and not cross:continue
                # Do not credit a remote single report solely because two others recur.
                if all(r['date'] for r in trio) and max(gap(i,j) for i,j in itertools.combinations(trio,2))>120:continue
                if not recurrent and strong<2:continue
                weight=.75*strong+.45*(3-strong)+.8*recurrent+.25*cross+.3*(x['screen']==y['screen']=='strong')
                if not best or weight>best[0]:best=(weight,[v['id'] for v in trio],recurrent,cross)
        return best or (0,[],False,False)
    out=[];suggested=nx.Graph()
    for pair,tokens in sorted(shared.items()):
        a,b=pair;strength,lag,co=context[pair]
        community=a in cid and cid.get(a)==cid.get(b)
        graph_bonus=.25*community+.12*min(2,co)+.18*(lag<=30)
        score,proof,rec,cross=corroboration(a,b)
        total=round(strength+score+graph_bonus,4)
        if not unique[a] or not unique[b]:reason='No usable evidence on one or both sides'
        elif not proof:reason='Insufficient independent reports or time separation'
        elif lag>120:reason='No trips observed within the time window'
        elif strength<.55 or total<4.4:reason='Limited corroboration from shared resources'
        elif not rec and strength<1.6:reason='Possible isolated episode'
        else:reason='Proposed for human review'
        flag=reason.startswith('Proposed')
        info=dict(a=a,b=b,tokens=sorted(tokens),resource=round(strength,4),days=lag if lag!=999 else None,community=community,context=round(graph_bonus,4),score=total,source_counts=[len(unique[a]),len(unique[b])],evidence=round(score,4),recurring=rec,cross=cross,support=proof,review=flag,reason=reason)
        out.append(info)
        if flag:
            suggested.add_edge(a,b)
            g.add_edge('agency:'+a,'agency:'+b,kind='review_link',status='proposed',weight=total,support=proof,recurring=rec)
    # An isolated alert is retained for individual examination, never automatically linked.
    result=dict(reports=sum(v['kind']=='report' for _,v in g.nodes(data=True)),proposals=sorted(sorted(e) for e in suggested.edges),components=sorted(sorted(c) for c in nx.connected_components(suggested)),communities=sorted(sorted(c) for c in communities),details=out,unlinked=[a for a in reports if unique[a] and a not in suggested])
    save('v2links'+n,result)
    save('v2graph'+n,nx.node_link_data(g,edges='edges'))
    print(n,result['reports'],len(result['proposals']),flush=True)
if __name__=='__main__':
    for n in list(map(str,range(1,13)))+['original']:build(n)
