# SETU Voice Intelligence Engine V0.6

Use fictional adult examples only, with permission. This prototype has no police integration. Do not rely on the output for decisions about people.

## V0.6 speech variation and noise

Run setup.cmd and .venv/Scripts/python.exe download_medium.py. Open Start SETU Voice.cmd (separate register on 8780). Choose V0.6 and explicitly select Marathi or Hindi. The original audio is used for review. A local 16 kHz spectral mask estimates stationary noise from the lower fifth of frame powers with overlapping 32 ms windows. A fourth transcript uses this filtered audio. The other three readings and editable draft match V0.5. Filtering may remove speech. Three readings use the same Indic model and are not independent votes.

V0.6 checks possible colloquial negative words including नाई and नाय, repeated words and potential corrections. These are lexical heuristics. ना and न require contextual review and are excluded from the numeric V0.6 listening check. The software does not infer speaker origin or identify a dialect. Keep the meaning of hesitations and corrections, and hold any ambiguous passage.

- [V0.6 results](natural/v6-results.md) and [local audio review](natural/local/v6.html).
- [Google FLEURS](https://huggingface.co/datasets/google/fleurs) dev supplied 20 read clips. Each has one deterministic 5 dB additive noise mixture. Even manifest indices use simulated fan and low frequency hum. Odd indices use varying hiss and a tone. SNR is based on the complete waveform. No real field noise was measured.
- [WhissleAI Marathi tagged IndicVoices](https://huggingface.co/datasets/WhissleAI/indicvoices_mr_tagged_transcripts/tree/3737a4e2456fcc40cd65f8da42ca2ed97770aa69) metadata is inconsistent. The card says Hindi, while selected text and speech are Marathi. Use only as exploratory conversation examples. Select 3–9 second adult-tagged conversation turns with no tagged entities or digits and at most two per filename prefix per group. Transcript tags stripped. Selection used vocabulary seen in this corpus, not a blind holdout. Some utterances may be prompted role play. No district-specific or spontaneous interview accuracy can be inferred.
- Both source datasets are marked [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Audio, transformed copies and raw transcripts are evaluation-only, outside Git. No real data enters the demo register. Benchmark audio is not for dashboard upload.

Reproduction from this directory: prepare V0.5 data first. Run fetch_conversation.py using Python with pyarrow. Then use the isolated environment to run noise_pairs.py, conversation_bench.py, filtered_bench.py and score_v6.py in that order. test_robust.py tests processing and flags. Run test_v6.py with the main Python, Playwright, Chrome and the live server for a fictional end-to-end check.

For a local field evaluation, run field_audit.py in the isolated environment to create natural/local/field/clips.csv. Use only fictional examples spoken by consenting adults. Put recordings next to the CSV and enter filename, mr or hi, self-reported dialect, speaking style, yes for permission, and an independently checked reference. Do not infer dialect from location. Run again to write local per-clip counts for comparison.

## V0.5 Hybrid review and human speech benchmark

Use Start SETU Voice.cmd and choose V0.5 plus an explicit language under New complaint. The default remains lightweight Small. Install both model families as below. The launcher uses a separate register on 8780. Try benchmark/mr21.wav for a fictional demo. Recordings from FLEURS are evaluation only and never go into the case register.

V0.5 keeps the editable padded IndicConformer draft. It adds a pass with the same model without padding and compares it against both V0.4 readings. The extra pass is correlated and cannot independently confirm a claim. Expanded Marathi cue recognition and per-passage counts catch some omissions. The reviewer must reconcile a flagged discrepancy and enter the number of recognized negative words when present. The count is lexical, not a count of allegations. If a valid expression is unsupported, hold the passage rather than changing its meaning. Identical omissions across all drafts can escape detection. The browser checks cannot prove that the operator listened.

### Reproduce

From SETU-Voice-Engine, use the isolated Python environment after model installation. Run fetch_natural.py, bench_natural.py, extra_natural.py and score_natural.py in order. The first downloads the two FLEURS dev archives and extracts matching WAV files locally. Only 20 selected files are decoded. Cached outputs live under natural/local (git ignored). Use an empty evaluation directory for new model runs. test_v5_rules.py exercises constructed comparisons. test_v5.py checks live dashboard handling with fictional audio.

- [Results](natural/results.md) and [clip IDs and hashes](natural/manifest.json)
- [Local listening page after running the benchmark](natural/local/review.html)

Source: Google FLEURS, Conneau et al., [dataset](https://huggingface.co/datasets/google/fleurs), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Original WAVs preserved, reference text normalized for scoring. No human recordings included in the repository. In each dev split, use the first recording per unique sentence ID, taking the first six matching target negative vocabulary and first four controls without selected cue/exclusion words in manifest order. This deliberately enriched convenience sample is unsuitable for estimating prevalence or operational accuracy. These are read sentences, not naturally occurring interviews. No training, speaker identification, or independent human adjudication. Runtime paths reuse common outputs across versions to isolate rule changes from decoder variance.

## V0.4 Hybrid review

Run setup.cmd and then .venv/Scripts/python.exe download_medium.py. The installed demo already has both sets of weights. Use Start SETU Voice.cmd in SETU-Dashboard. Select V0.4 Hybrid review and Marathi or Hindi. English and auto detection stay on Whisper. Local hybrid inference uses two CPU decoders sequentially with a ten minute request limit. Try benchmark/mr21.wav.

The editable text starts with padded IndicConformer. Whisper Medium runs independently over the same audio intervals with a Marathi hint or without a Hindi hint. Both originals remain visible. Confirm each passage against the audio. Resolve flagged differences before extraction. If unclear, hold it. Only the final form and source label persist. Replaying and confirming are reviewer responsibilities. The interface cannot attest that the listener heard correctly.

Rules compare lexical cues, nearby subject matter, numbers, a limited location list, repeated text and missing transcripts. A supplied fictional spelling appearing in only one draft triggers a browser warning. This does not identify a person. A difference may reflect spelling alone. Unlisted names, inflections, clause scope, identical omissions and transliterations can evade detection. No automatic replacement or score boost is applied.

- [Listen to 28 paired drafts](benchmark/hybrid.html)
- [Audit results](benchmark/hybrid.md) and [per-record output](benchmark/hybrid.json)
- Run python audit.py to replay recorded outputs. Run python test_conflicts.py for constructed rule checks and python test_hybrid.py with Chrome and the live server for real decoder-to-form transfers. The audit uses saved model outputs rather than claiming a fresh run of all audio. Synthetic test selection and model choices were informed by earlier runs. Real-speaker and independent reviewer validation is still needed.

## V0.3 IndicConformer

Run setup.cmd for the isolated environment, Small and Indic models. For existing installations install the updated requirements.txt into .venv and run download_indic.py. Choose IndicConformer in New complaint and select Marathi or Hindi explicitly. English and automatic detection remain on Faster-Whisper. Port 8780 uses a separate register. Restart any earlier dashboard to load server changes.

The model files are community INT8 CTC exports attributed to AI4Bharat at https://huggingface.co/remiai3/STT_MODELS_FOR_APP . The downloader verifies files against revision 667748c1d78e6d9265e8c4cba804095842e99047. No remote model code is run. Local sherpa-onnx greedy decoding uses 16 kHz mono, 80 features and four CPU threads. Review uses passage playback only, without word timing or confidence. Long clips split at low-energy points after 16–24 seconds, so check across boundaries. No fine-tuning.

Two variants were evaluated. Dashboard V0.3 uses 350 ms of silence before and after each passage. This choice was made on the benchmark, so it needs independent validation. Marathi retained the exact negative word in 2/5 cases, plus one isolated न blocked by the UI. Hindi retained 3/5 versus Medium plain 4/5. Word errors fell for both languages, while character errors and bilingual word errors increased against the respective V0.2 configurations. Mixed English is often transliterated, which exact-script WER penalizes. Keep human verification for every clip.

Run .venv/Scripts/python.exe bench_indic.py and repeat with the pad argument before scoring. test_indic.py exercises live ASR and transfer to the editable form in both languages on the demo server.

## Earlier V0.2 findings

For Hindi, try Medium plain. It had the lowest single-language word error rate (50.8% versus 87.3% on V0.1) and retained a recognized negative word in four out of five negatives. Some verbs and identities were still wrong. A second live API call on the same clip differed slightly from the saved output. Treat scores as one recorded run.

For Marathi, manually verify from the original recording. Medium with a language hint reduced character error from 97.9% to 38.0% but still missed all five negative cues. Without a hint, repeated unrelated characters produced 212% character error. All configurations missed most names and location forms. Avoid automatic use of speech-derived identifiers. Neither the review gates nor the spelling suggestions count toward measured ASR accuracy.

## Run

On Windows x64 with the main SETU project installed, run setup.cmd for the isolated Python environment and Small weights. Run .venv\Scripts\python.exe download_medium.py once for Medium (about 1.53 GB). Downloads use pinned Hugging Face revisions and verify file hashes. The local machine used for development already has both. Restart the dashboard after upgrading its server. Start SETU Voice.cmd in SETU-Dashboard opens the port 8780 register. The static HTML replay has no microphone or transcription.

1. Open New complaint, choose a recording or record after confirming permission. Use one speaker, up to 2 minutes, 10 MB and 1200 reviewed characters. Try example.wav in English. For Marathi/Hindi, explicitly choose the language for the neutral prompt. Automatic language detection and Medium plain omit the prompt. Hints may leak into the transcription.
2. Choose a decoder. V0.1 Small retains the original beam 5 and temperature fallback. V0.2 Small and Medium use beam 2, temperature 0, repetition penalty 1.05 and an optional neutral language hint. Baseline now has the same review gates. All use local CPU INT8, voice activity detection and approximate word timestamps. The isolated process exits after each request. Model startup can take time and the dashboard times out after five minutes.
3. Optional fictional reference spellings stay in the browser. Near spellings and a limited district list are review suggestions. They never replace a name, prove identity, or supply features to matching. Review all original words against the audio. Click the timestamps to play a passage or the word buttons for a shorter replay.
4. For each passage, select whether you heard negative wording. An unknown answer, conflict with the cue list or obvious loop prevents confirmation. Correct against audio, then answer again. Do not insert a cue simply to satisfy the checker. If an authentic expression is unsupported, stop and use a separately verified manual statement. A cue can apply to a different verb or speaker. The checker cannot validate scope, omitted clauses or reviewer honesty.
5. Verify the transcript, extract using V0.3, apply to the editable form and verify final fields including the district. Changes to final text remove the audio link. The immediate case page supports replay until navigation. Submitted form fields and engine label persist locally. No case audio is saved by the service. The review steps are browser safeguards, not server authentication.

## Evidence and reproduction

- [Listen to paired synthetic recordings and inspect raw transcripts](benchmark/compare.html)
- [Single-language scores](benchmark/results.md) and [bilingual stress tests](benchmark/mixed/results.md)
- JSONL files retain raw transcripts, recording checksums and wall times. Identical audio was used across model runs. No manual transcript corrections or spelling hints were counted toward accuracy.
- Each language uses five pairs from a single eSpeak NG synthetic voice. Word and character error are corpus edit distances. A missing negative word can be more consequential than several spelling errors. Retaining a cue does not establish preserved meaning. Exact-term counts include two district forms, a borrowed word and a fictional name across paired cases. The additional eight bilingual clips use an artificial English voice splice. Test with consenting adult speakers and independent language reviewers before making accuracy claims.
- Timing measures warm inference through word alignment. Concurrent tasks and different CPU loads make timings illustrative. V0.1 fallback sampling can vary. No neural weights were fine-tuned.

From SETU-Voice-Engine, after installation, run each benchmark command below with the isolated interpreter. Rerunning overwrites that configuration's output. Fixture regeneration is optional. The committed WAVs and manifests suffice. To regenerate, install espeakng-loader==0.2.4 into .venv/speech-test using pip --target, run fixtures.py and then mixed.py with the supplied prefix.wav.

~~~powershell
foreach ($variant in 'v1','small2','v2','plain') {
  .\.venv\Scripts\python.exe bench.py $variant
  .\.venv\Scripts\python.exe bench.py $variant mixed
}
python score.py
python score.py mixed
python compare.py
~~~

Browser tests use Python Playwright and Chrome. Set SETU_PORT to the running test server port, then run test_review.py (mock responses, opposite polarity and uncertain answers) and test_voice.py (real English ASR, simulated microphone, adds one fictional case). The reference selections in tests are simulated. These checks are separate from ASR scoring.
