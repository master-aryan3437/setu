"""Non-destructive V0.6 comparison pass for noisy and conversational speech."""
import numpy as np
from natural_rules import expanded,evaluate
from review import tokens
from hybrid_voice import compare
VARIANTS=set('नाई नाईत नाय नायी नाय् नाईये नाईए नाईएत नाईयेत नाईतं न्हवतं न्हवते न्हती न्हता न्हाई न्हाय नाहीए नाहीयेत नसलं नसल्यामुळं'.split())
REPAIRS=set('म्हणजे म्हंजे मजे सॉरी sorry बल्कि मतलब actually'.split())
def markers(text):
    out=[]
    for w in tokens(text):
        if w in ('नाहीनाही','नाहीनाय'):out.extend(['नाही',w[4:]])
        elif w in VARIANTS or expanded(w):out.append(w)
    return out

def clean(audio):
    # 32 ms Hann windows, 75% overlap, framewise Wiener-like soft mask.
    x=np.asarray(audio,dtype=np.float32)
    n=512;hop=128
    padded=np.pad(x,(n,n+(-len(x))%hop))
    win=np.hanning(n)
    frames=np.lib.stride_tricks.sliding_window_view(padded,n)[::hop]
    spec=np.fft.rfft(frames*win)
    power=abs(spec)**2
    noise=np.quantile(power,.20,axis=0)/.22314
    avg=np.pad(power,((1,1),(0,0)),mode='edge')
    smooth=(avg[:-2]+2*avg[1:-1]+avg[2:])/4
    gain=np.sqrt(np.maximum(.045,1-1.25*noise/(smooth+1e-10)))
    gain[:,:3]*=.15
    blocks=np.fft.irfft(spec*gain)*win
    y=np.zeros_like(padded,dtype=float)
    for i,block in enumerate(blocks):y[i*hop:i*hop+n]+=block
    y=y[n:n+len(x)]/1.497
    return (y/max(1,np.max(abs(y))/.98)).astype(np.float32)

def analyse(a,b,c,d):
    readings=[a,b,c,d]
    result=evaluate(a,b,c)
    issues=result['issues']
    lists=[markers(t) for t in readings]
    def add(key):
        if key not in issues:issues.append(key)
    if len({tuple(l) for l in lists})>1:add('negation')
    if len(set(map(len,lists)))>1:add('negative word count')
    if any({'न','ना'}&set(l) for l in lists):add('ambiguous particle · check न / ना in context')
    if any(set(l)&VARIANTS for l in lists):add('possible regional negative form')
    if any(set(tokens(t))&REPAIRS for t in readings):add('possible self-correction')
    if any(any(x==y for x,y in zip(l,l[1:])) for l in map(tokens,readings)):add('repeated word · verify emphasis')
    for issue in compare(a,d)['issues']:
        add(issue)
    if not d.strip():add('filtered pass empty')
    result['cueLists']=lists
    return result
