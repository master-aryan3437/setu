from pathlib import Path
import hashlib,json
from voice import decode
from indic import load,transcribe
from faster_whisper import WhisperModel
from review import params
root=Path('natural/local/conversation')
w=WhisperModel('models/medium',device='cpu',compute_type='int8',cpu_threads=4,local_files_only=True)
m=load('mr')
for r in json.loads((root/'rows.json').read_text('utf8')):
    raw=(root/(r['id']+'.wav')).read_bytes()
    assert hashlib.sha256(raw).hexdigest()==r['sha']
    x=decode(raw)
    f=root/(r['id']+'.json')
    if f.exists():continue
    a,c=[' '.join(z['text'] for z in transcribe(m,x,pad=pad)) for pad in (True,False)]
    segs,_=w.transcribe(x,language='mr',task='transcribe',vad_filter=True,word_timestamps=True,condition_on_previous_text=False,**params('mr'))
    b=' '.join(z.text.strip() for z in segs).strip()
    f.write_text(json.dumps(dict(a=a,b=b,c=c)),'utf8')
    print(r['id'],flush=True)
