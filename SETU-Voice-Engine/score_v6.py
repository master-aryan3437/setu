"""Score fixed shared drafts, additional filtered candidate, and review flags separately."""
import json,hashlib,html,wave
from pathlib import Path
import numpy as np
from robust import markers,analyse,clean
from natural_rules import expanded,evaluate
from score import distance
from review import tokens
from noise_pairs import ROOT,pairs,mix
from voice import decode
root=ROOT/'local'
conv=root/'conversation'
def read(p):return json.loads(p.read_text('utf8'))
def digest(x):return hashlib.sha256(x.tobytes()).hexdigest()
def cue(fn,t):return [w for w in fn(t) if w not in ('न','ना')]
def wav(p,x):
    with wave.open(str(p),'wb') as w:
        w.setparams((1,2,16000,0,'NONE','NONE'))
        w.writeframes((np.clip(x,-1,1)*32767).astype('<i2').tobytes())
cards=[];data=[]
def record(group,key,ref,x,a,b,c,d,source):
    before=evaluate(a,b,c)['issues']
    after=analyse(a,b,c,d)['issues']
    old=[cue(expanded,t) for t in (a,b,c)]
    new=[cue(markers,t) for t in (a,b,c,d)]
    n=len(cue(markers,ref))
    z=tokens(ref)
    out=dict(group=group,key=key,n=n,words=len(z),raw=distance(z,tokens(a)),filtered=distance(z,tokens(d)),
     old=any(len(v)==n for v in old),new=any(len(v)==n for v in new),
     raw_count=len(old[0]),filtered_count=len(new[3]),before=before,after=after)
    data.append(out)
    name=key+'-filtered.wav'
    wav(root/name,clean(x))
    esc=html.escape
    cards.append(f'<article data-group="{group}"><h2>{group} · {key}</h2><div><label>Input<audio preload="none" controls src="{source}"></audio></label><label>Filtered<audio preload="none" controls src="{name}"></audio></label></div>'+
     ''.join('<p><b>'+label+'</b><br>'+esc(text or '[empty]')+'</p>' for label,text in [('Reference',ref),('Shared editable draft',a),('Whisper',b),('Without padding',c),('V0.6 filtered candidate',d),('V0.5 review',', '.join(before) or 'No alert'),('V0.6 review',', '.join(after) or 'No alert')])+'</article>')
for i,(r,x) in enumerate(pairs()):
    key=r['lang']+r['id']; original=read(root/(key+'.json'))
    noise=read(root/(key+'.noisy'))
    for kind,y in [('original',x),('noisy',mix(x,int(r['id']),5,noise['style']))]:
        base=read(root/(key+'.'+kind+'6'))
        assert base['hash']==digest(y)
        if kind=='noisy':
            assert noise['hash']==digest(y)
            file=key+'-mix.wav';wav(root/file,y)
        else:file=r['file']
        record(kind+' '+r['lang'],key+kind,original['ref'],y,base['a'],noise['text'] if kind=='noisy' else original['b'],base['c'],base['d'],file)
for r in read(conv/'rows.json'):
    key=r['id'];f=conv/(key+'.wav')
    assert hashlib.sha256(f.read_bytes()).hexdigest()==r['sha']
    y=decode(f.read_bytes());base=read(conv/(key+'.pass6'))
    assert base['hash']==digest(y)
    record('conversation '+r['group'],key,r['ref'],y,base['a'],read(conv/(key+'.json'))['b'],base['c'],base['d'],'conversation/'+key+'.wav')
report=['# V0.6 paired audio audit','','|Group|N|Shared draft WER|Filtered WER|V0.5 / V0.6 count coverage|Any alerts V0.5 / V0.6|','|---|---:|---:|---:|---:|---:|']
for key in dict.fromkeys(r['group'] for r in data):
    g=[r for r in data if r['group']==key]
    n=sum(bool(r['n']) for r in g)
    def wer(k):return round(100*sum(r[k] for r in g)/sum(r['words'] for r in g),1)
    def hits(k):return sum(r[k] for r in g if r['n'])
    def alerts(k):return sum(bool(r[k]) for r in g)
    report.append(f"|{key}|{len(g)}|{wer('raw')}%|{wer('filtered')}%|"+(f"{hits('old')}/{n} → {hits('new')}/{n}" if n else 'no target')+f"|{alerts('before')} → {alerts('after')}|")
report+=['','Each version starts with the same unfiltered draft. Filtered WER measures the extra reading alone. Count coverage means at least one reading has the same number of recognized candidate negatives as the reference. Excludes standalone न and ना. Counts cannot prove meaning or scope. Alerts measure workload, not accuracy.','',
'Google FLEURS dev (20 human readings, also mixed with deterministic 5 dB fan-like or varying hiss noise); WhissleAI Marathi IndicVoices tagged transcripts (13 selected conversation-tagged clips, not district-labelled, possible role play). CC BY 4.0. IDs, derivation and limitations in README.']
variants=[r for r in read(conv/'rows.json') if r['group']=='variant']
report.extend(['','Reference-text rule check only: on five selected variant transcripts, the candidate negative count matched the reference lexicon in '+str(sum(len(cue(expanded,r['ref']))==len(cue(markers,r['ref'])) for r in variants))+'/5 under V0.5 and 5/5 under V0.6. The new lexicon was designed using these forms. This is a regression check rather than a held-out recognition test.'])
for prefix in ('conversation','noisy','original'):
    rows=[r for r in data if r['group'].startswith(prefix)]
    total=sum(r['words'] for r in rows)
    report.append(f"- {prefix}: {total} reference words, {sum(r['raw'] for r in rows)} shared errors, {sum(r['filtered'] for r in rows)} filtered errors.")
(ROOT/'v6-results.md').write_text('\n'.join(report),'utf8')
(ROOT/'v6-scores.json').write_text(json.dumps(data,indent=2),'utf8')
(root/'v6.html').write_text("""<!doctype html><meta charset=utf-8><title>SETU V0.6 · Listening tests</title><style>body{background:#eef4f7;color:#18364a;max-width:940px;margin:auto;padding:24px;font:17px/1.55 system-ui}article{padding:24px;background:white;border-radius:16px;margin:20px 0}p{overflow-wrap:anywhere}div{display:flex;flex-wrap:wrap;gap:24px}audio{display:block;max-width:100%}select{padding:8px}</style><h1>SETU · Speech variation and noise</h1>
<a href="https://huggingface.co/datasets/google/fleurs">Google FLEURS</a> and <a href="https://huggingface.co/datasets/WhissleAI/indicvoices_mr_tagged_transcripts">WhissleAI Marathi IndicVoices</a> · <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>. Original, noise-added and filtered audio with machine transcripts for evaluation. Conversation tags do not establish a specific dialect.<p><select id="pick"><option value="">All samples</option></select></p>"""+''.join(cards)+"""<script>const pick=document.querySelector('#pick'),cards=[...document.querySelectorAll('article')];for(const k of new Set(cards.map(x=>x.dataset.group)))pick.add(new Option(k,k));pick.onchange=()=>{for(const x of cards){x.hidden=!!pick.value&&x.dataset.group!==pick.value;if(x.hidden)x.querySelectorAll('audio').forEach(a=>a.pause())}}</script>""",'utf8')
print('\n'.join(report[4:11]))

