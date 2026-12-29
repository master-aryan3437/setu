"""Compare independently decoded, time-aligned passages. Never merge allegations."""
import re,unicodedata
from pathlib import Path
from review import annotate,cues,tokens,PLACES,params
CONCEPTS={
 'threat':{'धमकी','धमकाया','धमकावले','threat','threatened'},
 'wages':{'पगार','वेतन','मजदूरी','मजुरी','पैसे','salary','wages','paid'},
 'assault':{'मारहाण','मारपीट','मारा','पीटा','hit','assaulted','beaten'},
 'permission':{'परवानगी','अनुमति','permission','allowed'},
 'work':{'काम','जॉब','work','job'},
 'phone':{'फोन','मोबाइल','मोबाईल','phone'},
 'travel':{'प्रवास','यात्रा','travelled','traveled'}}
LOCATIONS=set(PLACES)|set('pune mumbai nagpur nashik satara sangli thane latur dhule jalgaon raigad nanded solapur kolhapur'.split())
NUMBERS=set('एक दो दोन तीन चार पांच पाच छह सहा सात आठ नौ नऊ दस दहा हजार लाख one two three four five six seven eight nine ten thousand lakh'.split())
def facts(text):
    t=tokens(text)
    concepts=[(i,k) for i,w in enumerate(t) for k,terms in CONCEPTS.items() if w in terms]
    scope=[]
    for i,w in enumerate(t):
        if cues(w):
            scope.append(min(concepts,key=lambda p:abs(p[0]-i))[1] if concepts else '?')
    numbers=[''.join(str(unicodedata.decimal(c)) for c in w) if w.isdecimal() else w for w in t if w.isdecimal() or w in NUMBERS]
    return {'negation':cues(text),'number':numbers,'location':[w for w in t if w in LOCATIONS],
            'subject matter':[k for _,k in concepts],'possible scope':scope}
def compare(a,b):
    x,y=facts(a),facts(b)
    issues=[k for k in x if x[k]!=y[k] and (k!='possible scope' or len(x['negation'])==len(y['negation']))]
    if not a.strip() or not b.strip():issues.append('missing transcript')
    if any(re.search(r'(?:^|\s)न[।.!?\s]*$',s) for s in (a,b)):issues.append('incomplete denial')
    if any(re.search(r'(.{1,40}?)\1{4,}',s) for s in (a,b)):issues.append('repeated wording')
    return dict(issues=issues,first=x,second=y)
def run(audio,lang,enhanced=False,robust_mode=False):
    if lang not in ('mr','hi'):raise ValueError('Choose Marathi or Hindi for hybrid review.')
    from indic import load,transcribe,chunks
    from faster_whisper import WhisperModel
    folder=Path(__file__).resolve().parent/'models'/'medium'
    if not (folder/'model.bin').is_file():raise ValueError('Run download_medium.py before hybrid review.')
    indic=load(lang)
    # Finish all Indic passes before loading Whisper to limit peak memory.
    readings=[]
    for a,b in chunks(audio):
        clip=audio[a:b]
        first=' '.join(s['text'] for s in transcribe(indic,clip,pad=True))
        extra={}
        if enhanced:
            extra['unpadded']=' '.join(s['text'] for s in transcribe(indic,clip,pad=False))
        if robust_mode:
            from robust import clean
            extra['filtered']=' '.join(s['text'] for s in transcribe(indic,clean(clip),pad=True))
        readings.append((a,b,first,extra))
    del indic
    whisper=WhisperModel(str(folder),device='cpu',compute_type='int8',cpu_threads=4,local_files_only=True)
    result=[]
    for a,b,first,extra in readings:
        clip=audio[a:b]
        segs,_=whisper.transcribe(clip,language=lang,task='transcribe',vad_filter=True,word_timestamps=True,
             condition_on_previous_text=False,**params(lang if lang=='mr' else None))
        second=' '.join(s.text.strip() for s in segs).strip()
        if not robust_mode and not first and not second and len(audio)==len(clip):raise ValueError('Neither model returned speech. Try a clearer clip.')
        if robust_mode:
            from robust import analyse
            if not any((first,second,*extra.values())) and len(audio)==len(clip):raise ValueError('No speech detected.')
            diff=analyse(first,second,extra['unpadded'],extra['filtered'])
        elif enhanced:
            from natural_rules import evaluate
            diff=evaluate(first,second,extra['unpadded'])
        else:diff=compare(first,second)
        result.append(annotate(dict(start=a/16000,end=b/16000,text=first,alternative=second,words=[],
                                     check=True,comparison=diff,**extra)))
    return result
