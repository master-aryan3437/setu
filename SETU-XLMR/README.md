# SETU | Partial fine-tuning on V2.1

XLM-R base uses the best validation checkpoint from epoch 4 of 5. Its global threshold is 0.12. Scores describe evidence language. They do not establish trafficking, guilt, or the truth of a statement.

## Original test · 1,050 passages

| Model | Precision | Recall | Micro F1 | Macro F1 | TP | FP | FN | Negative passages flagged |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| E5 + LR (0.47) | 57.24% | 72.35% | 63.92% | 63.00% | 581 | 434 | 222 | 107/347 |
| E5 + LR (0.49) | 58.50% | 71.11% | 64.19% | 63.09% | 571 | 405 | 232 | 102/347 |
| E5 + LR with review check | 61.42% | 68.00% | 64.54% | 63.33% | 546 | 343 | 257 | 79/347 |
| XLM-R (0.12) | 64.89% | 84.93% | 73.57% | 72.82% | 682 | 369 | 121 | 87/347 |

| Model | Denied label triggered | Question label triggered | Uncertain label triggered |
|---|---:|---:|---:|
| E5 + LR (0.47) | 68/234 | 38/60 | 47/65 |
| E5 + LR (0.49) | 68/234 | 38/60 | 44/65 |
| E5 + LR with review check | 58/234 | 2/60 | 1/65 |
| XLM-R (0.12) | 94/234 | 22/60 | 52/65 |

XLM-R minus E5 + LR (0.47) is +9.65 micro F1 points. The paired 95% bootstrap interval across 300 scenario families runs from +6.36 to +12.83 points.

XLM-R minus E5 + LR with review check is +9.03 micro F1 points. The paired 95% bootstrap interval across 300 scenario families runs from +5.76 to +12.24 points.

## V2 challenge · 168 passages

| Model | Precision | Recall | Micro F1 | Macro F1 | TP | FP | FN | Negative passages flagged |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| E5 + LR (0.47) | 58.46% | 90.48% | 71.03% | 37.34% | 76 | 54 | 8 | 37/84 |
| E5 + LR (0.49) | 59.84% | 90.48% | 72.04% | 37.86% | 76 | 51 | 8 | 35/84 |
| E5 + LR with review check | 66.06% | 85.71% | 74.61% | 38.60% | 72 | 37 | 12 | 21/84 |
| XLM-R (0.12) | 47.74% | 88.10% | 61.92% | 35.06% | 74 | 81 | 10 | 42/84 |

| Model | Denied label triggered | Question label triggered | Uncertain label triggered |
|---|---:|---:|---:|
| E5 + LR (0.47) | 8/28 | — | — |
| E5 + LR (0.49) | 8/28 | — | — |
| E5 + LR with review check | 3/28 | — | — |
| XLM-R (0.12) | 15/28 | — | — |

XLM-R minus E5 + LR (0.47) is -9.10 micro F1 points. The paired 95% bootstrap interval across 12 scenario families runs from -20.56 to +1.29 points.

XLM-R minus E5 + LR with review check is -12.69 micro F1 points. The paired 95% bootstrap interval across 12 scenario families runs from -22.48 to -3.78 points.

## V2.1 focus · 120 passages

| Model | Precision | Recall | Micro F1 | Macro F1 | TP | FP | FN | Negative passages flagged |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| E5 + LR (0.47) | 44.93% | 77.50% | 56.88% | 24.71% | 31 | 38 | 9 | 11/30 |
| E5 + LR (0.49) | 46.15% | 75.00% | 57.14% | 24.97% | 30 | 35 | 10 | 11/30 |
| E5 + LR with review check | 55.56% | 75.00% | 63.83% | 25.80% | 30 | 24 | 10 | 5/30 |
| XLM-R (0.12) | 35.11% | 82.50% | 49.25% | 21.09% | 33 | 61 | 7 | 22/30 |

| Model | Denied label triggered | Question label triggered | Uncertain label triggered |
|---|---:|---:|---:|
| E5 + LR (0.47) | 1/15 | 19/30 | 21/30 |
| E5 + LR (0.49) | 1/15 | 19/30 | 19/30 |
| E5 + LR with review check | 0/15 | 18/30 | 16/30 |
| XLM-R (0.12) | 9/15 | 27/30 | 28/30 |

XLM-R minus E5 + LR (0.47) is -7.63 micro F1 points. The paired 95% bootstrap interval across 6 scenario families runs from -14.27 to -1.08 points.

XLM-R minus E5 + LR with review check is -14.58 micro F1 points. The paired 95% bootstrap interval across 6 scenario families runs from -21.15 to -7.82 points.

## Test scores by labels

| Group | Positive labels | E5 F1 (0.47) | E5 review F1 | XLM-R F1 | XLM-R precision | XLM-R recall | XLM-R FP |
|---|---:|---:|---:|---:|---:|---:|---:|
| DECEPTION | 61 | 59.54% | 63.33% | 67.48% | 53.92% | 90.16% | 47 |
| MOVEMENT_RESTRICTION | 52 | 37.40% | 33.93% | 44.90% | 34.74% | 63.46% | 62 |
| ISOLATION | 64 | 66.12% | 63.16% | 70.87% | 71.43% | 70.31% | 18 |
| THREAT | 64 | 79.43% | 74.24% | 75.38% | 74.24% | 76.56% | 17 |
| PHYSICAL_ABUSE | 59 | 54.67% | 56.34% | 59.55% | 44.54% | 89.83% | 66 |
| DOCUMENT_RETENTION | 68 | 64.60% | 65.28% | 65.33% | 59.76% | 72.06% | 33 |
| WAGE_WITHHOLDING | 76 | 70.86% | 70.06% | 72.73% | 67.42% | 78.95% | 29 |
| DEBT_COERCION | 58 | 62.67% | 63.89% | 83.21% | 72.15% | 98.28% | 22 |
| ABUSIVE_CONDITIONS | 61 | 61.16% | 62.71% | 71.43% | 69.23% | 73.77% | 20 |
| FORCED_WORK | 113 | 67.39% | 70.99% | 88.19% | 79.43% | 99.12% | 29 |
| COMMUNICATION_RESTRICTION | 45 | 49.18% | 56.60% | 75.44% | 62.32% | 95.56% | 26 |
| ASSISTANCE_REQUEST | 82 | 82.99% | 79.43% | 99.39% | 100.00% | 98.78% | 0 |

## Test scores by languages

| Group | Positive labels | E5 F1 (0.47) | E5 review F1 | XLM-R F1 | XLM-R precision | XLM-R recall | XLM-R FP |
|---|---:|---:|---:|---:|---:|---:|---:|
| en | 233 | 70.99% | 72.26% | 77.50% | 71.22% | 84.98% | 80 |
| hi | 233 | 70.42% | 66.95% | 74.63% | 65.27% | 87.12% | 108 |
| hi-Latn | 14 | 11.94% | 12.00% | 39.22% | 27.03% | 71.43% | 27 |
| hi-en | 24 | 76.00% | 74.42% | 76.92% | 71.43% | 83.33% | 8 |
| mr | 233 | 65.50% | 66.80% | 74.73% | 65.18% | 87.55% | 109 |
| mr-Latn | 33 | 25.40% | 29.09% | 50.00% | 44.19% | 57.58% | 24 |
| mr-en | 33 | 66.67% | 68.66% | 75.68% | 68.29% | 84.85% | 13 |

## Training history

| Epoch | Training loss | Validation precision | Validation recall | Validation F1 | Threshold | Elapsed seconds |
|---|---:|---:|---:|---:|---:|---:|
| 1 | 0.3211 | 54.39% | 62.95% | 58.36% | 0.34 | 121 |
| 2 | 0.0883 | 55.18% | 70.94% | 62.08% | 0.3 | 234 |
| 3 | 0.0441 | 52.78% | 75.91% | 62.26% | 0.09 | 350 |
| 4 | 0.0269 | 54.92% | 74.33% | 63.17% | 0.12 | 470 |
| 5 | 0.0205 | 53.51% | 74.82% | 62.39% | 0.11 | 604 |

## Interpretation and method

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
