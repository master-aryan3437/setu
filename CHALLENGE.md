# SETU Challenge 1.0.0

The challenge build combines FIR Extraction V0.3, Hybrid Voice V0.6, Evidence V1.0, person and incident matching V0.2, Knowledge Graph V0.2, the Maharashtra investigation map and PDF reporting. This is a fictional adult demonstration with human review. It has no police-system connection.

## Rehearsal

Follow the [setup guide](README.md). For the offline fallback, open SETU-Dashboard/SETU.html in Chrome or Edge. Choose the Pune example for matching and the Nanded example for network review. Voice and custom uploads need the live dashboard. Keep the laptop awake and run one dashboard at a time.

## Changes since voice-v0.6

- Changing or discarding the recording invalidates approval of imported voice details. A separate action clears the stale form.
- Forced PDF OCR withholds structured fields that conflict with the embedded text. Check the original document, especially for images without a text layer.
- Hybrid inference releases the Indic model before loading Whisper to reduce memory overlap. The dashboard handles interrupted connections and displays corrected multilingual labels.

## Validation

All 50 live dashboard checks passed. Separate voice tests exercised Marathi and Hindi V0.6, English Whisper Small, simulated microphone capture, review controls and restart persistence. The recruiter audit recovered 10 of 18 expected links. Four conflicting OCR fields were withheld. See the [full report](SETU-Dashboard/validation/challenge.md) and [machine-readable results](SETU-Dashboard/validation/challenge-results.json) for scope and limitations.

## Integrity and distribution

The release manifest covers every versioned file except the manifest itself. The tag identifies the commit containing the manifest. The voice candidate manifest records the exact tested integration and model hashes. The earlier voice-only release remains available under voice-v0.6. Model weights, external evaluation recordings, temporary registers and dependency installations are excluded. Setup scripts restore the runtime weights.
