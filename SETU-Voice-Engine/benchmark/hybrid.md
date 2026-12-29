# V0.4 paired decoder audit

Reference cue counts are lexical checks. Either counts a cue in one or both drafts, before human review. A warning does not restore the cue.

|Group|Negative clips|V0.3 exact|Either exact|New cues flagged|Both miss|Cue conflicts on affirmatives|Any review alert|
|---|---:|---:|---:|---:|---:|---:|---:|
|mr|5|2|2|0|3|0/5|4/10|
|hi|5|3|4|1|1|0/5|3/10|
|mixed mr|2|0|0|0|2|0/2|2/4|
|mixed hi|2|0|2|2|0|0/2|4/4|

Replays saved V0.3 padded outputs and Whisper Medium (Marathi with language hint, Hindi plain) on the same file hashes. All recordings are synthetic, with artificial English splices for mixed clips. The comparison does not use reference text. References are only used by the scorer. The editable draft remains V0.3, so automatic WER and exact cue retention are unchanged. No human correction rate is estimated.