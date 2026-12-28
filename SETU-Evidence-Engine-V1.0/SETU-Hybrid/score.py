"""Score short passages with both validation-selected hybrid settings."""
from hybrid import *
from predict import classify
from encode import init,embed
def run(texts):
    model=joblib.load(H/'assertion.joblib')
    cfg=json.loads((H/'selection.json').read_text())
    assert model['labels']==names
    rx=np.array([[p['scores'][l] for l in names] for p in classify(texts)])
    # Dynamic int8 E5 quantization depends on other inputs in a batch.
    # Always use a single passage per E5 call.
    engine=init()
    x=np.vstack([embed(engine,[t]) for t in texts]).astype(float)
    c=components(model,texts,x,rx)
    out=[dict(assertion=str(a)) for a in c['states']]
    for tag in ['Hybrid','Hybrid high recall']:
        scores_=fuse(c,**cfg[tag])
        for row,vals in zip(out,scores_):
            row[tag]=dict(review=[n for n,v in zip(names,vals) if v>=cfg[tag]['threshold']],scores=dict(zip(names,vals.tolist())))
    return out
if __name__=='__main__':
    if sys.argv[1:]==['--check']:
        d=read(V,'test')
        ix=[next(i for i,r in enumerate(d) if r['lang']==l) for l in sorted(set(v['lang'] for v in d))]
        out=run([d[i]['text'] for i in ix])
        config=json.loads((H/'selection.json').read_text())
        for tag in ['Hybrid','Hybrid high recall']:
            a=np.array([list(o[tag]['scores'].values()) for o in out])
            model=joblib.load(H/'assertion.joblib')
            c=components(model,[d[i]['text'] for i in ix],np.load(H/'test_single.npy')[ix].astype(float),np.load(H/'test_live_xlm.npy')[ix])
            b=fuse(c,**config[tag])
            t=config[tag]['threshold']
            print(tag,'max drift',float(abs(a-b).max()),'changed labels',int(((a>=t)!=(b>=t)).sum()))
            assert np.array_equal(a>=t,b>=t)
        print(json.dumps([v['Hybrid high recall']['review'] for v in out]))
    else:print(json.dumps(run(sys.argv[1:] or json.load(sys.stdin)),indent=2))
