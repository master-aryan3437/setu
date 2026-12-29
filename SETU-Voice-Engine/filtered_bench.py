from noise_pairs import ROOT,pairs,mix
from indic import load,transcribe
from robust import clean
import json,hashlib
models={}
def run(r,x,dest):
    if r['lang'] not in models:models[r['lang']]=load(r['lang'])
    m=models[r['lang']]
    def decode(audio,pad=True):return ' '.join(s['text'] for s in transcribe(m,audio,pad=pad))
    result=dict(a=decode(x),c=decode(x,False),d=decode(clean(x)),hash=hashlib.sha256(x.tobytes()).hexdigest())
    dest.write_text(json.dumps(result),'utf8')
for i,(r,x) in enumerate(pairs()):
    for kind,y in [('noisy',mix(x,int(r['id']),5,'fan' if i%2==0 else 'hiss')),('original',x)]:
        run(r,y,ROOT/'local'/(r['lang']+r['id']+'.'+kind+'6'))
from voice import decode
root=ROOT/'local'/'conversation'
for r in json.loads((root/'rows.json').read_text('utf8')):
    run(dict(lang='mr'),decode((root/(r['id']+'.wav')).read_bytes()),root/(r['id']+'.pass6'))
