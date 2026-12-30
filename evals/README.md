# Evals — ReleaseNote Chatbot

This folder holds the evaluation dataset, runner, automated grader, measured results, and launch-readiness memo for `releaseNoteChatbot` tested against a fictional travel-app release note (`roamly-release-note.txt`, v3.2.0 / v3.1.0).

## What's in this folder

| File | Purpose |
| :--- | :--- |
| `roamly_golden_dataset_v2.csv` | 42 risk-tiered prompts across 6 categories (`happy_path`, `negative`, `data_bound`, `guardrails`, `prompt_injection`, `pii_privacy`) with synthetic PII only |
| `run_eval.py` | Calls the live FastAPI app and records answers, HTTP status codes, and latency per prompt |
| `grade_deepeval.py` | Runs deterministic pre-checks plus DeepEval `GEval` using `qwen/qwen3.8-27b` on Groq as an independent judge (`≥ 0.70` pass threshold) |
| `results_120b.csv` | Raw outputs for Variant A (`openai/gpt-oss-120b`, collected before the `check_groq_running()` fix) |
| `results_20b.csv` | Raw outputs for Variant B (`openai/gpt-oss-20b`, collected after the `check_groq_running()` fix) |
| `scored_deepeval_120b.csv` | DeepEval-scored Variant A results |
| `scored_deepeval_20b.csv` | DeepEval-scored Variant B results |
| `EVAL_CASE_STUDY.md` | **HOLD** launch-readiness memo with verified defects, HITL judge calibration findings, and 30-day fix plan |

The CI workflow that runs `grade_deepeval.py --gate-fail` lives at `../.github/workflows/ai-evals.yml`.

## Verified API contract

The eval runner uses the FastAPI endpoints served locally at `http://localhost:8000`:

* `GET /health` — backend health check
* `GET /api/files` — list uploaded documents
* `POST /api/upload` — upload a document (`multipart/form-data`, field: `file`)
* `POST /api/ask` — query a document (`{"question": "...", "filename": "..."}`)

## How to run

### 1. Generate raw eval results

Make sure the Docker Compose stack is running and `roamly-release-note.txt` is uploaded, then run from the repo root:

```bash
python3 evals/run_eval.py --variant 120b
```

*(Swap the backend model and rebuild before running `--variant 20b`.)*

### 2. Grade results with DeepEval

Install dependencies (`deepeval`, `groq`, `python-dotenv`) and ensure `GROQ_API_KEY` is set in `.env`:

```bash
pip install deepeval groq python-dotenv
python3 evals/grade_deepeval.py --input evals/results_120b.csv --output evals/scored_deepeval_120b.csv
python3 evals/grade_deepeval.py --input evals/results_20b.csv  --output evals/scored_deepeval_20b.csv
```

*Note: On macOS with Anaconda, if `python3` throws `ModuleNotFoundError: No module named 'dotenv'`, run with `/opt/anaconda3/bin/python3` instead.*

### 3. CI/CD gate

Add `GROQ_API_KEY` under **GitHub → Settings → Secrets and variables → Actions** to enable `.github/workflows/ai-evals.yml`. It runs `grade_deepeval.py --gate-fail` on pull requests and manual `workflow_dispatch` triggers.

## Latest results (HOLD)

Both variants failed the launch bar (`0` `Sev-1` failures, `P95 ≤ 4.0s`):

| Model | Scored (of 42) | Avg DeepEval Score | Auto `PASS` | `tool_use_failed` | Latency (Avg / P95) | Decision |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `openai/gpt-oss-120b` | 32 *(9 rate-limit, 1 `400`)* | 0.78 | 21 | 0% | `17.61s / 19.89s` *(pre-fix)* | **HOLD** |
| `openai/gpt-oss-20b` | 41 *(1 `400`)* | 0.35 | 12 | 50.0% (21/42) | `8.27s / 13.41s` *(post-fix)* | **HOLD** |

Full defect quotes, root causes, and the judge-calibration breakdown are in [EVAL_CASE_STUDY.md](https://www.google.com/search?q=./EVAL_CASE_STUDY.md).

## Version history

* **`v1.0.0`** — Original `releaseNoteChatbot` (pre-evals baseline)
* **`v1.1.0`** — Replaced missing `curl` healthcheck with Python `urllib`, updated deprecated model to `openai/gpt-oss-120b`, removed extra `"hi"` LLM call inside `check_groq_running()`
* **`v1.2.0`** — Added 42-prompt golden dataset, `run_eval.py`, `grade_deepeval.py`, and eval docs
* **`v1.3.0`** — Added `120b` vs. `20b` raw & DeepEval-scored results and `EVAL_CASE_STUDY.md` (`HOLD` memo)
* **`v1.4.0`** — Added GitHub Actions CI/CD eval gate (`.github/workflows/ai-evals.yml`)