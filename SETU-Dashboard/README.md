# SETU | SEVA challenge prototype

Use only fictional adult cases. The workspace has no CCTNS, Cri-MAC or police records connection. Every alert requires independent human review.

Open MAP-GUIDE.md for the interactive map walkthrough and location limits.

## Present from this laptop

Double-click Start SETU.cmd in SETU-Dashboard. Wait for Live · local at http://127.0.0.1:8765 and leave the terminal open. If already running, the launcher opens the existing session. The full project folders, installed Python environment and frozen weights must stay together for live inference.

For a presentation on another laptop, open SETU.html directly in Chrome or Edge. This standalone copy has two recorded examples. It requires no server or model downloads. Each submission replays one saved result from the initial register. Refresh to restore the initial view. Custom text requires the live version.

## Upload an FIR in live mode

Choose V0.3 for narrative role review. Try FIR-samples/V0.3/Denial.txt and expand Compare V0.2. See fir_v3/REPORT.md for limitations and evaluation. Select V0.1 for labelled forms. For short unstructured text select V0.2 · Narrative (XLM-R) and choose FIR-samples/narrative-mr.txt, narrative-hi.txt or narrative-en.txt. Review the proposed relationships and expand Entity roles and Compare V0.1. Verify subject and journey details before applying. Supply a short statement manually if absent. Recruiter names are review-only. See fir_v2/REPORT.md for the benchmark, limitations and reproduction instructions.

Open New complaint. Choose FIR-samples/en.pdf, mr.pdf or hi.pdf. Confirm fictional adult data and click Extract details. Compare each L number with the source line. Apply to editable form replaces all current entries. Check the statement, language and identifiers against the original before confirming and selecting Analyse complaint. The English and Marathi files are alternatives to the corresponding buttons below. Avoid submitting the same example twice.

The local extractor reads UTF-8 text, Word body paragraphs, digital PDFs and printed PNG/JPEG images. It uses PDFium and local Tesseract language data. Choose the language for scans and force OCR if the PDF has broken embedded text. The upload limit is 5 MB and PDFs must have at most eight pages. Use clear single-person examples. Only the original 16 simulation districts are supported. Numeric dates use day/month/year or ISO order. Multiple parties, handwriting, poor scans, tables, mixed languages and free prose can be misread. The rules cannot reliably identify all roles or ages. Always verify negations and IDs. An unfamiliar token can be genuine or misread. No fuzzy ID replacements are made. The original document is processed in memory. After submission the edited statement and structured data persist in the local session.

For extraction tests run python SETU-Dashboard/fir_tests.py and python SETU-Dashboard/fir_browser.py from the project root. Keep the vendor and ocr folders with the server. The OCR worker needs Node.js and Pillow.

## Three-minute walkthrough

1. Open Overview. Start with 481 synthetic reports across 16 districts and 21 proposed agency links. Of these, 17 enter primary review and four enter secondary review.
2. Choose New complaint → Load Pune example. Confirm fictional data and submit. Read the English statement. Look for forced work and debt coercion. Compare the person fields and the two journey suggestions. A follow-up can identify a person without providing another independent source.
3. Choose New complaint → Load Nanded example. Confirm and submit. The Marathi statement describes forced work to repay an advance. Open Evidence trail. With the original register, this new journey moves one held agency pair into secondary review. Inspect the three supporting reports and the source count on each side. One side still needs corroboration.
4. In Network explorer open Held back. Inspect a decision reason. Shared transport or a worksite can reflect legitimate contracting. A held link does not clear anyone or dismiss a complaint.
5. Save a review as Needs corroboration. Export JSON and check Review log. In live mode, also try a fictional voluntary-work statement without an agency to demonstrate independent evidence screening.

## Interpretation and storage

Evidence Engine V1.0 evaluates a short passage in Marathi, Hindi or English. Enter identity and journey details separately. FIR extraction V0.1 suggests structured details for review from supported layouts and short narrative patterns. Person and Incident Matching V0.2 compare cross-district reports. Knowledge Graph V0.2 rebuilds the review queue using resources, timing, estimated source independence and recurrence. Scores are not probabilities of trafficking. The simulation demonstrates software behavior and cannot establish field accuracy.

Live submissions persist locally in session-8765.json. Repeated submissions can change counts. To start fresh, stop the server, rename that file as a backup if it exists, and restart. Review notes stay in the browser profile for that address. Export them before clearing site data. The prototype has no production authentication or secure records management.

## Developer checks on the original laptop

Run python SETU-Dashboard/pipeline.py from the project root to verify baseline proposals and match counts and check live evidence decisions in three languages. Run python SETU-Dashboard/build.py after editing the interface to regenerate SETU.html. The standalone presentation contains recorded outputs only. The local browser test uses an isolated test server on port 8767 and writes synthetic submissions there.

## Voice intake V0.6

See [voice setup and limitations](../SETU-Voice-Engine/README.md). Start SETU Voice.cmd opens the separate voice demo register.

