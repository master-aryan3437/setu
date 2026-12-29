# V0.5 natural read speech audit

Google FLEURS dev • CC BY 4.0 • 10 distinct sentences per language. Six with a target cue and four controls.

|Language|Version|Draft WER|Reference cue in draft|Draft cue recognized|Tracked cue in either / any|Pair cue differences flagged|Negation alerts on controls|Any alert|
|---|---|---|---|---|---|---|---|---|
|mr|V0.4|15.7%|6/6|4/6|4/6|3/5|0/4|6/10|
|mr|V0.5|15.7%|6/6|6/6|6/6|5/5|0/4|7/10|
|hi|V0.4|9.3%|6/6|6/6|6/6|none present|0/4|2/10|
|hi|V0.5|9.3%|6/6|6/6|6/6|none present|0/4|2/10|

Pair differences compare the ordered target word sequences from the two shared decoders. This is lexical rule coverage, not independent semantic adjudication. Controls lack the selected words and need not be semantically affirmative. Extra alerts may be errors. Neither the original transcript nor a final user correction is inferred from the alerts. WER uses the same padded draft. The third pass is correlated with the first. No training or police records were used.

Source: [Google FLEURS](https://huggingface.co/datasets/google/fleurs/tree/70bb2e84b976b7e960aa89f1c648e09c59f894dd) by Conneau et al., [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Selected dev WAVs are unchanged. Text is normalized for scoring.

The Marathi draft already contained नसते and नका. V0.5 identified those forms and flagged the different Whisper reading. In Hindi, clip 1546 included a न versus ना difference that both versions flagged. It is outside the narrower target vocabulary used for the pair metric. No automatic reconstruction or consequential decision was made.

Target vocabulary: नका, नको, नये, नव्हता, नव्हती, नव्हते, नव्हत्या, नसतात, नसते, नसतो, नहीं, नाही, नाहीत. One matching target per clip counts as a hit. This does not establish the scope or meaning of a denial.