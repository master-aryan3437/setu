from pathlib import Path
import json,hashlib,zipfile
P=Path(__file__).resolve().parent
out=json.loads((P/'results.json').read_text())
a,b=out['test']['original'],out['test']['selected']
lines=['''# SETU evidence classifier | v2 pilot

The revised E5 classifier catches 548 of 803 affirmed labels and makes 385 extra label predictions. Among 347 fully scored passages with no affirmed evidence, 98 still trigger an alert. Use these outputs for prototype error analysis only. A label describes language in a passage and cannot establish trafficking or wrongdoing.

## What changed

The training corpus grew from 4,900 to 5,880 passages. The 980 additions represent 35 new paired scenarios, each with a concern and a similar denial or benign explanation, in seven language forms and two reporting styles. The second style quotes the same statement. There are 490 direct versions and 490 quotations. Distinct normalized annotated claim strings rose from 441 to 805. These figures count translations and are not independent incidents.

Seven pairs each target deception, movement and communication. The other 14 cover the remaining nine labels. English, Marathi and Hindi are accompanied by Romanised Marathi and Hindi and two mixed English forms. Mixed forms use a phrase substitution. Real conversations may switch language more freely.

## Comparison on the unchanged 1,050 test passages

| Training and threshold | True labels found | Extra labels | Missed labels | Precision | Recall | Micro F1 | Negative passages flagged / 347 |
|---|---:|---:|---:|---:|---:|---:|---:|''']
for key,label in zip(out['test'],['Original, original thresholds','Expanded, original thresholds','Original, 0.50','Expanded, 0.50','Original, validation choice 0.45','Expanded with double weight on additions, validation choice 0.49']):
    r=out['test'][key]
    c=r['micro']
    lines.append(f"| {label} | {c['tp']} | {c['fp']} | {c['fn']} | {c['precision']:.1%} | {c['recall']:.1%} | {c['f1']:.1%} | {r['flags']['all_negative'][0]} |")
lines.append("""
At both fixed settings, adding examples improved recall and F1 while increasing extra labels. Changing the decision rule explains much of the reduction. Even against the original model with its own validation-selected global threshold, the selected version finds 47 more true labels and makes 48 fewer false predictions.

The frozen multilingual E5 embeddings feed 12 balanced logistic regressions with C = 8. Selection compared equal weights and twice the weight for additions, searching global thresholds from 0.30 through 0.80 in steps of 0.01. The criterion was highest validation micro F1 with at least 62% validation recall, breaking ties by fewer extra labels. The recall floor is an experimental choice. Thresholds are classifier settings, not probabilities of trafficking. Question and uncertainty cells are excluded using loss_mask.

## Original and selected models
""")
for s in ['labels','languages']:
    lines.extend(['| Group | Positive labels | Original FP | Selected FP | Original F1 | Selected F1 | Selected recall |','|---|---:|---:|---:|---:|---:|---:|'])
    for k,c in a[s].items():
        v=b[s][k]
        lines.append(f"| {k} | {v['support']} | {c['fp']} | {v['fp']} | {c['f1']:.1%} | {v['f1']:.1%} | {v['recall']:.1%} |")
    lines.append('')
lines.append("""## Stress test and review priorities

Across 12 additional scenario pairs rendered seven ways, the selected model detected the target on the concern and withheld it on the control in 46 of 84 pairs, up from 24. This measure ignores other labels. Counting any alert, 36 of 84 controls still trigger one, down from 49. Related translations make the sample small. The original benchmark informed the design of this extension, so these are development results. Neither benchmark measures performance on police records.

1. Review the Romanised examples in data/review_pairs.csv with bilingual readers. The original test contains only 30 Romanised Hindi and 45 Romanised Marathi passages. Collect independently phrased spellings and local idioms for a fresh evaluation.
2. Check debt versus compelled work, delayed versus withheld pay, physical abuse versus accidental injury, and changed job terms versus deliberate deception. Allow overlapping labels where the statement supports both. Keep unresolved labels masked. Use error_review.csv for diagnosis only. Its expected column lists scored positives only.
3. Before XLM-R training, adjudicate new training pairs for translation fidelity, naturalness, polarity and missing labels. Keep all versions of each family together. Never feed IDs, modes, targets, spans, sources or pattern IDs into the classifier. Reserve the challenge and test splits for evaluation.

## Reproduction in the current workspace

Run python build.py, python cache.py, python evaluate.py and python report.py in this folder using the existing Python environment and sibling SETU-Evidence-7K, SETU-baseline and SETU-E5 folders. The archive includes the extension, data, classifier heads and reports. The original resources and encoder are external dependencies. Copy any completed human reviews elsewhere before regenerating CSV files.

The build checks original hashes, family separation, normalized exact text uniqueness, disjoint normalized claim strings between splits, label and mask consistency and span offsets. These checks do not exclude paraphrase overlap or confirm meaning. All annotations remain synthetic and unreviewed. No XLM-R training was performed.""")
(P/'README.md').write_text('\n'.join(lines),encoding='utf8')
files=[f for f in sorted(P.rglob('*')) if f.is_file() and f.suffix not in ('.npz','.pyc') and f.name!='sha256.txt']
(P/'sha256.txt').write_text(''.join(hashlib.sha256(f.read_bytes()).hexdigest()+'  '+f.relative_to(P).as_posix()+'\n' for f in files))
with zipfile.ZipFile(P.parent/'SETU-Evidence-v2.zip','w',zipfile.ZIP_DEFLATED) as z:
    for f in files+[P/'sha256.txt']:z.write(f,f.relative_to(P.parent))
with zipfile.ZipFile(P.parent/'SETU-Evidence-v2.zip') as z:assert z.testzip() is None

