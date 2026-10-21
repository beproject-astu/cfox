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

**Forecast baselines.** The Forecast view uses three baseline methods: naive (last month), seasonal naive (same month last year) and a 3-month moving average. Each is scored with a rolling-origin backtest (MAE, RMSE, MAPE) over the last 12 months, and "best" picks the one with the lowest MAE. These baselines are the yardstick that the planned ML forecasters (Prophet vs XGBoost vs LSTM, choice still open) will have to beat. They need more than 12 complete months of data.

The Streamlit prototype from Review 1 (`prototype_ui/`) still works as before.
