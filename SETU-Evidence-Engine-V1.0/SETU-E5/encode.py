from pathlib import Path
import sys,time,json,hashlib
from fetch import ROOT,FILES,digest
HERE=ROOT.parent
DATA=HERE.parent/'SETU-Evidence-7K'/'data'
sys.path.insert(0,str(HERE.parent/'.e5libs'))
import numpy as np
from tokenizers import Tokenizer
import onnxruntime as ort
def init():
    for k,h in FILES.items():assert digest(ROOT/k)==h
    tok=Tokenizer.from_file(str(ROOT/'tokenizer.json'))
    tok=tok.compile()
    
    opt=ort.SessionOptions()
    opt.intra_op_num_threads=4
    opt.inter_op_num_threads=1
    sess=ort.InferenceSession(str(ROOT/list(FILES)[1]),sess_options=opt,providers=['CPUExecutionProvider'])
    return tok,sess
def embed(engine,texts):
    tok,sess=engine
    ids=[list(e.ids)[:511]+[2] if len(e.ids)>512 else list(e.ids) for e in tok.encode_batch(['query: '+s for s in texts])]
    out=np.zeros((len(ids),768),np.float32)
    order=sorted(range(len(ids)),key=lambda i:len(ids[i]))
    start=time.monotonic()
    for n in range(0,len(ids),32):
        idx=order[n:n+32]
        tokens=np.ones((len(idx),len(ids[idx[-1]])),np.int64)
        mask=np.zeros_like(tokens)
        for j,i in enumerate(idx):
            tokens[j,:len(ids[i])]=ids[i];mask[j,:len(ids[i])]=1
        batch={'input_ids':tokens,'attention_mask':mask,'token_type_ids':np.zeros_like(mask)}
        hidden=sess.run(None,{inp.name:batch[inp.name] for inp in sess.get_inputs()})[0]
        assert hidden.ndim==3 and hidden.shape[2]==768
        vec=(hidden*mask[:,:,None].astype('f')).sum(1)/mask.sum(1,keepdims=True)
        out[idx]=vec/np.linalg.norm(vec,axis=1,keepdims=True)
        if n%512==0 and len(ids)>32:print(n+len(idx),len(ids),tokens.shape,round(time.monotonic()-start,1),flush=True)
    assert np.isfinite(out).all() and np.allclose(np.linalg.norm(out,axis=1),1)
    return out
if __name__=='__main__':
    engine=init()
    print([(i.name,i.shape) for i in engine[1].get_inputs()],flush=True)
    for split in sys.argv[1:]:
        path=DATA/(split+'.jsonl')
        t=time.monotonic()
        rows=[json.loads(line) for line in path.read_text(encoding='utf8').splitlines()]
        x=embed(engine,[d['text'] for d in rows])
        np.savez(HERE/(split+'.npz'),x=x,ids=[d['id'] for d in rows],sha=digest(path),seconds=time.monotonic()-t)
        print(split,x.shape,'done',time.monotonic()-t,flush=True)

