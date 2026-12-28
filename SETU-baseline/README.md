# SETU baseline v1
Open results.html locally. The test predictions and scores are in predictions.csv. Only text is input. A positive label represents reported language in the synthetic corpus. Thresholded scores have no legal or welfare interpretation. Do not use them for emergency routing.
 
Trained on Python 3.14 with packages pinned in requirements.txt. Use only trusted joblib files. From SETU-baseline, run
```
python -X utf8 baseline.py predict "I asked for help contacting the police."
```
Training is already complete. To reproduce, keep the SETU-Evidence-7K folder next to SETU-baseline with the original data and checksums. Running the following replaces existing results in the current package.
```
python -X utf8 baseline.py train
python -X utf8 report.py
```
The training script checks input hashes, excludes masked cells, and fits one balanced logistic regression per label. It compares word unigrams and bigrams, within-word character 3-5 grams, and both with C values 1 and 8. It considers a 0.5 threshold, a shared micro-F1 optimum and independent label F1 optima on validation. The full search is in selection.json. The selected pipeline was saved before test evaluation. Inspecting errors now makes this test set a known benchmark. Use fresh independently written examples for final performance claims. No weights are trained from test data.

Outputs use template-derived labels, no independent human audit. 300 test families generate 1050 multilingual passages. Repeated examples in a family are dependent. Assessment excludes uncertain and question targets according to loss_mask. The classifier makes predictions on all 12 labels at inference and does not identify the masks or independently resolve negation. For row groups without positives, only the false alarm counts are useful.
