# CFOX — Rules for AI-Assisted Development

CFOX is a **Multi-Agent Explainable Finance Decision Intelligence** platform for Indian MSMEs — a Virtual AI CFO, not a chatbot. Follow these rules on every task in this repo.

## 1. Core Architectural Rule (non-negotiable)

**The LLM must never be the source of financial calculations.**

Flow: `Financial Data → Data Cleaning → Financial Analytics Engine → ML Models / Scenario Engine → Decision Engine → Evidence Layer → RAG (if needed) → LLM Explanation → Dashboard`

Never write code where a user query goes straight to an LLM for a numeric financial answer. All numbers must originate from deterministic Python code / validated models.

## 2. System Components

- **Financial Analytics Engine** (Python) — computes revenue, expenses, cash flow, burn rate, runway, EBITDA, gross/net margin, liquidity ratios, department spend. This is the trusted numerical foundation.
- **Forecasting Engine** — Prophet / XGBoost / LSTM (choice to be finalized) for revenue, expense, cash-flow forecasts.
- **Anomaly Detection Engine** — Isolation Forest / Autoencoders for unusual transactions, duplicates, vendor anomalies. **Anomaly ≠ fraud** — never label flagged transactions as fraudulent.
- **Scenario Simulation Engine** — what-if calculations (hiring, machinery purchase, revenue decline, loans, budget reallocation). Python performs the math; LLM only explains the result.
- **Decision Engine** — converts verified analytical outputs into structured decision-support results (not free-form LLM reasoning).
- **Evidence Layer** — attaches supporting calculations, transactions, assumptions, and confidence scores to every recommendation before it reaches the LLM.
- **Multi-Agent Layer** — Orchestrator Agent + specialized agents (Analytics, Forecasting, Anomaly, Scenario, RAG). Preserve this separation; don't collapse agents into one.
- **RAG** — supporting module only, for policy/GST/contract document Q&A. RAG must never compute financial metrics (EBITDA, runway, cash flow, forecasts, scenario outcomes).
- **LLM** — explanation and natural-language interaction layer only.

## 3. Development Rules

1. Keep financial/numerical logic **deterministic, testable, and independent** of LLM text generation (i.e., pure functions/services the LLM calls, not vice versa).
2. If a component is proposed but not yet built, label it `# TODO: planned` or `# not yet implemented` — never present stubs as complete.
3. State scenario assumptions explicitly in code/output (e.g., "salary remains constant").
4. Preserve the human-in-the-loop principle — the system recommends, it never auto-executes financial decisions.
5. Keep the Indian MSME context in data models and examples (Tally, GST, UPI, INR, bank statements) — don't genericize to a global fintech assistant.
6. Don't invent datasets, benchmark results, or model accuracies that haven't actually been produced by this project.
7. When choosing between suggested stack options (e.g., LangGraph vs CrewAI, Prophet vs XGBoost), note it's a choice being made — don't silently pick one and present it as predetermined.

## 4. Suggested Stack (finalize as you go)

Frontend: React · Backend: FastAPI · DB: PostgreSQL · Vector DB: ChromaDB/FAISS · Agent framework: LangGraph/CrewAI · ML: Python/Pandas/Prophet/XGBoost/Isolation Forest

## 5. Full Project Context

See `CFOX_Project_Context.md` in the repo (or the Claude Project) for full architecture diagrams, module details, academic framing, and example queries. This file is the condensed version for coding sessions — defer to the full doc for anything not covered here.

## 6. Current Phase

Current phase: Phase 3, forecasting model comparison, built on Phases 1–2 (Review 1 prototype: Analytics Engine, Scenario Simulator, Anomaly Detection, scope in docs/PROTOTYPE_BRIEF.md; Phase 2: forecast baselines, FastAPI backend in `backend/`, basic React dashboard in `frontend/`). Phase 3 adds Prophet and XGBoost (`cfox_engine/forecast_ml.py`), a comparison against the baselines (`python -m cfox_engine.model_comparison`, results in docs/MODEL_COMPARISON.md), a `months` option on the data generator (default 24 must stay byte-identical to the Review 1 dataset; a hash test enforces this), and a rule-based duplicate-payment check alongside Isolation Forest. Still no LLM, agents, RAG or Decision Engine; LSTM is not implemented (not justified for this data size); datasets are kept in memory (PostgreSQL not yet implemented). Which forecaster to adopt is a team decision informed by docs/MODEL_COMPARISON.md.
