# V0.6 paired audio audit

|Group|N|Shared draft WER|Filtered WER|V0.5 / V0.6 count coverage|Any alerts V0.5 / V0.6|
|---|---:|---:|---:|---:|---:|
|original mr|10|15.7%|15.2%|6/6 → 6/6|7 → 7|
|noisy mr|10|19.2%|20.7%|6/6 → 6/6|8 → 8|
|original hi|10|9.3%|9.3%|6/6 → 6/6|2 → 4|
|noisy hi|10|13.9%|12.7%|6/6 → 6/6|4 → 5|
|conversation variant|5|48.0%|45.3%|5/5 → 5/5|5 → 5|
|conversation standard|4|19.7%|19.7%|4/4 → 4/4|4 → 4|
|conversation control|4|29.5%|27.3%|no target|0 → 2|

Each version starts with the same unfiltered draft. Filtered WER measures the extra reading alone. Count coverage means at least one reading has the same number of recognized candidate negatives as the reference. Excludes standalone न and ना. Counts cannot prove meaning or scope. Alerts measure workload, not accuracy.

Google FLEURS dev (20 human readings, also mixed with deterministic 5 dB fan-like or varying hiss noise); WhissleAI Marathi IndicVoices tagged transcripts (13 selected conversation-tagged clips, not district-labelled, possible role play). CC BY 4.0. IDs, derivation and limitations in README.

Reference-text rule check only: on five selected variant transcripts, the candidate negative count matched the reference lexicon in 0/5 under V0.5 and 5/5 under V0.6. The new lexicon was designed using these forms. This is a regression check rather than a held-out recognition test.
- conversation: 185 reference words, 62 shared errors, 59 filtered errors.
- noisy: 457 reference words, 74 shared errors, 74 filtered errors.
- original: 457 reference words, 55 shared errors, 54 filtered errors.