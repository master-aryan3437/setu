from pathlib import Path
import json,zipfile,hashlib
p=Path(__file__).resolve().parent
out=json.loads((p/'results.json').read_text())
lines=['''# SETU V2.1 | Evidence in text

The classifier flags wording for human review. It cannot establish an incident, assign responsibility or determine whether trafficking occurred. No XLM-R training was run.

## Dataset

6,821 training passages including all 5,880 from V2. The 941 additions comprise 551 spelling rewrites of Romanised training passages, 240 direct examples and 150 mixed passages. There are 12 new training scenarios across debt coercion, wage withholding and physical abuse. Each has five language forms, a positive, a denial or ordinary alternative, a question and an unverified report. Mixed examples join a positive to a different topic. Romanised Marathi gained 364 passages and Romanised Hindi 343. Variants and translations are correlated.

Validation (1,050), test (1,050) and challenge (168) were copied unchanged. Focus (120) uses six additional scenarios with new question and uncertainty frames. There are 9,209 passages overall. Build checks normalized text uniqueness, disjoint families and annotated strings between splits, IDs, offsets, labels and masks. Similar meanings can recur. The synthetic labels and spellings have not undergone bilingual human review. Use data/review.csv to inspect additions. Copy reviews before rebuilding.

## How to read the results

V2 uses the saved classifier at 0.49. Fixed uses the same threshold on new training data and is the primary dataset comparison. V21 uses the validation-selected 0.47. Review adds an experimental passage-level TF-IDF logistic classifier to Fixed. It predicts whether any claim is affirmed, suppressing automatic labels below 0.24. A suppressed passage may still need review. This check cannot resolve individual clauses. The idea was tested after inspecting the first comparison, so treat results as exploratory.

All versions use frozen multilingual E5 features with balanced logistic regression heads, C = 8. V2 and new authored examples have weight two, other rows including rewrites have weight one. Global threshold selection maximizes validation micro F1 with recall at least 62%. The review threshold uses the same constraint and subtracts the fraction of validation passages with a masked label triggered from micro F1. No test rows were used for fitting. The benchmark has repeatedly informed development.

Questions and uncertain claims are masked for their respective evidence labels. The last three columns count passages where the model emitted at least one label with the stated assertion status, divided by passages containing that status. These diagnostics are separate from micro scores. An uncertain allegation has unresolved truth.
''']
for k,variants in out.items():
    lines+=['## '+k.title(),'','| Variant | Precision | Recall | Micro F1 | Macro F1 | FP | FN | Fully negative flagged | Denial | Question | Uncertain |','|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for tag,r in variants.items():
        a=r['micro']
        def ratio(key):
            n,d=r[key]
            return f'{n}/{d}' if d else '—'
        lines.append(f"| {tag} | {a['precision']:.2%} | {a['recall']:.2%} | {a['f1']:.2%} | {r['macro_f1']:.2%} | {a['fp']} | {a['fn']} | "+' | '.join(ratio(c) for c in ['negative','NEGATED','QUESTION','UNCERTAIN'])+' |')
    lines.append('')
lines+=['## Test F1 by label and language','','| Group | V2 | Fixed | V21 | Review |','|---|---:|---:|---:|---:|']
for field,keys in [('labels',out['test']['V2']['labels']),('slices',['mr','hi','en','mr-Latn','hi-Latn','mr-en','hi-en'])]:
    for key in keys:lines.append('| '+key+' | '+' | '.join(f"{v[field][key]['f1']:.2%}" for v in out['test'].values())+' |')
lines+=['','''## Interpretation

The fixed comparison increases recall but also raises false positives. Review reduces overall false positives, yet debt coercion false positives rise from 29 to 40 and forced work F1 falls. The review check misses the intent of many novel questions and unverified statements on Focus. Romanised results remain weak on just 45 Marathi and 30 Hindi test passages. Validate on independent natural phrasing before drawing operational conclusions.

## Rebuild

Use the existing workspace environment with sibling SETU-Evidence-v2, SETU-Evidence-7K, SETU-E5 and SETU-baseline folders and local encoder assets. Run python make21.py, python compare.py and python report.py here. Encoder weights, caches and earlier projects are external. The saved E5 heads default to 0.47. For the review experiment, use the separate review.joblib and its label_threshold of 0.49. predictions.csv includes all four outputs. Use only text as input and keep all related scenarios in their assigned split.''']
(p/'README.md').write_text('\n'.join(lines),encoding='utf8')
files=sorted(f for f in p.rglob('*') if f.is_file() and f.suffix not in ['.npz','.pyc'] and f.name!='sha256.txt')
(p/'sha256.txt').write_text(''.join(hashlib.sha256(f.read_bytes()).hexdigest()+'  '+f.relative_to(p).as_posix()+'\n' for f in files))
dest=p.parent/'SETU-Evidence-v2.1.zip'
with zipfile.ZipFile(dest,'w',zipfile.ZIP_DEFLATED) as z:
    for f in files+[p/'sha256.txt']:z.write(f,f.relative_to(p.parent))
with zipfile.ZipFile(dest) as z:assert z.testzip() is None
print(dest.stat().st_size)
