from features import *
import xgboost as xgb,joblib,random
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score,brier_score_loss
from match import stats
truth={r['id']:r for r in baseline.read('truth')}
def target(rows,idx,task):
    key='person' if task=='person' else 'event'
    a=np.array([truth[r['id']][key] for r in rows])
    return a[idx[0]]==a[idx[1]]
def cut(y,s,goal):
    n=int(np.ceil(y.sum()*goal))
    threshold=float(np.partition(s[y],-n)[-n])
    if threshold<=0:raise ValueError('Too few corroborated candidates')
    return threshold
def partition():
    train=baseline.read('train')
    groups=sorted({truth[r['id']]['group'] for r in train})
    random.Random(33).shuffle(groups)
    cal=set(groups[:48])
    return [[enrich(r) for r in train if (truth[r['id']]['group'] in cal)==side] for side in [False,True]]+[[enrich(r) for r in baseline.read('validation')]]
def fit():
    tr,ca,va=partition()
    groups=[{truth[r['id']]['group'] for r in docs} for docs in [tr,ca,va,baseline.read('test')]]
    assert sum(map(len,groups))==len(set.union(*groups))
    summary={}
    for task in ['person','incident']:
        print('Training',task,xgb.__version__,flush=True)
        idx=indices(tr);y=target(tr,idx,task)
        x,valid,cols=build(tr,idx,task)
        # Retain all plausible negatives as well as positives, excluding pairs failing the fixed gate.
        print('Training candidates',valid.sum(),'of',len(y),flush=True)
        tree=xgb.XGBClassifier(tree_method='hist',n_jobs=4,random_state=33,n_estimators=165,learning_rate=.055,max_depth=4,min_child_weight=3,reg_lambda=2,subsample=.9,colsample_bytree=.9,base_score=float(y[valid].mean()))
        tree.fit(x[valid],y[valid])
        summary[task]=dict(fit_rows=len(tr),fit_pairs=len(y),fit_candidates=int(valid.sum()),positives=int(y[valid].sum()),calibration_rows=len(ca))
        del x
        ci=indices(ca);cy=target(ca,ci,task)
        cx,ok,_=build(ca,ci,task)
        margins=tree.predict(cx[ok],output_margin=True)
        calibrator=LogisticRegression(C=10).fit(margins[:,None],cy[ok])
        assert calibrator.coef_[0,0]>0
        model=dict(tree=tree,calibrator=calibrator,columns=cols)
        vi=indices(va);vy=target(va,vi,task)
        s=predict_bundle(va,vi,task,model)
        # Keep baseline validation detections for incident matching, and raise the target for people.
        goal=.80 if task=='person' else 273/347
        thresholds={k:cut(vy,s,t) for k,t in [('standard',goal),('sensitive',.87),('intermediate',.82)]}
        # Added after first benchmark review. Allow at most 80% of old validation FP.
        if task=='incident':
            cap=int(.8*json.loads((OLD/'metrics.json').read_text())['validation'][task]['fp'])
            thresholds['priority']=float(np.nextafter(np.sort(s[~vy])[-cap-1],np.inf))
            assert int(((s>=thresholds['priority'])&~vy).sum())<=cap
        model['thresholds']=thresholds
        summary[task].update(thresholds=thresholds,validation={k:stats(vy,s>=t) for k,t in thresholds.items()},average_precision=float(average_precision_score(vy,s)),brier=float(brier_score_loss(vy,s)))
        print(summary[task],flush=True)
        joblib.dump(model,P/(task+'.joblib'),compress=3)
        assert np.allclose(s,predict_bundle(va,vi,task,joblib.load(P/(task+'.joblib'))))
    save('selection',summary)
if __name__=='__main__':fit()
