# SETU Evidence 7K • v0.1

A synthetic multilingual corpus for learning to recognise **reported circumstances** in short worker statements, complaint excerpts and follow-up notes. All text is fictional. No police data, real complainant records, paid API, model download or GPU was used. This is not a corpus of 7,000 real FIRs or 7,000 independent incidents.

## Files

- `data/train.jsonl`, `data/validation.jsonl` and `data/test.jsonl` contain 4,900, 1,050 and 1,050 rows. Each line is a complete UTF-8 JSON object. Preserve these partitions.
- `data/all.csv` is a combined spreadsheet-friendly view. Filter by split. Use JSONL for exact offsets and loss masks.
- `data/label_order.json` defines the order of the 12 outputs.
- `data/checks.json` contains the measured distribution of labels, claim annotations, languages, modes, ignored targets and pattern counts. `data/sha256.txt` fingerprints the generated training files.
- `data/review_queue.csv` is a stratified checklist of 809 examples. It covers every available pattern and language pairing, including all 162 base patterns in each core language. It is deliberately selected for coverage and cannot estimate the population error rate. Copy before editing.

## Composition

Each of 2,000 scenario families has an English, Marathi and Hindi rendering. Half also have a fourth version. The additional 1,000 comprise 300 Romanised Marathi, 200 Romanised Hindi, 300 Marathi-English and 200 Hindi-English passages. Mixed examples switch between a reporting frame and another language. Informal Roman spelling varies. These examples do not cover all forms of spontaneous code mixing.

The generator combines 120 parallel evidence and counterstatement patterns with 12 questions, 30 background patterns, reporting frames, brief context sentences and controlled lexical variants. A row can contain two reports of circumstances from the same speaker. These examples use authored phrases and deterministic composition. The 2,000 family IDs distinguish generated variants, not 2,000 independently sourced stories. Repeated phrases inside a split are expected. Some background and attribution wording recurs across splits. No base claim pattern or exact normalised claim sentence crosses the three splits. This protection does not eliminate semantic similarity or template bias.

## Training contract

Use **only text as model input**. The ID, family, source, mode, pattern IDs, text spans, labels and mask encode target information or experimental design. Never concatenate them with the input. Keep all renderings of one family together. Fit preprocessing and classifiers on train, select thresholds on validation, and reserve test for final evaluation.

- `labels[i]=1` means the statement presents the circumstance as reported. This does not confirm truth, guilt or trafficking. Zero means the row has no affirmative annotation for that category. It does not prove safety.
- `loss_mask[i]=0` means ignore the corresponding target during training AND scoring. These cells cover questions and uncertain retellings. A zero in a masked cell is a placeholder. Use an elementwise loss, multiply by the mask, sum, and divide by the number of unmasked cells. For independent sklearn classifiers, keep only rows with mask 1 for that classifier.
- `claims` gives the authored evidence clauses. Python Unicode offsets are zero-based and end-exclusive. Check `text[start:end] == quote` on the original string before changing case or normalising Unicode. Spans are complete clauses, not minimal tokens. The surrounding attribution supplies context for uncertainty. No separate time labels or verified legal findings are provided.
- `source` describes the reporting frame. FIRST_PERSON means direct account, SECOND_HAND means attributed or forwarded information and QUESTIONER marks a query. A direct account may refer to a relative. Source is separate from assertion.
- AFFIRMED means stated by a source, including a second-hand report. NEGATED includes explicit denials and counterstatements such as being paid in full. UNCERTAIN means the narrator expresses doubt about a relayed claim. QUESTION asks about a circumstance without asserting it. An actual request phrased as a question can be an AFFIRMED assistance request.
- All debt-coercion examples here describe compulsory work and receive both DEBT_COERCION and FORCED_WORK when affirmed. Multiple labels can share one span. A report of lost contact alone stays background. An advance, migration, common employer or group travel alone also stays background.
- One input represents a synthetic excerpt. Do not infer incident links or person identities from a shared family, label or wording. This corpus does not train the person or incident matching models.

## Label guide

| Label | Intended target |
|---|---|
| DECEPTION | A specific account of promised terms differing materially from what happened. Intent remains unknown. |
| MOVEMENT_RESTRICTION | Reported refusal to allow departure or physical confinement. |
| ISOLATION | Interference with visits or access to other people. |
| THREAT | Threats or intentional intimidation. |
| PHYSICAL_ABUSE | Reported physical mistreatment. Accidental injury alone is background. |
| DOCUMENT_RETENTION | Reported involuntary loss of access to original documents. |
| WAGE_WITHHOLDING | Earned wages reported unpaid or held back. Intent and coercion require separate assessment. |
| DEBT_COERCION | Reported compulsion to work tied to debt or an advance. |
| ABUSIVE_CONDITIONS | Specific reported deprivation or unsafe accommodation. |
| FORCED_WORK | A statement that work was imposed against the speaker's will. |
| COMMUNICATION_RESTRICTION | Human interference with contact. A dead battery or missed call alone is insufficient. |
| ASSISTANCE_REQUEST | Request for assistance, including a reported request. It does not by itself establish exploitation. |

## Review before making performance claims

Labels are programmatic and have not been independently verified by native speakers or practitioners. The mechanical validator checks consistency and offsets, not factual meaning. The reporting frames for uncertainty and questions can be shortcuts. Check for secondary meanings, grammatical variation, regional wording, assertion scope, speaker ambiguity and realistic mixed-language use. A target may be missed if a clause implies an additional circumstance. No evidence category is an emergency triage decision.

1. Have reviewers use copies of the queue. Record KEEP, FIX, REJECT or UNCERTAIN under decision. Note corrected labels, attribution or text and the reason. For blind review, hide the existing labels and assertions. Keep test review separate from model tuning.
2. Reconcile disagreements. Inspect all variants of corrected patterns. The queue is a checklist, not an automatic override. Keep corrections separate from generated originals and version any adjudicated release.
3. Use a separate random family sample to measure annotation error. Report counts by language and label. Commission fresh, independently written passages for a credible generalisation test. Do not claim field accuracy from synthetic scores.

## Reproduction

Python 3.14 standard library, tested on Windows. From this folder, run `python generate.py` then `python verify.py` in a fresh copy. The generator replaces the dataset in that copy. The checker preserves an existing review queue to protect reviewer edits. To regenerate a queue after changing the bank, work in a fresh folder. Do not run with Python optimisation flags, which disable assertions.

The five columns of phrases.txt and contexts.txt are English, Marathi, Hindi, Romanised Marathi and Romanised Hindi. Each label block has 10 numbered entries starting at zero. Indices 0, 1, 2 and 5 are reserved for training, 3, 6 and 7 for validation, and 4, 8 and 9 for testing. Entries 5, 7 and 9 are counterstatements. Preserve these roles when extending the bank. Repeated frames and low lexical diversity are limitations of this first version.
