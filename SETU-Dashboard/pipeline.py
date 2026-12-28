"""Live local integration of frozen SETU engines. Run directly to refresh the demonstration snapshot."""
from pathlib import Path
import json,sys,hashlib,types,time,os
P=Path(__file__).resolve().parent
ROOT=P.parent
G=ROOT/'SETU-Graph-v0.2'
E=ROOT/'SETU-Evidence-Engine-V1.0'
sys.dont_write_bytecode=True
sys.path[:0]=[str(G),str(ROOT/'SETU-Graph-v0.1'),str(ROOT/'.xlrlibs'),str(ROOT/'.e5libs')]
from queues import primary
import network,graph,features
from generate import districts
import numpy as np
def read(path):return json.loads(path.read_text(encoding='utf8'))
seed=read(G/'world37.json')
scores=dict(graph.scores)
def clone(fn,**bindings):
    return types.FunctionType(fn.__code__,dict(fn.__globals__,**bindings),fn.__name__)
def review_screen(v):
    # Keep raw scores for review, but do not let a mixed passage corroborate an agency.
    if v['assertion']=='MIXED':return 'check wording'
    return network.bucket(v)
def compute(rows):
    matches={'person':[],'incident':[]}
    def capture(batch,idx,task,model):
        s=features.predict_bundle(batch,idx,task,model)
        cut=model['thresholds']
        default=cut.get('priority',cut['standard'])
        for p in np.flatnonzero(s>=cut['sensitive']):
            a,b=[batch[i[p]] for i in idx]
            matches[task].append([a['id'],b['id'],round(float(s[p]),5),'review' if s[p]>=default else 'secondary'])
        return s
    proxy=types.SimpleNamespace(indices=features.indices,predict_bundle=capture,np=np)
    _,base=clone(graph.build,f=proxy,scores=scores)(rows)
    store={}
    def get(key,n):return rows if key=='world' else graph.nx.node_link_data(base,edges='edges')
    clone(network.build,get=get,save=store.__setitem__,bucket=review_screen)('live')
    result=store['v2linkslive']
    report={v['id']:v for v in store['v2graphlive']['nodes'] if v['kind']=='report'}
    links=[]
    for v in result['details']:
        v['queue']='primary' if primary(v) else 'secondary' if v['review'] else 'held'
        links.append(v)
    links.sort(key=lambda r:(['primary','secondary','held'].index(r['queue']),-r['score']))
    for k in matches:matches[k].sort(key=lambda a:-a[2])
    evid={r['statement']:scores[r['statement']] for r in rows}
    return dict(rows=rows,scores=evid,matches=matches,links=links,districts=districts,screen={k:v['screen'] for k,v in report.items()},buckets={k:[v['person'],v['incident']] for k,v in report.items()},thresholds={k:m['thresholds'] for k,m in graph.models.items()})
def warm():
    global inference,encoder
    assert hashlib.sha256((E/'sha256.txt').read_bytes()).hexdigest()=='95071195b1ce160deb8c5922118a61d2d070592416e4a390a1aa8177bad23eb7'
    sys.path[:0]=[str(E),str(E/'SETU-Hybrid'),str(E/'SETU-XLMR')]
    import evidence
    import importlib.util
    spec=importlib.util.spec_from_file_location('frozen_score',E/'SETU-Hybrid/score.py');frozen=importlib.util.module_from_spec(spec);spec.loader.exec_module(frozen)
    from predict import Frozen,getmodel,torch
    assert E in Path(frozen.__file__).parents
    head=getmodel();encoder=Frozen();engine=frozen.init()
    bundle=frozen.joblib.load(frozen.H/'assertion.joblib')
    cfg=read(frozen.H/'selection.json')
    @torch.no_grad()
    def infer(text):
        try:tokens=encoder.tokens([text])
        except AssertionError:raise ValueError('Shorten this statement to fit the 512-token model limit.')
        x,m=encoder.run(tokens)
        rx=head(x.half().float(),m).sigmoid().numpy().astype(float)
        z=frozen.embed(engine,[text]).astype(float)
        c=frozen.components(bundle,[text],z,rx)
        out={'assertion':str(c['states'][0])}
        for name,k in [('Hybrid','balanced'),('Hybrid high recall','high_recall')]:
            vals=frozen.fuse(c,**cfg[name])[0]
            out[k]=dict(review=[l for l,v in zip(frozen.names,vals) if v>=cfg[name]['threshold']],scores=dict(zip(frozen.names,vals.tolist())))
        return out
    inference=infer
    for lang in ['en','mr','hi']:
        text=next(v['statement'] for v in seed if v['language']==lang)
        a=infer(text);b=scores[text]
        assert a['assertion']==b['assertion'] and all(a[k]['review']==b[k]['review'] for k in ('balanced','high_recall'))
    print('Verified live evidence inference in three languages',flush=True)
def analyse(rows,new):
    result=inference(new['statement'])
    scores[new['statement']]=result
    return compute(rows+[new])
if __name__=='__main__':
    state=compute(seed)
    old=read(G/'v2links37.json')
    assert sorted([v['a'],v['b']] for v in state['links'] if v['review'])==old['proposals']
    assert all(len([v for v in state['matches'][k] if v[3]=='review'])==read(G/'links37.json')['matches'][k] for k in state['matches'])
    (P/'seed.json').write_text(json.dumps(state,ensure_ascii=False,separators=(',',':')),encoding='utf8')
    print(len(seed),len(state['links']))
    warm()


