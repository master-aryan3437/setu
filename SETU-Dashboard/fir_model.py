from fir_corpus import P
import sys,re,json
sys.path.insert(0,str(P.parents[1]/'SETU-XLMR'))
from encoder import Frozen,torch,nn
def words(t):return [(m.start(),m.end()) for m in re.finditer(r'[^\s.,।;:!?()“”"]+',t)]
def encode(enc,texts):
    w=[words(t) for t in texts]
    tok=enc.tok.encode_batch([t[a:b] for t,ws in zip(texts,w) for a,b in ws])
    it=iter(tok);seq=[];counts=[]
    for ws in w:
        pieces=[list(next(it).ids)[1:-1] or [3] for _ in ws]
        ids=[0]+sum(pieces,[])+[2]
        if len(ids)>512:raise ValueError('Use a shorter excerpt.')
        seq.append(ids);counts.append([len(p) for p in pieces])
    x,_=enc.run(seq)
    return [torch.stack([s.mean(0) for s in row[1:1+sum(c)].split(c)]) for row,c in zip(x,counts)]
if __name__=='__main__':
    enc=Frozen()
    for k in ['train','dev','test']:
        docs=json.loads((P/(k+'.json')).read_text(encoding='utf8'))
        z=[]
        for i in range(0,len(docs),12):
            z.extend(encode(enc,[d['text'] for d in docs[i:i+12]]))
            if i%60==0:print(k,i,flush=True)
        torch.save(z,P/(k+'.pt'))
