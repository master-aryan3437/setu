# SETU investigation PDFs

## Demonstration

Open SETU.html and choose Inspect link on Overview. Choose Investigation PDF. In live mode Download PDF creates an A4 document using the local Chrome installation. In either version select Print / Save as PDF, choose Save as PDF, A4, 100% and turn off browser headers and footers. Close returns to the current selection. Offline replay and live data may differ after submissions.

Available on a case, comparison, agency link or selected map group. On the map, select a group in the list before opening the report. The report covers unique reports in that group. The map filters select the starting cases. The PDF can include further direct matches and related proposals outside those filters.

Save review first to make notes available. Including the selected saved review is optional and off by default. A map selection has no saved review. Downloaded files can contain fictional names, statements and selected notes. Use fictional data only. No external PDF service is contacted.

## Reading the document

High-recall / balanced shows two screening modes. Below means the score in that mode did not cross its cutoff. Check the original statement for denial or uncertainty. A score is not a probability of guilt. Compare original fields and use independent corroboration.

At most 12 candidate pairs and six agency links are shown with totals. Selected pair first, then highest scores. Only links whose support IDs overlap the selection contribute to the supported count. Shared agency context is marked separately. Shared resource lists show up to eight tokens. Arrows are schematic endpoints. Added fictional recruitment notes are labelled separately. No original FIR file or complete audit trail is embedded.

## Files

SETU-Agency-Review.pdf demonstrates a three-report evidence trail, a saved sample review, the verification plan, a diagram and a district map. SETU-Case-Review.pdf demonstrates the single-case version. Both are synthetic.

Source files require the existing SETU workspace including .setutest Playwright, local Chrome, PDFium and Pillow for testing. Run python build.py to refresh the embedded dashboard and python test_brief.py with the server running for checks. Runtime PDF downloads use pdf_export.py. The frozen extraction model is unchanged.
