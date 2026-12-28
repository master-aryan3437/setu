from pathlib import Path
import sys,csv,json,hashlib
import numpy as np
P=Path(__file__).resolve().parent
V=P.parent/'SETU-Evidence-v2.1'
D=V/'data'
sys.path.insert(0,str(P.parent/'SETU-baseline'))
from baseline import counts,summary
labels=json.loads((D/'label_order.json').read_text())
def read(k):return [json.loads(v) for v in (D/(k+'.jsonl')).read_text(encoding='utf8').splitlines()]
def asvec(s):return [l in s.split(' | ') for l in labels]
def metrics(d,y,m,p):
    r=summary(y,p,m,labels)
    r['languages']={}
    for lang in sorted({row['lang'] for row in d}):
        a=np.array([row['lang']==lang for row in d])
        r['languages'][lang]=dict(n=int(a.sum()),**counts(y[a],p[a],m[a]))
    for state in ['NEGATED','QUESTION','UNCERTAIN']:
        a=np.array([[any(c['label']==l and c['assertion']==state for c in row['claims']) for l in labels] for row in d])
        r[state]=[int((p&a).any(1).sum()),int(a.any(1).sum())]
    a=~y.any(1)&m.all(1)
    r['negative']=[int(p[a].any(1).sum()),int(a.sum())]
    return r
def bootstrap(d,y,m,p,q):
    # Paired resampling of whole scenario families, retaining translations.
    f,ix=np.unique([r['family'] for r in d],return_inverse=True)
    def totals(a):
        return np.stack([np.bincount(ix,weights=z.sum(1)) for z in [a&y&m,a&~y&m,~a&y&m]],axis=1)
    rng=np.random.default_rng(30)
    draws=rng.integers(len(f),size=(3000,len(f)))
    def estimate(a):
        tp,fp,fn=totals(a)[draws].sum(axis=1).T
        return 2*tp/np.maximum(1,2*tp+fp+fn)
    return dict(families=len(f),interval=np.quantile(estimate(p)-estimate(q),[.025,.975]).tolist())
def compare(with_x=False):
    e5=json.loads((V/'results.json').read_text())
    with (V/'predictions.csv').open(encoding='utf-8-sig') as f:rows=list(csv.DictReader(f))
    if with_x:
        from train import getmodel,batchset,predict
        model=getmodel()
        sel=json.loads((P/'selection.json').read_text())
        threshold=sel['winner']['validation']['t']
    out={};records=[]
    for k in ['test','challenge','focus']:
        d=read(k)
        b=[r for r in rows if r['split']==k]
        assert len(d)==len(b)
        y=np.array([v['labels'] for v in d],bool)
        m=np.array([v['loss_mask'] for v in d],bool)
        for v,r in zip(d,b):
            assert (r['id'],r['text'],r['lang'])==(v['id'],v['text'],v['lang'])
            assert asvec(r['affirmed'])==v['labels'] and asvec(r['masked'])==[not j for j in v['loss_mask']]
        preds={tag:np.array([asvec(r[tag]) for r in b],bool) for tag in ['V21','fixed','review']}
        if with_x:
            scores=predict(model,batchset(k)[0])
            preds['XLM-R']=scores>=threshold
            np.save(P/(k+'_scores.npy'),scores)
            for i,row in enumerate(b):
                def text(a):return ' | '.join(np.array(labels)[a])
                p=preds['XLM-R'][i]
                records.append([row[v] for v in ['split','id','lang','text','affirmed','masked','V21','fixed','review']]+[text(p),text(p&~y[i]&m[i]),text(~p&y[i]&m[i])])
        out[k]={}
        for tag,p in preds.items():
            r=metrics(d,y,m,p)
            if tag!='XLM-R':
                for key in ['micro','macro_f1','labels','negative','QUESTION','UNCERTAIN','NEGATED']:assert r[key]==e5[k][tag][key]
                if with_x:r['xlmr_minus_e5']=bootstrap(d,y,m,preds['XLM-R'],p)
            print(k,tag,r['micro'],r['negative'],r['NEGATED'],r['QUESTION'],r['UNCERTAIN'],flush=True)
            out[k][tag]=r
    if with_x:
        (P/'results.json').write_text(json.dumps(out,indent=2))
        with (P/'predictions.csv').open('w',encoding='utf-8-sig',newline='') as f:
            w=csv.writer(f);w.writerow(['split','id','lang','text','affirmed','masked','E5','E5_fixed','E5_review','XLM-R','extra','missed']);w.writerows(records)
if __name__=='__main__':compare('--evaluate' in sys.argv)
