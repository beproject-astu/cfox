# CFOX Implementation Report (Phases 1–3)

**Project:** CFOX — Multi-Agent Explainable Finance Decision Intelligence for Indian MSMEs
**Team 4, Computer Engineering, TSEC Mumbai (2026–27)** · Guide: Prof. Vaibhav Ambhire
**Repository:** `beproject-astu/cfox`, branch `main` (after PR #5)

This report describes everything implemented so far: how to run it, what each part does and how it works, the measured results, and what is still to be built. Every number in it was produced by running the code on the project's synthetic data; nothing is estimated or typed in by hand.

---

## Contents

1. [Summary](#1-summary)
2. [How to run it](#2-how-to-run-it)
3. [Architecture](#3-architecture)
4. [Repository map](#4-repository-map)
5. [Phase 1: Review 1 prototype](#5-phase-1-review-1-prototype)
6. [Phase 2: forecast baselines, FastAPI, React dashboard](#6-phase-2-forecast-baselines-fastapi-react-dashboard)
7. [Phase 3: ML forecasting comparison and duplicate-payment rule](#7-phase-3-ml-forecasting-comparison-and-duplicate-payment-rule)
8. [Results](#8-results)
9. [Testing](#9-testing)
10. [Design decisions](#10-design-decisions)
11. [Limitations and what is not built yet](#11-limitations-and-what-is-not-built-yet)
12. [Next steps and open decisions](#12-next-steps-and-open-decisions)
13. [Appendix: command and API reference](#13-appendix-command-and-api-reference)

---

## 1. Summary

CFOX computes every financial number with deterministic Python code or a validated ML model, attaches evidence to it (formula, inputs, assumptions, source transactions), and keeps the human in charge of decisions. **No language model is used anywhere yet.**

| Phase | What it delivered | Status |
|---|---|---|
| **1. Review 1 prototype** | Synthetic MSME dataset, data cleaning, Financial Analytics Engine, Scenario Simulator (revenue change, hiring), Isolation Forest anomaly detection, Evidence object, Streamlit UI | ✅ Done (demonstrated 1 Oct 2026) |
| **2. First vertical slice** | Forecast baselines with backtesting, FastAPI backend (16 endpoints), React dashboard | ✅ Done |
| **3. Model comparison** | Prophet and XGBoost forecasters, comparison against baselines over 5 seeds, longer synthetic histories, rule-based duplicate-payment check | ✅ Done |
| 4. Decision intelligence | Decision Engine, more scenarios, confidence scores | ❌ Not started |
| 5. Agents, LLM, RAG | Orchestrator and agents, LLM explanations, document retrieval | ❌ Not started |
| 6–7. Full system, evaluation, finalisation | PostgreSQL, full dashboard, baseline comparisons, final report | ❌ Not started |

**Size:** about 3,400 lines of code across the engine, backend, Streamlit app and React dashboard; **67 automated tests, all passing.**

---

## 2. How to run it

### 2.1 Requirements

| Tool | Version | Used for |
|---|---|---|
| Python | 3.11 or newer | Engine, API, Streamlit, tests |
| Node.js | 20.19+ or 22.12+ (includes npm) | React dashboard only |
| Git | any | Getting the code |

### 2.2 One-time setup

**macOS / Linux**
```bash
git clone https://github.com/beproject-astu/cfox.git
cd cfox
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cd frontend && npm install && cd ..
```

**Windows (PowerShell)**
```powershell
git clone https://github.com/beproject-astu/cfox.git
cd cfox
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
cd frontend; npm install; cd ..
```

`pip install` takes a few minutes the first time (Prophet and XGBoost are large). If PowerShell blocks the activate script, run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once.

### 2.3 Run the full system (API + React dashboard)

Use **two terminals**, both in the `cfox` folder with the virtual environment activated.

**Terminal 1: the API**
```bash
uvicorn backend.main:app --reload
```
Wait for `Uvicorn running on http://127.0.0.1:8000`. Interactive API docs: <http://127.0.0.1:8000/docs> (this page loads its styling from the internet).

**Terminal 2: the dashboard**
```bash
cd frontend
npm run dev
```
Open <http://localhost:5173>.

**Using the dashboard**

1. Choose **24 months (Review 1)** or **60 months (model comparison)** and click **Use sample data**, or upload a ledger CSV with an opening cash balance.
2. Use the four tabs: **Financial Overview**, **Forecast**, **Scenario Simulator**, **Anomalies**. Click **Evidence** under any number to see how it was calculated.
3. To see Prophet and XGBoost in the Forecast tab, load the **60 months** sample. On 24 months they are shown as "not compared".

### 2.4 Run the Review 1 Streamlit prototype (optional)

```bash
streamlit run prototype_ui/streamlit_app.py
```
Open <http://localhost:8501> and click **Use sample data**. It shows exactly the Review 1 results.

### 2.5 Other commands

```bash
pytest -q                                                    # all 67 tests (about 45 s)
python -m cfox_engine.data_gen --seed 42 --out data/         # write the 24-month sample to data/
python -m cfox_engine.data_gen --months 60 --out data/60m/   # write a 60-month history
python -m cfox_engine.model_comparison                       # regenerate docs/MODEL_COMPARISON.md (1–2 min)
```

### 2.6 Troubleshooting

| Problem | Fix |
|---|---|
| Dashboard shows "Request failed" or nothing loads | The API is not running. Start Terminal 1 first. |
| `Address already in use` | Another program uses port 8000 / 5173 / 8501. Stop it, or run `uvicorn backend.main:app --port 8001` and `CFOX_API_URL=http://127.0.0.1:8001 npm run dev`. |
| "Dataset not found" after restarting the API | Datasets are kept in memory and reset on restart. Click **Use sample data** again. |
| Forecast tab takes several seconds on 60 months | Expected the first time: it runs 12 Prophet fits per target. Results are then cached. |
| Prophet / XGBoost "not compared" | The dataset is shorter than 36 months. Use the 60-month sample. |
| `/docs` page is unstyled | It needs internet access for its stylesheet; the API itself works offline. |

---

## 3. Architecture

```
 Browser    React dashboard (frontend/)          Streamlit prototype (prototype_ui/)
                  │ HTTP / JSON                         │ direct Python calls
                  ▼                                     │
 Backend    FastAPI (backend/)                          │
            in-memory dataset store                     │
                  │ Python calls                        │
                  ▼                                     ▼
 Engine     cfox_engine/  (pure Python, deterministic)
            data_gen ─► ingest ─► analytics ─► scenarios
                              ├─► forecast + forecast_ml
                              └─► anomaly (Isolation Forest + duplicate rule)
            every result carries an Evidence object
```

**The core rule:** `cfox_engine` is the only place numbers are computed. The API serialises engine results; the dashboards only display and format them (₹ with Indian digit grouping). This is what will let the planned agents and LLM explain numbers without ever calculating them.

**Mapping to the full CFOX pipeline** (`Financial Data → Data Cleaning → Analytics Engine → ML / Scenario Engine → Decision Engine → Evidence Layer → RAG → LLM → Dashboard`):

| Pipeline stage | Implemented as | Status |
|---|---|---|
| Financial Data | `data_gen.py` (synthetic) or CSV upload | ✅ |
| Data Cleaning | `ingest.py` | ✅ |
| Financial Analytics Engine | `analytics.py` | ✅ (EBITDA and liquidity ratios not yet) |
| ML Models | `forecast.py`, `forecast_ml.py`, `anomaly.py` | ✅ |
| Scenario Engine | `scenarios.py` | ✅ (2 of 5 planned scenarios) |
| Decision Engine | — | ❌ |
| Evidence Layer | `evidence.py`, attached to every result | ✅ (confidence scores not yet) |
| RAG, LLM, agents | — | ❌ |
| Dashboard | React (`frontend/`), Streamlit prototype | ✅ basic |

---

## 4. Repository map

```
cfox/
├── cfox_engine/              computation engine (no UI, no LLM)
│   ├── data_gen.py           synthetic MSME dataset generator (CLI)
│   ├── holidays.py           approximate Maharashtra holiday list
│   ├── ingest.py             CSV loading, validation, cleaning
│   ├── evidence.py           Evidence dataclass
│   ├── formatting.py         ₹ formatting (Indian digit grouping)
│   ├── analytics.py          KPIs, monthly table, department spend, vendors, salary reference
│   ├── scenarios.py          revenue-change and hiring simulations
│   ├── anomaly.py            Isolation Forest + duplicate rule + reasons + evaluation
│   ├── forecast.py           baselines, backtesting, model comparison, forecasts
│   ├── forecast_ml.py        Prophet and XGBoost forecasters
│   └── model_comparison.py   multi-seed comparison report (CLI)
├── backend/                  FastAPI app: main.py, store.py, serialize.py
├── frontend/                 React (Vite) dashboard: src/App.jsx, src/components/*
├── prototype_ui/             Review 1 Streamlit app
├── tests/                    67 pytest tests + a 22-row hand-checked fixture
├── docs/                     brief, guides, model comparison, this report
└── requirements.txt          Python dependencies
```

---

## 5. Phase 1: Review 1 prototype

### 5.1 Synthetic dataset (`data_gen.py`)

**What:** a reproducible dataset for a fictional corrugated-box maker, *Shree Ganesh Packaging Pvt Ltd* (Bhiwandi, Maharashtra).

**How:**

- NumPy random generator with a fixed seed (42), so every run produces identical files.
- 10 customers, 30 vendors (each with a category, typical bill size, GST rate and payment methods), 25 employees.
- Revenue ≈ ₹30 lakh/month with festive peaks (Oct +26%, Nov +22%), a monsoon dip (Jun–Jul −10%), a revenue shock in March 2026 (−30%), and from April 2026 a customer loss, higher raw-material costs and an 8% salary increment.
- Normal transactions occur only on business days. 16 anomalies of 4 types are injected (duplicate payment, amount outlier, large payment to a new vendor, large cash payment on a Sunday/holiday) and their IDs are written to a separate ground-truth file the model never sees.

**Output (default, 24 months):** 2,483 transactions (1 Oct 2024 – 30 Sep 2026), `employees.csv`, `company.json` (opening cash ₹45,00,000), `ground_truth_anomalies.csv`.

### 5.2 Data cleaning (`ingest.py`)

Checks the 13 required columns, parses `DD-MM-YYYY` and `YYYY-MM-DD` dates, converts amounts, drops exact duplicate rows and unusable rows, flags negative amounts and missing values, title-cases vendor names (keeping acronyms like MSEDCL), and returns the clean data plus a list of warnings.

### 5.3 Financial Analytics Engine (`analytics.py`)

| Metric | Formula | Seed-42 value |
|---|---|---|
| Cash balance | opening balance + total revenue − total expenses | ₹49,80,050 |
| Gross burn | mean monthly expenses, last 3 complete months | ₹31,27,277 / month |
| Net burn | mean of (expenses − revenue), last 3 complete months | ₹3,46,923 / month |
| Runway | cash balance ÷ net burn ("not burning cash" if net burn ≤ 0) | 14.4 months |
| Gross margin | (revenue − COGS) ÷ revenue, last 12 months; COGS = raw materials + freight | 44.2% |
| Net profit margin | (revenue − all expenses) ÷ revenue, last 12 months | −3.1% |

Also: monthly table, department spend, top vendors, and (Phase 2) a salary reference for hiring. A month counts as "complete" only if the data runs to its last day.

### 5.4 Scenario Simulator (`scenarios.py`)

Baseline = the last-3-month averages, held flat for 12 months.

- **Revenue change by p%:** revenue × (1 + p/100); COGS scales the same way; other costs unchanged.
- **Hiring n people at salary s:** expenses + n × s from next month.

Each returns before/after values (revenue, expenses, net burn, runway, cash after 6 and 12 months), a 12-month cash projection, the month cash reaches zero, the full list of assumptions, and Evidence. Example: revenue −15% → runway 14.4 → **9.7 months**, cash reaches zero in **July 2027**; hiring 3 × ₹25,000 → runway **11.8 months**.

### 5.5 Anomaly detection (`anomaly.py`)

- **Model:** scikit-learn `IsolationForest(n_estimators=200, contamination=0.02, random_state=42)` on debits only.
- **Nine features:** log amount, amount ÷ vendor median, amount ÷ category median, vendor payment count, day of week, Sunday flag, public-holiday flag, cash flag, possible-duplicate flag.
- **Reasons:** built by fixed if-then rules from the features (e.g. "Amount ₹1,90,500 is 46.6× this vendor's usual ₹4,090; Paid on a Sunday…"). Wording is always "unusual / needs review", never "fraud".
- **Evaluation:** precision and recall against the injected anomalies.

### 5.6 Evidence object (`evidence.py`)

Every number carries: `metric, value, formula, inputs, assumptions, source_transaction_ids` (first 50) + `source_count`, `notes`, `label`. Both dashboards show it in an expandable **Evidence** panel. In the planned system, this is what the LLM will receive instead of raw data.

### 5.7 Streamlit prototype (`prototype_ui/`)

The Review 1 interface: three tabs (Financial Overview, Scenario Simulator, Anomalies) calling the engine directly. It keeps the Review 1 behaviour (anomaly model only), so its numbers match the Review 1 report.

![Streamlit prototype: Financial Overview](img/streamlit_overview.png)

---

## 6. Phase 2: forecast baselines, FastAPI, React dashboard

### 6.1 Forecast baselines (`forecast.py`)

**What:** three transparent forecasting methods for monthly revenue, expenses and net cash flow:

| Method | Rule |
|---|---|
| Naive | next month = last month |
| Seasonal naive | next month = same month last year |
| Moving average | next month = mean of the last 3 months |

**How accuracy is measured — rolling-origin backtest:** each of the last 12 complete months is forecast using only the months before it, and MAE, RMSE and MAPE are computed over those 12 forecasts. "Best" = lowest MAE. The forecast band shown on charts is ± the backtest MAE, an empirical error range (stated as *not* a statistical confidence interval).

### 6.2 FastAPI backend (`backend/`)

**What:** an HTTP API exposing every engine function, with interactive docs at `/docs`.

**How:**

- Each endpoint calls `cfox_engine` and returns its results plus Evidence as JSON (`serialize.py` converts DataFrames, dates and NumPy values).
- Datasets live in an in-memory store (`store.py`, up to 20 datasets); slow results (anomaly scoring, model comparison) are cached per dataset behind a lock.
- Engine input errors become clean HTTP 422 messages; unknown datasets return 404; uploads are limited to 20 MB.
- CORS allows the dashboard's local address.

The 16 endpoints are listed in the [appendix](#13-appendix-command-and-api-reference).

### 6.3 React dashboard (`frontend/`)

**What:** a Vite + React app (charts with Recharts) with four views: Financial Overview, Forecast, Scenario Simulator, Anomalies.

**How:** it gets every number from the API; the browser only formats values. It supports the sample data (24 or 60 months) and CSV upload with an opening balance, shows validation warnings, and has an Evidence panel under each result. It works at phone width.

![React dashboard: Financial Overview](img/react_overview.png)

![React dashboard: Scenario Simulator (revenue −15%)](img/react_scenario.png)

---

## 7. Phase 3: ML forecasting comparison and duplicate-payment rule

### 7.1 Longer synthetic histories

The generator gained a `months` option (up to 120). Longer histories end in September 2026 and extend backwards; before October 2024 the business is scaled down by 8% a year (a growth phase). **The default 24-month seed-42 output is byte-for-byte identical to the Review 1 dataset**, enforced by a hash test, so all Review 1 numbers stay valid. A 60-month history has 6,221 transactions (Oct 2021 – Sep 2026) and 36 injected anomalies.

**Why:** ML forecasters need history to learn from. With 24 months, Prophet and XGBoost have nothing to train on before the 12-month test window.

### 7.2 Prophet and XGBoost (`forecast_ml.py`)

| Model | Configuration (fixed in advance, not tuned to the results) |
|---|---|
| **Prophet** | Additive trend + yearly seasonality (Fourier order 6, the most monthly data supports); no weekly/daily terms; no uncertainty sampling, so results are deterministic |
| **XGBoost** | Features: lags 1, 2, 3, 12 and month of year (sine/cosine); depth 2, 300 trees, learning rate 0.05, seed 42, single thread; multi-month forecasts feed each prediction back as a lag |
| **LSTM** | Not implemented: with 24–60 monthly observations a recurrent network is not justified |

Both need 24 months of history before a forecast. They are scored on **exactly the same backtest** as the baselines; on datasets that are too short they are reported as "not compared" with the reason, never forced.

### 7.3 Model comparison (`model_comparison.py`)

`python -m cfox_engine.model_comparison` runs every method on 5 seeds (42–46) at 24 and 60 months and writes [`docs/MODEL_COMPARISON.md`](MODEL_COMPARISON.md). Results are in [Section 8.3](#83-forecasting-model-comparison).

![React dashboard: Forecast view on 60 months (Prophet chosen)](img/react_forecast60.png)

### 7.4 Duplicate-payment rule (`anomaly.py`)

**Why:** in Review 1, Isolation Forest caught 0 of 4 duplicate payments. Its `possible_duplicate` feature marked all four correctly, but the model rarely isolates a payment on a single yes/no signal when everything else about it is normal.

**How:** a deterministic rule flags any payment with an earlier payment to the same vendor for the same amount within 3 days. It runs alongside the model; each flag records `detected_by` = `model`, `rule`, or `model + rule`. The API returns both the combined and the model-only evaluation; the Streamlit Review 1 app keeps model-only results.

![React dashboard: anomaly evaluation, model only vs model + rule](img/react_anomaly_eval.png)

---

## 8. Results

All measured on synthetic data generated by `data_gen.py`.

### 8.1 Financial analytics and scenarios (24-month sample, seed 42)

Cash balance ₹49,80,050 · net burn ₹3,46,923/month · runway 14.4 months · gross margin 44.2% · net margin −3.1%.
Revenue −15% → runway 9.7 months, cash reaches zero July 2027. Hiring 3 × ₹25,000 → runway 11.8 months.

### 8.2 Anomaly detection

| Dataset | Detector | Flags | Precision | Recall | Duplicates caught |
|---|---|---:|---:|---:|---:|
| 24 months (Review 1) | Isolation Forest only | 21 of 1,043 | 0.476 | 0.625 | 0 / 4 |
| 24 months (Review 1) | **+ duplicate rule** | 25 | **0.560** | **0.875** | **4 / 4** |
| 60 months | Isolation Forest only | 51 of 2,551 | 0.529 | 0.750 | 2 / 9 |
| 60 months | **+ duplicate rule** | 58 | **0.586** | **0.944** | **9 / 9** |

The rule raised no false alarms on either dataset. F1 for the Review 1 model-only result is 0.541 (derived from precision and recall).

### 8.3 Forecasting model comparison

Mean backtest MAE over 5 seeds (lower is better); full tables with RMSE and MAPE in `docs/MODEL_COMPARISON.md`.

**60-month history**

| Target | Best method | Mean MAE | Wins (of 5 seeds) | Next best |
|---|---|---:|---:|---|
| Revenue | **Prophet** | ₹1.59 L | 5 | XGBoost ₹2.36 L · Seasonal naive ₹2.46 L |
| Expenses | **Prophet** | ₹2.62 L | 3 | Moving average ₹3.16 L (2 wins) |
| Net cash flow | **Moving average (3)** | ₹2.95 L | 3 | Naive ₹3.17 L (2 wins); Prophet ₹3.26 L |

**24-month history (Review 1 length):** Prophet and XGBoost cannot be compared. Best baselines: seasonal naive for revenue (₹2.33 L, all 5 seeds), naive for expenses (₹3.10 L, 3 seeds), moving average / naive for net cash flow.

**How to read this:**

- Each score rests on 12 forecast months per seed, so small differences are not meaningful.
- The generator builds revenue as trend + yearly seasonality, exactly Prophet's model, which favours Prophet. Results should be re-checked on anonymised real data before relying on them.
- No ML model beats the simple moving average for net cash flow.

---

## 9. Testing

`pytest -q` → **67 passed**.

| Test file | Tests | What it proves |
|---|---:|---|
| `test_analytics.py` | 13 | Every KPI matches hand calculations on a 22-row fixture (e.g. runway 27.0 months); edge cases |
| `test_scenarios.py` | 7 | Exact before/after values; 0% change; runway becoming "not burning"; cash-zero month; invalid inputs |
| `test_ingest.py` | 7 | Date formats, name cleaning, duplicate removal, every warning type, missing columns |
| `test_anomaly.py` | 8 | Recall ≥ 0.6 (model only), deterministic results, no "fraud" wording, reason rules, duplicate rule 4/4 with no false positives |
| `test_forecast.py` | 9 | Baselines and error metrics on hand-checkable series; fair backtest; MAPE rules |
| `test_forecast_ml.py` | 7 | Prophet/XGBoost deterministic; history requirements; 24-month "not compared"; comparison logic |
| `test_data_gen.py` | 3 | Review 1 dataset byte-identical (hash); month ranges; reproducible long histories |
| `test_api.py` | 9 | Every endpoint; API numbers equal engine numbers; uploads; 404/422 handling; ML forecasts on 60 months |
| `test_formatting.py` | 3 | ₹ Indian digit grouping; evidence ID cap |
| `test_app_smoke.py` | 1 | Streamlit app loads and all tabs render |

The React dashboard was additionally checked in a real browser (all views, CSV upload, short-history message, phone width) with no console errors.

---

## 10. Design decisions

1. **Computation first, explanation later.** All numbers come from `cfox_engine`; UI layers only format. No LLM yet.
2. **Evidence on everything,** so results are auditable now and explainable by an LLM later.
3. **Synthetic data with injected ground truth,** because real ledgers are confidential and known answers allow honest precision/recall.
4. **Reproducibility:** fixed seeds everywhere; the Review 1 dataset is protected by a hash test.
5. **Fair model comparison:** same backtest window for every method, settings fixed before running, results over several seeds, methods without enough data reported rather than forced.
6. **Anomaly ≠ fraud:** flags say "unusual / needs review"; the duplicate rule complements rather than replaces the model.
7. **Human in the loop:** the simulator and forecasts show outcomes; nothing recommends or executes decisions.
8. **Choices made along the way (can be revisited):** Streamlit for Review 1; React + Vite + Recharts for the dashboard; in-memory storage until PostgreSQL; MAE as the "best method" criterion.

---

## 11. Limitations and what is not built yet

**Current limitations**

- All results are on synthetic data; the generator's structure favours Prophet.
- Cash-basis accounting only: no receivables/payables, bank reconciliation or GST settlement.
- Only two scenarios (revenue change, hiring); flat 12-month baseline.
- Datasets are in memory and reset when the API restarts; no authentication.
- The holiday list is approximate and covers only Oct 2024 – Sep 2026.

**Not yet implemented** (from the project plan)

- EBITDA and liquidity ratios (need balance-sheet / interest / tax / depreciation data)
- Scenarios: machinery purchase, loans, budget reallocation
- Decision Engine and confidence scores
- Multi-agent layer (Orchestrator + Analytics, Forecasting, Anomaly, Scenario, RAG agents)
- RAG over GST/policy documents; LLM explanations
- PostgreSQL storage; direct Tally / bank-statement import
- LSTM forecaster (not justified at this data size)

---

## 12. Next steps and open decisions

**Next phase in the plan — Phase 4: Decision intelligence**

- Scenario v2: machinery purchase, loan, budget reallocation
- Decision Engine: transparent rules turning analytics, forecasts and scenarios into risk categories
- Evidence Layer: add confidence (e.g. from forecast backtest error) and `decision_type`

**Then Phase 5:** Orchestrator and specialised agents calling the API, grounded LLM explanations with a check that every number appears in the evidence, and RAG for documents.

**Decisions for the team**

1. **Which forecaster to adopt.** Evidence (Section 8.3) points to Prophet for revenue and expenses and the moving average for net cash flow, with the caveat about synthetic data.
2. **Agent framework:** LangGraph vs CrewAI (needed before Phase 5).
3. **LLM provider:** API (OpenAI/Gemini) vs local model (Ollama), based on cost and privacy.

---

## 13. Appendix: command and API reference

### Commands

| Command | Purpose |
|---|---|
| `uvicorn backend.main:app --reload` | Start the API on port 8000 |
| `cd frontend && npm run dev` | Start the React dashboard on port 5173 |
| `streamlit run prototype_ui/streamlit_app.py` | Start the Review 1 Streamlit app on port 8501 |
| `pytest -q` | Run all tests |
| `python -m cfox_engine.data_gen [--seed N] [--months M] --out DIR` | Write a synthetic dataset |
| `python -m cfox_engine.model_comparison [--seeds ...] [--out FILE]` | Regenerate the model comparison report |

### API endpoints (base `http://127.0.0.1:8000`)

| Method | Path | Returns |
|---|---|---|
| GET | `/api/health` | Server status |
| GET | `/api/meta` | Forecast targets/methods and the not-yet-implemented list |
| POST | `/api/datasets/sample?months=24` | Loads the seed-42 sample (24–120 months) |
| POST | `/api/datasets/upload` | Uploads a ledger CSV (`file`, `opening_cash_balance`) |
| GET | `/api/datasets` | All loaded datasets |
| GET | `/api/datasets/{id}` | Dataset info and validation warnings |
| GET | `/api/datasets/{id}/summary` | KPIs, each with Evidence |
| GET | `/api/datasets/{id}/monthly` | Monthly revenue, expenses, COGS, net flow, cash |
| GET | `/api/datasets/{id}/departments` | Department spend by month |
| GET | `/api/datasets/{id}/vendors?n=10` | Top vendors |
| GET | `/api/datasets/{id}/salary-reference` | Median salaries (sample data only) |
| POST | `/api/datasets/{id}/scenarios/revenue-change` | Body `{"pct": -15}` |
| POST | `/api/datasets/{id}/scenarios/hiring` | Body `{"n_employees": 3, "monthly_salary_each": 25000}` |
| GET | `/api/datasets/{id}/anomalies` | Flags with reasons and `detected_by`; combined and model-only evaluation |
| GET | `/api/datasets/{id}/forecast?target=revenue&method=best&horizon=6` | Forecast, backtest and Evidence |
| GET | `/api/datasets/{id}/forecast/compare?target=revenue` | Every method's backtest error and which is best |

**Example (with the API running):**
```bash
curl -X POST http://127.0.0.1:8000/api/datasets/sample           # copy "dataset_id" from the reply
curl http://127.0.0.1:8000/api/datasets/<dataset_id>/summary
curl -X POST http://127.0.0.1:8000/api/datasets/<dataset_id>/scenarios/revenue-change \
     -H "Content-Type: application/json" -d '{"pct": -15}'
```
