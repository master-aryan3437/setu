# SETU FIR Extraction V0.2 | Narrative benchmark

Use only fictional adult reports. This is a local demonstration of information extraction. It has no access to police records.

## Demo

Open the live dashboard and select New complaint → V0.2 · Narrative (XLM-R). Select the language and upload narrative-mr.txt, narrative-hi.txt or narrative-en.txt. Compare the results with the original paragraph. Expand Entity roles and Compare V0.1. The person in a report may differ from the informant. Recruiter names stay in review and never populate the graph token automatically. Where needed, copy an appropriate statement manually for the evidence classifier. Use V0.1 for labelled forms.

## Results on fresh synthetic text

90 single-subject reports, 30 per language, two new paragraph patterns per language, with shuffled clauses, omitted facts and new first names. They follow the same conventions as the training generator. Each item includes a subject and an informant. Some also contain a witness or excluded person. The set has no subject-free or multi-subject controls. No OCR was included. A small range of repeated patterns means these figures cannot establish real FIR accuracy.

| Exact micro metric | TP | FP | FN | Precision | Recall | F1 |
|---|---:|---:|---:|---:|---:|---:|
| V0.1 shared fields |249|0|471|100.0%|34.6%|51.4%|
| V0.2 shared fields |478|3|242|99.4%|66.4%|79.6%|
| V0.1 implied links |189|0|351|100.0%|35.0%|51.9%|
| V0.2 proposed links |343|4|197|98.8%|63.5%|77.3%|
| V0.2 coarse entity spans |960|6|12|99.4%|98.8%|99.1%|
| V0.2 exact role spans |821|145|151|85.0%|84.5%|84.7%|

| Language | Field F1 V0.1 → V0.2 | Link F1 V0.1 → V0.2 |
|---|---:|---:|
| English |55.9% → 88.2%|51.9% → 84.0%|
| Marathi |49.1% → 74.9%|51.9% → 73.8%|
| Hindi |49.1% → 74.7%|51.9% → 73.7%|

V0.1 has no explicit entity spans or relation head. We joined given and family names and interpreted populated attributes in the same record as links to that subject. An exact triple requires the full subject, role and normalized value. The fields are subject, reporting district, age, home, origin, destination, journey date, vehicle and recruiter. Links exclude subject and reporting district. Counts describe extracted suggestions before human review. Dates use ISO, districts map to the existing 16 labels and ages use ASCII digits. Coarse spans require both boundaries and type. Role spans require both boundaries and the specific role. These are separate from normalized field scores.

V0.2 missed 44 of 72 recruiters and returned two incorrect recruiters. One wrong subject also propagated to links. Inspect audit.json at zero-based rows 23, 35 and 59. The vehicle, date and route recall remain limited. No score is a finding of wrongdoing.

## Implementation and reproducibility

The local model reuses the first 11 frozen XLM-RoBERTa base blocks. Word-level pieces are pooled and passed through a neighbouring-word BIO classifier. It assigns coarse types and roles jointly. Adjacent person spans are merged and role cues, district checks and ambiguity rules refine the output. A second classifier scores pairs of pooled mentions for seven relations plus no relation. Training uses gold spans, while evaluation uses predicted spans. The role and relation must agree, with one subject of two to three words and one target for that role. The score cutoff of 0.40 was chosen on development F1. The scores are uncalibrated. Both classifiers were trained for 14 epochs. The transformer weights were frozen.

The development pipeline used 300 training reports, 54 validation reports and 90 initial diagnostic reports. Name-splitting errors on the diagnostic reports motivated the merge and context rules. Those 90 reports are excluded from the table. The final 90 are from fir_holdout.py. Results for final evaluation are in holdout_metrics.json and audit.json. Earlier diagnostics are in metrics.json. Do not pool them.

On this laptop run these scripts in order from SETU-Dashboard using Python. The bundle depends on the existing SETU workspace, encoder weights and libraries.

1. fir_corpus.py generates the initial annotated reports.
2. fir_model.py generates frozen features.
3. fir_heads.py trains the two heads.
4. fir_eval.py scores development and diagnostic reports.
5. fir_holdout.py generates the final evaluation set and scores both versions.
6. verify_narrative.py tests the running dashboard with Chrome and the three example uploads.

Keep excerpts below 512 subword tokens including special tokens and 5,000 characters. Longer reports require selecting a passage. The models do not resolve multiple victims, coreference across pages, or all possible job roles. Labels for unsupported entities, unrecognised districts and missing statements require manual review. A single upload can contain identifying details, so never use genuine FIRs in this prototype.
