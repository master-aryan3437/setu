"""Structured record linkage for fictional cases only. Scores are uncalibrated."""
import os
for key in ['OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS']:os.environ[key]='1'
from generate import P,D,first,last
import json,random,csv,itertools
from datetime import date
from functools import lru_cache
from difflib import SequenceMatcher
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score,precision_recall_curve
def read(k):return [json.loads(s) for s in (D/(k+'.jsonl')).read_text(encoding='utf8').splitlines()]
def write(file,data):(P/file).write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf8')
# The prototype has a closed bilingual vocabulary. Only canonical spellings are mapped.
trans={v.split('/')[1]:v.split('/')[0] for v in first+last}
def norm(x):return trans.get(x,x).casefold().replace('aa','a').replace('ee','i').replace('oo','u').replace('w','v')
@lru_cache(None)
def sim(x,y):
    x,y=norm(x),norm(y)
    if min(len(x),len(y))==1:return .55 if x[0]==y[0] else 0
    return SequenceMatcher(None,x,y).ratio()
@lru_cache(None)
def day(x):return date.fromisoformat(x).toordinal()
keys={'person':['given','surname','age','relative','home','mark','contact'],'incident':['date','origin','destination','pickup','worksite','vehicle','agency','sector']}
def signals(a,b,task):
    a,b=a[task],b[task]
    vals=[]
    for k in keys[task]:
        u,v=a.get(k),b.get(k)
        if u in (None,'') or v in (None,''):vals.extend((0,0));continue
        if k in ['given','surname','relative']:
            s=sim(u,v);vals.extend((s if s>=.55 else 0,float(s<.55)))
        elif k in ['age','date']:
            delta=abs(u-v) if k=='age' else abs(day(u)-day(v))
            vals.extend((max(0,1-delta/5),float(delta>4)))
        else:vals.extend((int(u==v),int(u!=v)))
    return vals
def score(X,model):
    X=np.asarray(X)
    raw=X@np.array(model['weights'])+model['intercept']
    # A common name, shared household number, agency or vehicle cannot trigger a match alone.
    valid=(X[:,::2]>0).sum(1)>=2
    return np.where(valid,1/(1+np.exp(-np.clip(raw,-60,60))),0.)
def explain(a,b,task):
    values=signals(a,b,task)
    def collect(i):return [k for j,k in enumerate(keys[task]) if values[2*j+i]>0]
    return dict(compatible=collect(0),conflicts=collect(1),unobserved=[k for j,k in enumerate(keys[task]) if not any(values[2*j:2*j+2])])
def compare(a,b,models):
    if a['district']==b['district']:raise ValueError('Expected different reporting districts')
    out={}
    for t,model in models.items():
        s=float(score([signals(a,b,t)],model)[0])
        out[t]=dict(score=s,review=s>=model['threshold'],**explain(a,b,t))
    return out
def stats(y,z):
    tp=int((y&z).sum());fp=int((~y&z).sum());fn=int((y&~z).sum())
    return dict(pairs=len(y),tp=tp,fp=fp,fn=fn,precision=tp/max(1,tp+fp),recall=tp/max(1,tp+fn),f1=2*tp/max(1,2*tp+fp+fn))
def main():
    truth={r['id']:r for r in read('truth')}
    for key in ['person','event','group']:
        assert len({(v[key],v['split']) for v in truth.values()})==len({v[key] for v in truth.values()})
    rng=random.Random(112);models={};summary={}
    for split in ['train','validation','test']:
        rows=read(split)
        t=[truth[r['id']] for r in rows]
        assert all(a['split']==split for a in t)
        pairs=[(i,j) for i,j in itertools.combinations(range(len(rows)),2) if rows[i]['district']!=rows[j]['district'] and (split!='train' or t[i]['group']==t[j]['group'] or rng.random()<.025)]
        print(split,len(pairs),flush=True)
        targets={task:np.array([t[i][key]==t[j][key] for i,j in pairs]) for task,key in [('person','person'),('incident','event')]}
        results={};summary[split]={}
        for task in keys:
            X=np.array([signals(rows[i],rows[j],task) for i,j in pairs],dtype=float)
            y=targets[task]
            if split=='train':
                clf=LogisticRegression(C=1,solver='liblinear',max_iter=500,random_state=30).fit(X,y)
                models[task]=dict(weights=clf.coef_[0].tolist(),intercept=float(clf.intercept_[0]),features=[k+'_'+v for k in keys[task] for v in ['support','conflict']])
                summary[split][task]=dict(pairs=len(y),positives=int(y.sum()))
                continue
            model=models[task]
            s=score(X,model)
            if split=='validation':
                pr,re,th=precision_recall_curve(y,s)
                f1=2*pr[:-1]*re[:-1]/np.maximum(1e-12,pr[:-1]+re[:-1])
                model['threshold']=float(th[np.argmax(np.where(th>0,f1,-1))])
            z=s>=model['threshold']
            a=stats(y,z)
            a['average_precision']=float(average_precision_score(y,s))
            base=(X[:,0]==1)&(X[:,2]==1) if task=='person' else (X[:,12]==1)&(X[:,10]==1)
            a['simple_rule']=stats(y,base)
            hard={'same_group':np.array([t[i]['group']==t[j]['group'] for i,j in pairs]),'same_event_different_person':targets['incident']&~targets['person'],'same_person_different_event':targets['person']&~targets['incident'],'different_script':np.array([rows[i]['person']['given'].isascii()!=rows[j]['person']['given'].isascii() for i,j in pairs]),'ordinary_shared_agency':np.array([t[i]['ordinary_agency'] and t[j]['ordinary_agency'] and bool(rows[i]['incident']['agency']) and rows[i]['incident']['agency']==rows[j]['incident']['agency'] for i,j in pairs])}
            for k,h in hard.items():a[k]=stats(y[h],z[h])
            print(task,model['threshold'],a,flush=True)
            summary[split][task]=a;results[task]=(s,z)
        if split=='validation':write('models.json',models)
        if split=='test':
            chosen=[]
            for n,(i,j) in enumerate(pairs):
                if not any(results[k][1][n] or targets[k][n] for k in keys):continue
                a,b=rows[i],rows[j]
                cur=compare(a,b,models)
                for k in keys:assert cur[k]['review']==results[k][1][n]
                chosen.append(dict(left=a['id'],right=b['id'],**cur,truth={k:bool(targets[k][n]) for k in keys}))
            write('audit.json',chosen)
            # Export only actual alerts. Exclude synthetic truth from reviewer input.
            with (P/'review.csv').open('w',encoding='utf-8-sig',newline='') as f:
                w=csv.writer(f);w.writerow(['left','right','task','score','compatible','conflicting','missing','decision','notes'])
                for pair in chosen:
                    for task in keys:
                        a=pair[task]
                        if a['review']:w.writerow([pair['left'],pair['right'],task,round(a['score'],6),*[' | '.join(a[k]) for k in ['compatible','conflicts','unobserved']],'',''])
    write('metrics.json',summary)
if __name__=='__main__':main()
