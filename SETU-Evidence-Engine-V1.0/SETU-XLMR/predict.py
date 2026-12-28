"""Usage: python predict.py "short passage" ["another passage" ...] or JSON array via stdin."""
from train import *
@torch.no_grad()
def classify(texts):
    if not isinstance(texts,list) or not texts or not all(isinstance(t,str) and t.strip() for t in texts):
        raise ValueError('Expected a nonempty list of short passages.')
    s=json.loads((P/'selection.json').read_text())
    assert s['base_revision']==rev and labels==s['labels']
    t=s['winner']['validation']['t']
    model=getmodel()
    enc=Frozen()
    for start in range(0,len(texts),16):
        seq=enc.tokens(texts[start:start+16])
        x,m=enc.run(seq)
        vals=model(x.half().float(),m).sigmoid().tolist()
        for v in vals:
            yield dict(threshold=t,review_labels=[l for l,p in zip(labels,v) if p>=t],scores=dict(zip(labels,v)))
if __name__=='__main__':
    passages=sys.argv[1:] or json.load(sys.stdin)
    print(json.dumps(list(classify(passages)),indent=2))
