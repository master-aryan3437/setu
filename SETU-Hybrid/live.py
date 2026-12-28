from hybrid import *
from encode import init,embed
engine=init()
from predict import classify
model=joblib.load(H/'assertion.joblib')
cfg=json.loads((H/'selection.json').read_text())
out={}
for k in ['test','challenge','focus']:
    d,x,y,m=data(k)
    texts=[r['text'] for r in d]
    f=H/(k+'_single.npy')
    if not f.exists():
        raw=[]
        for i,t in enumerate(texts):
            raw.append(embed(engine,[t])[0])
            if i%200==0:print(k,i,flush=True)
        np.save(f,np.array(raw))
    new=np.load(f).astype(float)
    # XLM-R is mask invariant to floating precision. Recompute raw input scores.
    xlm=np.array([[p['scores'][l] for l in names] for p in classify(texts)])
    print('XLM drift',abs(xlm-np.load(R/(k+'_scores.npy'))).max(),flush=True)
    c=components(model,texts,new,xlm)
    out[k]={}
    orig=np.load(H/(k+'_scores.npz'))
    for tag,t in [('XLM-R',.12),('E5',.47),('Blend',cfg['Blend']['threshold']),('Hybrid',cfg['Hybrid']['threshold']),('Hybrid high recall',cfg['Hybrid high recall']['threshold'])]:
        a={'XLM-R':xlm,'E5':c['e5']}.get(tag)
        if a is None:a=fuse(c,**cfg[tag])
        z=a>=t
        r=metrics(d,y,m,z)
        r['changed']=int((z!=(orig[tag]>=t)).sum())
        out[k][tag]=r
        print(k,tag,r['micro'],r['changed'],r['negative'],flush=True)
    np.save(H/(k+'_live_xlm.npy'),xlm)
    (H/'live_results.json').write_text(json.dumps(out,indent=2))
