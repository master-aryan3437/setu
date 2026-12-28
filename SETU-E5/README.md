# SETU multilingual E5 comparison

Open comparison.html in a browser. It is local and includes test examples. Predictions.csv contains both models' scored flags, targets and ignored cells for each passage. The last 12 columns are raw E5 logistic scores, including masked scores. Flags in the comparison exclude masked cells. Inspect selection.json for all six E5 validation trials and test_metrics.json for full counts.

## Design

A frozen official intfloat/multilingual-e5-base encoder converts the full text into 768 features. fetch.py pins repository revision d128750597153bb5987e10b1c3493a34e5a4502a and verifies both SHA-256 digests. The 8-bit ONNX CPU export processes length-sorted batches of 32 using four inference threads, a query prefix, attention-masked mean pooling, and L2 normalisation. Inputs longer than 512 tokens are truncated. Dynamic quantisation means single-item scores may differ slightly from batch scores.

Training uses the exact baseline dataset hashes, loss masks, balanced liblinear logistic regressions with C in {1, 8}, and selection by validation micro-F1. Candidates use 0.5, a shared threshold or 12 individual thresholds. Each threshold search uses 0.01 to 0.99 in steps of 0.01. The scripts save the winning classifier before computing the test results. No encoder fine-tuning was performed. No test labels were used to fit or select models. The baseline had already been evaluated on this test set.

## Run locally

The working folder already has the encoder and its tokenizer in weights. From the SETU-E5 directory use:

    python -X utf8 e5.py predict "I asked a colleague to help me find my family."

Only open joblib files from trusted sources. Scores indicate text patterns for review and have no calibrated probability interpretation. At prediction time no ground-truth masks are available.

## Portable archive

The archive keeps the sibling folders SETU-E5, SETU-baseline and SETU-Evidence-7K. It includes embeddings for all splits so the classifier comparison can be repeated offline once dependencies are installed. It excludes local Python libraries and the 296 MB encoder assets. Use Python 3.14 and install the requirements in a virtual environment. In SETU-E5 run:

    python -m pip install -r requirements.txt
    python -X utf8 e5.py train
    python -X utf8 compare.py

For new text or to rebuild embeddings, run python fetch.py once, then python encode.py train validation test to refresh all caches. Retraining replaces the outputs. Keep the original benchmark unchanged and use a fresh copy if experimenting. The cached vectors are verified against the original input hashes and record order. Regenerate them when changing encoding settings.

## Scope

The data comes from 162 underlying templates. Multilingual versions share scenario families, and source annotations are rule-generated. Repetition, limited vocabulary and imbalanced Romanised language subsets limit inference. A negated claim can be incorrectly flagged, and an urgent request can be missed. Do not use the scores to decide emergency response, legal classification or identity. Use fresh, independently annotated passages to evaluate future changes.
