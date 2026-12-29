# SETU | Maharashtra inter-district case review

SEVA Innovation Challenge prototype for reviewing missing-person reports and possible exploitation across Maharashtra. It combines Marathi, Hindi and English FIR extraction, evidence classification, person and incident matching, a case graph, a map and PDF reports.

Use fictional adult records only. Matches are leads for human verification. A shared contractor or journey does not establish trafficking. There is no CCTNS or Cri-MAC connection.

## Challenge release 1.0.0

[Release notes](CHALLENGE.md) · [Validation report](SETU-Dashboard/validation/challenge.md) · [Test results](SETU-Dashboard/validation/challenge-results.json)

The annotated Git tag `challenge-v1.0.0` freezes the whole prototype. Run `python verify_challenge.py` in a fresh checkout before setting up the models. Use Google Chrome for the tested PDF export workflow.

## Try the demo

Download [SETU.html](SETU-Dashboard/SETU.html) and open it locally in Chrome or Edge. This offline demo replays two saved examples. For custom input use the live dashboard.

## Run locally on Windows

Clone the repository and run these commands from its root with Python 3.14, Node.js and npm installed.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r SETU-Evidence-Engine-V1.0/requirements.txt networkx xgboost pypdfium2 defusedxml Pillow playwright python-docx shapely
python -m playwright install chromium
npm ci --prefix SETU-Dashboard/ocr --ignore-scripts
python restore_models.py
python SETU-Dashboard/server.py --open
```

The restore script downloads about 1.3 GiB of pinned multilingual E5 and XLM-R base weights from Hugging Face and verifies the frozen evidence engine against its SHA-256 manifest. Keep the terminal open and visit http://127.0.0.1:8765.

For separate training experiments run python SETU-E5/fetch.py and python SETU-XLMR/fetch_xlr.py in the repository root. Regenerate embedding and tensor caches using the respective training guides.

## Challenge build with Hybrid Voice V0.6

The frozen baseline is `voice-v0.6`. The challenge release includes the subsequent validation fixes. See the [challenge validation report](SETU-Dashboard/validation/challenge.md). After setting up the main project, run the following from the repository root on Windows with Python 3.14.

```powershell
python SETU-Voice-Engine/verify_candidate.py
.\SETU-Voice-Engine\setup.cmd
.\SETU-Voice-Engine\.venv\Scripts\python.exe SETU-Voice-Engine\download_medium.py
python SETU-Voice-Engine/verify_candidate.py --models
& ".\SETU-Dashboard\Start SETU Voice.cmd"
```

At http://127.0.0.1:8780 choose **New complaint**, **V0.6**, and Marathi or Hindi. Try [the fictional Marathi clip](SETU-Voice-Engine/benchmark/mr21.wav). Review each passage against the original recording. For English choose Whisper.

The release includes [source and setup notes](SETU-Voice-Engine/README.md), [benchmark scores](SETU-Voice-Engine/natural/v6-results.md), synthetic fixtures and [SHA-256 checksums](SETU-Voice-Engine/challenge-candidate.json). Model weights download separately. Evaluation recordings from external datasets and local case sessions stay outside Git. Filtering had mixed results, and named dialects have not been validated.

## Explore

- [Dashboard and FIR walkthrough](SETU-Dashboard/README.md)
- [Synthetic FIR samples](SETU-Dashboard/FIR-samples)
- [Investigation map](SETU-Dashboard/MAP-GUIDE.md) and [reports](SETU-Dashboard/REPORT-GUIDE.md)
- [Validation artifacts](SETU-Dashboard/validation)
- [Frozen evidence engine](SETU-Evidence-Engine-V1.0/README.md)

Synthetic benchmark scores do not measure real-world police performance.
