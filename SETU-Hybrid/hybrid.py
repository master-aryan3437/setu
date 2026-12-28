import os,sys,json,csv,hashlib
from pathlib import Path
for k in ['OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS']:os.environ[k]='1'
H=Path(__file__).resolve().parent
V=H.parent/'SETU-Evidence-v2.1'
R=H.parent/'SETU-XLMR'
sys.path[:0]=[str(V),str(R),str(H.parent/'SETU-E5')]
from make21 import read,names,fingerprint
from cache import extra,np
from e5 import scores,joblib,counts,LogisticRegression,read_inputs,BASE
from baseline import features
from metrics import metrics,bootstrap
from scipy.sparse import hstack,csr_matrix
from sklearn.multiclass import OneVsRestClassifier
from sklearn.metrics import classification_report
hashes=json.loads((BASE/'selection.json').read_text())['hashes']
e5=joblib.load(V/'e5_lr_v21.joblib')
assert names==e5['names']==json.loads((R/'selection.json').read_text())['labels']
def cached(path,docs):
    with np.load(path) as z:
        assert z['sha'].item()==fingerprint(docs)
        return z['x']
def data(k):
    d=read(V,k)
    assert hashlib.sha256((V/'data'/(k+'.jsonl')).read_bytes()).hexdigest()==(R/(k+'.sha')).read_text()
    blocks=[]
    if k in ['train','validation','test']:
        orig,x,*_=read_inputs(k,names,hashes)
        assert d[:len(orig)]==orig
        blocks.append(x)
    if k in ['train','challenge']:
        v2=read(V.parent/'SETU-Evidence-v2',k)
        assert d[:len(v2)]==v2
        blocks.append(cached(V.parent/'SETU-Evidence-v2'/(k+'_extra.npz'),extra(k)))
    if k=='train':blocks.append(cached(V/'added.npz',d[len(v2):]))
    if k=='focus':blocks.append(cached(V/'focus.npz',d))
    x=np.vstack(blocks).astype(float)
    assert x.shape==(len(d),768)
    return d,x,np.array([v['labels'] for v in d],bool),np.array([v['loss_mask'] for v in d],bool)
def state(row):
    s={c['assertion'] for c in row['claims']}
    return 'MIXED' if len(s)>1 else next(iter(s),'BACKGROUND')
def matrix(vec,texts,x,center):
    return hstack([vec.transform(texts),csr_matrix(1.5*(x-center))],format='csr')
def fit():
    d,x,y,m=data('train')
    texts=[v['text'] for v in d]
    vec=features('both').fit(texts)
    center=x.mean(0)
    a=matrix(vec,texts,x,center)
    clf=OneVsRestClassifier(LogisticRegression(C=8,solver='liblinear',max_iter=500,random_state=30))
    clf.fit(a,[state(v) for v in d])
    print('passage classes',clf.classes_,flush=True)
    # Non-affirmation is explicitly annotated, never inferred from a missing label.
    neg=np.array([[any(c['label']==l and c['assertion']!='AFFIRMED' for c in v['claims']) for l in names] for v in d])
    assert not (neg&y).any()
    heads=OneVsRestClassifier(LogisticRegression(C=4,class_weight='balanced',solver='liblinear',max_iter=500,random_state=30))
    heads.fit(a,neg)
    joblib.dump(dict(vec=vec,center=center,clf=clf,heads=heads,labels=names),H/'assertion.joblib',compress=3)
def components(model,texts,x,rx):
    a=matrix(model['vec'],texts,x,model['center'])
    clf=model['clf']
    probs=clf.predict_proba(a)
    support=probs[:,np.isin(clf.classes_,['AFFIRMED','MIXED'])].sum(1,keepdims=True)
    reject=model['heads'].predict_proba(a)
    return dict(xlm=rx.astype(float),e5=scores(e5,x),support=support,reject=reject,states=clf.classes_[probs.argmax(1)],prob=probs)
def fuse(c,alpha,gamma,beta,**kwargs):
    # Logarithmic pooling. Clip to avoid zeroing weak evidence.
    return (np.maximum(c['xlm'],1e-8)**alpha*np.maximum(c['e5'],1e-8)**(1-alpha)
            *np.maximum(c['support'],.02)**gamma*np.maximum(1-c['reject'],.02)**beta)
def get(k,model):
    d,x,y,m=data(k)
    texts=[v['text'] for v in d]
    rx=np.load(R/(k+'_scores.npy'))
    assert rx.shape==y.shape
    return d,y,m,components(model,texts,x,rx)
def match(s,y,m,n):
    return float(np.partition(s[y&m],-n)[-n])
def select(model):
    d,y,m,c=get('validation',model)
    goal=counts(y,c['xlm']>=.12,m)['tp']
    assert goal==614
    trials=[]
    for alpha in [.2,.4,.6,.8,1.,0.]:
        for gamma in [0,.5,1.,2.,3.]:
            for beta in [0,.5,1.,2.]:
                args=dict(alpha=alpha,gamma=gamma,beta=beta)
                s=fuse(c,**args)
                for n in [goal,int(np.ceil((y&m).sum()*.80))]:
                    t=match(s,y,m,n)
                    p=s>=t
                    trials.append(dict(**args,threshold=t,target=n,masked=int((p&~m).sum()),**counts(y,p,m)))
    def pick(tag,n):
        def allowed(a):
            if tag=='Blend':return 0<a['alpha']<1 and a['gamma']==a['beta']==0
            if tag=='XLM + assertion':return a['alpha']==1 and a['gamma']>0
            if tag=='E5 + assertion':return a['alpha']==0 and a['gamma']>0
            return 0<a['alpha']<1 and a['gamma']>0 and a['beta']>0
        return min((a for a in trials if a['target']==n and allowed(a)),key=lambda a:(a['fp']+a['masked'],a['fp']))
    plan={k:pick(k,goal) for k in ['Blend','XLM + assertion','E5 + assertion','Hybrid']}
    plan['Hybrid high recall']=pick('Hybrid',int(np.ceil((y&m).sum()*.80)))
    (H/'selection.json').write_text(json.dumps(plan,indent=2))
    (H/'trials.json').write_text(json.dumps(trials,indent=2))
    print(plan,flush=True)
if __name__=='__main__':
    fit()
    select(joblib.load(H/'assertion.joblib'))
