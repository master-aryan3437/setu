# SETU | Hybrid classifier on V2.1

For this prototype, start with the high-recall setting when missing evidence is costly. The stricter hybrid reduces extra flags further. Review the individual predictions before choosing a workflow. A flag describes language, never proof of trafficking. A missing flag cannot rule out harm.

## What was compared

The original E5 logistic heads and the fine-tuned XLM-R checkpoint are unchanged. The new assertion model uses word and character TF-IDF plus centered E5 embeddings. It learns six passage categories from training annotations. They are affirmed, mixed, background, negated, question and uncertain. Twelve binary heads separately estimate whether a particular label occurs in a denial, a question or an unverified claim. Mixed passages can keep individual positive labels. At prediction time only the passage text is supplied.

Training used 6,821 rows. On 1,050 validation passages the standard setting matched XLM-R's 614 detected labels out of 826. The high-recall setting targeted at least 80% validation recall (661 labels). The search minimized extra labels plus flags on masked cells at each target. The latter represent unresolved claims and are reported separately from false positives. All test thresholds were frozen before testing. Scores are uncalibrated.

For label j the hybrid score is XLM-R^0.4 × E5^0.6 × support^gamma × (1 − rejection_j)^0.5. Support sums the affirmed and mixed class estimates. Both assertion factors are floored at 0.02. Base model scores are floored at 1e-8. Standard gamma is 0.5 and high-recall gamma is 1. See selection.json for exact thresholds. The Blend omits both assertion factors. E5 review is the earlier V2.1 TF-IDF filter.

## Original benchmark batches

The tables reuse the exact original embeddings and XLM-R scores. The individual model metrics were checked against the previous report. Negative alerts count fully scored passages without positive labels that received any automatic label. One passage can have several false-positive labels.

### Test

| Model | Precision | Recall | Micro F1 | TP | FP | FN | Negative alerts | Denials | Questions | Uncertain |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| E5 | 57.24% | 72.35% | 63.92% | 581 | 434 | 222 | 107/347 | 68/234 | 38/60 | 47/65 |
| E5 review | 61.42% | 68.00% | 64.54% | 546 | 343 | 257 | 79/347 | 58/234 | 2/60 | 1/65 |
| XLM-R | 64.89% | 84.93% | 73.57% | 682 | 369 | 121 | 87/347 | 94/234 | 22/60 | 52/65 |
| Blend | 69.99% | 83.06% | 75.97% | 667 | 286 | 136 | 74/347 | 80/234 | 22/60 | 49/65 |
| XLM + assertion | 68.11% | 84.06% | 75.25% | 675 | 316 | 128 | 34/347 | 62/234 | 1/60 | 0/65 |
| E5 + assertion | 55.46% | 77.83% | 64.77% | 625 | 502 | 178 | 48/347 | 59/234 | 0/60 | 0/65 |
| Hybrid | 71.60% | 81.94% | 76.42% | 658 | 261 | 145 | 47/347 | 53/234 | 1/60 | 2/65 |
| Hybrid high recall | 66.89% | 86.05% | 75.27% | 691 | 342 | 112 | 49/347 | 59/234 | 1/60 | 0/65 |

Passage assertion accuracy was 84.86%. This is separate from the twelve evidence predictions.

### Challenge

| Model | Precision | Recall | Micro F1 | TP | FP | FN | Negative alerts | Denials | Questions | Uncertain |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| E5 | 58.46% | 90.48% | 71.03% | 76 | 54 | 8 | 37/84 | 8/28 | — | — |
| E5 review | 66.06% | 85.71% | 74.61% | 72 | 37 | 12 | 21/84 | 3/28 | — | — |
| XLM-R | 47.74% | 88.10% | 61.92% | 74 | 81 | 10 | 42/84 | 15/28 | — | — |
| Blend | 64.71% | 91.67% | 75.86% | 77 | 42 | 7 | 35/84 | 11/28 | — | — |
| XLM + assertion | 58.68% | 84.52% | 69.27% | 71 | 50 | 13 | 12/84 | 2/28 | — | — |
| E5 + assertion | 63.56% | 89.29% | 74.26% | 75 | 43 | 9 | 15/84 | 0/28 | — | — |
| Hybrid | 71.43% | 89.29% | 79.37% | 75 | 30 | 9 | 19/84 | 2/28 | — | — |
| Hybrid high recall | 66.10% | 92.86% | 77.23% | 78 | 40 | 6 | 17/84 | 3/28 | — | — |

Passage assertion accuracy was 80.95%. This is separate from the twelve evidence predictions.

### Focus

| Model | Precision | Recall | Micro F1 | TP | FP | FN | Negative alerts | Denials | Questions | Uncertain |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| E5 | 44.93% | 77.50% | 56.88% | 31 | 38 | 9 | 11/30 | 1/15 | 19/30 | 21/30 |
| E5 review | 55.56% | 75.00% | 63.83% | 30 | 24 | 10 | 5/30 | 0/15 | 18/30 | 16/30 |
| XLM-R | 35.11% | 82.50% | 49.25% | 33 | 61 | 7 | 22/30 | 9/15 | 27/30 | 28/30 |
| Blend | 50.75% | 85.00% | 63.55% | 34 | 33 | 6 | 13/30 | 4/15 | 26/30 | 27/30 |
| XLM + assertion | 47.83% | 82.50% | 60.55% | 33 | 36 | 7 | 11/30 | 5/15 | 9/30 | 20/30 |
| E5 + assertion | 50.77% | 82.50% | 62.86% | 33 | 32 | 7 | 8/30 | 0/15 | 2/30 | 18/30 |
| Hybrid | 62.26% | 82.50% | 70.97% | 33 | 20 | 7 | 6/30 | 1/15 | 15/30 | 20/30 |
| Hybrid high recall | 53.12% | 85.00% | 65.38% | 34 | 30 | 6 | 8/30 | 3/15 | 11/30 | 20/30 |

Passage assertion accuracy was 62.50%. This is separate from the twelve evidence predictions.

### Validation

| Model | Precision | Recall | Micro F1 | TP | FP | FN | Negative alerts | Denials | Questions | Uncertain |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| E5 | 54.69% | 67.07% | 60.25% | 554 | 459 | 272 | 112/333 | 76/222 | 29/64 | 41/61 |
| E5 review | 58.65% | 64.04% | 61.23% | 529 | 373 | 297 | 84/333 | 57/222 | 2/64 | 0/61 |
| XLM-R | 54.92% | 74.33% | 63.17% | 614 | 504 | 212 | 142/333 | 93/222 | 23/64 | 43/61 |
| Blend | 65.53% | 74.33% | 69.65% | 614 | 323 | 212 | 104/333 | 80/222 | 24/64 | 46/61 |
| XLM + assertion | 60.20% | 74.33% | 66.52% | 614 | 406 | 212 | 64/333 | 58/222 | 0/64 | 0/61 |
| E5 + assertion | 53.67% | 74.33% | 62.34% | 614 | 530 | 212 | 66/333 | 53/222 | 0/64 | 0/61 |
| Hybrid | 69.61% | 74.33% | 71.90% | 614 | 268 | 212 | 71/333 | 60/222 | 1/64 | 0/61 |
| Hybrid high recall | 63.56% | 80.02% | 70.85% | 661 | 379 | 165 | 67/333 | 59/222 | 0/64 | 0/61 |

Passage assertion accuracy was 80.19%. This is separate from the twelve evidence predictions.

## Same-recall diagnostic

Ranking each model on the original test to find exactly 682 true labels gives the following false-positive counts. This uses test labels for a retrospective curve comparison only. These thresholds are never used in the scorer. E5 review has a hard filter and is omitted.

- E5 produced 805 false positives.
- XLM-R produced 365 false positives.
- Blend produced 313 false positives.
- XLM + assertion produced 335 false positives.
- E5 + assertion produced 718 false positives.
- Hybrid produced 304 false positives.
- Hybrid high recall produced 307 false positives.

The 95% paired bootstrap interval for the standard hybrid's change in micro F1 versus XLM-R was +1.19 to +4.58 percentage points. Against the blend without the assertion check it was −0.55 to +1.53 points. The second interval includes zero. These intervals resample the 300 synthetic test families 3,000 times and cannot measure field performance.

## Reproducibility with individual inputs

The original quantized E5 encoder can change its output when neighboring texts change. The local scorer now processes each E5 input independently. The following checks repeat the evaluation from raw text using that approach and the same thresholds, with no refit. XLM-R still uses masked batches. Predictions.csv describes the original batches. Live_predictions.csv describes the independent E5 calls.

### Test

| Model | Precision | Recall | Micro F1 | TP | FP | FN | Negative alerts | Denials | Questions | Uncertain |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| XLM-R | 64.89% | 84.93% | 73.57% | 682 | 369 | 121 | 87/347 | 94/234 | 22/60 | 52/65 |
| E5 | 57.91% | 72.98% | 64.57% | 586 | 426 | 217 | 112/347 | 76/234 | 36/60 | 46/65 |
| Blend | 70.05% | 83.31% | 76.11% | 669 | 286 | 134 | 79/347 | 81/234 | 21/60 | 48/65 |
| Hybrid | 71.15% | 81.69% | 76.06% | 656 | 266 | 147 | 48/347 | 55/234 | 1/60 | 2/65 |
| Hybrid high recall | 66.99% | 86.43% | 75.48% | 694 | 342 | 109 | 46/347 | 59/234 | 1/60 | 0/65 |

### Challenge

| Model | Precision | Recall | Micro F1 | TP | FP | FN | Negative alerts | Denials | Questions | Uncertain |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| XLM-R | 47.74% | 88.10% | 61.92% | 74 | 81 | 10 | 42/84 | 15/28 | — | — |
| E5 | 61.60% | 91.67% | 73.68% | 77 | 48 | 7 | 34/84 | 10/28 | — | — |
| Blend | 64.96% | 90.48% | 75.62% | 76 | 41 | 8 | 33/84 | 11/28 | — | — |
| Hybrid | 71.84% | 88.10% | 79.14% | 74 | 29 | 10 | 19/84 | 3/28 | — | — |
| Hybrid high recall | 68.42% | 92.86% | 78.79% | 78 | 36 | 6 | 16/84 | 2/28 | — | — |

### Focus

| Model | Precision | Recall | Micro F1 | TP | FP | FN | Negative alerts | Denials | Questions | Uncertain |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| XLM-R | 35.11% | 82.50% | 49.25% | 33 | 61 | 7 | 22/30 | 9/15 | 27/30 | 28/30 |
| E5 | 44.78% | 75.00% | 56.07% | 30 | 37 | 10 | 14/30 | 4/15 | 18/30 | 23/30 |
| Blend | 50.00% | 85.00% | 62.96% | 34 | 34 | 6 | 14/30 | 6/15 | 26/30 | 27/30 |
| Hybrid | 65.38% | 85.00% | 73.91% | 34 | 18 | 6 | 6/30 | 2/15 | 14/30 | 20/30 |
| Hybrid high recall | 56.45% | 87.50% | 68.63% | 35 | 27 | 5 | 8/30 | 3/15 | 12/30 | 20/30 |

## Original test by labels

| Group | XLM-R TP / FP | Hybrid TP / FP | High recall TP / FP |
|---|---:|---:|---:|
| DECEPTION | 55 / 47 | 52 / 29 | 55 / 40 |
| MOVEMENT_RESTRICTION | 33 / 62 | 31 / 46 | 34 / 52 |
| ISOLATION | 45 / 18 | 40 / 7 | 49 / 12 |
| THREAT | 49 / 17 | 51 / 4 | 52 / 12 |
| PHYSICAL_ABUSE | 53 / 66 | 49 / 46 | 51 / 56 |
| DOCUMENT_RETENTION | 49 / 33 | 49 / 29 | 50 / 34 |
| WAGE_WITHHOLDING | 60 / 29 | 62 / 18 | 67 / 24 |
| DEBT_COERCION | 57 / 22 | 55 / 26 | 57 / 33 |
| ABUSIVE_CONDITIONS | 45 / 20 | 46 / 9 | 49 / 12 |
| FORCED_WORK | 112 / 29 | 109 / 37 | 111 / 52 |
| COMMUNICATION_RESTRICTION | 43 / 26 | 42 / 10 | 42 / 15 |
| ASSISTANCE_REQUEST | 81 / 0 | 72 / 0 | 74 / 0 |

## Original test by languages

| Group | XLM-R TP / FP | Hybrid TP / FP | High recall TP / FP |
|---|---:|---:|---:|
| en | 198 / 80 | 192 / 57 | 199 / 75 |
| hi | 203 / 108 | 198 / 64 | 211 / 84 |
| hi-Latn | 10 / 27 | 9 / 22 | 9 / 29 |
| hi-en | 20 / 8 | 19 / 6 | 20 / 7 |
| mr | 204 / 109 | 198 / 85 | 204 / 107 |
| mr-Latn | 19 / 24 | 14 / 19 | 19 / 29 |
| mr-en | 28 / 13 | 28 / 8 | 29 / 11 |

## Limitations and reproduction

On the original test the high-recall hybrid gained 36 detections and lost 27 compared with XLM-R. Assistance requests fell from 81 to 74 detected. Forced work and debt coercion produced more false positives. Do not use the model to suppress help requests. The two smaller sets represent 12 and 6 scenario families. Unfamiliar uncertainty wording remains difficult. Synthetic labels, repeated templates and prior use of these benchmarks in development limit generalization. Independent bilingual review is still needed.

Run from SETU-Hybrid in the current workspace with sibling V2.1, V2, 7K, XLM-R, E5 and baseline resources intact. The archive excludes the base models, packages, embedding caches and data projects. The local joblib file should only be loaded from a trusted source.

- Use `python score.py "short passage"` for both settings. The XLM-R limit is 512 tokens including special tokens.
- Use `python hybrid.py` to fit and select, then `python evaluate.py` for the original benchmark.
- Use `python live.py` for independent E5 inputs and `python score.py --check` to verify seven language forms.
- Use `python report.py` to rebuild this report and archive.
