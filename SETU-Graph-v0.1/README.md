# SETU Knowledge Graph V0.1

Open SETU-Graph.html locally. Choose a filter, expand the group overview and select a direct agency link. The diagram shows observed shared resources. Dashed connections are discounted because more than five agencies used that resource. The three quoted reports are one qualifying example. Expand report details for proposed duplicate links. Reveal the simulation answer only after making your assessment. All IDs are synthetic. There are no live police records, external calls, identity merges or messages to agencies.

## What the graph measured

Four separate synthetic datasets contain 1,971 reports, 345 agency tokens and 48 planted groups of two or three agencies. Shared resources, reporting errors, duplicate statements and missing information occur in both network and control scenarios. The simulation labels a group as a network before generating its statements. Coordinated exploitation is more common in planted groups by design. These are demonstration labels, not legal findings. Each simulation is independent and no resources link different simulations.

The original 608 reports also have a graph, with 319 proposed person links, 411 proposed journey links and 32 direct agency proposals. They have no network membership labels. They are excluded from performance calculations.

| Benchmark method | Correct direct links | Incorrect links | Missed links | Precision | Recall | Legitimate agencies involved |
|---|---:|---:|---:|---:|---:|---:|
| Any shared resource | 90 | 2,936 | 0 | 2.97% | 100% | 173 / 173 |
| Two resource types with frequency cap | 71 | 122 | 19 | 36.79% | 78.89% | 112 / 173 |
| Add evidence and time checks without duplicate discounting | 57 | 9 | 33 | 86.36% | 63.33% | 3 / 173 |
| Full graph | 54 | 8 | 36 | 87.10% | 60.00% | 3 / 173 |

The final link F1 is 71.05%. The evidence and time checks together accounted for most of the false-link reduction after structural filtering. Discounting duplicates removed one incorrect link and three correct ones. It reduced F1 relative to that intermediate method. This needs further study. Every method is a rule comparison on the same scenarios, not a field benchmark.

At least one correct direct link appeared in 34 of 48 planted networks. Twenty-five had exactly the right agency membership as a connected component, including no outsiders. Nine more were at least partially located and 14 were missed. This does not mean every pair inside a component has supporting evidence. There were 39 proposed components and seven included agencies that did not belong together in one planted network. Of 36 missed direct links, 19 lacked qualifying shared resources and 17 failed the later criteria.

## Legitimate contractors and difficult controls

Of 173 agencies designated legitimate, none of 59 routine agencies, one of 58 busy shared-infrastructure agencies and two of 56 denial-heavy agencies were implicated in a proposal. The observed rate is 1.73%. The simulation separately models 55 agencies in groups with an isolated coercion episode, without a coordinated network. Ten of those agencies were flagged. Including that distinct control population gives 13 of 228 non-network agencies flagged (5.70%). The sample is deliberately enriched for networks. Do not extrapolate these rates to Maharashtra.

Every incorrect link involving a legitimate agency relied on the English denial “No one kept us inside after the shift ended.” V1.0 treated it as affirmed movement restriction. A retrospective diagnostic excluded all 14 occurrences from supporting reports and repeated the qualification check. Three erroneous links disappeared, five remained and the 54 true links stayed. This is an error investigation, not a corrected benchmark. The deployed scorer has no exception for that wording. Review denials, report sources and the role of each organization before drawing conclusions. Shared facilities and transport alone indicate no wrongdoing.

## Implementation

The directed multigraph contains reports, districts, agency tokens, recruiters, vehicles, worksites, pickups and indicator nodes. Each report retains the quote, date, predicted assertion and model labels. V0.2 person standard and journey priority edges are explicitly marked proposed. Their undirected connected components provide temporary duplicate buckets. V1.0 high-recall labels are cached on 75 fictional statements across English, Marathi and Hindi, plus 18 original quote templates. No model was retrained. A report mentioning an agency does not prove that agency was responsible. A person may appear in multiple reports or relay a common source. Predicted distinct identities do not prove independent testimony.

Two agencies need at least two shared resource types among recruiter, worksite, vehicle and pickup. Resources used by more than five agencies in that dataset do not count. A qualifying example requires three reports from at least two reporting districts, three different estimated person buckets and affirmed or mixed exploitation indicators. A report on each side must indicate forced work, debt coercion, movement restriction, threat or physical abuse. These two reports must fall in separate estimated journeys, 5–120 days apart. Both are needed. This is a prototype heuristic, not a statutory or empirically validated threshold. Components use direct qualifying edges only. They do not propagate allegations. Unlinked cases can still need urgent individual attention.

Important limits include the small repeated phrase bank, correlated translations, mostly clean agency tokens, planted resource reuse, the assumption that agency members of a synthetic group belong together, missing actors and possible transitive duplicate errors. Broader paraphrases, varying prevalence, contradictory accounts and reviewer-verified source independence should be tested on an independent benchmark. No precision or recall on actual trafficking cases is established.

## Files and reproduction

The HTML, audit.csv, metrics.json and graph JSON files work without the model folders. The graph exports use NetworkX node-link JSON with edges under the edges key. links files contain review evidence, components and comparison methods. audit.csv includes benchmark suggestions, missed positives and selected controls. Simulation truth is deliberately separate from graph inputs.

To rebuild in the existing project, retain the sibling SETU-Matching, SETU-Matching-v0.2, SETU-Evidence-Engine-V1.0 and the current Python libraries including NetworkX 3.7 and XGBoost 3.5.0. The ZIP excludes these external dependencies. Run the following in this folder.

1. python simulate.py recreates the four report and truth datasets using fixed seeds.
2. python score.py refreshes the frozen evidence outputs. Skip this if using scores.json.
3. python graph.py verifies matcher hashes and builds all five graphs without loading truth.
4. python evaluate.py scores hidden memberships. python check.py runs the retrospective diagnostic.
5. python package.py checks supporting report references and builds the viewer and archive.

These commands rewrite generated files in this version. Use the original frozen engines only with trusted local model files.
