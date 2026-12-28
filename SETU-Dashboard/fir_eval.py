from fir_heads import *
from collections import defaultdict
def base(t):
    try:r=extract(t)['fields'].copy()
    except ValueError:return {}
    if 'given' in r:r['subject']=' '.join([r['given'],r.get('surname','')]).strip()
    return {k:v for k,v in r.items() if k in types}
def triples(fields):
    return {(fields['subject'],k,v) for k,v in fields.items() if k in links} if 'subject' in fields else set()
def metric(a):
    tp,fp,fn=a
    return dict(tp=tp,fp=fp,fn=fn,precision=round(tp/max(1,tp+fp),4),recall=round(tp/max(1,tp+fn),4),f1=round(2*tp/max(1,2*tp+fp+fn),4))
def run(net,rows,cut,save=False):
    counts=defaultdict(lambda:[0,0,0]);logs=[]
    def compare(k,g,p):
        for j,v in enumerate([g&p,p-g,g-p]):counts[k][j]+=len(v)
    for r,x in rows:
        t=r['text'];gold=r['spans'];lang=r['lang']
        ents,edges=net.predict(t,x,cut)
        allroles={(a,b,k) for a,b,k in gold}
        roles={(e['start'],e['end'],e['role']) for e in ents}
        for key in ['all',lang]:
            compare(key+'/v2/NER',{(a,b,types[k]) for a,b,k in allroles},{(a,b,types[k]) for a,b,k in roles})
            compare(key+'/v2/roles',allroles,roles)
        truth={k:value(k,t[l:h]) for l,h,k in gold if k in links+['subject','district']}
        old=base(t)
        pred={k:v for k,(v,_) in project(ents,edges,cut).items()}
        for ver,fields in [('v1',old),('v2',pred)]:
            for key in ['all',lang]:
                compare(key+'/'+ver+'/fields',set(truth.items()),set(fields.items()))
                compare(key+'/'+ver+'/triples',triples(truth),triples(fields))
            for k in links[1:]+['subject','district']:
                compare('field/'+ver+'/'+k,{truth[k]} if k in truth else set(),{fields[k]} if k in fields else set())
        logs.append(dict(text=t,expected=truth,v1=old,v2=pred,entities=ents,relationships=edges))
    if save:(P/'audit.json').write_text(json.dumps(logs,ensure_ascii=False,indent=1),encoding='utf8')
    return {k:metric(v) for k,v in counts.items()}
if __name__=='__main__':
    torch.set_num_threads(1)
    model=Heads();dev=loadset('dev')
    scores={c:run(model,dev,c)['all/v2/triples'] for c in [.4,.55,.65,.75,.85,.9]}
    print(scores)
    cut=max(scores,key=lambda c:(scores[c]['f1'],c))
    result=run(model,loadset('test'),cut,False)
    (P/'metrics.json').write_text(json.dumps(dict(cut=cut,dev=scores,test=result),indent=2))
    print(cut)
    for k,v in result.items():
        if not k.startswith('field') or 'v2' in k:print(k,v['precision'],v['recall'],v['f1'],v['fp'])
