"""Check the PyTorch block against a direct forward pass from the source tensors."""
from encoder import *
@torch.no_grad()
def verify():
    torch.manual_seed(1)
    with safe_open(P/'model.safetensors',framework='pt',device='cpu') as f:
        for i in [0,11]:
            def get(k):return f.get_tensor(f'roberta.encoder.layer.{i}.'+k)
            def proj(x,k):return F.linear(x,get(k+'.weight'),get(k+'.bias'))
            def norm(x,k):return F.layer_norm(x,(768,),get(k+'.weight'),get(k+'.bias'),1e-5)
            x=torch.randn(2,15,768)
            mask=torch.arange(15)[None,:]>=torch.tensor([15,10])[:,None]
            q,k,v=[proj(x,'attention.self.'+s).reshape(2,15,12,64).transpose(1,2) for s in ['query','key','value']]
            att=(q@k.transpose(-1,-2)/8).masked_fill(mask[:,None,None,:],-torch.inf).softmax(-1)
            y=(att@v).transpose(1,2).reshape(2,15,768)
            z=norm(x+proj(y,'attention.output.dense'),'attention.output.LayerNorm')
            ref=norm(z+proj(F.gelu(proj(z,'intermediate.dense')),'output.dense'),'output.LayerNorm')
            actual=block(f,i).eval()(x,src_key_padding_mask=mask)
            print('layer',i,'max difference',float((actual-ref).abs().max()),flush=True)
            torch.testing.assert_close(actual,ref,rtol=1e-4,atol=1e-4)
if __name__=='__main__':verify()
