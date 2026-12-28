from hybrid import *
from sklearn.metrics import average_precision_score
model=joblib.load(H/'assertion.joblib')
plan=json.loads((H/'selection.json').read_text())
previous=json.loads((R/'results.json').read_text())
review=joblib.load(V/'review.joblib')
results={};diag={}
def labels(row):return ' | '.join(np.array(names)[row])
with (H/'predictions.csv').open('w',encoding='utf-8-sig',newline='') as f:
    writer=csv.writer(f)
    writer.writerow(['split','id','lang','text','affirmed','masked','assertion_true','assertion_pred','E5','E5 review','XLM-R',*plan,'hybrid extra','hybrid missed','new misses vs XLM-R','new detections vs XLM-R'])
    for k in ['validation','test','challenge','focus']:
        d,y,m,c=get(k,model)
        gate=review['gate'].predict_proba([r['text'] for r in d])[:,1]
        s={'E5':c['e5'],'E5 review':np.where(gate[:,None]>=review['threshold'],c['e5'],0),'XLM-R':c['xlm']}
        thresholds={'E5':.47,'E5 review':.49,'XLM-R':.12}
        for tag,param in plan.items():
            s[tag]=fuse(c,**param)
            thresholds[tag]=param['threshold']
        p={tag:z>=thresholds[tag] for tag,z in s.items()}
        ref=p['XLM-R'];hy=p['Hybrid']
        n=int((ref&y&m).sum())
        results[k]={}
        diag[k]=classification_report([state(a) for a in d],c['states'],output_dict=True,zero_division=0)
        print(k,'assertion accuracy',diag[k]['accuracy'])
        for tag,z in p.items():
            r=metrics(d,y,m,z)
            if tag in ['XLM-R','E5','E5 review'] and k!='validation':
                assert r['micro']==previous[k][{'E5':'V21','E5 review':'review','XLM-R':'XLM-R'}[tag]]['micro']
            r['ap']=float(average_precision_score(y[m],s[tag][m]))
            if tag!='E5 review':
                r['at_xlm_recall']=counts(y,s[tag]>=match(s[tag],y,m,n),m)
            r['lost_vs_xlm']=int((ref&~z&y&m).sum())
            r['gained_vs_xlm']=int((~ref&z&y&m).sum())
            if tag in ['XLM-R','E5','Blend','E5 review']:r['hybrid_delta']=bootstrap(d,y,m,hy,z)
            results[k][tag]=r
            a=r['micro']
            print(tag,a['tp'],a['fp'],round(a['f1'],4),r['negative'],r['NEGATED'],r['QUESTION'],r['UNCERTAIN'],r.get('at_xlm_recall',{}).get('fp'))
        for i,row in enumerate(d):
            writer.writerow([k,row['id'],row['lang'],row['text'],labels(y[i]),labels(~m[i]),state(row),c['states'][i],*[labels(a[i]) for a in p.values()],labels(hy[i]&~y[i]&m[i]),labels(~hy[i]&y[i]&m[i]),labels(ref[i]&~hy[i]&y[i]&m[i]),labels(~ref[i]&hy[i]&y[i]&m[i])])
        np.savez_compressed(H/(k+'_scores.npz'),**s)
(H/'results.json').write_text(json.dumps(results,indent=2))
(H/'assertion_metrics.json').write_text(json.dumps(diag,indent=2))
