from hybrid import *
import zipfile
def load(k):return json.loads((H/(k+'.json')).read_text())
res=load('results');live=load('live_results');cfg=load('selection');diag=load('assertion_metrics')
lines=['''# SETU | Hybrid classifier on V2.1

For this prototype, start with the high-recall setting when missing evidence is costly. The stricter hybrid reduces extra flags further. Review the individual predictions before choosing a workflow. A flag describes language, never proof of trafficking. A missing flag cannot rule out harm.

## What was compared

The original E5 logistic heads and the fine-tuned XLM-R checkpoint are unchanged. The new assertion model uses word and character TF-IDF plus centered E5 embeddings. It learns six passage categories from training annotations. They are affirmed, mixed, background, negated, question and uncertain. Twelve binary heads separately estimate whether a particular label occurs in a denial, a question or an unverified claim. Mixed passages can keep individual positive labels. At prediction time only the passage text is supplied.

Training used 6,821 rows. On 1,050 validation passages the standard setting matched XLM-R's 614 detected labels out of 826. The high-recall setting targeted at least 80% validation recall (661 labels). The search minimized extra labels plus flags on masked cells at each target. The latter represent unresolved claims and are reported separately from false positives. All test thresholds were frozen before testing. Scores are uncalibrated.

For label j the hybrid score is XLM-R^0.4 × E5^0.6 × support^gamma × (1 − rejection_j)^0.5. Support sums the affirmed and mixed class estimates. Both assertion factors are floored at 0.02. Base model scores are floored at 1e-8. Standard gamma is 0.5 and high-recall gamma is 1. See selection.json for exact thresholds. The Blend omits both assertion factors. E5 review is the earlier V2.1 TF-IDF filter.

## Original benchmark batches

The tables reuse the exact original embeddings and XLM-R scores. The individual model metrics were checked against the previous report. Negative alerts count fully scored passages without positive labels that received any automatic label. One passage can have several false-positive labels.
''']
def table(rows):
    lines.extend(['| Model | Precision | Recall | Micro F1 | TP | FP | FN | Negative alerts | Denials | Questions | Uncertain |','|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|'])
    for tag,r in rows.items():
        v=r['micro']
        def ratio(k):
            a,b=r[k];return f'{a}/{b}' if b else '—'
        lines.append(f"| {tag} | {v['precision']:.2%} | {v['recall']:.2%} | {v['f1']:.2%} | {v['tp']} | {v['fp']} | {v['fn']} | "+' | '.join(ratio(k) for k in ['negative','NEGATED','QUESTION','UNCERTAIN'])+' |')
    lines.append('')
for k in ['test','challenge','focus','validation']:
    lines.extend(['### '+k.title(),''])
    table(res[k])
    lines.append(f"Passage assertion accuracy was {diag[k]['accuracy']:.2%}. This is separate from the twelve evidence predictions.\n")
lines+=['''## Same-recall diagnostic

Ranking each model on the original test to find exactly 682 true labels gives the following false-positive counts. This uses test labels for a retrospective curve comparison only. These thresholds are never used in the scorer. E5 review has a hard filter and is omitted.
''']
for tag,r in res['test'].items():
    if 'at_xlm_recall' in r:lines.append(f"- {tag} produced {r['at_xlm_recall']['fp']} false positives.")
lines+=['','''The 95% paired bootstrap interval for the standard hybrid's change in micro F1 versus XLM-R was +1.19 to +4.58 percentage points. Against the blend without the assertion check it was −0.55 to +1.53 points. The second interval includes zero. These intervals resample the 300 synthetic test families 3,000 times and cannot measure field performance.

## Reproducibility with individual inputs

The original quantized E5 encoder can change its output when neighboring texts change. The local scorer now processes each E5 input independently. The following checks repeat the evaluation from raw text using that approach and the same thresholds, with no refit. XLM-R still uses masked batches. Predictions.csv describes the original batches. Live_predictions.csv describes the independent E5 calls.
''']
with (H/'live_predictions.csv').open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.writer(f);w.writerow(['split','id','text','affirmed','masked','E5','XLM-R','Hybrid','Hybrid high recall'])
    model=joblib.load(H/'assertion.joblib')
    for k in ['test','challenge','focus']:
        lines+=['### '+k.title(),'']
        table(live[k])
        d=read(V,k)
        c=components(model,[v['text'] for v in d],np.load(H/(k+'_single.npy')).astype(float),np.load(H/(k+'_live_xlm.npy')))
        predictions=[c['e5']>=.47,c['xlm']>=.12]+[fuse(c,**cfg[t])>=cfg[t]['threshold'] for t in ['Hybrid','Hybrid high recall']]
        for i,row in enumerate(d):
            w.writerow([k,row['id'],row['text']]+[' | '.join(np.array(names)[p]) for p in [np.array(row['labels'],bool),~np.array(row['loss_mask'],bool),*[a[i] for a in predictions]]])
for g in ['labels','languages']:
    lines+=['## Original test by '+g,'','| Group | XLM-R TP / FP | Hybrid TP / FP | High recall TP / FP |','|---|---:|---:|---:|']
    for key in res['test']['Hybrid'][g]:
        lines.append('| '+key+' | '+' | '.join(f"{a['tp']} / {a['fp']}" for a in [res['test'][t][g][key] for t in ['XLM-R','Hybrid','Hybrid high recall']])+' |')
    lines+=['']
lines+=['''## Limitations and reproduction

On the original test the high-recall hybrid gained 36 detections and lost 27 compared with XLM-R. Assistance requests fell from 81 to 74 detected. Forced work and debt coercion produced more false positives. Do not use the model to suppress help requests. The two smaller sets represent 12 and 6 scenario families. Unfamiliar uncertainty wording remains difficult. Synthetic labels, repeated templates and prior use of these benchmarks in development limit generalization. Independent bilingual review is still needed.

Run from SETU-Hybrid in the current workspace with sibling V2.1, V2, 7K, XLM-R, E5 and baseline resources intact. The archive excludes the base models, packages, embedding caches and data projects. The local joblib file should only be loaded from a trusted source.

- Use `python score.py "short passage"` for both settings. The XLM-R limit is 512 tokens including special tokens.
- Use `python hybrid.py` to fit and select, then `python evaluate.py` for the original benchmark.
- Use `python live.py` for independent E5 inputs and `python score.py --check` to verify seven language forms.
- Use `python report.py` to rebuild this report and archive.
''']
(H/'README.md').write_text('\n'.join(lines),encoding='utf8')
files=sorted(f for f in H.iterdir() if f.suffix in ['.py','.md','.joblib','.json','.csv','.npz'])
(H/'sha256.txt').write_text(''.join(hashlib.sha256(f.read_bytes()).hexdigest()+'  '+f.name+'\n' for f in files))
dest=H.parent/'SETU-Hybrid.zip'
with zipfile.ZipFile(dest,'w',zipfile.ZIP_DEFLATED) as z:
    for f in files+[H/'sha256.txt']:z.write(f,f.relative_to(H.parent))
with zipfile.ZipFile(dest) as z:assert z.testzip() is None
print(dest.stat().st_size)
