from pathlib import Path
import sys,json,hashlib,time,csv,warnings
HERE=Path(__file__).resolve().parent
BASE=HERE.parent/'SETU-baseline'
sys.path.insert(0,str(BASE))
from baseline import choose,counts,summary,load_data,DATA,LogisticRegression,ConvergenceWarning,joblib,np
MODEL=HERE/'e5_lr.joblib'
def write(name,obj):
    (HERE/name).write_text(json.dumps(obj,indent=2,ensure_ascii=False)+'\n',encoding='utf8')
def read_inputs(part,names,hashes):
    docs,y,m=load_data(part,names,hashes)
    cache=HERE/(part+'.npz')
    if not cache.exists():
        import subprocess
        subprocess.run([sys.executable,str(HERE/'encode.py'),part],check=True)
    with np.load(cache,allow_pickle=False) as data:
        assert data['sha'].item()==hashes[part+'.jsonl']
        assert data['ids'].tolist()==[d['id'] for d in docs]
        x=data['x'].astype('float64')
        assert x.shape==(len(docs),768) and np.allclose(np.linalg.norm(x,axis=1),1)
        return docs,x,y,m,float(data['seconds'])
def scores(model,x):
    return np.column_stack([c.predict_proba(x)[:,1] for c in model['clf']])
def train():
    warnings.simplefilter('error',ConvergenceWarning)
    prev=json.loads((BASE/'selection.json').read_text())
    hashes=prev['hashes']
    lp=DATA/'label_order.json'
    assert hashlib.sha256(lp.read_bytes()).hexdigest()==hashes[lp.name]
    names=json.loads(lp.read_text())
    tr,x,y,m,t1=read_inputs('train',names,hashes)
    va,vx,vy,vm,t2=read_inputs('validation',names,hashes)
    fam=lambda docs:{d['family'] for d in docs}
    assert not fam(tr)&fam(va)
    t=time.monotonic()
    trials=[];best=-1
    for C in (1.,8.):
        clfs=[]
        for j in range(len(names)):
            rows=m[:,j]
            clf=LogisticRegression(C=C,solver='liblinear',class_weight='balanced',random_state=30,max_iter=500)
            clfs.append(clf.fit(x[rows],y[rows,j]))
        s=scores({'clf':clfs},vx)
        for item in choose(vy,s,vm):
            item.update(C=C)
            trials.append(item)
            if item['f1']>best:
                best=item['f1']
                winner=dict(clf=clfs,names=names,selection=item)
                val=summary(vy,s>=item['thresholds'],vm,names)
    joblib.dump(winner,MODEL,compress=3)
    train_sec=time.monotonic()-t
    write('selection.json',dict(trials=trials,validation=val,selection=winner['selection'],hashes=hashes,fit_select_seconds=train_sec))
    print('Frozen selection',winner['selection'],flush=True)
    model=joblib.load(MODEL)
    docs,x,y,m,t3=read_inputs('test',names,hashes)
    assert not fam(docs)&(fam(tr)|fam(va))
    s=scores(model,x)
    p=s>=model['selection']['thresholds']
    r=summary(y,p,m,names)
    r['fixed_0.5']=counts(y,s>=.5,m)
    r['encoding_seconds']=t1+t2+t3
    tf=joblib.load(BASE/'baseline.joblib')
    from baseline import scores as tf_score
    bp=tf_score(tf,[d['text'] for d in docs])>=tf['selection']['thresholds']
    before=json.loads((BASE/'test_metrics.json').read_text())
    assert summary(y,bp,m,names)['labels']==before['labels']
    for field in ('lang','mode'):
        r[field]={}
        for key in sorted(set(d[field] for d in docs)):
            a=np.array([d[field]==key for d in docs])
            r[field][key]=dict(rows=int(a.sum()),flagged_rows=int((p[a]&m[a]).any(axis=1).sum()),**counts(y[a],p[a],m[a]))
    write('test_metrics.json',r)
    with (HERE/'predictions.csv').open('w',encoding='utf-8-sig',newline='') as f:
        out=csv.writer(f)
        out.writerow(['id','lang','mode','text','actual','TF-IDF','E5','E5 extra','E5 missed','masked',*names])
        lab=lambda a:' | '.join(np.array(names)[a])
        for d,v,p0,p1,mask,sc in zip(docs,y,bp,p,m,s):
            out.writerow([d['id'],d['lang'],d['mode'],d['text'],lab(v&mask),lab(p0&mask),lab(p1&mask),lab(~v&p1&mask),lab(v&~p1&mask),lab(~mask),*sc.round(6)])
    print('test micro',r['micro'],'macro',r['macro_f1'],flush=True)
if __name__=='__main__':
    if sys.argv[1:]==['train']:train()
    elif sys.argv[1:2]==['predict']:
        from encode import init,embed
        model=joblib.load(MODEL)
        text=' '.join(sys.argv[2:]).strip()
        if not text:raise ValueError('Supply text')
        vals=scores(model,embed(init(),[text]).astype('float64'))[0]
        print(json.dumps({k:dict(score=round(float(v),5),threshold=t,flagged=bool(v>=t)) for k,v,t in zip(model['names'],vals,model['selection']['thresholds'])},indent=2))
    else: print('Use train or predict "your passage"')
