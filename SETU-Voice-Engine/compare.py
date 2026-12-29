"""Generate a portable local comparison from finished runs. Audio stays beside HTML."""
import json,html
from pathlib import Path
from review import cues
from score import score
root=Path('benchmark')
esc=html.escape
out=['''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>SETU · Voice evaluation</title><style>
body{background:#f4f7f8;color:#183452;font:16px/1.55 system-ui;margin:0 auto;padding:28px;max-width:1160px}
header,article,section{border:1px solid #d5dfe3;background:white;border-radius:15px;padding:22px;margin:16px 0}
header{background:#122e49;color:white}h1,h2,p{margin:6px 0 12px}small{letter-spacing:.09em;font-weight:700}
table{border-collapse:collapse;width:100%;text-align:left;white-space:nowrap}td,th{padding:10px;border-bottom:1px solid #e4e9ec}
section{overflow:auto}select,button{border:1px solid #94acb4;border-radius:8px;font:inherit;padding:7px;background:white;margin:4px}
article div{display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:12px}
article div p{padding:14px;border-radius:10px;background:#edf4f6;overflow-wrap:anywhere}
strong{display:block;font-size:14px}audio{max-width:100%;width:380px}
.warn{color:#932e1a;background:#fff0de}.cue{color:#036450}em{font-size:13px;display:block;margin-top:12px}
</style><header><small>SETU / VOICE INTELLIGENCE</small><h1>What did the models hear?</h1>
Synthetic stress tests · Marathi and Hindi · CPU INT8<br>Listen to each pair before comparing the transcripts. No human speech benchmark.</header>
<p>Lower word and character error rates are better. Any cue counts a recognized negative word, even an isolated न. Reference cue requires a matching word in the reference. V0.3 uses silence padding in the dashboard. Its presence does not guarantee the right meaning. Review warnings are excluded from accuracy scores.</p>''']
cards=[]
for folder,label in [(root,'Single language'),(root/'mixed','English + local language')]:
 cases=json.loads((folder/'cases.json').read_text('utf8'))
 engines={}
 for key,name in [('v1','V0.1 Small'),('small2','V0.2 Small'),('v2','V0.2 Medium + hint'),('plain','V0.2 Medium plain'),('indic','V0.3 IndicConformer'),('indic_pad','V0.3 + silence padding')]:
    path=folder/(key+'.jsonl')
    if not path.exists():continue
    rows=[json.loads(x) for x in path.read_text('utf8').splitlines()]
    if len(rows)!=len(cases):continue
    assert all(all(r[k]==v for k,v in ref.items()) for r,ref in zip(rows,cases))
    engines[name]=rows
 out.append('<section><h2>'+label+'</h2><table><tr><th>Engine<th>Language<th>Clips<th>Word error<th>Character error<th>Any cue<th>Reference cue<th>Inserted cue')
 for lang in ['mr','hi']:
    language={'mr':'Marathi','hi':'Hindi'}[lang]
    for name,rows in engines.items():
        s=score([r for r in rows if r['language']==lang])
        out.append(('<tr><td>'+name+'<td>'+language+'<td>{n}<td>{wer}%<td>{cer}%<td>{cue_hits}/{negative}<td>{exact}/{negative}<td>{inserted}/{positive}').format(**s))
 out.append('</table></section>')
 for i,ref in enumerate(cases):
    path=(folder/(ref['id']+'.wav')).relative_to(root).as_posix()
    neg=ref['negative']
    head=f'<article data-lang="{ref["language"]}" data-neg="{neg}"><small>{label} · {ref["id"]} · '+('Negative' if neg else 'Affirmative')+'</small><h2>'+esc(ref['reference'])+'</h2><audio preload="none" controls src="'+path+'"></audio><div>'
    for name,rows in engines.items():
        text=rows[i]['hypothesis']
        markers=cues(text)
        issue=bool(markers)!=bool(neg)
        head+='<p class="'+('warn' if issue else '')+'"><strong>'+name+'</strong>'+esc(text or '[no text]')+'<em>'+('Check mismatch · ' if issue else '')+esc(', '.join(markers) or 'No cue')+'</em></p>'
    cards.append(head+'</div></article>')
out.append('''<h2>Listen and compare</h2><label>Language <select id="language"><option value="">All</option><option value="mr">Marathi</option><option value="hi">Hindi</option></select></label>
<label>Wording <select id="kind"><option value="">All</option><option value="1">Negative</option><option value="0">Affirmative</option></select></label>
<script>document.onchange=()=>{let l=document.querySelector('#language').value,k=document.querySelector('#kind').value;for(let a of document.querySelectorAll('article')){a.hidden=!!((l&&a.dataset.lang!==l)||(k&&a.dataset.neg!==k));if(a.hidden)a.querySelector('audio').pause()}}</script>''')
(root/'compare.html').write_text(''.join(out+cards)+'</html>','utf8')
