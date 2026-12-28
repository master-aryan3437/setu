from fir3 import *
from fir_eval import metric,triples
from collections import defaultdict
def evaluate(name,rows):
    counts=defaultdict(lambda:[0,0,0]);audit=[]
    enc=Frozen()
    texts=[s for r in rows for s in needed(enc,r['text'])]
    z=vectors(enc,texts);torch.set_num_threads(1)
    for r in rows:
        t=r['text'];gold=set(map(tuple,r['gold']))
        ents,edges,pred,notes,base=infer(enc,t,z)
        assert base is not None
        v2={k:v for k,(v,_) in project(*base,.4).items()}
        v3={k:v for k,(v,_) in pred.items()}
        log=dict(**r,v2=v2,v3=v3,notes=notes,entities=ents)
        audit.append(log)
        for version,fields in [('v2',v2),('v3',v3)]:
            rel=triples(fields)
            for section in ['all',r['lang'],r.get('group','original')]:
                for kind in ['recruiter','relationships','other','name']:
                    def view(tr):
                        if kind=='name':return {v for u,k,v in tr if k=='recruiter'}
                        return {(u,k,v) for u,k,v in tr if kind=='relationships' or (k=='recruiter')==(kind=='recruiter')}
                    y,p=view(gold),view(rel)
                    for j,s in enumerate([p&y,p-y,y-p]):counts[section+'/'+kind+'/'+version][j]+=len(s)
    result={k:metric(v) for k,v in counts.items()}
    for key,v in sorted(result.items()):
        if key.startswith('all/'):print(key,v,flush=True)
    for suffix,d in [('metrics',result),('audit',audit)]:
        (D/(name+'_'+suffix+'.json')).write_text(json.dumps(d,ensure_ascii=False,indent=1),encoding='utf8')
if __name__=='__main__':
    if 'fresh' in sys.argv:
        from fir3_cases import cases
        evaluate('fresh',cases())
    else:
        rows=json.loads((P/'holdout.json').read_text(encoding='utf8'))
        for r in rows:
            y={k:value(k,r['text'][a:b]) for a,b,k in r.pop('spans')}
            r['gold']=sorted(triples(y))
        evaluate('original',rows)
