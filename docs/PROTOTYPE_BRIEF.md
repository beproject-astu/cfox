# CFOX — Review 1 Prototype: Build Brief for Claude Code

This brief is for the existing repo `beproject-astu/cfox`. Save it in the repo as **`docs/PROTOTYPE_BRIEF.md`**, commit it, open Claude Code in the repo root, and start with:

> Read CLAUDE.md, CFOX_Project_Context.md and docs/PROTOTYPE_BRIEF.md. Do step 0 of "Build order" in the brief, then build the remaining steps in order. After each step, run the tests and show me the result before moving on. If CLAUDE.md and the brief ever conflict on architecture rules, CLAUDE.md and the project context win; the brief only sets the scope for Review 1.

Deadline: working demo by **30 Sep 2026** (Review 1 is 1 Oct 2026).

---

## 0. Working with the existing repo

The repo currently holds `CFOX_Project_Context.md`, `CLAUDE.md`, `README.md` and a file named `gitignore`, on a single `main` branch.

- **Do not rewrite** `CFOX_Project_Context.md`. It is the project's source of truth.
- **`CLAUDE.md`:** keep everything already there. Append a short section at the end:
  "Current phase: Review 1 prototype (Analytics Engine, Scenario Simulator, Anomaly Detection). Scope and build order: docs/PROTOTYPE_BRIEF.md. No LLM, agents, RAG, FastAPI or React in this phase."
- **`README.md`:** keep the project description. Append a "Running the Review 1 prototype" section (install, generate data, run app, run tests).
- **`gitignore`:** the file is missing its leading dot, so Git never applies its rules. Rename it with `git mv gitignore .gitignore`, then make sure it covers `__pycache__/`, `*.pyc`, `.venv/`, `venv/`, `.pytest_cache/`, `.env`, `.streamlit/secrets.toml`, `.DS_Store`, and `data/*.csv` (generated data is reproducible from the seed, so it isn't committed).
- Keep the top-level folders compatible with the full system planned later: `backend/` (FastAPI) and `frontend/` (React) will be added in later phases. Do not create them now.

---

## 1. Goal

A small, honest, working prototype of three CFOX features on synthetic Indian MSME data:

1. **Financial Analytics Engine**: KPIs from a ledger CSV.
2. **Scenario Simulator**: revenue change and hiring, with before/after results.
3. **Anomaly Detection**: Isolation Forest flags unusual transactions, each with a reason.

Every result must show its **evidence**: formula, input values, assumptions and source transaction IDs.

## 2. Non-negotiable rules

- **No LLM anywhere in this prototype.** All numbers come from deterministic Python or scikit-learn.
- Keep the engine a **pure Python package** (`cfox_engine/`) with no UI code in it. The Streamlit app only calls it. The engine will later sit behind FastAPI unchanged.
- Every public engine function returns a result plus an evidence dict (see §6).
- Use a fixed random seed everywhere so the demo is reproducible.
- Currency is INR. Format as ₹ with Indian digit grouping (₹12,34,567).
- Out of scope: agents, RAG, LLM, database, FastAPI, React, auth, forecasting. Do not build these.

## 3. Tech

Python 3.11+, pandas, numpy, scikit-learn, streamlit, plotly, pytest. Put them in `requirements.txt`.

## 4. Repo layout

Existing files are marked *(existing)*; everything else is new.

```
cfox/
├── CFOX_Project_Context.md       (existing, do not edit)
├── CLAUDE.md                     (existing, append a section)
├── README.md                     (existing, append a section)
├── .gitignore                    (renamed from gitignore)
├── requirements.txt
├── docs/
│   └── PROTOTYPE_BRIEF.md        (this file)
├── cfox_engine/                  # pure Python engine, reused by FastAPI later
│   ├── __init__.py
│   ├── data_gen.py               # synthetic dataset generator
│   ├── ingest.py                 # load + validate + clean CSV
│   ├── analytics.py              # KPI engine
│   ├── scenarios.py              # what-if engine
│   ├── anomaly.py                # Isolation Forest + reasons + evaluation
│   ├── evidence.py               # evidence dataclass/helpers
│   └── formatting.py             # ₹ formatting
├── prototype_ui/                 # temporary Streamlit UI for Review 1 only
│   └── streamlit_app.py
├── data/
│   └── .gitkeep                  # generated CSVs land here (git-ignored)
└── tests/
    ├── fixtures/tiny_ledger.csv
    ├── test_analytics.py
    ├── test_scenarios.py
    ├── test_ingest.py
    └── test_anomaly.py
```

The engine package is named `cfox_engine` (not `cfox`) so it is not confused with the repo folder, and so the later FastAPI backend can import it directly.

## 5. Synthetic dataset (`cfox_engine/data_gen.py`)

One fictional manufacturing MSME in Maharashtra, e.g. "Shree Ganesh Packaging Pvt Ltd". 24 months of data: **Oct 2024 – Sep 2026**. CLI: `python -m cfox_engine.data_gen --seed 42 --out data/`.

**Output files**

- `data/ledger.csv`: all transactions (the file the app uploads).
- `data/ground_truth_anomalies.csv`: `transaction_id, anomaly_type` for injected anomalies. **Not** a column in ledger.csv, so the model never sees the labels.
- `data/company.json`: opening cash balance (e.g. ₹45,00,000 on 1 Oct 2024) and company name.
- `data/employees.csv`: employee_id, department, role, monthly_salary.

**ledger.csv columns**

`transaction_id, date, account, transaction_type (credit|debit), amount, vendor, customer, department, category, payment_method (UPI|NEFT|RTGS|Cash|Cheque), invoice_id, gst_amount, description`

- `amount` is **excluding GST**. `gst_amount` is stored separately (e.g. 18% on most goods, 5% on some).
- Credits are revenue from customers. Debits are expenses paid to vendors or salaries.

**Realistic patterns**

- Departments: Production, Sales, Admin, HR, Logistics.
- Revenue: 8–12 customers, 40–80 invoices a month, base about ₹25–35 lakh a month, with festive peaks in Oct–Nov (+20–30%) and a slow Jun–Jul (monsoon, −10%).
- Expense categories: Raw materials (largest, ~45–55% of revenue, varies with revenue), Salaries (monthly, from employees.csv, ~25 employees), Rent (fixed monthly), Utilities, Logistics/Freight, Marketing, Maintenance, Office supplies, Professional fees.
- About 30 vendors, each tied to 1–2 categories, with a typical amount range.
- Choose parameters so the business is **slightly cash-negative in recent months** (net burn > 0), giving a finite, meaningful runway of roughly 8–18 months. Print the resulting runway when generating.

**Injected anomalies** (about 1–2% of debits, recorded in ground truth):

- `duplicate_payment`: same vendor, same amount, 1–3 days apart, different transaction_id.
- `amount_outlier`: a payment 5–10× the vendor's usual amount.
- `new_vendor_large`: a vendor seen only once, with a large payment.
- `odd_timing`: a large cash payment on a Sunday or public holiday.

**Revenue shock:** one month (e.g. Mar 2026) where revenue drops about 30%.

## 6. Evidence object (`cfox_engine/evidence.py`)

```python
@dataclass
class Evidence:
    metric: str                 # e.g. "runway_months"
    value: float | None
    formula: str                # human-readable, e.g. "cash_balance / net_monthly_burn"
    inputs: dict                # named input values used
    assumptions: list[str]
    source_transaction_ids: list[str]   # may be a sample (cap at 50) + count
    notes: str = ""
```

The UI shows this in an expandable "Evidence" panel under every number.

## 7. Analytics Engine (`cfox_engine/analytics.py`)

Use these exact definitions so they can be hand-checked:

| Metric | Definition |
|---|---|
| Monthly revenue | Sum of credit `amount` in the month |
| Monthly expenses | Sum of debit `amount` in the month |
| Net cash flow (month) | revenue − expenses |
| Cash balance | opening balance + cumulative net cash flow (GST ignored in the prototype; state this as an assumption) |
| Gross burn | Mean monthly expenses over the last 3 complete months |
| Net burn | Mean of (expenses − revenue) over the last 3 complete months |
| Runway (months) | cash balance ÷ net burn. If net burn ≤ 0, return `None` and label it "Not burning cash (cash-flow positive)" |
| COGS | Debits in categories Raw materials + Logistics/Freight |
| Gross margin | (revenue − COGS) ÷ revenue, over a chosen period |
| Net profit margin | (revenue − all expenses) ÷ revenue, over a chosen period |
| Department spend | Debits grouped by department and month |
| Top vendors | Debits grouped by vendor, top 10 |

Main function: `compute_summary(ledger_df, company) -> dict[str, Evidence]` plus `monthly_table(ledger_df) -> DataFrame`.

## 8. Scenario Simulator (`cfox_engine/scenarios.py`)

Baseline = the last-3-month averages from the Analytics Engine, held flat into the future (state this assumption).

- `revenue_change(summary, pct)`: e.g. −15. Revenue × (1 + pct/100). COGS scales with revenue proportionally (assumption). Other expenses unchanged.
- `hiring(summary, n_employees, monthly_salary_each)`: adds n × salary to monthly expenses from next month.

Each returns: before and after for **monthly revenue, monthly expenses, net burn, runway, cash balance after 6 and 12 months**, plus an Evidence list and a 12-month projected cash-balance series (before vs after) for a chart.

Edge cases to handle and test: net burn goes from negative to positive, runway becomes `None`, pct = 0 gives identical results, cash balance reaches zero within the horizon (report the month).

## 9. Anomaly Detection (`cfox_engine/anomaly.py`)

- Model: `sklearn.ensemble.IsolationForest(n_estimators=200, contamination=0.02, random_state=42)` on **debit** transactions only.
- Features (engineered, not raw text):
  - log(amount)
  - amount ÷ vendor median amount
  - amount ÷ category median amount
  - vendor transaction count (rarity)
  - day of week, is_weekend
  - is_cash payment
  - `possible_duplicate`: same vendor and same amount within 3 days
- Output per flagged transaction: transaction_id, date, vendor, category, amount, anomaly score, and a **reason string built by deterministic rules** from the features, e.g.:
  - "Amount ₹4,80,000 is 7.8× this vendor's usual ₹61,500"
  - "Same vendor and amount as TXN-001234 two days earlier: possible duplicate"
  - "First payment ever to this vendor, and in the top 1% of amounts"
- `evaluate(flags, ground_truth)`: precision, recall and a confusion summary against `ground_truth_anomalies.csv`.
- Wording rule: always say **"unusual / needs review"**, never "fraud".

## 10. Streamlit app (`prototype_ui/streamlit_app.py`)

Run with `streamlit run prototype_ui/streamlit_app.py`.

- **Sidebar:** "Use sample data" button (runs the generator if data/ is empty) or a CSV upload. Show row count, date range, and validation warnings from `ingest.py`.
- **Tab 1, Financial Overview:** KPI cards (cash balance, gross burn, net burn, runway, gross margin, net margin), a monthly revenue vs expenses chart, a cash-balance line, department spend bars, a top-vendors table. Evidence expander under each KPI.
- **Tab 2, Scenario Simulator:** choose "Revenue change" (slider −50% to +50%) or "Hiring" (number of employees, salary each). Before/after table, a projected cash chart with both lines, an assumptions list, and an evidence expander.
- **Tab 3, Anomalies:** table of flagged transactions sorted by score, reasons shown, a filter by anomaly reason, and an "Evaluation on injected anomalies" box with precision and recall (only when ground truth exists).
- Footer on every tab: "Prototype on synthetic data. All figures computed in Python; no AI language model is used for any number. Decisions remain with the user."
- Keep the design clean: a light theme, one accent colour, consistent ₹ formatting.

## 11. Ingestion (`cfox_engine/ingest.py`)

Validate required columns and types, parse dates (accept `DD-MM-YYYY` and `YYYY-MM-DD`), strip and title-case vendor names, drop exact duplicate rows (log how many), flag negative amounts and missing values. Return `(clean_df, warnings: list[str])`.

## 12. Tests

- `tests/fixtures/tiny_ledger.csv`: about 20 hand-made rows across 3 months with numbers simple enough to check by hand. Write the expected values in comments in the test file.
- Tests for every metric in §7 against those hand values.
- Scenario tests, including every edge case in §8.
- Anomaly test: on the generated data with the seed fixed, recall on injected anomalies is at least 0.6. Report the number; don't tune just to pass.
- `pytest -q` must pass before the demo.

## 13. Build order (one Claude Code session per step is fine)

0. Repo housekeeping (§0): rename `gitignore` to `.gitignore` and extend it, create `docs/`, `data/.gitkeep`, `requirements.txt`, append the phase note to `CLAUDE.md`. Commit as "chore: prototype scaffolding".
1. Scaffold `cfox_engine/` with `evidence.py` and `formatting.py`, plus `tests/`.
2. `data_gen.py`, then generate data and print a summary (months, rows, runway, anomaly count).
3. `ingest.py` + tests.
4. `analytics.py` + the tiny fixture + tests.
5. `scenarios.py` + tests.
6. `anomaly.py` + evaluation + tests.
7. Streamlit app: Tab 1, then Tab 2, then Tab 3.
8. Polish: append the run instructions to `README.md`, check the first-run experience, and get all tests passing.

Commit after each step with a clear message (e.g. `feat(engine): analytics KPIs + tests`).

## 14. Suggested team split for the next 7 days

| Days | Person A | Person B | Person C | Person D |
|---|---|---|---|---|
| 24–25 Sep | Data generator | Anomaly features research | Evidence + formatting modules | Deck edits, speaker notes |
| 26–27 Sep | Analytics Engine + tests | Anomaly module + evaluation | Scenario module + tests | Streamlit Tab 1 |
| 28 Sep | Bug fixes | Streamlit Tab 3 | Streamlit Tab 2 | Integration |
| 29 Sep | Full run-through, fix what breaks, record a backup demo video | | | |
| 30 Sep | Rehearse the presentation with the demo, twice | | | |

**Git workflow.** The repo has one branch (`main`). Keep `main` always runnable:

- Each person works on a branch named after their module: `feat/data-gen`, `feat/analytics`, `feat/scenarios`, `feat/anomaly`, `feat/ui`.
- Open a pull request into `main` when tests pass; another team member glances at it and merges. Merge at least once a day.
- Person A lands `evidence.py`, `formatting.py` and `data_gen.py` first (by 25 Sep evening), since every other module depends on them.
- Freeze `main` on the evening of 29 Sep. After that, only demo-breaking fixes go in.

## 15. Demo script (about 4 minutes)

1. Click "Use sample data". Point out 24 months of ledger data and the validation summary.
2. Tab 1: read out cash balance, net burn and runway. Open the runway evidence panel and show the formula and inputs.
3. Tab 2: set revenue to −15%. Show runway before vs after and the assumptions. Then try hiring 3 people at a salary the panel suggests.
4. Tab 3: open the top flagged transaction and read its reason. Show precision/recall against injected anomalies. Say "unusual, needs review", not "fraud".
5. Close: "Everything you saw was computed in Python. In the full system, agents will call these same functions and an LLM will only explain the evidence."

## 16. Acceptance checklist

- [ ] `.gitignore` works (no `__pycache__` or generated CSVs in the repo) and `CFOX_Project_Context.md` is unchanged.
- [ ] `git clone`, `pip install -r requirements.txt`, `python -m cfox_engine.data_gen --seed 42 --out data/`, then `streamlit run prototype_ui/streamlit_app.py` works on a fresh laptop.
- [ ] Sample data generates in under 10 seconds with seed 42.
- [ ] All three tabs work with no errors.
- [ ] Every KPI and scenario number has an evidence panel.
- [ ] `pytest -q` passes.
- [ ] No LLM or API key is required anywhere.
- [ ] A backup screen recording of the demo exists.
