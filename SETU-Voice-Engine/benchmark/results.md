# Matched synthetic clips

|Engine|Language|Clips|WER %|CER %|Any cue|Reference cue|Cue on affirmative|Exact terms|Empty|Median seconds|
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|V0.1 Small|mr|10|108.9|97.9|0/5|0/5|0/5|0/8|0|7.21|
|V0.1 Small|hi|10|87.3|36.3|0/5|0/5|0/5|0/8|0|5.61|
|V0.2 Small|mr|10|101.8|39.7|0/5|0/5|0/5|0/8|0|9.1|
|V0.2 Small|hi|10|93.7|58.0|0/5|0/5|0/5|0/8|0|8.44|
|V0.2 Medium + hint|mr|10|92.9|38.0|0/5|0/5|0/5|0/8|0|12.87|
|V0.2 Medium + hint|hi|10|63.5|27.9|4/5|4/5|0/5|2/8|0|13.23|
|V0.2 Medium plain|mr|10|92.9|212.0|0/5|0/5|0/5|0/8|0|12.78|
|V0.2 Medium plain|hi|10|50.8|21.7|4/5|4/5|0/5|3/8|0|12.14|
|V0.3 IndicConformer|mr|10|60.7|47.1|3/5|2/5|0/5|0/8|1|0.12|
|V0.3 IndicConformer|hi|10|44.4|28.3|1/5|1/5|0/5|4/8|0|0.17|
|V0.3 + silence padding|mr|10|57.1|41.7|3/5|2/5|0/5|1/8|0|0.15|
|V0.3 + silence padding|hi|10|41.3|22.6|3/5|3/5|0/5|4/8|0|0.17|

NFC, lowercase, punctuation removed. Corpus edit distance divided by reference units. CER excludes spaces and counts Unicode code points. WER can exceed 100%. Exact terms include district forms, names and a borrowed word. Latency excludes model loading and includes concurrent CPU load.

A retained cue is a lexical check only. Wrong verbs, subjects or scope can still reverse meaning. Single eSpeak voice per language, five minimal pairs each, explicit language selection. These results cannot establish accuracy on human speech.
