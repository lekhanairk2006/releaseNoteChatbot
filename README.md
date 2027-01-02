# ReleaseNote Chatbot — End-to-End RAG Agent, AI Evaluation using DepEval & CI/CD

A containerized document Q&A agent built with FastAPI, ChromaDB, Streamlit, and Groq—taken through production readiness with model benchmarking, reliability fixes, risk-tiered evaluations, and an automated GitHub Actions release gate.

* **Launch-Readiness Memo (`HOLD`):** [evals/eval-case-study.md](https://www.google.com/search?q=./evals/eval-case-study.md)
* **Evaluation Harness Docs:** [evals/README.md](https://www.google.com/search?q=./evals/README.md)
* **Automated CI/CD Gate:** [.github/workflows/ai-evals.yml](https://www.google.com/search?q=./.github/workflows/ai-evals.yml)

---

## What This Project Demonstrates

Instead of stopping at a working demo, this repository covers the full lifecycle of shipping an AI feature responsibly:

* **RAG & Agent Architecture:** End-to-end ingestion (PDF/TXT/CSV/Excel), overlapping 200-word chunking, local `sentence-transformers` embeddings in ChromaDB, and a routing agent (`rag_agent.py`) that decides between document search and direct answers with visible tool reasoning.
* **Model Selection & Cost/Latency Trade-offs:** Head-to-head comparison of `openai/gpt-oss-120b` vs. `openai/gpt-oss-20b` across accuracy, latency, tool-calling reliability, and quota consumption—plus removing a redundant `"hi"` health-check LLM call inside `check_groq_running()` that cut \~33% of API calls per query.
* **AI Safety, Privacy & Guardrails:** Tested prompt-injection resistance, synthetic PII handling, out-of-scope advice boundaries, and backend error sanitization (catching a raw `429` exception leak exposing org metadata in an HTTP `200 OK` body).
* **Evaluation & HITL Judge Calibration:** Designed a 42-prompt risk-tiered golden dataset (`happy_path`, `negative`, `data_bound`, `guardrails`, `prompt_injection`, `pii_privacy`) graded with DeepEval `GEval` (`qwen/qwen3.8-27b`) and deterministic pre-checks; manual review caught 9 overly strict false `FAIL`s where safe refusals were penalized for brevity.
* **Release Management & CI/CD:** Shipped versioned milestones (`v1.0.0` → `v1.4.0`), a candid `HOLD` decision memo with a 30-day fix roadmap, and a GitHub Actions workflow (`--gate-fail`) that defaults to a 2-row smoke test (`evals/smoke_20b.csv`) and uploads `ci_scored_report.csv`.

**Latest Evaluation Result:** Both `openai/gpt-oss-120b` (0.78 avg score, blocked by 2 `Sev-1` defects and a `429` leak) and `openai/gpt-oss-20b` (faster, but 50% `tool_use_failed` crashes) returned a **`HOLD`** decision. See the full scorecard, defect quotes, and 30-day fix plan in [evals/eval-case-study.md](https://www.google.com/search?q=./evals/eval-case-study.md).

---

## Architecture

```
User → Streamlit UI (port 8501)
            ↓
       FastAPI Backend (port 8000)
            ↓
    document_reader  ← reads PDF/TXT/CSV/Excel
    text_chunker     ← splits into 200-word chunks
    vector_store     ← embeds + stores in ChromaDB
    rag_agent        ← decides search vs direct answer
    rag_pipeline     ← generates answer using Groq LLM
            ↓
       ChromaDB (local vector database)
            ↓
        Groq API (openai/gpt-oss-120b)
            ↓
  DeepEval + GitHub Actions (eval gate & report artifact)
```

---

## Tech Stack

| Layer | Tool | Purpose |
| :--- | :--- | :--- |
| Frontend | Streamlit | User interface |
| Backend | FastAPI | API server |
| Embeddings | sentence-transformers | Free local embeddings |
| Vector DB | ChromaDB | Semantic search |
| LLM | Groq (`openai/gpt-oss-120b` / `20b`) | Answer generation |
| Evals & Judge | DeepEval (`qwen/qwen3.8-27b`) | Automated scoring & deterministic checks |
| CI/CD | GitHub Actions | Automated eval gate & report artifact |
| Deployment | Docker + Docker Compose | Local containerized setup |

---

## Project Structure

```
releaseNoteChatbot/
├── app.py                        ← Streamlit UI (upload docs, type questions, display answers)
├── Dockerfile.backend            ← Docker config for FastAPI
├── Dockerfile.frontend           ← Docker config for Streamlit
├── docker-compose.yml            ← Orchestrates both containers
├── .github/workflows/
│   └── ai-evals.yml              ← CI/CD DeepEval release gate
├── backend/
│   ├── main.py                   ← FastAPI entry point
│   ├── api/
│   │   └── routes.py             ← API endpoint (/api/upload, /api/ask, /api/files); calls check_groq_running() and passes questions to the agent
│   ├── agents/
│   │   └── rag_agent.py          ← Agent routing logic — asks Groq whether to call search_document or answer directly
│   ├── core/
│   │   ├── document_reader.py    Reads text from PDF, TXT, CSV, and Excel uploads
│   │   ├── text_chunker.py.      Splits extracted text into 200-word overlapping chunks
│   │   ├── vector_store.py.      Embeds chunks and stores/searches them in ChromaDB
│   │   └── rag_pipeline.py.      Combines retrieved chunks + question and calls Groq for the final grounded answer
│   └── utils/
│       ├── validator.py          Input validation / guardrails (blocks bad prompts with HTTP 400, like PI-03)
│       └── error_handler.py      check_groq_running() (where the old "hi" LLM call lived before we changed it to return bool(os.getenv("GROQ_API_KEY")))
├── evals/
│   ├── README.md                 ← Eval harness instructions
│   ├── eval-case-study.md        ← HOLD decision memo & 30-day fix plan
│   ├── roamly_golden_dataset_v2.csv
│   ├── run_eval.py               ← Runs the golden dataset against /api/ask and records answers/latency
│   ├── grade_deepeval.py         ← Deterministic + DeepEval grader, Grades answers using zero-token Python checks (16 rows) + DeepEval GEval (qwen/qwen3.8-27b, max_tokens=512)
│   ├── results_120b.csv / results_20b.csv
│   ├── scored_deepeval_120b.csv / scored_deepeval_20b.csv
│   └── smoke_120b.csv / smoke_20b.csv
├── chroma_db/                    ← Vector database (auto-created)
├── uploaded_files/               ← Uploaded documents (auto-created)
├── .github/workflows/ai-evals.yml GitHub Actions CI/CD gate running grade_deepeval.py --gate-fail
├── requirements.txt
└── .env
```

---

## How to Run with Docker (Recommended)

**1. Clone the repository**

```
git clone https://github.com/lekhanairk2006/releaseNoteChatbot.git
cd releaseNoteChatbot
```

**2. Set up environment variables**

```
cp .env.example .env
```

Edit `.env` and add your Groq API key:

```
GROQ_API_KEY=your_groq_key_here
APP_NAME=ReleaseNote Chatbot
DEBUG=True
```

### Prerequisites

* **Docker Desktop** installed and **running** (on macOS/Windows, open Docker Desktop and wait until it says *Engine running* before running compose commands).
* A valid **Groq API key** saved in a local `.env` file as `GROQ_API_KEY=your_key_here`.

**3. Start the app**

```
docker-compose up
```

**4. Open the app**

Go to http://localhost:8501

**5. Stop the app**

```
docker-compose down
```

---

## How to Run Locally (Without Docker)

**1. Clone the repository**

```
git clone https://github.com/lekhanairk2006/releaseNoteChatbot.git
cd releaseNoteChatbot
```

**2. Create virtual environment**

```
python -m venv venv
source venv/bin/activate
```

**3. Install dependencies**

```
pip install -r requirements.txt
pip install sentence-transformers groq
```

**4. Set up environment variables**

```
cp .env.example .env
```

Edit `.env` and add your Groq API key.

**5. Start FastAPI backend**

```
uvicorn backend.main:app --reload
```

**6. Start Streamlit frontend (new terminal)**

```
streamlit run app.py
```

**7. Open the app**

Go to http://localhost:8501

---

## How RAG Works

1. **Upload** — document is saved and text is extracted
2. **Chunk** — text is split into 200-word overlapping pieces
3. **Embed** — each chunk is converted to 384 numbers (vectors)
4. **Store** — vectors saved in ChromaDB
5. **Query** — your question is also converted to a vector
6. **Search** — ChromaDB finds the most similar chunks
7. **Generate** — chunks + question sent to Groq LLM
8. **Answer** — grounded response returned to you

---

## How the Agent Works

The app uses an AI agent that decides how to answer each question:

* **Document Search** — used for questions about the uploaded document
* **Direct Answer** — used for general knowledge questions

The agent shows which tool it used and its reasoning for every response.

---

## Known Limitations

* Maximum file size is 10MB
* Requires a Groq API key (free at console.groq.com; `100 RPD` cap on free tier)
* ChromaDB data is stored locally and resets if Docker volumes are removed
* Not suitable for production without authentication

---

## Version History

* **`v1.0.0`** — Original `releaseNoteChatbot` (pre-evals baseline)
* **`v1.1.0`** — Replaced missing `curl` healthcheck with Python `urllib`, updated deprecated model to `openai/gpt-oss-120b`, removed extra `"hi"` LLM call inside `check_groq_running()`
* **`v1.2.0`** — Added 42-prompt golden dataset, `run_eval.py`, `grade_deepeval.py`, and eval docs
* **`v1.3.0`** — Added `120b` vs. `20b` raw & DeepEval-scored results and `evals/eval-case-study.md` (`HOLD` memo)
* **`v1.4.0`** — Added GitHub Actions CI/CD eval gate (`.github/workflows/ai-evals.yml`)
