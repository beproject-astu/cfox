# CFOX — Multi-Agent Explainable Finance Decision Intelligence

**An Explainable Multi-Agent AI Framework for Financial Decision Intelligence and Scenario Simulation for Indian MSMEs**

CFOX is an AI-powered Financial Decision Intelligence platform (Virtual CFO) for Indian MSMEs. It goes beyond bookkeeping and reporting by combining a verified Financial Analytics Engine, ML forecasting, anomaly detection, scenario simulation, multi-agent orchestration, and explainable AI to answer forward-looking questions like *"Can we afford to hire three employees this quarter?"* — with evidence-backed, human-reviewed recommendations.

> **Core principle:** The LLM never performs financial calculations. All numbers come from verified computation (Financial Analytics Engine, ML models, Scenario Engine); the LLM only explains already-computed, evidence-backed results.

## Team

B.E. Major Project — Team 4, Department of Computer Engineering, Thadomal Shahani Engineering College (TSEC), Mumbai — AY 2026–2027
Guide: Prof. Vaibhav Ambhire
Members: Udit Ahuja, Tejashwini Gowda, Ayushi Negi, Shivendra Patil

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

## Running the API and React dashboard (Phase 2)

Phase 2 adds forecast baselines, a FastAPI backend and a basic React dashboard on top of the same `cfox_engine`. The API and the dashboard compute nothing themselves: every number comes from the engine, with its evidence. Datasets are kept in memory, so they reset when the server restarts (PostgreSQL is planned).

**1. Start the API** (from the repo root, after `pip install -r requirements.txt`)

```bash
uvicorn backend.main:app --reload
```

The API runs on http://127.0.0.1:8000. Interactive documentation for every endpoint is at http://127.0.0.1:8000/docs.

**2. Start the dashboard** (in a second terminal; needs Node.js 20.19+ or 22.12+)

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173 and click **Use sample data**, or upload a ledger CSV. The dashboard has four views: Financial Overview, Forecast, Scenario Simulator and Anomalies. In development, Vite forwards `/api` requests to the API on port 8000.

**Forecasting.** The Forecast view scores five methods on the same backtest (each of the last 12 months forecast using only earlier months): three baselines (naive, seasonal naive, 3-month moving average) and two ML models (Prophet, XGBoost). "Best" picks the lowest MAE. Prophet and XGBoost need at least 36 months of data, so load the **60 months** sample to compare them; on the 24-month Review 1 data they are shown as "not compared".

The Streamlit prototype from Review 1 (`prototype_ui/`) still works as before.

## Phase 3: forecasting model comparison

```bash
python -m cfox_engine.data_gen --seed 42 --months 60 --out data/60m/   # optional: write a 60-month history
python -m cfox_engine.model_comparison                                 # rewrites docs/MODEL_COMPARISON.md (about 1-2 minutes)
```

The comparison runs every forecasting method on 5 seeds at 24 and 60 months and writes the measured errors to [`docs/MODEL_COMPARISON.md`](./docs/MODEL_COMPARISON.md). The default 24-month dataset is unchanged from Review 1.

**Duplicate-payment rule.** The API and the React dashboard flag payments with Isolation Forest plus a deterministic rule (same vendor and amount within 3 days), and report both the model-only and the combined precision/recall. The Streamlit Review 1 app keeps model-only results, so its numbers match the Review 1 report.
