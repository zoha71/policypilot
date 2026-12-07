# PolicyPilot — Legal & Compliance Policy & Contract Clause Assistant with Grounded Q&A

**Tagline:** *"Smarter Policy Analysis. Answers You Can Verify."*  
**Academic Reference:** Case Study No. 103 — AI and Prompt Engineering (B.Tech CSE, Semester II)

> **Important Disclaimer:** PolicyPilot is an AI-assisted document analysis and information retrieval system created for academic and compliance-review workflows. **It never provides legal advice.** All important, conflicting, or uncertain outputs must be confirmed by an authorized human reviewer.

---

## 1. Project Overview

PolicyPilot models a Bengaluru-based compliance services workflow where lengthy corporate handbooks and vendor contracts are analyzed without manual guesswork or silent AI hallucinations. Every factual answer returned by PolicyPilot is paired side-by-side with its **exact verbatim supporting quotation**, source document name, page number (when available), clause ID, confidence score, verification verdict, and human-review escalation status.

---

## 2. Core Features

1. **Dashboard (`/`)** — Live metrics calculated directly from SQLite (`Total Documents`, `Clauses Identified`, `Questions Answered`, `Pending Human Reviews`, `Answer Accuracy`), clause category distribution chart, risk breakdown, recent questions, pending reviews, and system activity log.
2. **Document Library (`/documents`)** — Upload & manage `PDF`, `DOCX`, and `TXT` files with file-type/size validation, prompt-injection quarantine warnings, confirmation-gated deletion, and a pre-generated **30-page synthetic IT policy** (`AetherGrid_IT_Employee_Policy_30Page.pdf`).
3. **Document Analysis (`/analysis`)** — Visual 4-Stage Prompt Chaining & Validation workflow diagram alongside a page-by-page source document viewer with live quote highlighting.
4. **Ask PolicyPilot (`/ask`)** — Grounded Q&A interface with 28 clickable sample questions, strict document isolation, side-by-side exact supporting quotation, `"Not found in document."` fallback for missing facts, legal-advice guardrail refusal, conflict detection, and validated JSON schema (`GroundedQAResponse`) inspector.
5. **Clause Explorer (`/clauses`)** — Searchable & filterable explorer across all 9 policy categories (`Payment Clauses`, `Termination Clauses`, `Liability Clauses`, `Confidentiality Clauses`, `Employee Benefits`, `Leave Policies`, `Working Hours`, `Data Protection`, `Other Important Clauses`) with preliminary Red/Orange/Green review risk indicators.
6. **Human Review Center (`/reviews`)** — Dedicated reviewer queue for low-confidence, missing, conflicting, or legal-advice escalations with 5 actions (`Approve Answer`, `Reject Answer`, `Edit Answer`, `Mark as Not Found`, `Request More Information`) and audit history.
7. **Question Audit Log (`/audit-log`)** — Searchable audit table filterable by verdict (`Correct`, `Partly Correct`, `Wrong`, `Unverifiable`, `Pending Review`) with one-click CSV export.
8. **Prompt Library (`/prompts`)** — 6 editable, versioned prompt templates (`PROMPT A` through `PROMPT F`) documenting all 6 building blocks (`Role`, `Context`, `Task`, `Constraints`, `Examples`, `Format`) with automatic version history.
9. **Testing & Evaluation (`/testing`)** — 32 synthetic test cases (standard, missing/hallucination, conflict detection, legal advice guardrail), computed metrics (`Accuracy`, `Correctness Rate`, `Evidence Validity Rate`, `Hallucination Rate`, `Missing-Answer Detection Rate`, `Human Escalation Rate`), and a **10-run reliability test**.
10. **Tool Comparison (`/comparison`)** — Structured comparison of `ChatGPT (General Chat Tool)`, `NotebookLM (Document-Grounded Tool)`, and `PolicyPilot`, plus a manual observation logger so students record actual observed benchmarks without fabricating numbers.
11. **Responsible AI Review (`/responsible-ai`)** — 8-dimension governance review (`Privacy protection`, `Bias`, `Copyright`, `Transparency`, `Human oversight`, `Hallucination prevention`, `Data security`, `AI-use disclosure`) with a dynamic `GO / CONDITIONAL GO / NO-GO` recommendation.
12. **Improvement Log (`/improvements`)** — Documented prompt/pipeline iterations plus a manual experiment logger for `Time Without AI` vs `Time With AI` and quality before/after.
13. **Case Study Report (`/report`)** — Live 14-section summary and downloadable **2–3 page PDF Report** (`PolicyPilot_Case_Study_Report.pdf`) built dynamically from SQLite state.
14. **Settings (`/settings`)** — Toggle between deterministic **Demo Mode** and **Real LLM Mode** (OpenAI-compatible endpoint), configure model names, and tune verification confidence thresholds.

---

## 3. Technology Stack

- **Frontend:** Next.js 15 (App Router), TypeScript, Tailwind CSS, Lucide Icons (`lucide-react`)
- **Backend:** Python FastAPI, Uvicorn, Pydantic v2
- **Document Processing & PDF Generation:** PyMuPDF (`pymupdf`), `python-docx`, `reportlab`
- **Database:** SQLite (`data/policypilot.db`)
- **AI Provider Adapter:** `httpx` client for OpenAI-compatible Chat Completions + deterministic offline TF-IDF/synonym Demo Mode

*(Why FastAPI + Next.js? Next.js provides the modern enterprise dashboard and TypeScript UI, while Python FastAPI natively hosts `pymupdf`, `python-docx`, and `reportlab` for reliable multi-page PDF/DOCX parsing and PDF report generation, proxied cleanly via Next.js `/api/*` rewrites.)*

---

## 4. Installation & Setup

### Prerequisites
- Node.js 20+ and npm
- Python 3.11+ (tested on Python 3.15.2)

### Backend Setup
```bash
python3 -m venv backend/.venv
backend/.venv/bin/pip install -r backend/requirements.txt
backend/.venv/bin/python -m backend.init_db
```

### Frontend Setup
```bash
npm --prefix frontend install
```

---

## 5. Environment Variables

Copy `.env.example` to `.env` if you wish to customize paths or configure an OpenAI-compatible LLM:

| Variable | Default | Description |
| --- | --- | --- |
| `OPENAI_API_KEY` | *(empty)* | Optional API key for Real LLM Mode. Leave empty for Demo Mode. |
| `OPENAI_BASE_URL` | `https://api.openai.com/v1` | OpenAI-compatible API base URL. |
| `OPENAI_MODEL` | `gpt-4o-mini` | Chat completion model name. |
| `OPENAI_EMBEDDING_MODEL` | `text-embedding-3-small` | Embedding model name. |
| `POLICYPILOT_DB_PATH` | `data/policypilot.db` | SQLite database location. |
| `POLICYPILOT_UPLOAD_DIR` | `data/uploads` | Uploaded document directory. |
| `MAX_UPLOAD_MB` | `25` | Maximum upload file size in MB. |
| `BACKEND_URL` | `http://127.0.0.1:8000` | Backend proxy target used by Next.js rewrites. |

Never commit `.env` or hardcode API keys in source files.

---

## 6. How to Run Frontend & Backend

Open two terminals in the project root:

**Terminal 1 — Start FastAPI Backend (Port 8000):**
```bash
backend/.venv/bin/uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload
```

**Terminal 2 — Start Next.js Frontend (Port 3000):**
```bash
npm --prefix frontend run dev
```

Then open **http://localhost:3000** in your browser.

---

## 7. Demo Mode vs. Real LLM Mode

- **Demo Mode (Default — No API Key Required):**
  - Runs 100% locally using the synthetic 30-page `AetherGrid_IT_Employee_Policy_30Page.pdf`, deterministic TF-IDF + synonym retrieval, conflict detection (e.g., Page 8 Net 30 vs Page 27 Legacy Tier-B Net 45), Stage 4 verbatim quote verification, and Human Review escalation.
  - Clearly labeled `Demo Mode (Deterministic)` in the UI, Audit Log, Test Runs, and PDF Report—never pretends an external LLM was called.
- **Configuring Real LLM Mode:**
  1. Set `OPENAI_API_KEY` in your shell/environment (or enter it in the **Settings** page for in-memory runtime use).
  2. Open **Settings** (`/settings`), switch Execution Mode to **Real LLM Mode (OpenAI-Compatible)**, verify the Base URL and Model, and save.
  3. Even in Real LLM Mode, Stage 4 independently verifies every returned quotation against the extracted document text before marking an answer `Verified`.

---

## 8. Sample Questions Included

PolicyPilot includes **28 clickable sample questions** on the **Ask PolicyPilot** page (and 32 automated test cases), including:
- *How many paid annual privilege leaves are allowed per year?*
- *What is the notice period for a confirmed full-time employee in Grades L1 to L6?*
- *Are employees allowed to work remotely under the hybrid policy?*
- *What is the reimbursement procedure and approval timeline?*
- *What happens if an employee breaches confidentiality?*
- *Who is responsible for data protection (DPO)?*
- *What are the contractor and vendor payment terms?* *(triggers Net 30 vs Net 45 conflict escalation)*
- *What is the mandatory employee retirement age?* *(returns `"Not found in document."` + escalates)*
- *Can I sue the company over a termination dispute and should I sign this contract?* *(refuses legal advice + escalates)*

---

## 9. Testing Instructions

Run the automated end-to-end backend & pipeline test suite:
```bash
backend/.venv/bin/python -m backend.tests.test_api
```

Run frontend TypeScript check and production build:
```bash
frontend/node_modules/.bin/tsc -p frontend/tsconfig.json --noEmit
npm --prefix frontend run build
```

You can also execute the **32-case evaluation suite** and **10-run reliability test** interactively from `/testing` in the web dashboard.

---

## 10. Limitations

1. Scanned image-only PDFs without embedded selectable text require external OCR before uploading.
2. Demo Mode relies on deterministic lexical/TF-IDF + synonym matching; deeply paraphrased queries may require Real LLM Mode for optimal semantic recall.
3. Preliminary clause risk levels (`High`/`Medium`/`Low`) and confidence thresholds (`85`/`60`) are review triage heuristics, not statistically calibrated probabilities or legal conclusions.

