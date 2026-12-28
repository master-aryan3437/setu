from encoder import *
import random
from baseline import counts
def batchset(k):
    d=docs(k)
    assert (P/(k+'.sha')).read_text()==sha(k)
    z,lens=torch.load(P/(k+'.pt'),weights_only=True,map_location='cpu')
    assert len(d)==len(lens)
    h=z.split(lens)
    y=torch.tensor([r['labels'] for r in d],dtype=torch.float)
    m=torch.tensor([r['loss_mask'] for r in d],dtype=torch.float)
    weights=torch.tensor([2. if r['id'].startswith(('V2-','V21-')) else 1. for r in d])
    return h,y,m,weights
def batches(h,shuffle=False):
    order=list(range(len(h)))
    if shuffle:random.shuffle(order)
    order.sort(key=lambda i:len(h[i]))
    blocks=[order[j:j+32] for j in range(0,len(order),32)]
    if shuffle:random.shuffle(blocks)
    for idx in blocks:
        x=nn.utils.rnn.pad_sequence([h[i] for i in idx],batch_first=True).float()
        mask=torch.arange(x.size(1))[None,:]>=torch.tensor([len(h[i]) for i in idx])[:,None]
        yield idx,x,mask
class Detector(nn.Module):
    def __init__(self,pretrained=False):
        super().__init__()
        if pretrained:
            with safe_open(P/'model.safetensors',framework='pt',device='cpu') as f:self.last=block(f,11)
        else:self.last=layer()
        # XLM-R uses dropout after the feed-forward output, not inside the GELU.
        self.last.dropout.p=0.
        self.register_buffer('center',torch.zeros(768))
        self.norm=nn.LayerNorm(768)
        self.dropout=nn.Dropout(.15)
        self.readout=nn.Linear(768,len(labels))
        nn.init.normal_(self.readout.weight,std=.012)
        nn.init.constant_(self.readout.bias,-1.5)
    def forward(self,x,mask):
        z=self.last(x,src_key_padding_mask=mask)
        z=self.dropout(self.norm(z-self.center))
        tok=self.readout(z).masked_fill(mask.unsqueeze(-1),-torch.inf)
        # Smooth maximum over tokens for each independent evidence label.
        return torch.logsumexp(tok,dim=1)-(~mask).sum(1,keepdim=True).log()
@torch.no_grad()
def predict(model,h):
    model.eval()
    res=torch.empty((len(h),len(labels)))
    for idx,x,mask in batches(h):res[idx]=model(x,mask).sigmoid()
    assert res.isfinite().all()
    return res.numpy()
def getmodel():
    model=Detector()
    model.load_state_dict(load_file(P/'best.safetensors'))
    model.eval()
    return model
def train():
    random.seed(30);torch.manual_seed(30)
    start=time.monotonic()
    h,y,m,w=batchset('train')
    vh,vy,vm,_=batchset('validation')
    vy=vy.numpy().astype(bool);vm=vm.numpy().astype(bool)
    model=Detector(True)
    orig=model.last.self_attn.in_proj_weight.detach().clone()
    model.eval()
    with torch.no_grad():
        total=0
        for _,x,pad in batches(h[::10]):
            z=model.last(x,src_key_padding_mask=pad)
            model.center+=z[~pad].sum(0)
            total+=int((~pad).sum())
        model.center/=total
    print('trainable',sum(p.numel() for p in model.parameters()),'center norm',model.center.norm().item(),flush=True)
    pos=(((1-y)*m).sum(0)/(y*m).sum(0)).sqrt()
    opt=torch.optim.AdamW([dict(params=model.last.parameters(),lr=5e-5),dict(params=[*model.readout.parameters(),*model.norm.parameters()],lr=.001)],weight_decay=.01)
    epochs=5
    steps=epochs*((len(y)+31)//32)
    scheduler=torch.optim.lr_scheduler.LambdaLR(opt,lambda i:min(1.,(i+1)/50,max(.12,(steps-i)/(steps-50))))
    best=-1;history=[]
    for epoch in range(1,epochs+1):
        model.train()
        losses=[]
        for step,(idx,x,mask) in enumerate(batches(h,True)):
            opt.zero_grad(set_to_none=True)
            logits=model(x,mask)
            loss=F.binary_cross_entropy_with_logits(logits,y[idx],pos_weight=pos,reduction='none')
            weight=m[idx]*w[idx,None]
            loss=(loss*weight).sum()/weight.sum()
            loss.backward()
            nn.utils.clip_grad_norm_(model.parameters(),1.,error_if_nonfinite=True)
            opt.step();scheduler.step()
            losses.append(loss.item())
            if step%75==0:print(epoch,step,round(float(np.mean(losses)),4),round(time.monotonic()-start,1),flush=True)
        scores=predict(model,vh)
        trials=[dict(t=i/100,**counts(vy,scores>=i/100,vm)) for i in range(1,100)]
        choice=max((a for a in trials if a['recall']>=.62),key=lambda a:(a['f1'],-a['fp']))
        diff=(orig-model.last.self_attn.in_proj_weight.detach()).norm().item()
        assert diff>0
        item=dict(epoch=epoch,validation=choice,train_loss=float(np.mean(losses)),attention_weight_change=diff,seconds=time.monotonic()-start)
        history.append(item)
        print(item,flush=True)
        if choice['f1']>best:
            best=choice['f1'];winner=item
            save_file(model.state_dict(),P/'best.safetensors')
            np.save(P/'validation_scores.npy',scores)
        (P/'selection.json').write_text(json.dumps(dict(winner=winner,epochs=history,labels=labels,base_revision=rev,train_sha=sha('train'),validation_sha=sha('validation')),indent=2))
        if epoch-winner['epoch']>=2:break
    assert np.allclose(predict(getmodel(),vh),np.load(P/'validation_scores.npy'),atol=1e-5)
    print('Reload verified',winner,flush=True)
if __name__=='__main__':train()
