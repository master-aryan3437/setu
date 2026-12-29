import sys,time,json,hashlib
from pathlib import Path
from voice import decode
from faster_whisper import WhisperModel
version=sys.argv[1]
root=Path('benchmark')
if 'mixed' in sys.argv:root=root/'mixed'
model=WhisperModel('models/'+('small' if version in ('v1','small2') else 'medium'),device='cpu',compute_type='int8',cpu_threads=4,local_files_only=True)
with (root/(version+'.jsonl')).open('w',encoding='utf8') as out:
 for row in json.loads((root/'cases.json').read_text('utf8')):
    raw=(root/(row['id']+'.wav')).read_bytes()
    assert hashlib.sha256(raw).hexdigest()==row['sha256']
    audio=decode(raw)
    start=time.perf_counter()
    lang=row['language']
    opts={}
    if version!='v1':
        from review import params
        opts=params(None if version=="plain" else lang)
    segs,_=model.transcribe(audio,language=lang,task='transcribe',beam_size=opts.pop("beam_size",5),vad_filter=True,word_timestamps=True,condition_on_previous_text=False,**opts)
    hyp=' '.join(s.text.strip() for s in segs)
    row.update(hypothesis=hyp,seconds=round(time.perf_counter()-start,3))
    print(json.dumps(row,ensure_ascii=False),file=out,flush=True)
    print(row['id'],row['seconds'],flush=True)
