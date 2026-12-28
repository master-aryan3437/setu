from pathlib import Path
import hashlib,json,zipfile
P=Path(__file__).resolve().parent
def read(k):return json.loads((P/(k+'.json')).read_text())
s=read('selection')
r=read('results')
win=s['winner']
threshold=win['validation']['t']
tags={'V21':'E5 + LR (0.47)','fixed':'E5 + LR (0.49)','review':'E5 + LR with review check','XLM-R':f'XLM-R ({threshold})'}
lines=['# SETU | Partial fine-tuning on V2.1','',
f"XLM-R base uses the best validation checkpoint from epoch {win['epoch']} of {len(s['epochs'])}. Its global threshold is {threshold}. Scores describe evidence language. They do not establish trafficking, guilt, or the truth of a statement.",'']
for k,title in [('test','Original test · 1,050 passages'),('challenge','V2 challenge · 168 passages'),('focus','V2.1 focus · 120 passages')]:
    lines+=['## '+title,'','| Model | Precision | Recall | Micro F1 | Macro F1 | TP | FP | FN | Negative passages flagged |','|---|---:|---:|---:|---:|---:|---:|---:|---:|']
    for tag,v in r[k].items():
        c=v['micro']
        lines.append(f"| {tags[tag]} | {c['precision']:.2%} | {c['recall']:.2%} | {c['f1']:.2%} | {v['macro_f1']:.2%} | {c['tp']} | {c['fp']} | {c['fn']} | {v['negative'][0]}/{v['negative'][1]} |")
    lines+=['','| Model | Denied label triggered | Question label triggered | Uncertain label triggered |','|---|---:|---:|---:|']
    for tag,v in r[k].items():
        fields=[v[n] for n in ['NEGATED','QUESTION','UNCERTAIN']]
        lines.append('| '+tags[tag]+' | '+' | '.join(f'{a}/{b}' if b else '—' for a,b in fields)+' |')
    lines+=['']
    for tag in ['V21','review']:
        d=r[k][tag]['xlmr_minus_e5']
        delta=r[k]['XLM-R']['micro']['f1']-r[k][tag]['micro']['f1']
        lo,hi=d['interval']
        lines+=[f"XLM-R minus {tags[tag]} is {100*delta:+.2f} micro F1 points. The paired 95% bootstrap interval across {d['families']} scenario families runs from {lo*100:+.2f} to {hi*100:+.2f} points.",'']
for g in ['labels','languages']:
    lines+=['## Test scores by '+g,'','| Group | Positive labels | E5 F1 (0.47) | E5 review F1 | XLM-R F1 | XLM-R precision | XLM-R recall | XLM-R FP |','|---|---:|---:|---:|---:|---:|---:|---:|']
    for key,x in r['test']['XLM-R'][g].items():
        a,b=[r['test'][tag][g][key] for tag in ['V21','review']]
        lines.append(f"| {key} | {x['support']} | {a['f1']:.2%} | {b['f1']:.2%} | {x['f1']:.2%} | {x['precision']:.2%} | {x['recall']:.2%} | {x['fp']} |")
    lines+=['']
lines+=['## Training history','','| Epoch | Training loss | Validation precision | Validation recall | Validation F1 | Threshold | Elapsed seconds |','|---|---:|---:|---:|---:|---:|---:|']
for epoch in s['epochs']:
    a=epoch['validation']
    lines.append(f"| {epoch['epoch']} | {epoch['train_loss']:.4f} | {a['precision']:.2%} | {a['recall']:.2%} | {a['f1']:.2%} | {a['t']} | {epoch['seconds']:.0f} |")
lines+=['','''## Interpretation and method

Each text may have several labels. Micro F1 pools all scored decisions. Macro F1 averages the 12 category scores. A false-positive label can occur even on a passage that has other correct labels. The negative passage count uses fully scored rows with no positive evidence. Question and uncertainty targets are excluded from the main metrics and displayed separately. The assertion tables count passages where the model emitted the corresponding label. Triggering a masked label is a concern for review, not proof of a false allegation.

Training used 6,821 synthetic passages. Only the 1,050 validation passages were used to choose the XLM-R checkpoint and global threshold. The selection criterion was maximum validation micro F1 with recall of at least 62%, using a 0.01 to 0.99 grid. E5 used a narrower grid (0.30 to 0.80). All three E5 variants were rescored from saved predictions after matching IDs, text, labels and masks. The review variant includes a separate TF-IDF logistic classifier. No review filter was applied to XLM-R.

Frozen XLM-R embeddings and blocks 1–11 ran in evaluation mode and their outputs were cached as float16. Block 12, a normalization layer and a token classifier were optimized in float32 on CPU with AdamW, seed 30, batches of 32, 50 warmup steps and linear decay. Learning rates were 0.00005 for the transformer and 0.001 for the head. Each label uses log-mean-exp pooling and masked binary cross-entropy with square-root inverse class odds. V2 and V2.1 authored rows have double weight, matching the E5 row weighting. The final checkpoint contains 7,098,636 trained parameters plus the training-derived centering vector.

Treat all scores as prototype results. These synthetic labels have not been independently verified. Earlier dataset changes were informed by benchmark errors. Templates, translations and spelling variants can exaggerate generalization. The 3,000-resample intervals group translations by family and describe variability within these synthetic samples only. The two small challenge sets contain just 12 and 6 families. An independent set of naturally phrased, bilingual-reviewed examples is needed before judging field performance.

## Local usage

Run commands from SETU-XLMR in the current project. The saved checkpoint depends on the base weights. The ZIP omits the base weights, caches, Python packages and sibling projects. Keep SETU-Evidence-v2.1 and SETU-baseline beside this folder. The current environment uses Python 3.14, torch 2.12.1 CPU and safetensors 0.8.0 from .xlrlibs, tokenizers 1.0.1 from .e5libs, NumPy and scikit-learn.

- Run `python fetch_xlr.py` to restore the pinned base model and tokenizer if absent.
- Run `python predict.py "A short statement for review"` to score a passage of up to 512 tokens including special tokens. Scores are uncalibrated. A missing flag does not rule out exploitation.
- Run `python metrics.py --evaluate` to rescore from existing caches or `python run.py` to rebuild missing caches, retrain and evaluate. Retraining replaces outputs in this folder.
- Run `python report.py` to regenerate this report and archive. See predictions.csv for individual disagreements and results.json for all metrics.
''']
(P/'README.md').write_text('\n'.join(lines),encoding='utf8')
files=sorted(f for f in P.iterdir() if f.suffix in ['.py','.csv','.json','.md','.npy','.sha','.safetensors'] and f.name not in ['tokenizer.json','model.safetensors'])
(P/'sha256.txt').write_text(''.join(hashlib.sha256(f.read_bytes()).hexdigest()+'  '+f.name+'\n' for f in files))
dest=P.parent/'SETU-XLMR.zip'
with zipfile.ZipFile(dest,'w',zipfile.ZIP_DEFLATED) as z:
    for f in files+[P/'sha256.txt']:z.write(f,f.relative_to(P.parent))
with zipfile.ZipFile(dest) as z:assert z.testzip() is None
print('Verified archive',dest.stat().st_size)
