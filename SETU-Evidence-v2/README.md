# SETU evidence classifier | v2 pilot

The revised E5 classifier catches 548 of 803 affirmed labels and makes 385 extra label predictions. Among 347 fully scored passages with no affirmed evidence, 98 still trigger an alert. Use these outputs for prototype error analysis only. A label describes language in a passage and cannot establish trafficking or wrongdoing.

## What changed

The training corpus grew from 4,900 to 5,880 passages. The 980 additions represent 35 new paired scenarios, each with a concern and a similar denial or benign explanation, in seven language forms and two reporting styles. The second style quotes the same statement. There are 490 direct versions and 490 quotations. Distinct normalized annotated claim strings rose from 441 to 805. These figures count translations and are not independent incidents.

Seven pairs each target deception, movement and communication. The other 14 cover the remaining nine labels. English, Marathi and Hindi are accompanied by Romanised Marathi and Hindi and two mixed English forms. Mixed forms use a phrase substitution. Real conversations may switch language more freely.

## Comparison on the unchanged 1,050 test passages

| Training and threshold | True labels found | Extra labels | Missed labels | Precision | Recall | Micro F1 | Negative passages flagged / 347 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Original, original thresholds | 521 | 551 | 282 | 48.6% | 64.9% | 55.6% | 135 |
| Expanded, original thresholds | 573 | 558 | 230 | 50.7% | 71.4% | 59.3% | 136 |
| Original, 0.50 | 465 | 336 | 338 | 58.1% | 57.9% | 58.0% | 88 |
| Expanded, 0.50 | 533 | 363 | 270 | 59.5% | 66.4% | 62.7% | 97 |
| Original, validation choice 0.45 | 501 | 433 | 302 | 53.6% | 62.4% | 57.7% | 108 |
| Expanded with double weight on additions, validation choice 0.49 | 548 | 385 | 255 | 58.7% | 68.2% | 63.1% | 98 |

At both fixed settings, adding examples improved recall and F1 while increasing extra labels. Changing the decision rule explains much of the reduction. Even against the original model with its own validation-selected global threshold, the selected version finds 47 more true labels and makes 48 fewer false predictions.

The frozen multilingual E5 embeddings feed 12 balanced logistic regressions with C = 8. Selection compared equal weights and twice the weight for additions, searching global thresholds from 0.30 through 0.80 in steps of 0.01. The criterion was highest validation micro F1 with at least 62% validation recall, breaking ties by fewer extra labels. The recall floor is an experimental choice. Thresholds are classifier settings, not probabilities of trafficking. Question and uncertainty cells are excluded using loss_mask.

## Original and selected models

| Group | Positive labels | Original FP | Selected FP | Original F1 | Selected F1 | Selected recall |
|---|---:|---:|---:|---:|---:|---:|
| DECEPTION | 61 | 25 | 36 | 6.7% | 53.0% | 57.4% |
| MOVEMENT_RESTRICTION | 52 | 174 | 47 | 27.5% | 41.6% | 50.0% |
| ISOLATION | 64 | 62 | 15 | 58.4% | 63.8% | 57.8% |
| THREAT | 64 | 9 | 17 | 82.3% | 82.6% | 89.1% |
| PHYSICAL_ABUSE | 59 | 45 | 49 | 47.1% | 46.8% | 55.9% |
| DOCUMENT_RETENTION | 68 | 42 | 36 | 64.2% | 66.7% | 76.5% |
| WAGE_WITHHOLDING | 76 | 39 | 32 | 65.5% | 61.5% | 63.2% |
| DEBT_COERCION | 58 | 20 | 29 | 68.9% | 61.9% | 67.2% |
| ABUSIVE_CONDITIONS | 61 | 21 | 25 | 53.6% | 57.9% | 57.4% |
| FORCED_WORK | 113 | 45 | 52 | 73.6% | 74.0% | 85.8% |
| COMMUNICATION_RESTRICTION | 45 | 61 | 44 | 38.2% | 49.2% | 64.4% |
| ASSISTANCE_REQUEST | 82 | 8 | 3 | 72.3% | 82.8% | 73.2% |

| Group | Positive labels | Original FP | Selected FP | Original F1 | Selected F1 | Selected recall |
|---|---:|---:|---:|---:|---:|---:|
| en | 233 | 106 | 65 | 63.3% | 72.1% | 72.1% |
| mr | 233 | 130 | 96 | 59.8% | 65.2% | 68.2% |
| hi | 233 | 123 | 86 | 61.7% | 67.9% | 70.4% |
| mr-Latn | 33 | 105 | 75 | 20.8% | 25.8% | 48.5% |
| hi-Latn | 14 | 61 | 45 | 2.6% | 9.7% | 21.4% |
| mr-en | 33 | 17 | 12 | 57.1% | 67.6% | 69.7% |
| hi-en | 24 | 9 | 6 | 56.5% | 66.7% | 62.5% |

## Stress test and review priorities

Across 12 additional scenario pairs rendered seven ways, the selected model detected the target on the concern and withheld it on the control in 46 of 84 pairs, up from 24. This measure ignores other labels. Counting any alert, 36 of 84 controls still trigger one, down from 49. Related translations make the sample small. The original benchmark informed the design of this extension, so these are development results. Neither benchmark measures performance on police records.

1. Review the Romanised examples in data/review_pairs.csv with bilingual readers. The original test contains only 30 Romanised Hindi and 45 Romanised Marathi passages. Collect independently phrased spellings and local idioms for a fresh evaluation.
2. Check debt versus compelled work, delayed versus withheld pay, physical abuse versus accidental injury, and changed job terms versus deliberate deception. Allow overlapping labels where the statement supports both. Keep unresolved labels masked. Use error_review.csv for diagnosis only. Its expected column lists scored positives only.
3. Before XLM-R training, adjudicate new training pairs for translation fidelity, naturalness, polarity and missing labels. Keep all versions of each family together. Never feed IDs, modes, targets, spans, sources or pattern IDs into the classifier. Reserve the challenge and test splits for evaluation.

## Reproduction in the current workspace

Run python build.py, python cache.py, python evaluate.py and python report.py in this folder using the existing Python environment and sibling SETU-Evidence-7K, SETU-baseline and SETU-E5 folders. The archive includes the extension, data, classifier heads and reports. The original resources and encoder are external dependencies. Copy any completed human reviews elsewhere before regenerating CSV files.

The build checks original hashes, family separation, normalized exact text uniqueness, disjoint normalized claim strings between splits, label and mask consistency and span offsets. These checks do not exclude paraphrase overlap or confirm meaning. All annotations remain synthetic and unreviewed. No XLM-R training was performed.