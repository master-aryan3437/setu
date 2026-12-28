# SETU · Cross-district matching prototype 0.1

Open **SETU-Review.html** locally. Start with Both suggested, compare the fields, then reveal the fictional answer. Try Incident only for co-travellers and Person only for repeat journeys. False suggestions and Missed links expose errors. A pair can appear in both queues if the two tasks fail in opposite ways. No records merge and no alert is sent. The viewer is a precomputed demonstration. The synthetic truth is embedded for learning.

The prototype uses 2,766 fictional adult records across 16 Maharashtra reporting districts. The records are brief FIR-style summaries, missing reports, found-person notes, witness statements and follow-ups. They are not official forms. All SIM codes are invented. No live police data or external service is used.

## Two decisions

- Person matching compares given name, surname, age, relative name, home district, mark and household token. Devanagari names use a small dictionary from the generator. Sequence similarity handles some alternate spellings. This closed vocabulary makes the test easier than unrestricted names.
- Incident matching means the same journey or episode. It compares date, origin, destination, pickup, worksite, vehicle, agency and sector. A later trip can be a distinct incident for the same person. Shared trips are possible for different people. Neither task establishes a trafficking network.

The two logistic regression models use separate structured fields. Scores are uncalibrated ranking signals. At least two supporting fields are required. Missing values give zero support and zero conflict. Scores, contact matches and review flags must never be interpreted as proof. The tool does not extract the structured fields from raw FIRs.

## Evaluation

The 400 scenario groups include household sharing, lookalikes, repeat trips, co-travellers, routine hiring, inaccurate observations and missing information. Groups, true identities and event IDs are disjoint between splits. The generator reuses names, locations and templates. data/truth.jsonl is for training labels and evaluation only. No true IDs, narrative templates, filing district, record type or evidence predictions enter either score. Filing district restricts candidate generation to different districts.

Training uses 1,675 reports and 37,231 pairs comprising all within-group cross-district pairs and a 2.5% sample of other pairs. On 483 validation reports, thresholds maximize pairwise F1 over all 108,847 cross-district pairs. Testing uses all 172,782 cross-district pairs from 608 reports. Only 320 person pairs and 447 episode pairs were true matches.

| Task | True links found | Incorrect suggestions | Missed | Precision | Recall | F1 | Simple rule F1 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Person | 244 | 202 | 76 | 54.71% | 76.25% | 63.71% | 28.61% |
| Incident | 313 | 113 | 134 | 73.47% | 70.02% | 71.71% | 21.29% |

The comparison rules require equal normalized given name and surname, or equal agency and vehicle tokens. Of 293 different-person pairs on the same journey, four triggered incorrect identity suggestions. Of 166 same-person pairs on different journeys, 32 triggered incorrect episode suggestions. In 632 ordinary shared-agency pairs there were 19 false person and 12 false incident suggestions. Review.csv lists task-level alerts. Audit.json includes the union of alerted pairs and true links. Metrics.json contains subgroup counts. Use this as a synthetic development benchmark only. The small name pool, repeatable scenario structure, artificial errors and 18 repeated quotation templates do not measure real-world performance.

## Reproduce locally

Use the current workspace Python environment with NumPy and scikit-learn. Run commands in SETU-Matching.

- `python query.py SIM-CEB5FB9F8358` compares one test report with every other reporting district. It reads the saved models without the truth file.
- `python generate.py` rebuilds the seeded data. `python match.py` fits and tests both models. Rebuilding overwrites derived outputs, including review.csv.
- `python evidence_demo.py` scores 18 distinct fictional quotes with the sibling SETU-Evidence-Engine-V1.0 release, using its high-recall setting. Evidence is displayed separately. Precomputed results are included for offline use.
- `python package.py` verifies saved pair scores and the single-field guard, then recreates the viewer and ZIP. review.html is the source template. Open SETU-Review.html for the working viewer.

The frozen V1.0 inference folder is separate from this ZIP. Run `python SETU-Evidence-Engine-V1.0/evidence.py --check` from the project root. The snapshot shares installed libraries with the workspace. Its manifest SHA-256 is 95071195b1ce160deb8c5922118a61d2d070592416e4a390a1aa8177bad23eb7. The included freeze.py is an archival build script and refuses to overwrite an existing release.

