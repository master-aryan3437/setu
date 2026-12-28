from fir_model import *
from fir import aliases,norm,extract
import datetime
types=dict(subject='person',caller='person',recruiter='person',other='person',district='place',home='place',origin='place',destination='place',date='date',filed='date',age='age',vehicle='vehicle')
links=['none','recruiter','home','origin','destination','date','age','vehicle']
tags=['O']+[b+k for k in types for b in ('B','I')]
def xy(x):
    z=torch.zeros_like(x[:1])
    return torch.cat([torch.cat([z,x[:-1]]),x,torch.cat([x[1:],z])],1)
def loadset(k):
    rows=json.loads((P/(k+'.json')).read_text(encoding='utf8'))
    return list(zip(rows,torch.load(P/(k+'.pt'),weights_only=True)))
def net(d,n):
    return nn.Sequential(nn.LayerNorm(d),nn.Dropout(.15),nn.Linear(d,128),nn.GELU(),nn.Dropout(.12),nn.Linear(128,n))
def train():
    torch.set_num_threads(4);torch.manual_seed(531)
    a=[];b=[];c=[];d=[]
    for row,x in loadset('train'):
        w=words(row['text']);y=['O']*len(w);sp=[]
        for l,h,k in row['spans']:
            ix=[i for i,(u,v) in enumerate(w) if u>=l and v<=h]
            assert ix and w[ix[0]][0]==l and w[ix[-1]][1]==h
            for j,i in enumerate(ix):y[i]=('I' if j else 'B')+k
            sp.append((k,x[ix].mean(0)))
        a.append(xy(x));b.extend(map(tags.index,y))
        for src,u in sp:
            if src not in ('subject','caller'):continue
            for dst,v in sp:
                if src==dst:continue
                c.append(torch.cat([u,v]));d.append(links.index(dst) if src=='subject' and dst in links else 0)
    for name,X,Y,n in [('roles',torch.cat(a),torch.tensor(b),len(tags)),('relations',torch.stack(c),torch.tensor(d),len(links))]:
        model=net(X.shape[1],n)
        optim=torch.optim.AdamW(model.parameters(),lr=.002)
        weight=Y.bincount(minlength=n).clamp(min=1).float()**-.4
        for ep in range(14):
            for ix in torch.randperm(len(X)).split(160):
                loss=nn.functional.cross_entropy(model(X[ix]),Y[ix],weight=weight)
                optim.zero_grad();loss.backward();optim.step()
        print(name,len(X),float(loss.detach()))
        torch.save(model.state_dict(),P/(name+'.pt'))
class Heads:
    def __init__(self):
        self.a=net(2304,len(tags));self.b=net(1536,len(links))
        for m,name in [(self.a,'roles'),(self.b,'relations')]:
            m.load_state_dict(torch.load(P/(name+'.pt'),weights_only=True));m.eval()
    @torch.no_grad()
    def predict(self,t,x,cut):
        w=words(t);probs=self.a(xy(x)).softmax(1);prob,ids=probs.max(1)
        spans=[]
        for i,v in enumerate(ids):
            tag=tags[int(v)]
            if tag=='O':continue
            role=tag[1:]
            if tag[0]=='I' and spans and spans[-1][2]==role and spans[-1][1]==i:
                spans[-1][1]+=1;spans[-1][3]=min(spans[-1][3],float(prob[i]))
            else:spans.append([i,i+1,role,float(prob[i])])
        # Treat an adjacent sequence of person pieces as a single mention.
        # A role switch inside a name must not generate a second person.
        merged=[]
        for i,j,k,p in spans:
            if types[k]=='person' and norm(t[w[i][0]:w[j-1][1]]).casefold() in aliases:continue
            if merged and types[k]==types[merged[-1][2]]=='person' and i==merged[-1][1] and t[w[i-1][1]:w[i][0]].isspace():
                merged[-1][1]=j
            else:merged.append([i,j,k,p])
        spans=merged
        for span in spans:
            i,j,k,p=span
            if types[k]!='person':continue
            a,b=w[i][0],w[j-1][1]
            clause=re.split('[.।;!?\n]',t[:a])[-1]+' '+re.split('[.।;!?\n]',t[b:])[0]
            if sum(types[q]=='person' and not re.search('[.।;!?\n]',t[min(a,w[u][0]):max(a,w[u][0])]) for u,_,q,_ in spans)!=1:continue
            if re.search(r'\bage[d]?\b|\byears old\b|वय|वर्षांचा|उम्र|साल का',clause,re.I):span[2]='subject'
            elif re.search(r'witness|not involved|ruled out|did not|साक्ष|नाही|नव्हता|गवाह|गवाही|नहीं',clause,re.I):span[2]='other'
            elif re.search(r'complain|informant|police|report lodged|तक्रार|फिर्यादी|पोलीस|पोलिस|शिकायत|थाने|पुलिस',clause,re.I):span[2]='caller'
            elif re.search(r'contractor|recruit|job|hiring|मुकादम|कंत्राटदार|कामावर|ठेकेदार|भर्ती|नौकरी',clause,re.I):span[2]='recruiter'
            span[3]=float(probs[i:j,1:9].sum(1).mean())
        ents=[];reps=[]
        for i,j,k,p in spans:
            l,h=w[i][0],w[j-1][1]
            ents.append(dict(start=l,end=h,role=k,kind=types[k],value=t[l:h],score=round(p,4),line=t[:l].count('\n')+1))
            reps.append(x[i:j].mean(0))
        subjects=[i for i,e in enumerate(ents) if e['role']=='subject']
        edges=[]
        if len(subjects)==1 and 2<=len(ents[subjects[0]]['value'].split())<=3:
            s=subjects[0]
            out=self.b(torch.stack([torch.cat([reps[s],v]) for v in reps])).softmax(1)
            for i,e in enumerate(ents):
                k=links[int(out[i].argmax())]
                if k=='none' or k!=e['role'] or sum(r['role']==k for r in ents)!=1:continue
                p=min(float(out[i].max()),e['score'],ents[s]['score'])
                if p>=cut:edges.append(dict(source=s,target=i,role=k,score=round(p,4)))
        return ents,edges
def value(k,v):
    v=norm(v)
    if k in ('district','origin','destination','home'):return aliases.get(v.casefold())
    if k in ('date','filed'):
        try:
            a,b,c=re.split('[-./]',v)
            if len(c)==4:a,c=c,a
            return datetime.date(int(a),int(b),int(c)).isoformat() if len(a)==4 else None
        except ValueError:return None
    if k=='age':return str(int(v)) if v.isdecimal() and len(v)<4 and 18<=int(v)<=100 else None
    return v if len(v)<=75 else None
def project(ents,edges,cut):
    result={}
    for k in ['district','subject']:
        chosen=[r for r in ents if r['role']==k]
        if len(chosen)==1 and chosen[0]['score']>=cut and (k!='subject' or 2<=len(chosen[0]['value'].split())<=3):result[k]=chosen[0]
    for edge in edges:result[edge['role']]=ents[edge['target']]
    return {k:(value(k,r['value']),r['line']) for k,r in result.items() if value(k,r['value'])}
if __name__=='__main__':train()
