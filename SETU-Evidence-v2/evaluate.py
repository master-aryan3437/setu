import os
for key in ['OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS']:os.environ[key]='1'
from cache import *
from e5 import scores,joblib,summary,counts,LogisticRegression,read_inputs,BASE
E=P.parent/'SETU-E5'
hashes=json.loads((BASE/'selection.json').read_text())['hashes']
def inputs(k):
    docs=read(k)
    blocks=[]
    if k!='challenge':
        original,x,*_=read_inputs(k,names,hashes)
        assert docs[:len(original)]==original
        blocks.append(x)
    if k in ('train','challenge'):
        with np.load(P/(k+'_extra.npz')) as cache:
            assert cache['sha'].item()==fingerprint(extra(k))
            blocks.append(cache['x'])
    X=np.vstack(blocks).astype(float)
    assert X.shape==(len(docs),768)
    return docs,X,np.array([d['labels'] for d in docs],bool),np.array([d['loss_mask'] for d in docs],bool)

tr,x,y,m=inputs('train')
va,vx,vy,vm=inputs('validation')
base=joblib.load(E/'e5_lr.joblib')
assert base['names']==names
models={'original':base}
for tag,w in [('augmented',1),('emphasis',2)]:
    weights=np.array([w if r['id'].startswith('V2-') else 1 for r in tr],float)
    clfs=[]
    for j in range(len(names)):
        rows=m[:,j]
        clf=LogisticRegression(C=8.,solver='liblinear',class_weight='balanced',random_state=30,max_iter=500)
        clfs.append(clf.fit(x[rows],y[rows,j],sample_weight=weights[rows]))
    models[tag]=dict(clf=clfs,names=names,selection=base['selection'])
trials=[]
for tag,model in models.items():
    s=scores(model,vx)
    for t in range(30,81):
        result=counts(vy,s>=t/100,vm)
        trials.append(dict(training=tag,thresholds=[t/100]*12,C=8,mode='global',**result))
def best(tags):
    return max((r for r in trials if r['training'] in tags and r['recall']>=.62),key=lambda a:(a['f1'],-a['fp']))
selection=best(['augmented','emphasis'])
def chosen(sel):
    return dict(models[sel['training']],selection=sel)
saved=P/'e5_lr_v2.joblib'
joblib.dump(chosen(selection),saved,compress=3)
print(selection,flush=True)
(P/'validation.json').write_text(json.dumps(dict(selection=selection,trials=trials),indent=2))
variants={tag:models[tag] for tag in ['original','augmented']}
for tag in list(variants):
    variants[tag+'_050']=dict(models[tag],selection=dict(thresholds=[.5]*12))
variants['original_retuned']=chosen(best(['original']))
variants['selected']=joblib.load(saved)
out={}
with (P/'error_review.csv').open('w',encoding='utf-8-sig',newline='') as f:
    writer=csv.writer(f)
    writer.writerow(['split','id','language','mode','text','expected','original','selected','extra','missed','review_notes'])
    for k in ['test','challenge']:
        docs,X,Y,M=inputs(k)
        out[k]={}
        for tag,model in variants.items():
            t=model['selection']['thresholds']
            p=scores(model,X)>=t
            if tag=='original':first=p.copy()
            stats=summary(Y,p,M,names)
            stats.update(thresholds=t,languages={},flags={})
            for lang in langs:
                a=np.array([r['lang']==lang for r in docs])
                stats['languages'][lang]=counts(Y[a],p[a],M[a])
            for mode in ['background','counter','all_negative']:
                a=np.array([r['mode']==mode for r in docs]) if mode!='all_negative' else ~Y.any(1)&M.all(1)
                stats['flags'][mode]=[int((p[a]&M[a]).any(1).sum()),int(a.sum())]
            if k=='challenge':
                pairs=defaultdict(list)
                for i,r in enumerate(docs):pairs[r['family'],r['lang']].append(bool(p[i,names.index(r['contrast_target'])]))
                stats['target_pairs_correct']=sum(v==[True,False] for v in pairs.values())
            out[k][tag]=stats
            print(k,tag,stats['micro'],stats['flags'],stats.get('target_pairs_correct'))
            if tag=='selected':
                for i,r in enumerate(docs):
                    def label(a):return ' | '.join(np.array(names)[a&M[i]])
                    if ((p[i]!=Y[i])&M[i]).any() or ((first[i]!=Y[i])&M[i]).any():
                        writer.writerow([k,r['id'],r['lang'],r['mode'],r['text'],label(Y[i]),label(first[i]),label(p[i]),label(p[i]&~Y[i]),label(Y[i]&~p[i]),''])
(P/'results.json').write_text(json.dumps(out,indent=2))

