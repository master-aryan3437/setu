"""Train with python baseline.py train; predict with python baseline.py predict "text"."""
import os
for k in ("OMP_NUM_THREADS","MKL_NUM_THREADS","OPENBLAS_NUM_THREADS"):
    os.environ[k]="1"
import csv, hashlib, json, sys, time, warnings
from pathlib import Path
import joblib, numpy as np, sklearn
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.exceptions import ConvergenceWarning
from sklearn.pipeline import FeatureUnion
from sklearn.preprocessing import Normalizer
from sklearn.pipeline import make_pipeline

ROOT=Path(__file__).resolve().parent
DATA=ROOT.parent/"SETU-Evidence-7K"/"data"
MODEL=ROOT/"baseline.joblib"
def dump(name,obj):
    (ROOT/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+"\n",encoding="utf8")

def counts(y,p,m):
    a=int((y&p&m).sum());b=int((~y&p&m).sum());c=int((y&~p&m).sum())
    return dict(tp=a,fp=b,fn=c,support=a+c,precision=a/max(a+b,1),recall=a/max(a+c,1),f1=2*a/max(2*a+b+c,1))

def summary(y,p,m,names):
    labs={k:counts(y[:,j],p[:,j],m[:,j]) for j,k in enumerate(names)}
    return dict(rows=len(y),masked=int((~m).sum()),micro=counts(y,p,m),
                macro_f1=float(np.mean([v["f1"] for v in labs.values()])),
                exact=float(np.mean(((y==p)|~m).all(axis=1))),labels=labs)

def load_data(part,names,hashes):
    path=DATA/(part+".jsonl")
    assert hashlib.sha256(path.read_bytes()).hexdigest()==hashes[path.name]
    docs=[json.loads(s) for s in path.read_text(encoding="utf8").splitlines()]
    y=np.array([d['labels'] for d in docs],bool)
    m=np.array([d['loss_mask'] for d in docs],bool)
    assert m.shape==y.shape==(len(docs),len(names)) and all(d['split']==part for d in docs)
    return docs,y,m

def features(kind):
    # Preserve vowel signs and conjuncts rather than splitting on Devanagari combining marks.
    word=TfidfVectorizer(ngram_range=(1,2),token_pattern=r"(?u)[\w\u0900-\u0963\u0966-\u097f]+",min_df=2,sublinear_tf=True)
    char=TfidfVectorizer(ngram_range=(3,5),analyzer="char_wb",min_df=2,sublinear_tf=True)
    return {"word":word,"char":char,"both":make_pipeline(FeatureUnion([("word",word),("char",char)]),Normalizer())}[kind]

def scores(model,texts):
    x=model['vec'].transform(texts)
    return np.column_stack([c.predict_proba(x)[:,1] for c in model['clf']])

def choose(y,s,m):
    candidates=[]
    grid=np.arange(1,100)/100
    def optimal(a,b,c):
        return float(max(grid,key=lambda t:(counts(a,b>=t,c)['f1'],-abs(t-.5))))
    for mode,thresholds in [
        ('default',[.5]*s.shape[1]),
        ('global',[optimal(y,s,m)]*s.shape[1]),
        ('per_label',[optimal(y[:,j],s[:,j],m[:,j]) for j in range(s.shape[1])])]:
        candidates.append(dict(mode=mode,thresholds=thresholds,**counts(y,s>=thresholds,m)))
    return candidates

def train():
    warnings.simplefilter('error',ConvergenceWarning)
    start=time.perf_counter()
    hashes={n:h for h,n in (line.split() for line in (DATA/'sha256.txt').read_text().splitlines())}
    lp=DATA/"label_order.json"
    assert hashlib.sha256(lp.read_bytes()).hexdigest()==hashes[lp.name]
    names=json.loads(lp.read_text())
    tr,y,m=load_data("train",names,hashes)
    val,vy,vm=load_data("validation",names,hashes)
    families=lambda docs:{d['family'] for d in docs}
    assert not families(tr)&families(val)
    best=-1
    trials=[]
    for kind in ('word','char','both'):
        vec=features(kind)
        x=vec.fit_transform([d['text'] for d in tr])
        for C in (1.,8.):
            clfs=[]
            for j in range(len(names)):
                rows=m[:,j]
                clf=LogisticRegression(C=C,solver='liblinear',class_weight='balanced',random_state=30,max_iter=500)
                clfs.append(clf.fit(x[rows],y[rows,j]))
            model=dict(vec=vec,clf=clfs,names=names)
            s=scores(model,[d['text'] for d in val])
            for item in choose(vy,s,vm):
                item.update(kind=kind,C=C,features=x.shape[1])
                trials.append(item)
                if item['f1']>best:
                    best=item['f1']
                    winner={**model,'selection':item}
                    vs=summary(vy,s>=item['thresholds'],vm,names)
            print(kind,C,'best validation micro F1',round(best,4),flush=True)
    joblib.dump(winner,MODEL,compress=3)
    dump('selection.json',dict(selection=winner['selection'],trials=trials,validation=vs,hashes=hashes,sklearn=sklearn.__version__))
    # Load the test records only after all choices have been frozen and saved.
    model=joblib.load(MODEL)
    docs,y,m=load_data("test",names,hashes)
    assert not families(docs)&(families(tr)|families(val))
    threshold=model['selection']['thresholds']
    s=scores(model,[d['text'] for d in docs])
    pred=s>=threshold
    res=summary(y,pred,m,names)
    res['fixed_0.5']=counts(y,s>=.5,m)
    for field in ('lang','mode'):
        res[field]={}
        for key in sorted(set(d[field] for d in docs)):
            a=np.array([d[field]==key for d in docs])
            res[field][key]=dict(rows=int(a.sum()),flagged_rows=int((pred[a]&m[a]).any(axis=1).sum()),**counts(y[a],pred[a],m[a]))
    res['all_zero_exact']=float((~(y&m).any(axis=1)).mean())
    res['seconds_total']=time.perf_counter()-start
    dump('test_metrics.json',res)
    with (ROOT/'predictions.csv').open('w',encoding='utf-8-sig',newline='') as f:
        out=csv.writer(f)
        out.writerow(['id','lang','mode','text','actual','predicted_scored','false_positives','missed','ignored_targets',*names])
        for d,truth,p,mask,sc in zip(docs,y,pred,m,s):
            lab=lambda a:' | '.join(np.array(names)[a])
            out.writerow([d['id'],d['lang'],d['mode'],d['text'],lab(truth&mask),lab(p&mask),lab(p&~truth&mask),lab(truth&~p&mask),lab(~mask),*sc.round(6)])
    print(winner['selection'],res['micro'],res['macro_f1'],res['seconds_total'])

def predict(text):
    if not text.strip():raise ValueError("Please supply a passage.")
    model=joblib.load(MODEL)
    vals=scores(model,[text])[0]
    return {k:dict(score=round(float(v),5),threshold=t,flagged=bool(v>=t))
            for k,v,t in zip(model['names'],vals,model['selection']['thresholds'])}
if __name__=='__main__':
    if sys.argv[1:]==['train']:train()
    elif sys.argv[1:2]==['predict']:print(json.dumps(predict(' '.join(sys.argv[2:])),indent=2))
    else:print(__doc__)
