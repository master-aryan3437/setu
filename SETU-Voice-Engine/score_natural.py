"""Paired ablation on frozen local FLEURS outputs. No references go into either decoder."""
from pathlib import Path
import hashlib,json,html
from hybrid_voice import compare
from natural_rules import evaluate,expanded
from review import tokens,cues
from score import distance
root=Path('natural/local')
esc=html.escape
terms=set('नाही नाहीत नव्हते नव्हती नसते नहीं नव्हता नका नव्हत्या नसतात नसतो नको नये'.split())
out=['# V0.5 natural read speech audit','','Google FLEURS dev • CC BY 4.0 • 10 distinct sentences per language. Six with a target cue and four controls.','',
'|Language|Version|Draft WER|Reference cue in draft|Draft cue recognized|Tracked cue in either / any|Pair cue differences flagged|Negation alerts on controls|Any alert|','|---|---|---|---|---|---|---|---|---|']
cards=[];manifest=[]
for lang in ('mr','hi'):
 ids=(root/(lang+'.ids')).read_text().split()
 assert len(set(ids))==10
 rows=[]
 for k in ids:
    p=root/(lang+k+'.json')
    r=json.loads(p.read_text('utf8'));extra=json.loads(p.with_suffix('.third').read_text('utf8'))
    assert extra['sha']==r['sha']==hashlib.sha256((root/r['file']).read_bytes()).hexdigest()
    a,b,c=r['a'],r['b'],extra['c']
    target=set(tokens(r['ref']))&terms
    assert bool(target)==bool(r['target'])
    old,new=compare(a,b)['issues'],evaluate(a,b,c)['issues']
    conflict=([w for w in tokens(a) if w in terms]!=[w for w in tokens(b) if w in terms])
    manifest.append(dict(lang=lang,id=k,file=r['file'],sha=r['sha'],negative=bool(target),v4=old,v5=new))
    rows.append((r,target,c,conflict,old,new))
    cards.append(f'<article data-lang="{lang}"><b>{lang} · {k}</b><br><audio controls preload="none" src="{r["file"]}"></audio>'+
      ''.join('<p><b>'+name+'</b><br>'+esc(text or '[empty]')+'</p>' for name,text in [('FLEURS reference',r['ref']),('IndicConformer draft',a),('Whisper Medium',b),('IndicConformer without padding',c),('V0.4 alerts',', '.join(old) or 'None'),('V0.5 alerts',', '.join(new) or 'None')])+'</article>')
 for version in [4,5]:
    we=wc=exact=recognized=available=detected=controls=alerts=diffs=negative=0
    for r,target,c,conflict,old,new in rows:
        a,b=r['a'],r['b']
        ref=tokens(r['ref'])
        we+=distance(ref,tokens(a));wc+=len(ref)
        negative+=bool(target)
        exact+=bool(target.intersection(tokens(a)))
        fn=cues if version==4 else expanded
        recognized+=bool(target.intersection(fn(a)))
        available+=any(target.intersection(fn(x)) for x in ([a,b] if version==4 else [a,b,c]))
        issues=old if version==4 else new
        alerts+=bool(issues)
        diffs+=conflict;detected+=conflict and 'negation' in issues
        controls+=not target and 'negation' in issues
    assert negative==6
    out.append(f'|{lang}|V0.{version}|{100*we/wc:.1f}%|{exact}/6|{recognized}/6|{available}/6|{detected}/{diffs} if present|{controls}/4|{alerts}/10|'.replace('0/0 if present','none present').replace(' if present',''))
out+=['','Pair differences compare the ordered target word sequences from the two shared decoders. This is lexical rule coverage, not independent semantic adjudication. Controls lack the selected words and need not be semantically affirmative. Extra alerts may be errors. Neither the original transcript nor a final user correction is inferred from the alerts. WER uses the same padded draft. The third pass is correlated with the first. No training or police records were used.','',
'Source: [Google FLEURS](https://huggingface.co/datasets/google/fleurs/tree/70bb2e84b976b7e960aa89f1c648e09c59f894dd) by Conneau et al., [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Selected dev WAVs are unchanged. Text is normalized for scoring.']
out.extend(['','The Marathi draft already contained नसते and नका. V0.5 identified those forms and flagged the different Whisper reading. In Hindi, clip 1546 included a न versus ना difference that both versions flagged. It is outside the narrower target vocabulary used for the pair metric. No automatic reconstruction or consequential decision was made.','', 'Target vocabulary: '+', '.join(sorted(terms))+'. One matching target per clip counts as a hit. This does not establish the scope or meaning of a denial.'])
Path('natural/results.md').write_text('\n'.join(out),'utf8')
Path('natural/manifest.json').write_text(json.dumps(manifest,indent=2),'utf8')
(root/'review.html').write_text("""<!doctype html><meta charset=utf-8><title>SETU · Human speech audit</title>
<style>body{max-width:920px;margin:auto;padding:24px;font:17px/1.6 system-ui;background:#edf2f6;color:#163553}article{background:white;padding:24px;margin:24px 0;border-radius:16px}audio{margin-top:12px;max-width:100%}p{overflow-wrap:anywhere}b{color:#155d62}</style>
<h1>SETU · Human read speech</h1>20 selected recordings · <a href="https://huggingface.co/datasets/google/fleurs">Google FLEURS, Conneau et al.</a> · <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>. Original recordings with reference text, model transcripts and rule annotations. Evaluation only.
""" + ''.join(cards),'utf8')
print('\n'.join(out[6:10]))
