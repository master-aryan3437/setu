# SETU Knowledge Graph V0.2

Open SETU-Graph-v02.html offline. Start with Final 24 simulations. Compare recovered links, incorrect proposals, missed links and secondary candidates. Filters with no cases disappear. The four tiles compare V0.1 with primary review. An evidence sample contains three reports. Expand the agencies to inspect additional statements. The simulation answer is visible for auditing. The viewer cannot determine whether a person or organization committed an offence.

## Final evaluation

The last 24 simulations comprise 11,421 reports and 288 planted agency groups. Rules for both queues were fixed before generating them. Both versions use identical reports and the same Evidence Engine V1.0 and Matching V0.2 outputs. These are synthetic, correlated cases from one generator. Counts describe this benchmark only.

| Measure | V0.1 | V0.2 primary | V0.2 both queues |
|---|---:|---:|---:|
| Groups with at least one correct direct link | 214 / 288 | 224 / 288 | 250 / 288 |
| Network detection | 74.31% | 77.78% | 86.81% |
| Exact groups without missing members or outsiders | 177 | 187 | 235 |
| Correct direct links | 322 | 333 | 399 |
| Incorrect direct links | 24 | 4 | 9 |
| Missed direct links | 174 | 163 | 97 |
| Direct link precision | 93.06% | 98.81% | 97.79% |
| Direct link recall | 64.92% | 67.14% | 80.44% |
| Direct link F1 | 76.48% | 79.95% | 88.27% |
| Legitimate agencies in proposals | 6 / 996 | 0 / 996 | 3 / 996 |
| Agencies from isolated-incident groups in proposals | 14 / 337 | 1 / 337 | 6 / 337 |
| Components containing unrelated agencies | 18 | 4 | 7 |

Both queues includes primary. The secondary queue adds 71 links for human checking, 66 correct and 5 incorrect in this simulation. Primary review minimizes unnecessary escalation. Examine secondary leads separately for recall. An isolated complaint remains independently reviewable. No agencies are merged and a group does not imply that every possible internal link is supported.

| Eight simulations per row | V0.1 detected | Primary detected | Both detected | Legitimate flagged in same order | Isolated flagged in same order |
|---|---:|---:|---:|---|---|
| Familiar phrases | 74 | 86 | 90 | 4 / 0 / 2 | 7 / 0 / 5 |
| Alternate phrases | 66 | 69 | 79 | 2 / 0 / 0 | 3 / 1 / 1 |
| Alternate phrases and noisy sectors | 74 | 69 | 81 | 0 / 0 / 1 | 4 / 0 / 0 |

Each row contains 96 planted groups. Primary detection fell below V0.1 in the noisy-sector set. Combining queues improved detection there while flagging one legitimate agency. The sets have different seeds. Do not attribute every difference to wording or noise. Zero observed alerts is not evidence of zero risk. Counts of flagged agencies are unique within each simulation and summed across simulations, not the number of individual offences.

## How it works

1. Rebuild from observation edges, the frozen model's evidence flags and proposed person and journey matches. Remove all earlier network proposals before scoring. Preserve quotes and dates for inspection. No model retraining.
2. Withhold question, uncertainty and possible denial passages from network support. This lightweight English, Marathi and Hindi text screen supplements the assertion model. It can incorrectly suppress mixed reports and does not resolve scope. Conflicting sources are not automatically adjudicated.
3. Estimate distinct sources with proposed person buckets and repeated normalized text in a journey. These are proxies for independence, not verified witnesses. Preserve the reported claims and suppress repeat counting only for scoring.
4. Score each shared resource by its type weight times the square root of two divided by the number of agencies using it. Keep the largest contribution per type. Recruiter, worksite, vehicle and pickup weights are 1.15, 1.05, 0.90 and 0.65. Weighted Louvain communities provide limited context. Neither indirect membership nor a shared contractor alone creates an alert.
5. Require three estimated sources from two or more reporting districts with an evidence-bearing report on each side, at least one core indicator and repeat activity on one side across distinct estimated journeys separated by 5–120 days. All three dates must fall within 120 days. Compare district overlap, sector agreement and time proximity. Review requires a closest trip gap no greater than 35 days, a minimum resource contribution of 0.65, a total of at least 4.25 and additional safeguards for weak overlap. See network.py for the exact evidence, time, resource and context checks. The score is an experimental rule weight.
6. Route proposals with at least two retained source buckets per agency to primary review. Remaining proposals go to secondary review. Sources beyond the three-report illustration may support this rule. Review graphs contain all source IDs. Never treat these scores as proof of coordinated exploitation.

## Development record and limitations

Runs 1–4 repeat V0.1's original benchmark. Primary detected 44 versus 34 networks and recovered 39 versus 25 exactly. Both queues found 46 and recovered 45 exactly. These are development numbers. An early permissive rule merged unrelated networks and produced 112 incorrect links in those runs. The final version adds stricter geography, recurrence and corroboration checks.

Runs 5–12 were additional development cases. Runs 13–24 evaluated the locked weighted model. Legitimate alerts rose from one to two, prompting a resource-dependent safeguard. On runs 25–36 that safeguard failed to reduce the six legitimate alerts, compared with one for V0.1. These two sets informed the final two-source rule. Runs 37–60 are the final comparison. The same alternate phrase bank was used during development. The generator reuses templates, has two or three agencies per planted network, concentrates recurring events in a small geographic zone, and usually shares a sector within a group. This makes some connections unusually easy. No field accuracy or legal determination can be inferred.

## Files and reproduction

- summary.json contains totals. Keys v1, v2, safe and primary denote baseline, both queues, discarded experimental safeguard and primary only. Use final for final scores. The earlier metrics.json and audit.csv cover only runs 1–24.
- links_audit.csv covers all 60 runs and the union of true links and proposals. review_graphs.zip has 60 labeled-run graphs without truth labels plus the original 608-report graph. Its review links have queue and source_reports fields. The 608 original reports do not have network-level truth and are excluded from every metric.
- The offline viewer and exports need no Python environment. To regenerate in the existing workspace keep sibling matching, frozen evidence and V0.1 graph folders and their installed dependencies. The distribution omits the model weights and intermediate caches. Extract separately. With the original workspace in place, run prepare.py, safeguard.py, queues.py, network.py, compare.py, summary.py and package.py in this folder using Python. The scripts check hashes for the frozen rules. Regeneration replaces V0.2 outputs. Avoid editing V0.1 or scoring scripts for a benchmark replay.

