# CFOX — Multi-Agent Explainable Finance Decision Intelligence

**An Explainable Multi-Agent AI Framework for Financial Decision Intelligence and Scenario Simulation for Indian MSMEs**

CFOX is an AI-powered Financial Decision Intelligence platform (Virtual CFO) for Indian MSMEs. It goes beyond bookkeeping and reporting by combining a verified Financial Analytics Engine, ML forecasting, anomaly detection, scenario simulation, multi-agent orchestration, and explainable AI to answer forward-looking questions like *"Can we afford to hire three employees this quarter?"* — with evidence-backed, human-reviewed recommendations.

> **Core principle:** The LLM never performs financial calculations. All numbers come from verified computation (Financial Analytics Engine, ML models, Scenario Engine); the LLM only explains already-computed, evidence-backed results.

## Team

B.E. Major Project — Team 4, Department of Computer Engineering, Thadomal Shahani Engineering College (TSEC), Mumbai — AY 2026–2027
Guide: Prof. Vaibhav Ambhire
Members: Udit Ahuja, Tejashwini Gowda, Ayushi Negi, Shivendra Patil

## Repo Structure

```
backend/            FastAPI backend (APIs for analytics, forecast, anomalies, scenarios, agents, RAG)
frontend/           React dashboard
analytics_engine/   Core Financial Analytics Engine (Python) — KPIs, ratios, cash flow
agents/             Multi-agent layer (Orchestrator, Analytics, Forecasting, Anomaly, Scenario, RAG agents)
data/               Synthetic/anonymized MSME datasets, test data (see .gitignore — raw data not committed)
```

## Documentation

- [`CLAUDE.md`](./CLAUDE.md) — condensed architectural rules for AI-assisted development in this repo
- [`CFOX_Project_Context.md`](./CFOX_Project_Context.md) — full project context: problem statement, architecture, modules, scope, evaluation plan

## Status

🚧 Early stage — architecture and requirements defined, implementation in progress (see Development Strategy in project context, Phase 1 onward).

## Tech Stack (proposed)

Frontend: React · Backend: FastAPI · DB: PostgreSQL · Vector DB: ChromaDB/FAISS · Agent framework: LangGraph/CrewAI (TBD) · ML: Python, Pandas, Prophet/XGBoost, Isolation Forest

## Running the Review 1 prototype

The Review 1 prototype covers three features on synthetic data for a fictional Maharashtra MSME: the Financial Analytics Engine, the Scenario Simulator (revenue change, hiring) and Anomaly Detection (Isolation Forest). There is no LLM, agent, RAG, database, FastAPI or React code in this phase, and no API key is needed. Scope and build order: [`docs/PROTOTYPE_BRIEF.md`](./docs/PROTOTYPE_BRIEF.md). How it all works, with worked examples and FAQs: [`docs/PROTOTYPE_GUIDE.md`](./docs/PROTOTYPE_GUIDE.md).

The engine is a pure Python package, `cfox_engine/`, with no UI code, so the FastAPI backend can import it unchanged later. `prototype_ui/streamlit_app.py` is a temporary UI that only displays engine results.

**1. Install** (Python 3.11+)

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

**2. Generate the sample data** (optional; the app's "Use sample data" button does this if `data/` is empty)

```bash
python -m cfox_engine.data_gen --seed 42 --out data/
```

This writes `data/ledger.csv`, `data/employees.csv`, `data/company.json` and `data/ground_truth_anomalies.csv` (Oct 2024 to Sep 2026). Generated files are git-ignored; the fixed seed reproduces them exactly.

**3. Run the app**

```bash
streamlit run prototype_ui/streamlit_app.py
```

Click **Use sample data** in the sidebar, or upload your own ledger CSV with the same columns as `data/ledger.csv` (dates as `DD-MM-YYYY` or `YYYY-MM-DD`, amounts excluding GST).

**4. Run the tests**

```bash
pytest -q
```

The anomaly test prints precision and recall on the injected anomalies.
