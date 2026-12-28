import os
for key in ['OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS']:os.environ[key]='1'
from make21 import P,V,read,fingerprint,names,json,csv
from cache import extra,np
from e5 import scores,joblib,summary,counts,LogisticRegression,read_inputs,BASE
hashes=json.loads((BASE/'selection.json').read_text())['hashes']
def cached(path,docs):
    with np.load(path) as z:
        assert z['sha'].item()==fingerprint(docs)
        return z['x']
def inputs(k):
    docs=read(P,k)
    blocks=[]
    if k in ['train','validation','test']:
        orig,x,*_=read_inputs(k,names,hashes)
        assert docs[:len(orig)]==orig
        blocks.append(x)
    if k in ['train','challenge']:
        v2=read(V,k)
        assert docs[:len(v2)]==v2
        blocks.append(cached(V/(k+'_extra.npz'),extra(k)))
    if k=='train':blocks.append(cached(P/'added.npz',docs[len(v2):]))
    if k=='focus':blocks.append(cached(P/'focus.npz',docs))
    X=np.vstack(blocks).astype(float)
    assert X.shape==(len(docs),768)
    return docs,X,np.array([d['labels'] for d in docs],bool),np.array([d['loss_mask'] for d in docs],bool)
tr,x,y,m=inputs('train')
va,vx,vy,vm=inputs('validation')
base=joblib.load(V/'e5_lr_v2.joblib')
assert base['names']==names
weights=np.array([2 if r['id'].startswith(('V2-','V21-')) else 1 for r in tr],float)
clfs=[]
for j in range(len(names)):
    rows=m[:,j]
    clf=LogisticRegression(C=8.,solver='liblinear',class_weight='balanced',random_state=30,max_iter=500)
    clfs.append(clf.fit(x[rows],y[rows,j],sample_weight=weights[rows]))
model=dict(clf=clfs,names=names)
s=scores(model,vx)
grid=[dict(t=i/100,**counts(vy,s>=i/100,vm)) for i in range(30,81)]
best=max((a for a in grid if a['recall']>=.62),key=lambda a:(a['f1'],-a['fp']))
model.update(selection=dict(C=8,mode='global',thresholds=[best['t']]*12,validation=best))
print(best,flush=True)
joblib.dump(model,P/'e5_lr_v21.joblib',compress=3)
(P/'validation.json').write_text(json.dumps(grid,indent=2))
variants={'V2':base,'fixed':dict(model,selection=base['selection']),'V21':joblib.load(P/'e5_lr_v21.joblib')}
# Exploratory second stage. Do not count a masked claim as a confirmed report.
from baseline import features
from sklearn.pipeline import make_pipeline
gate=make_pipeline(features('both'),LogisticRegression(C=8,solver='liblinear',random_state=30,max_iter=500))
gate.fit([r['text'] for r in tr],y.any(1))
def confidence(docs):return gate.predict_proba([r['text'] for r in docs])[:,1]
g=confidence(va)
def routing(t):
    p=(s>=.49)&(g[:,None]>=t)
    a=counts(vy,p,vm)
    return dict(t=t,masked_flags=int((p&~vm).any(1).sum()),**a)
choices=[routing(i/100) for i in range(0,81)]
route=max((a for a in choices if a['recall']>=.62),key=lambda a:(a['f1']-a['masked_flags']/len(va),-a['fp']))
print('review',route,flush=True)
(P/'routing_validation.json').write_text(json.dumps(choices,indent=2))
joblib.dump(dict(gate=gate,threshold=route['t'],label_threshold=.49),P/'review.joblib',compress=3)
variants['review']=variants['fixed']
def detail(docs,Y,p,M):
    r=summary(Y,p,M,names)
    r['slices']={}
    for field in ['lang','mode']:
        for key in sorted(set(d[field] for d in docs)):
            a=np.array([d[field]==key for d in docs])
            r['slices'][key]=dict(n=int(a.sum()),flags=int(p[a].any(1).sum()),**counts(Y[a],p[a],M[a]))
    for state in ['NEGATED','QUESTION','UNCERTAIN']:
        a=np.array([[any(c['label']==l and c['assertion']==state for c in d['claims']) for l in names] for d in docs])
        r[state]=[int((p&a).any(1).sum()),int(a.any(1).sum())]
    a=~Y.any(1)&M.all(1)
    r['negative']=[int(p[a].any(1).sum()),int(a.sum())]
    return r
out={}
with (P/'predictions.csv').open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.writer(f);w.writerow(['split','id','lang','mode','text','affirmed','masked','V2','fixed','V21','review'])
    for k in ['test','challenge','focus']:
        docs,X,Y,M=inputs(k)
        out[k]={};pred=[]
        for tag,mod in variants.items():
            p=scores(mod,X)>=mod['selection']['thresholds']
            if tag=='review':p &= confidence(docs)[:,None]>=route['t']
            pred.append(p)
            r=detail(docs,Y,p,M);out[k][tag]=r
            print(k,tag,r['micro'],r['negative'],r['NEGATED'],r['QUESTION'],r['UNCERTAIN'])
        for i,d in enumerate(docs):
            w.writerow([k,d['id'],d['lang'],d['mode'],d['text']]+[' | '.join(np.array(names)[v[i]]) for v in [Y,~M]+pred])
assert out['test']['V2']['micro']==json.loads((V/'results.json').read_text())['test']['selected']['micro']
(P/'results.json').write_text(json.dumps(out,indent=2))
for key in ['mr-Latn','hi-Latn','DEBT_COERCION','WAGE_WITHHOLDING','PHYSICAL_ABUSE','FORCED_WORK']:
    print(key,[(round(v['f1'],4),v['tp'],v['fp'],v['fn']) for a in out['test'].values() for v in [a['slices'].get(key) or a['labels'][key]]])

