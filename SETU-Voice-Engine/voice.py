"""Offline, single-request worker. Only JSON on stdout."""
import io,sys,json,os
from pathlib import Path
os.environ["HF_HUB_OFFLINE"]="1"
def fail(message):
    print(json.dumps(dict(error=message)))
    raise SystemExit

def decode(raw):
    import av,numpy as np
    fmt=next((fmt for magic,fmt in [(b"RIFF","wav"),(b"OggS","ogg"),(b"fLaC","flac"),(b"ID3","mp3"),(b"\x1aE\xdf\xa3","webm")] if raw.startswith(magic)),None)
    if raw[4:8]==b"ftyp":fmt="mov"
    if raw[:1]==b"\xff":fmt="mp3"
    if not fmt:fail("Use WAV, MP3, M4A, FLAC, Ogg or WebM audio.")
    chunks=[];size=0
    with av.open(io.BytesIO(raw),format=fmt,options={"protocol_whitelist":"none"}) as source:
        if len(source.streams.audio)!=1:fail("Use one audio track.")
        resampler=av.AudioResampler(format="s16",layout="mono",rate=16000)
        from itertools import chain
        for frame in chain(source.decode(audio=0),[None]):
            for part in resampler.resample(frame):
                size+=part.samples
                if size>16000*120:fail("Use a clip of at most two minutes.")
                chunks.append(part.to_ndarray().flatten())
    if size<8000:fail("Record at least half a second.")
    return np.concatenate(chunks).astype(np.float32)/32768

if __name__=="__main__":
    try:audio=decode(sys.stdin.buffer.read())
    except Exception:fail("Audio could not be decoded. Try a WAV recording.")
    if sys.argv[2:3] in (['hybrid'],['v5'],['v6']):
        from hybrid_voice import run
        try:segments=run(audio,sys.argv[1],enhanced=sys.argv[2] in ('v5','v6'),robust_mode=sys.argv[2]=='v6')
        except ValueError as e:fail(str(e))
        print(json.dumps(dict(engine=sys.argv[2],language=sys.argv[1],uncertain=False,segments=segments)))
        sys.exit(0)
    if sys.argv[2:3]==['indic']:
        from indic import load,transcribe
        try:segments=transcribe(load(sys.argv[1]),audio,pad=True)
        except ValueError as e:fail(str(e))
        if not segments:fail('No transcript. Try a clearer recording.')
        print(json.dumps(dict(engine='indic',language=sys.argv[1],uncertain=False,segments=segments)))
        sys.exit(0)
    from faster_whisper import WhisperModel
    from review import params,annotate
    engine=sys.argv[2] if len(sys.argv)>2 else 'v1'
    if engine not in ('v1','small2','v2','plain'):fail('Unknown voice engine.')
    size='medium' if engine in ('v2','plain') else 'small'
    folder=Path(__file__).parent/'models'/size
    if not (folder/'model.bin').exists():fail('Install '+size+' weights or choose another engine.')
    model=WhisperModel(str(folder),device="cpu",compute_type="int8",cpu_threads=4,local_files_only=True)
    lang=sys.argv[1]
    opts={'beam_size':5} if engine=='v1' else params(None if engine=="plain" else lang)
    segments,info=model.transcribe(audio,language=None if lang=="auto" else lang,task="transcribe",vad_filter=True,word_timestamps=True,condition_on_previous_text=False,**opts)
    result=[]
    for s in segments:
        if not s.text.strip():continue
        words=[dict(text=w.word,start=w.start,end=w.end,low=w.probability<.6) for w in s.words or []]
        result.append(dict(start=s.start,end=s.end,text=s.text.strip(),words=words,
          check=s.avg_logprob<-.8 or s.no_speech_prob>.4 or s.compression_ratio>2.2 or any(w["low"] for w in words) or any(r["text"]==s.text.strip() for r in result)))
    if not result:fail("No speech detected. Try a clearer recording.")
    if info.language not in ("mr","hi","en"):fail("Language unclear. Select Marathi, Hindi or English and retry.")
    for segment in result:annotate(segment)
    print(json.dumps(dict(engine=engine,language=info.language,uncertain=info.language_probability<.75,segments=result),default=lambda value:value.item()))

