import sys,time,json,os,hashlib
from fetch_xlr import P,valid,files,rev
sys.path[:0]=[str(P.parent/a) for a in ['.xlrlibs','.e5libs','SETU-baseline']]
os.environ['OMP_NUM_THREADS']='8'
os.environ['OPENBLAS_NUM_THREADS']='1'
import torch
from torch import nn
from torch.nn import functional as F
from safetensors import safe_open
from safetensors.torch import save_file,load_file
from tokenizers import Tokenizer
import numpy as np
torch.set_num_threads(8)
V=P.parent/'SETU-Evidence-v2.1'
D=V/'data'
labels=json.loads((D/'label_order.json').read_text())
parts=['train','validation','test','challenge','focus']
def docs(k):return [json.loads(s) for s in (D/(k+'.jsonl')).read_text(encoding='utf8').splitlines()]
def sha(k):return hashlib.sha256((D/(k+'.jsonl')).read_bytes()).hexdigest()
def layer():
    return nn.TransformerEncoderLayer(768,12,3072,dropout=.1,activation='gelu',batch_first=True,norm_first=False,layer_norm_eps=1e-5)
def block(f,i):
    a=layer()
    def get(n):return f.get_tensor(f'roberta.encoder.layer.{i}.'+n)
    d={}
    for w in ['weight','bias']:
        d['self_attn.in_proj_'+w]=torch.cat([get('attention.self.'+k+'.'+w) for k in ('query','key','value')])
        for old,new in [('attention.output.dense','self_attn.out_proj'),('attention.output.LayerNorm','norm1'),('intermediate.dense','linear1'),('output.dense','linear2'),('output.LayerNorm','norm2')]:
            d[new+'.'+w]=get(old+'.'+w)
    a.load_state_dict(d)
    return a
class Frozen:
    def __init__(self):
        assert all(valid(P/k,h) for k,h in files.items())
        self.tok=Tokenizer.from_file(str(P/'tokenizer.json')).compile()
        with safe_open(P/'model.safetensors',framework='pt',device='cpu') as f:
            self.e={s.split('embeddings.',1)[1]:f.get_tensor(s) for s in f.keys() if s.startswith('roberta.embeddings.')}
            self.layers=[block(f,i).eval().requires_grad_(False) for i in range(11)]
    @torch.no_grad()
    def run(self,seq):
        ids=nn.utils.rnn.pad_sequence([torch.tensor(x) for x in seq],batch_first=True,padding_value=1)
        mask=ids.eq(1)
        e=self.e
        pos=torch.arange(ids.size(1))+2
        x=e['word_embeddings.weight'][ids]+e['token_type_embeddings.weight'][0]+e['position_embeddings.weight'][pos]
        x=F.layer_norm(x,(768,),e['LayerNorm.weight'],e['LayerNorm.bias'],1e-5)
        for b in self.layers:x=b(x,src_key_padding_mask=mask)
        return x,mask
    def tokens(self,texts):
        ids=[list(v.ids) for v in self.tok.encode_batch(texts)]
        assert all(v[0]==0 and v[-1]==2 and len(v)<=512 for v in ids)
        return ids
def cache():
    start=time.monotonic()
    enc=Frozen()
    for k in parts:
        path=P/(k+'.pt')
        if path.exists() and (P/(k+'.sha')).exists() and (P/(k+'.sha')).read_text()==sha(k):continue
        seq=enc.tokens([r['text'] for r in docs(k)])
        order=sorted(range(len(seq)),key=lambda i:len(seq[i]))
        print(k,len(seq),sum(map(len,seq)),max(map(len,seq)),flush=True)
        result=[None]*len(seq)
        for n in range(0,len(seq),32):
            idx=order[n:n+32]
            x,_=enc.run([seq[i] for i in idx])
            if not n:
                single,_=enc.run([seq[idx[0]]])
                assert torch.allclose(single[0],x[0,:single.size(1)],atol=0.001)
            for j,i in enumerate(idx):result[i]=x[j,:len(seq[i])].half().clone()
            if n%512==0:print(k,n+len(idx),round(time.monotonic()-start,1),flush=True)
        z=torch.cat(result)
        assert z.isfinite().all()
        torch.save((z,list(map(len,seq))),path)
        (P/(k+'.sha')).write_text(sha(k))
        del z,result
    print('cache complete',round(time.monotonic()-start,1),flush=True)
if __name__=='__main__':cache()
