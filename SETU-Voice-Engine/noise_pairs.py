"""Fixed noise pairs. Cache only inside gitignored local/."""
from pathlib import Path
import hashlib,json
import numpy as np
from voice import decode
ROOT=Path(__file__).parent/'natural'
def mix(x,seed,db,style):
    rng=np.random.default_rng(seed)
    t=np.arange(len(x))/16000
    z=rng.normal(size=len(x))
    if style=='fan':
        z=np.convolve(z,np.ones(18)/18,mode='same')+.32*np.sin(2*np.pi*100*t)+.15*np.sin(2*np.pi*200*t)
    else:
        z=z*(.5+.35*np.cos(2*np.pi*.6*t))+.25*np.sin(2*np.pi*350*t)
    y=x+z*(np.linalg.norm(x)/np.linalg.norm(z))*10**(-db/20)
    return (y/max(1,np.max(abs(y))/.97)).astype('float32')
def pairs():
    for i,r in enumerate(json.loads((ROOT/'manifest.json').read_text())):
        raw=(ROOT/'local'/r['file']).read_bytes()
        assert hashlib.sha256(raw).hexdigest()==r['sha']
        yield r,decode(raw)
if __name__=='__main__':
    from faster_whisper import WhisperModel
    from review import params
    w=WhisperModel('models/medium',device='cpu',compute_type='int8',cpu_threads=4,local_files_only=True)
    for i,(r,x) in enumerate(pairs()):
        lang=r['lang']
        f=ROOT/'local'/(lang+r['id']+'.noisy')
        if f.exists():continue
        style='fan' if i%2==0 else 'hiss'
        y=mix(x,int(r['id']),5,style)
        s,_=w.transcribe(y,language=lang,task='transcribe',vad_filter=True,word_timestamps=True,condition_on_previous_text=False,**params(lang if lang=='mr' else None))
        f.write_text(json.dumps(dict(text=' '.join(k.text.strip() for k in s).strip(),style=style,hash=hashlib.sha256(y.tobytes()).hexdigest())),'utf8')
        print(i,lang,flush=True)
