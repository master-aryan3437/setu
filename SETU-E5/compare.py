from pathlib import Path
import json,csv,html
root=Path(__file__).resolve().parent
base=root.parent/'SETU-baseline'
tf,e5=[json.loads((p/'test_metrics.json').read_text()) for p in [base,root]]
sel=json.loads((root/'selection.json').read_text())
rows=list(csv.DictReader((root/'predictions.csv').open(encoding='utf-8-sig')))
assert len(rows)==1050
def tags(t):return set(t.split(' | ')) if t else set()
def pack(r):
    a=tags(r['actual']);b=tags(r['TF-IDF']);e=tags(r['E5'])
    r['result']='Both correct' if a==b==e else 'E5 fixed' if a==e else 'E5 regressed' if a==b else 'Both wrong'
    return {k:r[k] for k in list(r)[:10]+['result']}
rows=list(map(pack,rows))
for name,m in [('E5',e5),('TF-IDF',tf)]:
    for label,v in m['labels'].items():
        hits=extra=miss=0
        for row in rows:
            if label in tags(row['masked']):continue
            a=label in tags(row['actual']);b=label in tags(row[name])
            hits+=a and b;extra+=b and not a;miss+=a and not b
        assert (hits,extra,miss)==(v['tp'],v['fp'],v['fn'])
def pct(x):return f'{x:.1%}'
def delta(a,b):return f'<span class="{"pos" if b>a else "neg" if a>b else ""}">{100*(b-a):+.1f} pp</span>'
def table(cols,vals):
    return '<div class="scroll"><table><thead><tr>'+''.join('<th>'+c+'</th>' for c in cols)+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+str(cell)+'</td>' for cell in row)+'</tr>' for row in vals)+'</tbody></table></div>'
lang={'mr':'Marathi','hi':'Hindi','en':'English','mr-Latn':'Romanised Marathi','hi-Latn':'Romanised Hindi','mr-en':'Marathi + English','hi-en':'Hindi + English'}
def tidy(k):return lang.get(k,k.replace('_',' ').capitalize())
def detail(g):
    values=[]
    for k,b in e5[g].items():
        a=tf[g][k]
        values.append([tidy(k),b.get('rows',b['support']),pct(a['f1']),pct(b['f1']),delta(a['f1'],b['f1']),pct(b['precision']),pct(b['recall'])])
    return table(['Group','Passages' if g=='lang' else 'Positives','TF-IDF F1','E5 F1','Change','E5 precision','E5 recall'],values)
page="""<!doctype html><html lang="en"><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
<title>SETU • E5 and TF-IDF</title><style>
body{background:#eef2f1;font:16px/1.55 system-ui;color:#142f40;margin:0}main{max-width:1030px;margin:auto;padding:24px 3%}
section,header{background:white;margin:16px 0;border-radius:14px;padding:24px}header{background:#123748;color:#fff}h1,h2{line-height:1.2;margin:10px 0}h1{font-size:clamp(29px,4vw,46px)}
small{font-size:13px;letter-spacing:1px}table{width:100%;border-collapse:collapse;font:15px/1.4 system-ui;font-variant-numeric:tabular-nums}
th,td{padding:10px 7px;text-align:right;white-space:nowrap;border-bottom:1px solid #dde4e5}
th:first-child,td:first-child{text-align:left}th{background:#edf4f5;font-size:14px}
.scroll{overflow:auto}.pos{color:#00664d;font-weight:bold}.neg{color:#ad340d;font-weight:bold}
button,select{margin:5px 0;padding:9px;font:inherit;max-width:100%;border:1px solid #abc;border-radius:6px;background:#fff;color:inherit}
article{border-top:1px solid #bacdcd;padding:15px 0}article p{font-size:18px;margin:8px 0}
@media print{section{padding:6px}td,th{font-size:10px;padding:4px}article{break-inside:avoid}}
</style><main><header><small>SETU / MULTILINGUAL EVIDENCE • SYNTHETIC BENCHMARK</small><h1>Can E5 recognise unfamiliar wording?</h1>"""
a,b=tf['micro'],e5['micro']
page+=f"""<p>Micro-F1 moved from <strong>{pct(a['f1'])}</strong> with TF-IDF to <strong>{pct(b['f1'])}</strong> with E5. Both used the same 1,050 test passages from 300 scenario families.</p></header><section><h2>Test results</h2>"""
page+=table(['Metric','TF-IDF','E5','Change'],[[k,pct(v),pct(w),delta(v,w)] for k,v,w in [('Micro-F1',a['f1'],b['f1']),('Macro-F1',tf['macro_f1'],e5['macro_f1']),('Precision',a['precision'],b['precision']),('Recall',a['recall'],b['recall']),('Exact label set',tf['exact'],e5['exact'])]])
page+=f"""<p>Of 803 positive labels, E5 detected {b['tp']} and missed {b['fn']}. It added {b['fp']} incorrect labels. Changes use percentage points (pp) before rounding. The 128 uncertain or question targets were excluded for both models.</p></section>
<section><h2>Language groups</h2>{detail('lang')}<p>Small samples and related translations limit the precision of these estimates.</p></section>
<section><h2>Evidence categories</h2>{detail('labels')}</section>
<section><h2>False alarms</h2><p>Passages with any incorrect flag on a scored label. Lower is better.</p>"""
page+=table(['Subset','Passages','TF-IDF','E5'],[[k,e5['mode'][c]['rows'],tf['mode'][c]['flagged_rows'],e5['mode'][c]['flagged_rows']] for c,k in [('background','Ordinary background'),('counter','Denials and counterstatements')]])
page+=f"""</section><section><h2>Method</h2><p>Frozen intfloat/multilingual-e5-base, official 8-bit ONNX export. We prefixed each text with query:, averaged the token vectors ignoring padding and normalised each 768-dimensional result. Both approaches used balanced logistic regression per category on 4,900 training passages. Validation micro-F1 on 1,050 passages selected C and thresholds.</p>
<p>E5 validation micro-F1 {pct(sel['selection']['f1'])} · C = {sel['selection']['C']} · {sel['selection']['mode']} threshold selection. Scores are uncalibrated. No transformer weights were updated.</p>
<p>The data was generated from templates with unreviewed labels. The test set was previously used for the baseline. This comparison does not validate real FIR performance. A predicted label describes text and cannot establish exploitation or a person's safety.</p></section>
<section><h2>Inspect the same passage in both models</h2><p>“E5 fixed” means all scored E5 labels match and TF-IDF missed or added at least one. “E5 regressed” means the reverse.</p>"""
for k,choices in [('result',['E5 fixed','E5 regressed','Both wrong','Both correct']),('lang',lang),('mode',e5['mode']),('label',e5['labels'])]:
    page+=f'<select aria-label="{k}" id="{k}"><option value="">Any {k}</option>'+''.join(f'<option value="{v}">{tidy(v)}</option>' for v in choices)+'</select> '
page+='<p id="num"></p><div id="rows"></div><button id="more">Show more</button></section></main><script>const data='+json.dumps(rows,ensure_ascii=False).replace('<','\\u003c')+""";
let limit=12;const el=k=>document.getElementById(k);
function show(){
const filtered=data.filter(r=>['lang','mode','result'].every(k=>!el(k).value||el(k).value===r[k])&&(!el('label').value||['actual','TF-IDF','E5'].some(k=>r[k].split(' | ').includes(el('label').value))));
el('num').textContent=filtered.length+' passages';el('rows').replaceChildren();
for(let r of filtered.slice(0,limit)){let a=document.createElement('article');
for(let [t,v] of [['small',r.id+' / '+r.result],['p',r.text],['div','Expected: '+(r.actual||'none')],['div','TF-IDF: '+(r['TF-IDF']||'none')],['div','E5: '+(r.E5||'none')],['div',r.masked?'Excluded: '+r.masked:'']]){let x=document.createElement(t);x.textContent=v;a.appendChild(x)}
el('rows').appendChild(a)}
el('more').hidden=limit>=filtered.length}
document.querySelectorAll('select').forEach(x=>x.onchange=()=>{limit=12;show()});el('more').onclick=()=>{limit+=12;show()};show()</script></html>"""
(root/'comparison.html').write_text(page,encoding='utf8')
from collections import Counter
print(Counter(r['result'] for r in rows))
for k,v in e5['labels'].items():print(k,round(tf['labels'][k]['f1'],3),round(v['f1'],3),v['tp'],v['fp'],v['fn'])
print(e5['lang'],e5['mode']['counter'],e5['mode']['background'],e5['exact'],e5['encoding_seconds'])

