# SETU challenge validation

This local build includes fixes after the frozen voice-v0.6 tag. All case submissions used fictional adult data in disposable registers. The test did not open or change the presentation register. No access to CCTNS, Cri-MAC or real FIRs was tested.

## Final results

All 50 live dashboard checks passed. The document run grew from 481 to 490 reports, from 688 to 693 matching pairs and from 21 to 22 network proposals. All nine additions survived a restart. Of 41 expected structured fields in the forced OCR comparison, 37 matched and four were withheld. Mobile scan review and offline replay isolation passed.

The separate voice register grew from 481 to 484 reports and retained all three submissions on restart. Hindi and Marathi V0.6 cases passed the evidence, graph, map and PDF checks. English upload, timestamp playback and simulated microphone tests passed. Eight invalid voice requests were rejected. The case graph stayed at 21 proposals in that session.

## Recommended rehearsal

1. Start SETU Voice.cmd and wait for Live · local on port 8780. Run only one dashboard on this laptop and keep it awake. Allow time for local model loading.
2. Select New complaint, V0.6, Marathi and the [fictional Marathi WAV](../../SETU-Voice-Engine/benchmark/mr21.wav). Listen and compare all readings. The reference is मी पुणे येथे काम केले नाही. Verify the place and the whole sentence. The test corrected the proposed text to the reference before analysis.
3. Enter the number of clear negative words and resolve any differences. Apply to the form, select Pune, verify the final fields and analyse. Show the case evidence, immediate audio replay and Investigation PDF. Leaving the case releases the recording. The PDF identifies the engine and excludes audio.
4. Demonstrate matching separately with the Pune sample and network review with Nanded. Live submissions persist. Use a separate rehearsal port to avoid changing a presentation session. For a fallback open SETU.html directly and use the recorded Pune and Nanded examples. Static replay cannot transcribe audio or analyse a new FIR.

## What changed after testing

- Discarding audio used to allow submission of the previously applied transcript after rechecking a box. Changing the voice source or transcript now invalidates the imported form until reapplication or explicit clearing.
- Repaired misencoded punctuation in the extraction preview and server messages. Both relationship-preview tests now locate their headings.
- Forced OCR previously proposed four incorrect identifiers across three text-bearing PDFs. When OCR and embedded text disagree on a structured field, the dashboard displays the discrepancy and leaves the field empty. Both sources need verification. The safeguard does not resolve differing narrative text or help a scan with no embedded text.
- Hybrid inference finishes IndicConformer passes before loading Whisper. This limits overlapping model lifetimes. During an earlier run Chrome reported suspended network I/O. A disconnected client now receives no second response attempt. The voice test requests wakefulness only during its run. No permanent power setting was changed.
- Audio tests now poll playback without requiring unsafe script evaluation.

## Limits that matter to the judges

- Across 35 synthetic narrative previews, 10 of 18 expected recruiter relationships were recovered, 8 missed and no additional recruiter links observed. Recruiter names remain review-only. An absent link does not rule out a connection.
- Six concerning evidence examples reached strong review. Six benign and three uncertain cases required wording review. One voluntary-work statement received raw exploitation flags. The mixed-assertion guard kept it from supporting a strong network proposal.
- Voice verification used reference corrections, not raw transcript accuracy as a success criterion. English used Whisper Small. The microphone test used simulated input in Chrome. No physical microphone, district-specific dialect or real interview validation was performed in this run.
- Review flags, match scores and route lines are investigative leads. Test results cannot establish guilt or real-world accuracy.

## Reproduction

Run python SETU-Voice-Engine/verify_candidate.py --models from the project root. The original verify_release.py targets the original tag. From SETU-Dashboard, qa_voice_full.py runs a temporary register with live models, browser and PDF tests. qa_run.py regenerates test artifacts, so run it in a separate sibling copy of the dashboard with the same dependencies and no saved sessions. qa_roles.py requires a running disposable server with SETU_QA_PORT set. qa_probe.py recomputes evidence and seeded results. Run model-heavy suites sequentially.

[Machine-readable checks](challenge-results.json)
