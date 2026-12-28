# SETU challenge rehearsal

The presentation register remains at 481 fictional adult reports. For a repeatable walkthrough, open SETU.html in a browser, choose New complaint and run the Pune replay. Inspect the person and two journey matches. Open a new complaint and replay Nanded. Inspect its secondary proposal, open Map evidence and use Investigation PDF. The standalone replays start independently. In live mode submissions persist.

## Live cross-language example

Use only in a practice session. On this laptop, open a separate PowerShell terminal in SETU-Dashboard and run the following commands using an unused port. Double-clicking Start SETU.cmd opens the presentation register instead.

    $env:SETU_PORT='8895'
    python -u server.py --open

Wait for Live and select V0.1 labelled forms. Apply and verify FIRs/en.pdf, FIRs/mr.txt, then FIRs/hi.docx. These fictional forms include signature footers. The English and Marathi reports describe the same person and journey. The Hindi report shares only a recruiter token. Use V0.3 for narrative files from the existing project. Statements and districts omitted in narratives require manual review and entry. Stop the practice terminal with Ctrl+C. This separate port saves a separate test session.

## Results and limitations

50 checks are assertions in qa_live.py, including invalid input handling and nine successful submissions. They do not measure population accuracy. Three V0.3 narrative drafts had missing districts and statements completed manually in the test. The separate browser suites, 15 statement probes, 35 role regressions and OCR comparisons are not added to that count. See live.json, browser.json, run.json, screening.json, roles.json and scans.json. Timings include local hardware conditions. QA case IDs vary by run. Pairs include both queues. Graph checks ensure supported proposals have three distinct estimated sources. The Marathi QA report is from the isolated test register. Its IDs will not appear in the clean presentation workspace.

OCR used clean PDFs rendered as images and a PNG, not field photographs. Comparison is against the text extraction baseline. Wrong identifiers can change case links. Verify all source values. The existing 35 narrative cases informed earlier fixes, so that regression is not a blind accuracy estimate. The dashboard withholds mixed claims from graph corroboration, which may miss genuine signals. No trained weights were changed. The original frozen V0.3 archive remains unchanged. The working dashboard includes post-freeze field parsing, OCR, submission and graph review fixes.

## Repeat automated checks

The scripts need the original project folders and installed local dependencies. Extract the QA archive over a separate working copy of SETU-Dashboard. Run python qa_probe.py for screening and frozen register parity. Run python qa_run.py for a fresh automated rehearsal. It generates sample files and test outputs and uses a temporary port. Run python qa_roles.py against an idle running dashboard on 8765 for preview-only role checks. Run python qa_report.py last to render the one-page summary. Its assertions pin the supplied regression expectations. The before-fix OCR file is retained as a historical reference. No real records or live police integration are involved.
