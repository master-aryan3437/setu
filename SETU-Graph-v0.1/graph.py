"""Build a typed observation graph. No ground truth is read in this module."""
from simulate import P,save,load
import sys,hashlib,json,itertools,collections
M=P.parent/'SETU-Matching-v0.2'
sys.path[:0]=[str(M),str(P.parent/'.xlrlibs')]
import features as f,joblib,networkx as nx
from datetime import date
from collections import defaultdict,Counter
weights={'person':'de58e6b102f7d6ccc709e18b6b69b1f35c66fc038f5ef1acb4b1b395ff230961','incident':'396b95d75a48b0458abff0312ce067c78e84a6c63dc3a77381a26713cf8fff19'}
def get(k):
    file=M/(k+'.joblib')
    assert hashlib.sha256(file.read_bytes()).hexdigest()==weights[k]
    return joblib.load(file)
models={k:get(k) for k in weights}
scores={**json.loads((P.parent/'SETU-Matching/evidence.json').read_text(encoding='utf8')),**load('scores')}
core={'DEBT_COERCION','FORCED_WORK','MOVEMENT_RESTRICTION','THREAT','PHYSICAL_ABUSE'}
concerns=core|{'DOCUMENT_RETENTION','DECEPTION','WAGE_WITHHOLDING','COMMUNICATION_RESTRICTION','ISOLATION','ABUSIVE_CONDITIONS'}
resources=['worksite','vehicle','recruiter','pickup']
def components(pairs):
    h=nx.Graph();h.add_edges_from(pairs)
    return sorted([sorted(c) for c in nx.connected_components(h)])
def build(rows):
    assert len({r['id'] for r in rows})==len(rows) and all(r['synthetic'] for r in rows)
    byid={r['id']:r for r in rows}
    graph=nx.MultiDiGraph()
    reports=defaultdict(set);uses=defaultdict(set)
    for r in rows:
        rid=r['id'];e=r['incident'];agency=e['agency']
        pred=scores[r['statement']]
        labs=pred['high_recall']['review']
        graph.add_node(rid,kind='report',district=r['district'],statement=r['statement'],assertion=pred['assertion'],labels=labs,date=e['date'])
        def link(kind,value,status='reported'):
            if not value:return
            key=kind+':'+value
            graph.add_node(key,kind=kind,value=value)
            graph.add_edge(rid,key,kind=kind,status=status)
        link('district',r['district']);link('agency',agency)
        for name in labs:link('indicator',name,'model flag')
        if agency:reports[agency].add(rid)
        for k in resources:
            v=e.get(k);link(k,v)
            if v and agency:uses[k,v].add(agency)
    idx=f.indices(rows);counts={}
    # Temporary buckets discount repeated reports. Nodes are never merged.
    for task,model in models.items():
        s=f.predict_bundle(rows,idx,task,model)
        threshold=model['thresholds'].get('priority',model['thresholds']['standard'])
        h=nx.Graph();h.add_nodes_from(byid)
        for q in f.np.flatnonzero(s>=threshold):
            a,b=(rows[v[q]]['id'] for v in idx)
            graph.add_edge(a,b,kind='possible_'+task,status='proposed',score=float(s[q]))
            h.add_edge(a,b)
        counts[task]=h.number_of_edges()
        for comp in nx.connected_components(h):
            for a in comp:graph.nodes[a][task]=min(comp)
    shared=defaultdict(list)
    for (k,v),ags in uses.items():
        for pair in itertools.combinations(sorted(ags),2):shared[pair].append((k,v,len(ags)))
    def test(a,b,discount=True):
        events=[]
        for ag in [a,b]:
            for rid in sorted(reports[ag]):
                node=graph.nodes[rid]
                labels=set(node['labels'])
                if node['assertion'] in ['AFFIRMED','MIXED'] and labels&concerns:
                    events.append((rid,ag,node,bool(labels&core)))
        if len(events)<3:return []
        for triple in itertools.combinations(events,3):
            if len({u[1] for u in triple})<2:continue
            if len({u[2]['district'] for u in triple})<2:continue
            if discount and len({u[2]['person'] for u in triple})<3:continue
            for x,y in itertools.combinations(triple,2):
                if x[1]==y[1] or not (x[3] and y[3]):continue
                if discount and x[2]['incident']==y[2]['incident']:continue
                if not x[2]['date'] or not y[2]['date']:continue
                days=abs((date.fromisoformat(x[2]['date'])-date.fromisoformat(y[2]['date'])).days)
                if 5<=days<=120:return [u[0] for u in triple]
        return []
    sets={k:[] for k in ['shared_only','structure','no_discount','review']}
    details=[]
    for (a,b),tokens in sorted(shared.items()):
        sets['shared_only'].append([a,b])
        eligible={k for k,v,n in tokens if n<=5}
        support=[]
        if len(eligible)>=2:
            sets['structure'].append([a,b])
            before=test(a,b,False)
            if before:sets['no_discount'].append([a,b])
            support=test(a,b)
            if support:
                sets['review'].append([a,b])
                graph.add_edge('agency:'+a,'agency:'+b,kind='review_link',status='proposed',support=support)
        details.append(dict(a=a,b=b,tokens=sorted(tokens),support=support,gate=len(eligible)>=2))
    # Project only direct review links. Co-membership never creates additional pair links.
    result=dict(reports=len(rows),agencies=len(reports),nodes=graph.number_of_nodes(),edges=graph.number_of_edges(),matches=counts,sets=sets,components=components(sets['review']),details=details)
    return result,graph
def run(k,rows):
    result,g=build(rows)
    save('links'+k,result)
    save('graph'+k,nx.node_link_data(g,edges='edges'))
    print(k,{a:result[a] for a in ['reports','agencies','nodes','edges','matches']},{a:len(b) for a,b in result['sets'].items()},flush=True)
if __name__=='__main__':
    for n in range(1,5):run(str(n),load('world'+str(n)))
    run('original',f.baseline.read('test'))
