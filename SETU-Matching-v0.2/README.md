# SETU matching V0.2 | Fictional cross-district reports

Open SETU-Review-v02.html in a browser. Use False links removed, New true links and True links lost to compare decisions. The viewer contains 1,000 pairs selected from the union of old alerts, sensitive alerts and true links. Truth is embedded for demonstration. The headline counts below use every cross-district test pair. No automatic merges, referrals or real police records are involved.

## Recommended review queues

Use Standard for person identity and Priority for the same journey. Keep additional Sensitive candidates separate from the main queue. Sensitive settings increase incident false positives considerably. Any identity or journey link needs human verification.

| Task and setting | Precision | Recall | F1 | True | False | Missed |
|---|---:|---:|---:|---:|---:|---:|
| Person V0.1 | 54.71% | 76.25% | 63.71% | 244 | 202 | 76 |
| Person standard | 87.46% | 87.19% | 87.32% | 279 | 40 | 41 |
| Person intermediate | 85.80% | 88.75% | 87.25% | 284 | 47 | 36 |
| Person sensitive | 80.44% | 91.25% | 85.51% | 292 | 71 | 28 |
| Incident V0.1 | 73.47% | 70.02% | 71.71% | 313 | 113 | 134 |
| Incident priority | 78.10% | 71.81% | 74.83% | 321 | 90 | 126 |
| Incident standard | 74.57% | 78.08% | 76.28% | 349 | 119 | 98 |
| Incident intermediate | 69.60% | 81.43% | 75.05% | 364 | 159 | 83 |
| Incident sensitive | 61.67% | 87.47% | 72.34% | 391 | 243 | 56 |

The two models are evaluated separately against the same 172,782 cross-district pairs from 608 reports. Identity means the same fictional adult. Incident means the same journey, including people travelling together. A shared journey or agency cannot establish exploitation.

At the recommended settings, person matching recovered 49 links missed by V0.1 and lost 14 previous detections. It removed 175 false suggestions and introduced 13. Journey matching recovered 32 and lost 24 true links, removing 49 false suggestions and introducing 26. At exactly V0.1's true-positive count, ranking V0.2 on the test set gave 21 person and 78 incident false links. That is a retrospective diagnostic only. The scorer uses validation thresholds.

## Error checks

| Slice | Result for V0.1 → recommended V0.2 |
|---|---|
| Different scripts in given name | Person TP 122 → 139, FP 97 → 22 |
| Similar-name decoys in a scenario | Person FP 94 → 29 |
| Same person on distinct trips | Incident FP 32 → 20 |
| Distinct people on one trip | Person FP 4 → 6 |
| Ordinary hires sharing an agency | Person FP 19 → 5, incident FP 12 → 16 |

These slices overlap. The last row concerns mistaken links, not accusations. Repeated routes, household contacts and group travel remain important error cases.

## Replication with fresh fictional cases

The priority incident option was added after seeing that the first setting increased test false positives. Its cutoff was calculated on validation to allow at most 80% of V0.1's validation false positives. The original test is therefore a development benchmark. For a separate check, replicate.py ran unchanged models on 624 newly generated reports with seed 804102, producing 182,234 cross-district pairs.

| Task | V0.1 false → V0.2 false | V0.1 true → V0.2 true | V0.1 recall → V0.2 recall |
|---|---:|---:|---:|
| Person standard | 160 → 27 | 245 → 259 | 73.35% → 77.54% |
| Journey priority | 116 → 101 | 343 → 343 | 74.08% → 74.08% |

The same generator supplies the spelling conventions, missingness, fictional routes and small name pool. No real-world performance claim follows. The person model uses journey context in addition to two required identity signals, so its gains cannot be attributed solely to phonetics. Regression testing on independent names, routes, agencies and dates is needed before operational consideration.

## Implementation and limits

The training split was divided by scenario into 1,335 fitting and 340 calibration records. For 834,991 cross-district fitting pairs, the candidate filters required at least two supporting fields. All qualifying pairs were used, including hard negatives such as similar names and repeated trips. Each XGBoost model was fitted separately. A logistic model calibrated each tree margin on eligible pairs from the reserved groups. Ineligible pairs receive zero. Treat scores as review ranks. Validation used all 108,847 pairs from 483 separate reports. Standard thresholds target 80% person recall and V0.1 journey validation recall. Intermediate and Sensitive target 82% and 87%. All settings and exact thresholds appear in selection.json.

Person features include a limited Devanagari converter, sound normalization, consonant comparisons, initials, sequence similarity, a small inherited name dictionary, relative, age, home, distinguishing marks, household and trip context. Incident features include date gaps, district origin and destination, route consistency, repeat trips, pickup, site, vehicle, sector and agency. Third-report corroboration and conflicts use observed data within the same batch. Scores can change when other reports arrive. Route logic uses district names and time differences. No real travel-time database or coordinates were available. The summary parser recovers name, date and endpoints only for the three simulated formats. It cannot parse arbitrary FIRs. Quoted statements and Evidence V1.0 flags are separate display information. Truth and group IDs are excluded from model inputs.

## Local reproduction

Extract the ZIP into a separate directory to preserve existing results. Keep the included SETU-Matching reference folder alongside SETU-Matching-v0.2. Use the existing Python 3.14 environment and project-local .matchlibs or install requirements.txt. Load only trusted model files.

- Run python query.py SIM-CEB5FB9F8358 for suggestions from the test corpus without reading truth.
- Run python train.py, python evaluate.py, python replicate.py and python package.py in this order to rebuild the models, metrics and viewer.
- comparison.csv lists candidate-level outcomes. metrics.json and replica.json give the full results. Rebuilding overwrites V0.2 outputs only.

