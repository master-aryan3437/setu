from pathlib import Path
import json,hashlib,html
from hybrid_voice import compare
from review import cues
root=Path('benchmark')
def read(folder,key):
    return {r['id']:r for r in map(json.loads,(folder/(key+'.jsonl')).read_text('utf8').splitlines())}
def exact(ref,text):
    return bool(set(cues(ref)) & set(cues(text)))
result=[]
report=['# V0.4 paired decoder audit','','Reference cue counts are lexical checks. Either counts a cue in one or both drafts, before human review. A warning does not restore the cue.','','|Group|Negative clips|V0.3 exact|Either exact|New cues flagged|Both miss|Cue conflicts on affirmatives|Any review alert|','|---|---:|---:|---:|---:|---:|---:|---:|']
for folder in (root,root/'mixed'):
    for lang,variant in [('mr','v2'),('hi','plain')]:
        first=read(folder,'indic_pad');second=read(folder,variant)
        group=('mixed ' if folder!=root else '')+lang
        rows=[]
        for ref in json.loads((folder/'cases.json').read_text('utf8')):
            if ref['language']!=lang:continue
            k=ref['id'];x=first[k];y=second[k]
            assert x['sha256']==y['sha256']==ref['sha256']==hashlib.sha256((folder/(k+'.wav')).read_bytes()).hexdigest()
            a,b=x['hypothesis'],y['hypothesis']
            diff=compare(a,b)
            rows.append(dict(group=group,id=k,reference=ref['reference'],negative=ref['negative'],indic=a,whisper=b,**diff,
                i=exact(ref['reference'],a),w=exact(ref['reference'],b)))
        result.extend(rows)
        n=[r for r in rows if r['negative']]
        hits=sum(r['i'] for r in n);either=sum(r['i'] or r['w'] for r in n)
        new=sum(not r['i'] and r['w'] and 'negation' in r['issues'] for r in n)
        extra=sum(not r['negative'] and 'negation' in r['issues'] for r in rows)
        report.append(f'|{group}|{len(n)}|{hits}|{either}|{new}|{len(n)-either}|{extra}/{len(rows)-len(n)}|{sum(bool(r["issues"]) for r in rows)}/{len(rows)}|')
(root/'hybrid.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),'utf8')
report+=['','Replays saved V0.3 padded outputs and Whisper Medium (Marathi with language hint, Hindi plain) on the same file hashes. All recordings are synthetic, with artificial English splices for mixed clips. The comparison does not use reference text. References are only used by the scorer. The editable draft remains V0.3, so automatic WER and exact cue retention are unchanged. No human correction rate is estimated.']
(root/'hybrid.md').write_text('\n'.join(report),'utf8')
print('\n'.join(report[4:10]))
esc=html.escape
cards=[]
for r in result:
    wav=('mixed/' if 'mixed' in r['group'] else '')+r['id']+'.wav'
    cards.append('<article><strong>'+esc(r['group']+' · '+r['id'])+'</strong><h3>'+esc(r['reference'])+'</h3><audio controls preload="none" src="'+wav+'"></audio><div><p><b>IndicConformer</b>'+esc(r['indic'])+'</p><p><b>Whisper Medium</b>'+esc(r['whisper'])+'</p></div><footer>'+esc(', '.join(r['issues']) or 'No rule fired. Verify against audio.')+'</footer></article>')
(root/'hybrid.html').write_text("""<!doctype html><meta charset=utf-8><title>SETU | Hybrid audit</title><style>body{max-width:1040px;margin:auto;padding:24px;background:#eff3f7;color:#18334b;font:16px/1.6 system-ui}article{background:white;border-radius:14px;margin:20px 0;padding:24px}div{display:grid;grid-template-columns:repeat(auto-fit,minmax(270px,1fr));gap:12px}p{background:#eef4f8;padding:14px;overflow-wrap:anywhere}b{display:block}footer{color:#913d12}</style><h1>SETU · V0.4 disagreement audit</h1>Each heading shows the fictional reference. Compare the two drafts against the recording. Agreement can still hide an omission."""+''.join(cards),'utf8')
