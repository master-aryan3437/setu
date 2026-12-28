"""Offline batch query for simulated reports. No synthetic truth is loaded."""
from features import *
import joblib
def run(rows,ident):
    if not all(v.get('synthetic') is True for v in rows):raise ValueError('Only simulated records are supported.')
    rows=list(map(enrich,rows))
    pos=next(i for i,r in enumerate(rows) if r['id']==ident)
    ij=indices(rows)
    hits=np.flatnonzero((ij[0]==pos)|(ij[1]==pos))
    result={}
    for k in ['person','incident']:
        model=joblib.load(P/(k+'.joblib'))
        scores=predict_bundle(rows,ij,k,model)
        thresh=model['thresholds']
        cutoff=thresh.get('priority',thresh['standard'])
        candidates=[]
        for a in hits:
            if scores[a]<thresh['sensitive']:continue
            other=rows[int(ij[0][a]+ij[1][a])-pos]
            candidates.append(dict(id=other['id'],district=other['district'],score=float(scores[a]),queue='review' if scores[a]>=cutoff else 'secondary'))
        result[k]=sorted(candidates,key=lambda a:a['score'],reverse=True)
    return result
if __name__=='__main__':
    rows=baseline.read('test')
    rid=sys.argv[1] if len(sys.argv)>1 else rows[0]['id']
    print(json.dumps(run(rows,rid),indent=2))
