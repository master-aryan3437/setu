# SETU FIR Extraction Engine V0.3

## Demo on the SETU laptop

Open Start SETU.cmd, wait for Live · local and open New complaint. Select V0.3 · Narrative + role review. Choose a file from FIR-samples/V0.3 and set the language manually for Romanised text. Confirm the fictional data and extract. Expand Compare V0.2.

1. Marathi.txt shows a proposed role. No recruiter name is copied into the graph identifier field.
2. Denial.txt says that a contractor did not hire the missing person. V0.2 proposed a recruiter. V0.3 withholds it.
3. Two-workers.txt holds the full record back. Open Review one person or a shorter excerpt, highlight the first two sentences, and analyse the selection. Include all relevant corrections and denials. The file is not edited.
4. Long-report.txt exercises windowing. The repeated filler is a software test only.

## Final comparison

After development, 35 additional short fictional reports were written separately from the generator. They contain 10 English, 9 Marathi, 8 Hindi, 4 Romanised Marathi and 4 Romanised Hindi narratives. The same developer authored and labelled them, so they do not constitute independent validation. Both versions received identical text. This is a narrow test of 18 recruiter links and 34 age links. Entries with no named subject, uncertain attribution or a denial have no positive recruiter label. A link must exactly match the reported person, relation and normalized target. A wrong prediction can be both a false positive and a missed gold link. Withholding a correct link counts as a miss. Scores are micro-averaged.

| Target | Engine | Correct | False positives | Misses | Precision | Recall | F1 |
|---|---|---:|---:|---:|---:|---:|---:|
| Recruiter | V0.2 | 2 | 5 | 16 | 28.6% | 11.1% | 16.0% |
| Recruiter | V0.3 | 10 | 1 | 8 | 90.9% | 55.6% | 69.0% |
| Age and recruiter | V0.2 | 17 | 5 | 35 | 77.3% | 32.7% | 45.9% |
| Age and recruiter | V0.3 | 25 | 1 | 27 | 96.2% | 48.1% | 64.1% |

Five false positives fell to one on this set. The absolute count is small. Of the 13 ordinary positive examples, V0.3 recovered 10. The 17 explicitly negative cases had two false recruiter proposals with V0.2 and one with V0.3. V0.3 missed both links in the two multiple-person cases and all three deliberately corrupted names. These OCR tests use injected character substitutions in text. They do not measure scan recognition. No automatic spelling repairs were attempted. The four positive Romanised cases were all recovered but are a tiny sample with capitalized names.

The remaining false positive was case 15 in final_audit.json. The Marathi wording “भरती केली असावी असे वाटते” expresses conjecture. After evaluation the dashboard added a document-wide speculative-language filter. The sample was retested successfully in the browser. Metrics above remain those of the frozen extraction logic before that extra safeguard. The additional filter can also suppress valid proposals in other sentences. This version has no fresh performance estimate for the extra filter.

## Development comparisons

The original 90 templated narratives were examined during development. They cover recruiter, vehicle, journey date, age, home, origin and destination. V0.2 correctly proposed 343 of 540 links with four errors, F1 77.3%. V0.3 correctly proposed 387 with no errors, F1 83.5%. V0.3 recognized all 72 recruiter links on these repetitive forms versus 28 for V0.2. The 315 correct non-recruiter links did not increase. These results are regression tests, unsuitable for estimating reliability in the field.

A separate 40-case diagnostic set informed the Romanised name boundary correction. Its files are named fresh_audit.json and fresh_metrics.json. They contain the revised results. Do not combine any of these sets. final_metrics.json and final_audit.json contain the 35-case comparison above.

## How the model works

The frozen XLM-R encoder and original V0.2 heads are reused. A new six-class head processes adjacent word pairs and pooled sentence context. Training used 510 synthetic short sentences across five language/script groups and 2,450 candidate pairs, including 1,940 background pairs. It was trained for 16 epochs on CPU. Role cues, exclusion rules, a Romanised capitalization fallback, and ambiguity checks contribute to decisions. This is a hybrid system. Its scores are not calibrated probabilities.

The recruiter edge requires a unique reported person and a unique candidate in the same model window. Other edges retain the V0.2 relationship classifier with additional subject, value and assertion checks. The model handles short two-word names best. It can miss single names, compound surnames, indirect language, corrections and references spanning sentences. More than one plausible subject triggers review when detected. The system does not reliably resolve every multi-person document. Long narratives split into windows of at most 510 word pieces plus special tokens, with an overall 9,000-piece limit. Review source text and identifiers manually. Use synthetic adult data only.

## Reproduction

The archive requires the existing local SETU project, XLM-R weights, V0.2 heads, dependencies and document readers. From SETU-Dashboard run the following commands in order. Re-training replaces the V0.3 head. The evaluations use fir3.infer. Browser checks exercise the additional display filter.

    python fir3_train.py
    python fir3_eval.py
    python fir3_eval.py fresh
    python fir3_final.py
    python build.py
    python verify_v3.py

The last step requires the updated local server, Chrome and the project's Playwright environment. No official FIRs were used.
