# SETU V2.1 | Evidence in text

The classifier flags wording for human review. It cannot establish an incident, assign responsibility or determine whether trafficking occurred. No XLM-R training was run.

## Dataset

6,821 training passages including all 5,880 from V2. The 941 additions comprise 551 spelling rewrites of Romanised training passages, 240 direct examples and 150 mixed passages. There are 12 new training scenarios across debt coercion, wage withholding and physical abuse. Each has five language forms, a positive, a denial or ordinary alternative, a question and an unverified report. Mixed examples join a positive to a different topic. Romanised Marathi gained 364 passages and Romanised Hindi 343. Variants and translations are correlated.

Validation (1,050), test (1,050) and challenge (168) were copied unchanged. Focus (120) uses six additional scenarios with new question and uncertainty frames. There are 9,209 passages overall. Build checks normalized text uniqueness, disjoint families and annotated strings between splits, IDs, offsets, labels and masks. Similar meanings can recur. The synthetic labels and spellings have not undergone bilingual human review. Use data/review.csv to inspect additions. Copy reviews before rebuilding.

## How to read the results

V2 uses the saved classifier at 0.49. Fixed uses the same threshold on new training data and is the primary dataset comparison. V21 uses the validation-selected 0.47. Review adds an experimental passage-level TF-IDF logistic classifier to Fixed. It predicts whether any claim is affirmed, suppressing automatic labels below 0.24. A suppressed passage may still need review. This check cannot resolve individual clauses. The idea was tested after inspecting the first comparison, so treat results as exploratory.

All versions use frozen multilingual E5 features with balanced logistic regression heads, C = 8. V2 and new authored examples have weight two, other rows including rewrites have weight one. Global threshold selection maximizes validation micro F1 with recall at least 62%. The review threshold uses the same constraint and subtracts the fraction of validation passages with a masked label triggered from micro F1. No test rows were used for fitting. The benchmark has repeatedly informed development.

Questions and uncertain claims are masked for their respective evidence labels. The last three columns count passages where the model emitted at least one label with the stated assertion status, divided by passages containing that status. These diagnostics are separate from micro scores. An uncertain allegation has unresolved truth.

## Test

| Variant | Precision | Recall | Micro F1 | Macro F1 | FP | FN | Fully negative flagged | Denial | Question | Uncertain |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| V2 | 58.74% | 68.24% | 63.13% | 61.81% | 385 | 255 | 98/347 | 63/234 | 34/60 | 45/65 |
| fixed | 58.50% | 71.11% | 64.19% | 63.09% | 405 | 232 | 102/347 | 68/234 | 38/60 | 44/65 |
| V21 | 57.24% | 72.35% | 63.92% | 63.00% | 434 | 222 | 107/347 | 68/234 | 38/60 | 47/65 |
| review | 61.42% | 68.00% | 64.54% | 63.33% | 343 | 257 | 79/347 | 58/234 | 2/60 | 1/65 |

## Challenge

| Variant | Precision | Recall | Micro F1 | Macro F1 | FP | FN | Fully negative flagged | Denial | Question | Uncertain |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| V2 | 59.68% | 88.10% | 71.15% | 35.28% | 50 | 10 | 36/84 | 8/28 | — | — |
| fixed | 59.84% | 90.48% | 72.04% | 37.86% | 51 | 8 | 35/84 | 8/28 | — | — |
| V21 | 58.46% | 90.48% | 71.03% | 37.34% | 54 | 8 | 37/84 | 8/28 | — | — |
| review | 66.06% | 85.71% | 74.61% | 38.60% | 37 | 12 | 21/84 | 3/28 | — | — |

## Focus

| Variant | Precision | Recall | Micro F1 | Macro F1 | FP | FN | Fully negative flagged | Denial | Question | Uncertain |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| V2 | 35.59% | 52.50% | 42.42% | 21.17% | 38 | 19 | 10/30 | 1/15 | 12/30 | 12/30 |
| fixed | 46.15% | 75.00% | 57.14% | 24.97% | 35 | 10 | 11/30 | 1/15 | 19/30 | 19/30 |
| V21 | 44.93% | 77.50% | 56.88% | 24.71% | 38 | 9 | 11/30 | 1/15 | 19/30 | 21/30 |
| review | 55.56% | 75.00% | 63.83% | 25.80% | 24 | 10 | 5/30 | 0/15 | 18/30 | 16/30 |

## Test F1 by label and language

| Group | V2 | Fixed | V21 | Review |
|---|---:|---:|---:|---:|
| DECEPTION | 53.03% | 59.84% | 59.54% | 63.33% |
| MOVEMENT_RESTRICTION | 41.60% | 36.97% | 37.40% | 33.93% |
| ISOLATION | 63.79% | 62.61% | 66.12% | 63.16% |
| THREAT | 82.61% | 80.00% | 79.43% | 74.24% |
| PHYSICAL_ABUSE | 46.81% | 54.79% | 54.67% | 56.34% |
| DOCUMENT_RETENTION | 66.67% | 66.24% | 64.60% | 65.28% |
| WAGE_WITHHOLDING | 61.54% | 72.09% | 70.86% | 70.06% |
| DEBT_COERCION | 61.90% | 62.16% | 62.67% | 63.89% |
| ABUSIVE_CONDITIONS | 57.85% | 62.18% | 61.16% | 62.71% |
| FORCED_WORK | 74.05% | 68.38% | 67.39% | 70.99% |
| COMMUNICATION_RESTRICTION | 49.15% | 50.42% | 49.18% | 56.60% |
| ASSISTANCE_REQUEST | 82.76% | 81.38% | 82.99% | 79.43% |
| mr | 65.16% | 65.74% | 65.50% | 66.80% |
| hi | 67.91% | 69.51% | 70.42% | 66.95% |
| en | 72.10% | 71.52% | 70.99% | 72.26% |
| mr-Latn | 25.81% | 26.45% | 25.40% | 29.09% |
| hi-Latn | 9.68% | 12.70% | 11.94% | 12.00% |
| mr-en | 67.65% | 67.65% | 66.67% | 68.66% |
| hi-en | 66.67% | 77.55% | 76.00% | 74.42% |

## Interpretation

The fixed comparison increases recall but also raises false positives. Review reduces overall false positives, yet debt coercion false positives rise from 29 to 40 and forced work F1 falls. The review check misses the intent of many novel questions and unverified statements on Focus. Romanised results remain weak on just 45 Marathi and 30 Hindi test passages. Validate on independent natural phrasing before drawing operational conclusions.

## Rebuild

Use the existing workspace environment with sibling SETU-Evidence-v2, SETU-Evidence-7K, SETU-E5 and SETU-baseline folders and local encoder assets. Run python make21.py, python compare.py and python report.py here. Encoder weights, caches and earlier projects are external. The saved E5 heads default to 0.47. For the review experiment, use the separate review.joblib and its label_threshold of 0.49. predictions.csv includes all four outputs. Use only text as input and keep all related scenarios in their assigned split.