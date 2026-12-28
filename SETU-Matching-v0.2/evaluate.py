import csv
from train import *
from collections import Counter
rows=baseline.read('test')
for r in rows:
    f=extract(r['narrative'])
    assert f['name']==' '.join(v for v in [r['person']['given'],r['person']['surname']] if v)
    for key in ['origin','destination','date']:assert f[key]==r['incident'][key]
rows=list(map(enrich,rows))
idx=indices(rows);i,j=idx
assert len(i)==172782
old=json.loads((OLD/'models.json').read_text())
ref=json.loads((OLD/'metrics.json').read_text())['test']
t=[truth[r['id']] for r in rows]
yp=target(rows,idx,'person');ye=target(rows,idx,'incident')
sub={'repeat_trips':yp&~ye,'co_travellers':ye&~yp,'ordinary_agency':np.array([t[a]['ordinary_agency'] and t[b]['ordinary_agency'] and bool(rows[a]['incident']['agency']) and rows[a]['incident']['agency']==rows[b]['incident']['agency'] for a,b in zip(i,j)]),'script_change':np.array([rows[a]['person']['given'].isascii()!=rows[b]['person']['given'].isascii() for a,b in zip(i,j)]),'namesakes':np.array([t[a]['group']==t[b]['group'] and t[a]['namesake']!=t[b]['namesake'] and rows[a]['person']['given'] and name_features(rows[a]['person']['given'],rows[b]['person']['given'])[0]>=.7 for a,b in zip(i,j)],bool)}
res={};output={};union=yp|ye
for task in ['person','incident']:
    y=target(rows,idx,task)
    model=joblib.load(P/(task+'.joblib'))
    s=predict_bundle(rows,idx,task,model)
    old_x=np.array([baseline.signals(rows[a],rows[b],task) for a,b in zip(i,j)])
    base=baseline.score(old_x,old[task])
    b=base>=old[task]['threshold']
    assert all(v==ref[task][k] for k,v in stats(y,b).items())
    flags={'V0.1':b,**{k:s>=v for k,v in model['thresholds'].items()}}
    flags['recommended']=flags.get('priority',flags['standard'])
    n=(y&b).sum()
    flags['matched_recall_diagnostic']=s>=np.partition(s[y],-n)[-n]
    res[task]={}
    for tag,z in flags.items():
        a=stats(y,z)
        a.update(lost=int((b&~z&y).sum()),gained=int((z&~b&y).sum()),removed_false=int((b&~z&~y).sum()),added_false=int((z&~b&~y).sum()))
        print(task,tag,a,flush=True)
        a['subsets']={k:stats(y[h],z[h]) for k,h in sub.items()}
        a['average_precision']=float(average_precision_score(y,base if tag=='V0.1' else s))
        res[task][tag]=a
    union|=b|flags['sensitive']
    output[task]=(s,base,flags,y)
save('metrics',res)
pairs=[]
with (P/'comparison.csv').open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.writer(f);w.writerow(['task','left','right','district_a','district_b','true_link','v01','v02_standard','v02_recommended','v02_intermediate','v02_sensitive','v02_score'])
    for n in np.flatnonzero(union):
        a,b=rows[i[n]],rows[j[n]]
        pair=dict(left=a['id'],right=b['id'],truth={},ordinary=bool(sub['ordinary_agency'][n]))
        for k,(s,base,flags,y) in output.items():
            pair['truth'][k]=bool(y[n])
            view=baseline.explain(a,b,k)
            if k=='person':
                for key in ['given','relative','surname']:
                    u,v=a[k][key],b[k][key]
                    if u and v:
                        vals=name_features(u,v)
                        for col in view.values():
                            if key in col:col.remove(key)
                        view['compatible' if vals[0]>=.62 or (vals[3] and vals[0]) else 'conflicts'].append(key)
            pair[k]=dict(score=float(s[n]),previous=float(base[n]),old=bool(flags['V0.1'][n]),review=bool(flags['recommended'][n]),sensitive=bool(flags['sensitive'][n]),**view)
            if y[n] or flags['V0.1'][n] or flags['sensitive'][n]:
                w.writerow([k,a['id'],b['id'],a['district'],b['district'],int(y[n]),*[int(flags[tag][n]) for tag in ['V0.1','standard','recommended','intermediate','sensitive']],round(float(s[n]),6)])
        pairs.append(pair)
save('audit',pairs)
print('Audited',len(pairs))
