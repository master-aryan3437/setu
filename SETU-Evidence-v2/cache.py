from build import *
import sys
sys.path.insert(0,str(P.parent/'SETU-E5'))
from encode import embed,init,np
def read(k):return [json.loads(s) for s in (D/(k+'.jsonl')).read_text(encoding='utf8').splitlines()]
def extra(k):
    rows=read(k)
    if k=='train':
        clean=old(k)
        assert rows[:len(clean)]==clean
        rows=rows[len(clean):]
    return rows
def fingerprint(rows):
    return hashlib.sha256(json.dumps([(r['id'],r['text']) for r in rows]).encode()).hexdigest()
if __name__=='__main__':
    model=init()
    for k in ['train','challenge']:
        rows=extra(k)
        X=embed(model,[r['text'] for r in rows])
        np.savez(P/(k+'_extra.npz'),x=X,sha=fingerprint(rows))
        print(k,X.shape,flush=True)
