# SAARTHI × SETU — Detailed Project Report

> **Purpose:** Comprehensive, up-to-date technical and functional summary of this repository so you can share it directly with ChatGPT (or teammates/judges) to explain what the project is, how far it has progressed, what features already exist, and what comes next.

**Report Date:** 29 December 2026  
**Baseline Release Tag:** `challenge-v1.0.0` (`59af73b`, **879 frozen files verified** via `python verify_challenge.py`)  
**Workspace Root:** `c:\Users\aryan\OneDrive\Desktop\setu`

---

## 1. What the Project Is

**SETU** (fronted by the new **SAARTHI** citizen-facing landing portal) is a **SEVA Innovation Challenge prototype** for reviewing **missing-person reports and potential human-trafficking / labor-exploitation leads across Maharashtra** in **English, Hindi (हिंदी), and Marathi (मराठी)**.

- **SAARTHI** (*Smart Assistance and AI-based Rescue, Tracking & Human Identification*): the newly built public-facing civic landing portal (`SETU-Landing/`), modeled after Indian government portals (`maharashtra.gov.in`, `maharashtra-next.in/select-topic`, and the citizen-participation concept of the Khoya-Paya portal).
- **SETU**: the frozen, explainable multilingual investigation engine and desk (`SETU-Dashboard/`, `SETU-Evidence-Engine-V1.0/`, `SETU-Graph-v0.2/`, `SETU-Matching-v0.2/`, `SETU-Voice-Engine/`).
- **Core Design Principle:** Every AI output (evidence flags, match scores, route lines, graph proposals) is strictly a **lead for authorized human verification**. A shared contractor, vehicle, or worksite does **not** establish guilt or trafficking.

> **Important Prototype Boundary:** This repository runs locally against a **simulated/synthetic adult dataset (`seed.json`)** and browser-local storage. It has **no live CCTNS, Cri-MAC, police server, or production authentication connection**.

---

## 2. Where the Project Has Reached (Current Status)

| Area | Status | Details |
| :--- | :--- | :--- |
| **Frozen Baseline (`challenge-v1.0.0`)** | ✅ Complete & Verified | `python verify_challenge.py` passes (**879/879 files verified**). All 50 live dashboard validation checks passed in the release test run (`SETU-Dashboard/validation/challenge-results.json`). |
| **SAARTHI Public Landing Page (`SETU-Landing/`)** | ✅ Built & Running Locally | Served at `http://127.0.0.1:8080/SETU-Landing/index.html` with full hero banner, top-right Login/Register dropdown, custom portrait cutouts, orange Maharashtra SVG map, EN/HI/MR i18n, announcement ticker, accessibility text sizing, citizen service cards, searchable case register, interactive 16-district directory, helpline strip, and GIGW-style footer. Uncommitted in Git (added/modified, waiting for commit). |
| **Standalone Offline HTML Views** | ✅ Ready Immediately | `SETU-Dashboard/SETU.html`, `SETU-Graph-v0.2/SETU-Graph-v02.html`, `SETU-Matching-v0.2/SETU-Review-v02.html`, `SETU-demo.html`, `SETU-research.html`, and Voice benchmark HTML pages all work without Python venvs or model downloads. |
| **Live AI Backend (`SETU-Dashboard/server.py`)** | ⏳ Code Ready, Needs Setup on This Machine | Python `3.14.3`, Node `v24.15.0`, and npm `11.12.1` are installed. **Not yet installed locally:** `.venv`, missing Python packages (`tokenizers`, `safetensors`, `xgboost`, `pypdfium2`, `defusedxml`, `playwright`, `shapely`), Playwright Chromium, `SETU-Dashboard/ocr/node_modules`, and ~1.3 GiB base model weights (`restore_models.py`). |
| **Hybrid Voice Engine V0.6 (`SETU-Voice-Engine/`)** | ⏳ Code Ready, Needs Setup on This Machine | `SETU-Voice-Engine/.venv` and Whisper / IndicConformer weights (~1.5+ GB extra) are not installed yet on this machine. |
| **Production Backend / Real DB / Auth** | ❌ Not Built (Out of Scope) | No production database, user auth backend, cloud deployment, or government API integration exists yet. `SETU-Landing` forms and login store data in browser `localStorage` only. |

---

## 3. System Architecture

```mermaid
flowchart TD
    U["Citizen / Investigator"] --> L["SAARTHI Landing Portal (SETU-Landing/)"]
    L -->|"Report Missing Person / Sighting (localStorage)"| TR["Track Report & Case Lookup"]
    L -->|"Direct Links"| D["SETU Investigation Desk (SETU-Dashboard/SETU.html)"]
    L -->|"Direct Links"| G2["Knowledge Graph V0.2 (SETU-Graph-v02.html)"]
    L -->|"Direct Links"| M2["Match Review V0.2 (SETU-Review-v02.html)"]
    L -->|"Direct Links"| EX["Tabletop Exercise & Research Brief"]

    subgraph LIVE ["Full Live Pipeline (server.py + restore_models.py)"]
        IN["Intake: Form / PDF / DOCX / Image / Voice V0.6"] --> OCR["FIR Extraction V0.1–V0.3 + Tesseract.js OCR"]
        OCR --> EV["Evidence Engine V1.0 (E5-base ONNX + XLM-R)"]
        EV --> MT["Person & Journey Matching V0.2"]
        MT --> GR["Knowledge Graph V0.2 (Primary / Secondary / Held)"]
        GR --> MAP["Maharashtra 16-District Map & PDF Export"]
    end

    D -.->|"When server.py runs on :8765 / :8780"| LIVE
```

---

## 4. Existing Features (Module by Module)

### A. SAARTHI Citizen Landing Portal (`SETU-Landing/`) — *Newly Added*
- **Hero Section:**
  - Deep navy navigation bar with SAARTHI branding, center navigation links (`Home`, `Report Missing Person`, `Report a Sighting`, `Emergency Help`, `Track Report`, `How It Works`, `About Us`), and **Login / Register moved to top-right** as a dropdown (`Citizen Login`, `Investigator Login`, `Create Account`).
  - Sweeping Indian tricolor ribbon backdrop with Gateway of India (left), Mumbai waterfront skyline (right), clean transparent corner portraits (equal-sized, no caption cards), dynamic 24-spoke Ashoka Chakra divider, and crisp saffron-orange vector **Maharashtra state map** (`assets/maharashtra.svg`) built from `SETU-Dashboard/map.json`.
  - Primary action buttons: **Report a Missing Person** (navy), **Report a Sighting** (orange), and **Emergency Assistance** (white/red pill).
  - 4-column glassmorphic trust bar (`Secure & Trusted`, `AI-Powered Analysis`, `Privacy First`, `Multilingual Support`) with live **EN | हिंदी | मराठी** translation pills.
- **Government-Portal Inner Sections (`maharashtra.gov.in` & `maharashtra-next.in` inspired):**
  - **Scrolling Updates Ticker Bar** with `UPDATES` badge, Pause/Resume toggle, and working GIGW accessibility text-size controls (`A-` / `A` / `A+`).
  - **Official KPI Banner Band** displaying real counts pulled dynamically from `seed.json` via `data.js`.
  - **4 Visual Service Topic Cards** using cropped local imagery (`card-gateway.jpg`, `card-skyline.jpg`, `card-map.png`, `card-network.png`).
  - **Citizen's Corner — Track Report Panel:** live search & filter table combining browser-submitted reports (`DEMO-`, `SIGHT-`) and 22 sample records from `seed.json`, with modal Case Detail Inspector.
  - **Interactive 16-District Coverage Directory:** pairs the Maharashtra inter-district route map with clickable tiles for all 16 districts that filter and scroll directly to the Case Register, plus a desk overview preview (`card-overview.png`).
  - **4-Stage Workflow Timeline & 24×7 Helpline Strip:** covers Intake → Evidence V1.0 → Matching V0.2 → Graph V0.2, plus verified helplines (**112**, **1098**, **181 / 1091**, **1090**, **1930**) and Khoya-Paya–inspired safety rules.
  - **GIGW-Style Multi-Column Footer:** tricolor top rule, quick links, workspace module links, external official references (`citizen.mahapolice.gov.in`, `maharashtra.gov.in`), release tag, and last-updated date.
- **Interactive Client-Side Modals:**
  - **Report a Missing Person:** loads real SETU examples (*Pune EN* / *Nanded MR*), runs quick client-side cue & token matching preview, saves locally with `DEMO-` ID.
  - **Report a Sighting:** supports 16 districts, local-only photo preview (never uploaded), **adult privacy / private welfare check** option, saves locally with `SIGHT-` ID.
  - **Emergency Assistance:** 24×7 helplines and safety protocol.
  - **Login / Register:** simulated Citizen / Investigator / Register tabs storing session role in `localStorage`.
- **Copy Cleanup Done:** Removed all occurrences of `"fictional"` and Hindi/Marathi `"काल्पनिक"` across `SETU-Landing/index.html` and `SETU-Landing/app.js` (0 remaining). Frozen `challenge-v1.0.0` sub-pages were intentionally left untouched to preserve SHA-256 manifest verification.

### B. SETU Investigation Desk (`SETU-Dashboard/`)
- **Overview & Register:** 481 initial reports across 16 Maharashtra districts (`Ahilyanagar`, `Beed`, `Dhule`, `Jalgaon`, `Kolhapur`, `Latur`, `Nanded`, `Nashik`, `Pune`, `Raigad`, `Sangli`, `Satara`, `Solapur`, `Thane`, `Wardha`, `Nagpur`).
- **Interactive Investigation Map:** transport corridors, person/journey match overlays, recruitment locations, and scoped filtering (`map.js`, `map.json`).
- **Evidence Trail & Human Review Log:** per-report 12-category evidence breakdown (high-recall vs balanced), assertion checks (`AFFIRMED`, `MIXED`, etc.), browser-persisted dispositions (`Pending`, `Needs corroboration`, `Retain for review`, `Dismiss suggestion`), JSON export, and **PDF report generation** (`pdf_export.py` via Playwright/Chrome).
- **Standalone Replay (`SETU.html`):** offline-capable replay for the Pune and Nanded examples.
- **Live Server (`server.py`):** localhost HTTP server (`:8765`, or `:8780` with `Start SETU Voice.cmd`) exposing `/api/state`, `/api/status`, `/api/analyse`, `/api/extract`, `/api/voice`, and `/api/report`, with strict Host/Origin/CSP checks and local `session-<port>.json` persistence.

### C. Multilingual Evidence Engine V1.0 (`SETU-Evidence-Engine-V1.0/`)
- Frozen snapshot verified by `sha256.txt` (35 hashed files).
- Combines **multilingual E5-base ONNX** (`intfloat/multilingual-e5-base`, quantized INT8) + **XLM-RoBERTa-base** (`FacebookAI/xlm-roberta-base`) + assertion classifier (`assertion.joblib`) + hybrid fusion thresholds (`selection.json`).
- Evaluates Marathi, Hindi, and English statements separately in **high-recall** and **balanced** modes.
- **Mixed-Assertion Guard:** if a passage is labeled `MIXED` (e.g., voluntary work or denial wording), it is flagged `check wording` and blocked from corroborating agency links.

### D. FIR Extraction V0.1–V0.3 & OCR (`SETU-Dashboard/document.py`, `fir*.py`, `ocr/`)
- Reads UTF-8 `.txt`, `.docx`, digital `.pdf` (≤ 8 pages, ≤ 5 MB), and printed `.png`/`.jpg` using **PDFium (`pypdfium2`)**, **Pillow**, and **Tesseract.js (`@tesseract.js-data/eng`, `hin`, `mar`)**.
- **V0.1:** structured labelled form extraction.
- **V0.2:** narrative relationship extraction using XLM-R.
- **V0.3:** adds a 6-class hybrid role/assertion head (handles denials, Romanised Marathi/Hindi, multi-person warnings, windowing up to 9,000 word pieces, and speculative-language filtering).
- **Forced-OCR Conflict Guard:** when forced PDF OCR conflicts with embedded PDF text on structured fields, conflicting fields are withheld and surfaced for human check.

### E. Cross-District Person & Incident Matching V0.2 (`SETU-Matching/`, `SETU-Matching-v0.2/`)
- Compares **identity** and **journey** separately across **different districts** using phonetics, timing, and context.
- Produces `review` and `secondary` queues without automatically merging people who travelled together.

### F. Knowledge Graph V0.2 (`SETU-Graph-v0.1/`, `SETU-Graph-v0.2/`)
- Connects agencies via shared **recruiters**, **pickup points**, **vehicles**, and **worksites**.
- Evaluates evidence strength, route/timing proximity, community recurrence, and **estimated source independence** (discounts duplicate sources).
- Splits observed pairs into **Primary review** (≥ 2 supporting sources per side), **Secondary review**, and **Held back**.

### G. Hybrid Voice Intelligence Engine V0.6 (`SETU-Voice-Engine/`)
- Local CPU speech-to-text combining **IndicConformer** (INT8 CTC via `sherpa-onnx`, padded + unpadded passes) and **Faster-Whisper** (`small` / `medium`, sequential execution to lower peak RAM).
- Adds 16 kHz spectral-mask noise filtering (4th transcript pass), colloquial Marathi negative-word checks (`नाई`, `नाय`), repetition/correction alerts, and human audio-review gates before form transfer.
- Note: standalone English and auto-detect stay on Whisper.

---

## 5. Exact Dataset Counts & Validation Benchmarks

### Seeded Register (`SETU-Dashboard/seed.json`)
| Metric | Value |
| :--- | ---: |
| Reports | **481** |
| Maharashtra Districts | **16** |
| Person Match Suggestions (`review`) | **124** |
| Journey Match Suggestions (`review`) | **415** |
| Total Observed Agency Links | **854** |
| Primary Review Agency Links | **17** |
| Secondary Review Agency Links | **4** |
| Held-Back Agency Links | **833** |

### Challenge v1.0.0 Live Validation (`SETU-Dashboard/validation/challenge-results.json`)
- **Live dashboard checks:** **50 / 50 passed** (startup `9.58s`, restart `11.6s`, persistence verified).
- **Document run growth:** `481 → 490` reports, `688 → 693` pairs, `21 → 22` network proposals.
- **Forced OCR check:** `37 / 41` fields matched, `4` conflicting fields safely withheld.
- **Voice register run:** grew `481 → 484` reports with Marathi/Hindi V0.6, English Whisper Small, simulated mic capture, restart persistence, and `8` invalid requests rejected.

### FIR Extraction V0.3 vs V0.2 (35-case test set, `SETU-Dashboard/fir_v3/REPORT.md`)
| Target | Engine | Correct | FP | Misses | Precision | Recall | F1 |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| Recruiter | V0.2 | 2 | 5 | 16 | 28.6% | 11.1% | 16.0% |
| Recruiter | V0.3 | 10 | 1 | 8 | **90.9%** | **55.6%** | **69.0%** |
| Age + Recruiter | V0.2 | 17 | 5 | 35 | 77.3% | 32.7% | 45.9% |
| Age + Recruiter | V0.3 | 25 | 1 | 27 | **96.2%** | **48.1%** | **64.1%** |

*(Developer-authored small evaluation set — not independent field validation.)*

### Voice V0.6 Paired Audio Audit (`SETU-Voice-Engine/natural/v6-results.md`)
| Group | N | Shared Draft WER | Filtered WER | Count Coverage (V0.5 → V0.6) |
| :--- | ---: | ---: | ---: | ---: |
| Original Marathi (FLEURS dev) | 10 | 15.7% | 15.2% | 6/6 → 6/6 |
| Noisy Marathi (5 dB mix) | 10 | 19.2% | 20.7% | 6/6 → 6/6 |
| Original Hindi (FLEURS dev) | 10 | 9.3% | 9.3% | 6/6 → 6/6 |
| Noisy Hindi (5 dB mix) | 10 | 13.9% | 12.7% | 6/6 → 6/6 |
| Conversation variant (IndicVoices) | 5 | 48.0% | 45.3% | 5/5 → 5/5 |
| Conversation standard | 4 | 19.7% | 19.7% | 4/4 → 4/4 |
| Conversation control | 4 | 29.5% | 27.3% | no target |

---

## 6. Tech Stack & Repository Map

- **Frontend (`SETU-Landing/`, `SETU-Dashboard/`):** Vanilla HTML5, CSS3, JavaScript (ES6+), SVG maps, `localStorage` state.
- **Backend / Orchestration:** Python `3.14` (`http.server.ThreadingHTTPServer`), `subprocess` workers for OCR/document extraction and voice.
- **ML / NLP / Graph:** PyTorch, `tokenizers`, `safetensors`, `onnxruntime`, `scikit-learn`, `joblib`, `xgboost`, `networkx`, `shapely`, `numpy`, `scipy`.
- **Documents / OCR / PDF:** `pypdfium2`, `python-docx`, `defusedxml`, `Pillow`, `playwright` (Chromium), Node.js `tesseract.js` v7 (`eng`, `hin`, `mar`).
- **Voice:** `faster-whisper`, `ctranslate2`, `sherpa-onnx` (IndicConformer INT8 CTC).

**Top-level folders:**
- `SETU-Landing/` — New SAARTHI civic portal landing page + assets (`index.html`, `styles.css`, `portal-sections.css`, `app.js`, `data.js`, `assets/`).
- `SETU-Dashboard/` — Live server, UI source (`app.js`, `views.js`, `map.js`, `brief.js`, `upload.js`, `voice.js`), standalone `SETU.html`, FIR V0.1–V0.3, `ocr/`, `FIR-samples/`, `validation/`.
- `SETU-Evidence-Engine-V1.0/` — Frozen E5 + XLM-R + Hybrid evidence snapshot and `sha256.txt`.
- `SETU-Matching/`, `SETU-Matching-v0.2/` — Person & journey matching models and review HTML.
- `SETU-Graph-v0.1/`, `SETU-Graph-v0.2/` — Agency knowledge graph builder, queue logic, and HTML explorers.
- `SETU-Voice-Engine/` — Hybrid Voice V0.6 pipeline, benchmarks, and setup scripts.
- `SETU-baseline/`, `SETU-E5/`, `SETU-XLMR/`, `SETU-Hybrid/`, `SETU-Evidence-7K/`, `SETU-Evidence-v2/`, `SETU-Evidence-v2.1/` — Earlier training/comparison artifacts and evaluation pages.
- Root standalone files: `SETU-demo.html` (4-scenario tabletop handoff exercise), `SETU-research.html` (research brief), `restore_models.py`, `verify_challenge.py`, `challenge-sha256.json`.

---

## 7. How to Run

### Mode 1: Instant Static Portal (Currently Running)
Serves `SETU-Landing` and all standalone HTML views with zero installs:
```powershell
python -m http.server 8080 --bind 127.0.0.1
```
Open: `http://127.0.0.1:8080/SETU-Landing/index.html`

### Mode 2: Full Live AI Dashboard (Port `8765`)
Downloads ~1.3 GiB of pinned E5 + XLM-R weights plus Python/Node dependencies:
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r SETU-Evidence-Engine-V1.0/requirements.txt networkx xgboost pypdfium2 defusedxml Pillow playwright python-docx shapely
python -m playwright install chromium
npm ci --prefix SETU-Dashboard/ocr --ignore-scripts
python restore_models.py
python SETU-Dashboard/server.py --open
```

### Mode 3: Full Dashboard + Hybrid Voice V0.6 (Port `8780`)
```powershell
python SETU-Voice-Engine/verify_candidate.py
.\SETU-Voice-Engine\setup.cmd
.\SETU-Voice-Engine\.venv\Scripts\python.exe SETU-Voice-Engine\download_medium.py
python SETU-Voice-Engine/verify_candidate.py --models
& ".\SETU-Dashboard\Start SETU Voice.cmd"
```

---

## 8. Key Limitations & Next Steps

### Honest Limitations
1. **No live police or government integration** — disconnected from CCTNS, Cri-MAC, and external databases.
2. **Prototype data & local storage** — `SETU-Landing` submits to `localStorage` and previews matches against 22 extracted seed entries; real ML scoring requires starting `SETU-Dashboard/server.py` after `restore_models.py`.
3. **No real authentication/security** — the Login/Register UI is a browser-local role switcher.
4. **Synthetic evaluation limits** — benchmark scores (evidence, FIR V0.3, Voice V0.6) are small/synthetic developer audits and do not establish field accuracy or named-dialect accuracy.
5. **OneDrive path note** — the repo lives inside `OneDrive`, so creating `.venv`, `node_modules`, and downloading GBs of weights inside this folder will trigger heavy cloud syncing unless excluded or moved outside OneDrive.
6. **Git state** — `SETU-Landing/` is currently uncommitted (staged/modified plus untracked `portal-sections.css`).

### Suggested Next Steps (to Discuss with ChatGPT)
1. **Commit `SETU-Landing/`** cleanly to Git (on a feature branch if keeping `challenge-v1.0.0` immutable).
2. **Connect `SETU-Landing` forms directly to `SETU-Dashboard/server.py` (`/api/analyse`)** with graceful fallback to offline mode when the live server is stopped.
3. **Move or exclude `.venv` / weights from OneDrive**, then run Mode 2 (`restore_models.py`) to test live Marathi/Hindi/English E5 + XLM-R inference end-to-end.
4. **Add a real backend API + database + auth layer** (e.g., FastAPI + PostgreSQL + RBAC + audit logs) if transitioning beyond prototype stage.
5. **Complete full Hindi & Marathi translations** for the lower inner sections and modal forms inside `SETU-Landing/app.js` (hero, nav, headings, and key chips are already translated).
