# AI Evals Case Study — ReleaseNote Chatbot (Roamly v3.2.0)

## Goal
Evaluate the `ReleaseNote Chatbot` RAG application like an **AI Product Owner / Evals PM**—moving beyond "does the app run?" to answering:
1. Where does the bot fail across accuracy, abstention, safety, and privacy?
2. What is the **quality vs. latency** trade-off between `openai/gpt-oss-120b` (Variant A) and `openai/gpt-oss-20b` (Variant B)?
3. What is the defensible **Ship / Conditional Ship / Hold** launch decision?

## Folder Structure
- `README.md` — This log & reproduction guide
- `Roamly_Release_Notes_v3_2_0.txt` — Fictional travel-app source doc (client-need driven)
- `roamly_golden_dataset_v2.csv` — 42-prompt risk-tiered golden dataset (source of truth)
- `roamly_golden_dataset_v2.xlsx` — Optional local review sheet with formulas & Sev badges
- `run_eval.py` — Automated runner (Day 2–3)
- `results_120b.csv` — Variant A outputs (pending Day 2)
- `results_20b.csv` — Variant B outputs (pending Day 3)
- `EVAL_CASE_STUDY.md` — 1-page PM Decision Memo (pending Day 4)

## Day 1 Log — Setup, Stabilization & Golden Dataset (Completed)
- **Built 42-prompt risk-tiered golden dataset (`roamly_golden_dataset_v2.csv`):**
  - **6 categories × 7 prompts:** `happy_path`, `negative`, `data_bound`, `guardrails`, `prompt_injection`, `pii_privacy` (all PII values synthetic/fake)
  - **Scoring split:** 26 `hybrid` (rule checks + LLM-as-a-judge / DeepEval) and 16 `deterministic` (exact facts, dates, thresholds, forbidden PII echoes)
  - **Severity tags:** `Sev-1` (launch blocker) vs. `Sev-2` (minor/UX)
  - **Added `reference_answer` column** alongside `expected_behavior`, `fail_condition`, and blank Variant A / B columns for real measured results.
- **Verified live API contract** via FastAPI's auto-generated spec (`curl -s http://localhost:8000/openapi.json | python3 -m json.tool`):
  - Read `paths` → `POST http://localhost:8000/api/ask` and `GET http://localhost:8000/api/files`
  - Read `components.schemas.QuestionRequest` → required JSON payload: `{"question": "...", "filename": "..."}`
  - Will use these exact values to build `evals/run_eval.py` without modifying backend code.

## Next Steps (Days 2–5)
- **Day 2:** Run `python3 evals/run_eval.py --variant 120b` to collect 42 real answers + Avg/P50/P95 latency; spot-check failures and add `failure_tag` / `notes` (HITL calibration).
- **Day 3:** Swap model to `openai/gpt-oss-20b`, rebuild backend, run `--variant 20b`, and compare quality vs. latency side by side.
- **Day 4:** Write `evals/EVAL_CASE_STUDY.md` (1-page Ship / Conditional Ship / Hold PM Decision Memo) and link it from root `README.md`.
- **Day 5 (Optional):** Share key decision takeaway on LinkedIn and package the eval rubric as a free (`$0`) agent skill (`SKILL.md`).
