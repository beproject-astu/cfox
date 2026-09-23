# CFOX Review 1 Prototype: Complete Guide

This guide explains how the Review 1 prototype works, end to end: what it does, where each piece of code lives, how every number is calculated, and answers to questions a reviewer is likely to ask. The build scope is set by [`PROTOTYPE_BRIEF.md`](./PROTOTYPE_BRIEF.md). The full system design is in [`../CFOX_Project_Context.md`](../CFOX_Project_Context.md).

All figures quoted below come from running the code on the sample data with seed 42. They are not estimates.

---

## Contents

1. [What the prototype is](#1-what-the-prototype-is)
2. [Running it](#2-running-it)
3. [Architecture and data flow](#3-architecture-and-data-flow)
4. [Repository map](#4-repository-map)
5. [The synthetic dataset](#5-the-synthetic-dataset)
6. [Ingestion and validation](#6-ingestion-and-validation)
7. [The Evidence object](#7-the-evidence-object)
8. [Financial Analytics Engine](#8-financial-analytics-engine)
9. [Scenario Simulator](#9-scenario-simulator)
10. [Anomaly Detection](#10-anomaly-detection)
11. [The Streamlit app](#11-the-streamlit-app)
12. [Tests](#12-tests)
13. [Assumptions in one place](#13-assumptions-in-one-place)
14. [Possible doubts, with answers](#14-possible-doubts-with-answers)
15. [Known limitations and what comes next](#15-known-limitations-and-what-comes-next)
16. [Glossary](#16-glossary)

---

## 1. What the prototype is

A small working version of three CFOX features, run on 24 months of synthetic data for one fictional Indian MSME:

| Feature | Question it answers | Engine file |
|---|---|---|
| **Financial Analytics Engine** | How much cash do we have, how fast are we burning it, how long will it last, what are our margins? | `cfox_engine/analytics.py` |
| **Scenario Simulator** | What happens to cash and runway if revenue changes by X%, or if we hire N people? | `cfox_engine/scenarios.py` |
| **Anomaly Detection** | Which payments look unusual and need a human to review them, and why? | `cfox_engine/anomaly.py` |

Every number comes with **evidence**: the formula, the input values, the assumptions and the source transaction IDs.

**Not in this prototype** (planned for later phases): LLM explanations, the multi-agent layer, RAG, forecasting (Prophet/XGBoost), the Decision Engine, FastAPI, React and PostgreSQL. **No language model is used anywhere.** Every number comes from plain Python (pandas/numpy) or scikit-learn.

---

## 2. Running it

```bash
python -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r requirements.txt                         # Python 3.11+
python -m cfox_engine.data_gen --seed 42 --out data/    # optional; the app can do this
streamlit run prototype_ui/streamlit_app.py
pytest -q
```

In the app, click **Use sample data** in the sidebar. If `data/` is empty, the app runs the generator first (under a second).

The generator prints a summary:

```
Shree Ganesh Packaging Pvt Ltd: wrote 2,483 ledger rows to data/ in 0.2s
  months: 24 (01 Oct 2024 to 30 Sep 2026)
  credits: 1,440  debits: 1,043
  injected anomalies: 16 ({'duplicate_payment': 4, 'odd_timing': 4, 'new_vendor_large': 4, 'amount_outlier': 4})
  employees: 25
  cash balance: ₹49,80,050  net burn: ₹3,46,923/month  runway: 14.4 months
```

---

## 3. Architecture and data flow

```mermaid
flowchart LR
    G["data_gen.py<br/>synthetic MSME data"] --> CSV["data/ledger.csv<br/>company.json<br/>employees.csv"]
    U["User's CSV upload"] --> I
    CSV --> I["ingest.py<br/>validate + clean"]
    I --> A["analytics.py<br/>KPIs"]
    A --> S["scenarios.py<br/>what-if"]
    I --> N["anomaly.py<br/>Isolation Forest + reasons"]
    GT["ground_truth_anomalies.csv"] --> E["anomaly.evaluate()<br/>precision / recall"]
    N --> E
    A --> EV["Evidence objects"]
    S --> EV
    N --> EV
    EV --> UI["prototype_ui/streamlit_app.py<br/>display only"]
```

How this maps to the full CFOX pipeline (`Financial Data → Data Cleaning → Analytics Engine → ML / Scenario Engine → Decision Engine → Evidence Layer → RAG → LLM → Dashboard`):

| Full-system stage | Review 1 prototype | Status |
|---|---|---|
| Financial Data | `data_gen.py` (synthetic) or CSV upload | Built |
| Data Cleaning | `ingest.py` | Built |
| Financial Analytics Engine | `analytics.py` | Built (subset of metrics) |
| ML Models | `anomaly.py` (Isolation Forest) | Built; forecasting not yet implemented |
| Scenario Engine | `scenarios.py` (revenue change, hiring) | Built (2 of the planned scenarios) |
| Decision Engine | none | Not yet implemented |
| Evidence Layer | `evidence.py`, attached to every result | Built |
| RAG, LLM, agents | none | Not yet implemented (out of scope) |
| Dashboard | Streamlit (temporary) | Built; React planned |

**The key design rule:** `cfox_engine/` is a pure Python package with no UI code and no LLM calls. The Streamlit app only calls it and displays results. When FastAPI is added, its endpoints will call these same functions unchanged, and later the agents will call those endpoints.

---

## 4. Repository map

```
cfox/
├── cfox_engine/              the engine (pure Python, reusable)
│   ├── __init__.py           exports Evidence, format_inr
│   ├── data_gen.py           synthetic dataset generator + CLI
│   ├── holidays.py           public-holiday list shared by data_gen and anomaly
│   ├── ingest.py             load, validate, clean a ledger CSV
│   ├── evidence.py           Evidence dataclass + make_evidence helper
│   ├── formatting.py         ₹ formatting with Indian digit grouping
│   ├── analytics.py          KPIs, monthly table, department spend, top vendors
│   ├── scenarios.py          revenue_change(), hiring(), Baseline, ScenarioResult
│   └── anomaly.py            build_features(), detect_anomalies(), evaluate()
├── prototype_ui/
│   └── streamlit_app.py      temporary UI for Review 1 (display only)
├── tests/
│   ├── fixtures/tiny_ledger.csv   22 hand-made rows for hand-checkable tests
│   ├── conftest.py           shared fixtures (seed-42 dataset)
│   ├── test_formatting.py    ₹ formatting, evidence capping
│   ├── test_ingest.py        date formats, cleaning, warnings
│   ├── test_analytics.py     every KPI against hand-calculated values
│   ├── test_scenarios.py     scenarios and all edge cases
│   ├── test_anomaly.py       recall, reason rules, evaluation maths
│   └── test_app_smoke.py     app loads and every tab renders
├── data/                     generated files land here (git-ignored)
├── docs/                     PROTOTYPE_BRIEF.md, this guide
├── .streamlit/config.toml    light theme, one accent colour
└── requirements.txt
```

---

## 5. The synthetic dataset

**File:** `cfox_engine/data_gen.py` · **Run:** `python -m cfox_engine.data_gen --seed 42 --out data/`

### The company

**Shree Ganesh Packaging Pvt Ltd**, a corrugated-box maker in Bhiwandi, Maharashtra. The company, customers, vendors and employees are all fictional. The only real names are public bodies such as MSEDCL (the state electricity distributor). Opening cash is **₹45,00,000 on 1 Oct 2024**. The data runs **Oct 2024 to Sep 2026** (24 months).

### Output files

| File | Contents |
|---|---|
| `data/ledger.csv` | All 2,483 transactions. This is the file the app analyses. |
| `data/ground_truth_anomalies.csv` | `transaction_id, anomaly_type` for the 16 injected anomalies. **Kept separate so the model never sees the labels.** |
| `data/company.json` | Company name, opening cash balance and date, `data_through` (30 Sep 2026), seed |
| `data/employees.csv` | 25 employees: `employee_id, department, role, monthly_salary` (current salary) |

### Ledger columns

`transaction_id, date, account, transaction_type (credit|debit), amount, vendor, customer, department, category, payment_method (UPI|NEFT|RTGS|Cash|Cheque), invoice_id, gst_amount, description`

- `amount` **excludes GST**. GST is stored separately in `gst_amount` (18% on most goods, 5% on freight and some sales, 0% on salaries and electricity).
- Credits are sales invoices to customers. Debits are payments to vendors and payroll.
- The `account` values follow Tally-style ledger names (for example "Purchase - Raw Materials", "Freight Outward", "Salaries & Wages").

### How the numbers are generated

| Item | Rule |
|---|---|
| **Revenue** | Base ₹30 lakh/month × seasonality × small random noise (±3%). Split into 40–80 invoices a month across 10 customers, with bigger customers weighted more heavily. |
| **Seasonality** | Festive peak Oct (+26%) and Nov (+22%); monsoon dip Jun–Jul (−10%); Sep +6% (pre-festive orders). |
| **Revenue shock** | Mar 2026 revenue × 0.70 (a 30% drop). |
| **FY 2026-27 change** (from Apr 2026) | A large customer cuts orders (revenue × 0.93), input costs rise, salaries get an 8% increment. This is what makes the business slightly cash-negative in recent months. |
| **Raw materials** | 41% of that month's revenue before Apr 2026, 49% from Apr 2026. Paid to 8 raw-material vendors, each with a typical bill size. |
| **Freight** | 4.5% of revenue, paid to 4 logistics vendors. |
| **Salaries** | One payroll debit per department on the last business day of the month, from `employees.csv`. Before Apr 2026 it is current salary ÷ 1.08. |
| **Rent** | ₹3,00,000 fixed, monthly. |
| **Utilities** | Electricity (~₹1.18 lakh, higher in Apr–May), water, internet. |
| **Other** | Marketing ~₹65k, maintenance ~₹55k, office supplies ~₹18k, professional fees ~₹60k a month, spread over a few payments. |
| **Dates** | Normal transactions fall on business days only: not Sundays and not public holidays (list in `holidays.py`). Saturdays are working days. |
| **Vendors** | 30 regular vendors, each tied to one category with a typical amount. Each payment is the typical amount × a lognormal factor (about ±20%). |

The generator's cost ratios were tuned across 10 seeds (40–49) so that recent net burn is positive for every seed and runway is finite. Seed 42 gives 14.4 months.

### Injected anomalies (about 1.5% of debits, 4 of each type)

| Type | How it is injected |
|---|---|
| `duplicate_payment` | Copies an existing payment (same vendor, same amount) to a new transaction ID dated 1–3 business days later. |
| `amount_outlier` | Changes an existing payment to 5–10× that vendor's typical amount. |
| `new_vendor_large` | Adds a payment of ₹2.8–6.5 lakh to a vendor that appears only once in the whole ledger. |
| `odd_timing` | Adds a ₹1.5–4 lakh **cash** payment on a Sunday or public holiday. |

The seed-42 anomalies are:

| ID | Date | Vendor | Amount | Type |
|---|---|---|---|---|
| TXN-000268 | 17 Dec 2024 | Bhiwandi Nizampur Municipal Water | ₹7,850 | duplicate_payment |
| TXN-000456 | 07 Feb 2025 | Kolhapur Recycled Fibres | ₹56,180 | duplicate_payment |
| TXN-000541 | 02 Mar 2025 | Shree Swami Samarth Electricals | ₹3,19,500 | odd_timing |
| TXN-000545 | 04 Mar 2025 | Unity Engineering Solutions | ₹5,33,000 | new_vendor_large |
| TXN-000807 | 13 May 2025 | Bhiwandi Nizampur Municipal Water | ₹9,390 | duplicate_payment |
| TXN-000960 | 24 Jun 2025 | Jai Malhar Tempo Services | ₹65,430 | amount_outlier |
| TXN-000975 | 29 Jun 2025 | Ganesh Diesel Point | ₹2,11,500 | odd_timing |
| TXN-001207 | 12 Sep 2025 | Pixel Pune Digital Marketing | ₹76,580 | duplicate_payment |
| TXN-001237 | 24 Sep 2025 | Sterling Business Advisory | ₹3,91,000 | new_vendor_large |
| TXN-001262 | 01 Oct 2025 | Apex Industrial Traders | ₹6,02,000 | new_vendor_large |
| TXN-001336 | 22 Oct 2025 | Mumbai Pune Transport Co | ₹2,50,500 | odd_timing |
| TXN-001778 | 25 Feb 2026 | Annapurna Pantry Supplies | ₹18,560 | amount_outlier |
| TXN-002168 | 25 Jun 2026 | Sahyadri Roadways | ₹2,21,990 | amount_outlier |
| TXN-002264 | 27 Jul 2026 | Ganesh Diesel Point | ₹90,410 | amount_outlier |
| TXN-002359 | 23 Aug 2026 | Datta Stationery Mart | ₹1,90,500 | odd_timing |
| TXN-002418 | 09 Sep 2026 | Rapid Cargo Movers | ₹2,88,000 | new_vendor_large |

**Reproducibility:** everything uses `numpy.random.default_rng(seed)`. The same seed always produces byte-identical files, which is why the generated CSVs are not committed to git.

---

## 6. Ingestion and validation

**File:** `cfox_engine/ingest.py` · **Main function:** `load_ledger(source) -> (clean_df, warnings)`

`source` can be a file path, an uploaded file object or a DataFrame. The steps run in this order:

1. **Column check.** Headers are lower-cased and trimmed. If any of the 13 required columns is missing, a `LedgerValidationError` is raised (the app shows it as an error). Extra columns are ignored, with a warning.
2. **Exact duplicate rows** (every column identical) are dropped, and the count is reported. Note that a *duplicate payment* with a different transaction ID is **not** an exact duplicate row, so it is kept for the anomaly engine to find.
3. **transaction_type** is lower-cased. Rows that are not `credit` or `debit` are dropped, with a warning.
4. **amount** is converted to a number. Non-numeric values are reported.
5. **date** accepts `YYYY-MM-DD` and `DD-MM-YYYY` (also `DD/MM/YYYY`, common in Tally exports). Anything else, including impossible dates like 31-02-2026, is reported as invalid. MM-DD-YYYY is deliberately **not** accepted because it is ambiguous with Indian DD-MM-YYYY.
6. Rows missing `transaction_id`, `date`, `transaction_type` or `amount` cannot be used in any calculation, so they are **dropped, with a warning**.
7. Repeated transaction IDs are **warned about** but kept.
8. **Negative amounts** are **kept but flagged** with the first few IDs, since they may be legitimate reversals that a person should check.
9. A missing `gst_amount` is treated as 0, with a warning.
10. **Vendor and customer names** are trimmed, extra spaces collapsed and title-cased, with acronyms kept (`"  shree   BALAJI traders "` → `"Shree BALAJI Traders"`, `MSEDCL` stays `MSEDCL`). This stops "patil estates" and "Patil Estates" from counting as two vendors.
11. Payment methods are normalised (`upi` → `UPI`, and so on). Debits without a vendor, credits without a customer and rows without a category produce warnings.

The sample data produces **no warnings**. The sidebar shows every warning for an uploaded file.

---

## 7. The Evidence object

**File:** `cfox_engine/evidence.py`

```python
@dataclass
class Evidence:
    metric: str                        # e.g. "runway_months"
    value: float | None
    formula: str                       # human-readable, e.g. "cash_balance ÷ net_burn"
    inputs: dict                       # the named values that went into the formula
    assumptions: list[str]
    source_transaction_ids: list[str]  # first 50 IDs only
    notes: str = ""
    source_count: int = 0              # total number of source transactions
    label: str = ""                    # display text when value is None, e.g. "Not burning cash"
```

- Every public engine function returns its result together with Evidence. `compute_summary()` returns a `dict[str, Evidence]`, where the Evidence *is* the result. `department_spend()`, `top_vendors()` and `detect_anomalies()` return `(table, Evidence)`. Scenarios return a `ScenarioResult` with a list of Evidence.
- **Why cap at 50 IDs:** cash balance draws on all 2,483 transactions. Listing them all would swamp the UI (and later an LLM prompt), so the first 50 are kept and `source_count` records the true total.
- `make_evidence(...)` builds one and applies the cap.
- **Why this matters for the full system:** the planned LLM layer will receive Evidence objects, not raw data. It can then explain "runway is 14.4 months because cash is ₹49.8 L and net burn is ₹3.47 L/month" without calculating anything itself.

---

## 8. Financial Analytics Engine

**File:** `cfox_engine/analytics.py` · **Main functions:** `compute_summary(ledger_df, company, period=None)`, `monthly_table(ledger_df, opening_balance=None)`, `department_spend(ledger_df)`, `top_vendors(ledger_df, n=10)`

### Key definitions

- **Month:** calendar month of the transaction date.
- **Complete month:** a month whose last day is on or before the "data through" date. That date is `company["data_through"]` if set, otherwise the last transaction date. This matters because a half-finished month would understate expenses and distort burn. For the sample data, Sep 2026 is complete.
- **Burn window:** the last 3 complete months. For seed 42 that is Jul, Aug and Sep 2026.
- **Margin period:** the last 12 complete months by default (Oct 2025 to Sep 2026), or any `period=("2026-02", "2026-03")` passed in.

### Metric definitions (from the brief, §7) and seed-42 values

| Metric | Formula | Seed-42 value |
|---|---|---|
| Monthly revenue | sum of credit `amount` in the month | chart |
| Monthly expenses | sum of debit `amount` in the month | chart |
| Net cash flow | revenue − expenses | monthly table |
| **Cash balance** | opening balance + total revenue − total expenses | **₹49,80,050** |
| **Gross burn** | mean monthly expenses over the burn window | **₹31,27,277** / month |
| **Net burn** | mean of (expenses − revenue) over the burn window | **₹3,46,923** / month |
| **Runway** | cash balance ÷ net burn; `None` if net burn ≤ 0 ("Not burning cash (cash-flow positive)") | **14.4 months** |
| COGS | debits in categories *Raw materials* + *Logistics/Freight* | ₹1,94,35,370 (12 months) |
| **Gross margin** | (revenue − COGS) ÷ revenue over the margin period | **44.2%** |
| **Net profit margin** | (revenue − all expenses) ÷ revenue over the margin period | **−3.1%** |
| Department spend | debits grouped by department and month | stacked bar chart |
| Top vendors | debits grouped by vendor, top 10 by total paid | table |
| Avg monthly revenue / COGS | means over the burn window (the scenario baseline) | ₹27,80,353 / ₹16,85,840 |

Seed-42 net burn by month: Jul 2026 ₹2,61,140 · Aug ₹3,65,640 · Sep ₹4,13,990 → mean ₹3,46,923. Runway = 49,80,050 ÷ 3,46,923 = 14.35 months.

### A worked example you can check by hand

The test fixture `tests/fixtures/tiny_ledger.csv` has 22 rows over Jan–Mar 2026, with opening balance ₹1,00,000:

| Month | Revenue | Expenses | COGS | Net cash flow |
|---|---|---|---|---|
| Jan | 80,000 | 50,000 | 25,000 | +30,000 |
| Feb | 60,000 | 70,000 | 35,000 | −10,000 |
| Mar | 40,000 | 70,000 | 30,000 | −30,000 |

- Cash balance = 1,00,000 + 1,80,000 − 1,90,000 = **90,000**
- Gross burn = (50,000 + 70,000 + 70,000) ÷ 3 = **63,333.33**
- Net burn = (−30,000 + 10,000 + 30,000) ÷ 3 = **3,333.33**
- Runway = 90,000 ÷ 3,333.33 = **27.0 months**
- Gross margin = (1,80,000 − 90,000) ÷ 1,80,000 = **50%**; net margin = −10,000 ÷ 1,80,000 = **−5.6%**

`tests/test_analytics.py` asserts exactly these numbers.

---

## 9. Scenario Simulator

**File:** `cfox_engine/scenarios.py` · **Main functions:** `revenue_change(summary, pct)`, `hiring(summary, n_employees, monthly_salary_each)`

### Baseline

The baseline is the burn-window averages from the Analytics Engine, **held flat for 12 months**:

- monthly revenue R = avg monthly revenue (₹27,80,353)
- monthly expenses E = gross burn (₹31,27,277)
- monthly COGS C = avg monthly COGS (₹16,85,840)
- starting cash = current cash balance (₹49,80,050)
- projection months = the 12 months after the data-through date (Oct 2026 to Sep 2027)

`Baseline.from_summary(summary)` builds this. You can also construct a `Baseline` directly, which the tests do for edge cases.

### The two scenarios

| Scenario | New revenue | New expenses |
|---|---|---|
| `revenue_change(pct)` | R × (1 + pct/100) | E − C + C × (1 + pct/100), i.e. COGS scales with revenue and everything else stays fixed |
| `hiring(n, s)` | R (unchanged) | E + n × s |

For both, before and after are computed with the same formulas:

- net burn = expenses − revenue
- runway = cash ÷ net burn (`None` if net burn ≤ 0)
- cash after *t* months = cash − *t* × net burn, reported for t = 6 and 12 and as a 12-point series for the chart
- **cash-zero month** = the first projected month where cash ≤ 0 (or `None` if cash stays positive for all 12 months)

A negative projected cash figure is shown as-is. It means a **funding shortfall** (the business would need an OD/CC limit or a loan), not a real negative bank balance.

### Output: `ScenarioResult`

| Field | Contents |
|---|---|
| `before`, `after` | dicts of monthly revenue, monthly expenses, net burn, runway, cash after 6 and 12 months |
| `comparison_table()` | metric / before / after / change as a DataFrame |
| `projection` | month, cash_before, cash_after (12 rows) |
| `cash_zero_month` | `{"before": ..., "after": ...}` |
| `assumptions` | the full assumption list, shown in the UI |
| `evidence` | one Evidence per after-metric, with formula and all inputs |

### Seed-42 examples (the demo)

| | Before | Revenue −15% | Hire 3 × ₹25,000 |
|---|---|---|---|
| Monthly revenue | ₹27,80,353 | ₹23,63,300 | ₹27,80,353 |
| Monthly expenses | ₹31,27,277 | ₹28,74,401 | ₹32,02,277 |
| Net burn | ₹3,46,923 | ₹5,11,100 | ₹4,21,923 |
| Runway | 14.4 months | 9.7 months | 11.8 months |
| Cash after 12 months | ₹8,16,970 | −₹11,53,154 | −₹83,030 |
| Cash reaches zero | not within 12 months | Jul 2027 | Sep 2027 |

Note that with −15% revenue, expenses also fall (by ₹2,52,876) because raw materials and freight scale down with sales. Net burn rises by less than the revenue lost.

### Edge cases (all tested)

| Case | Behaviour |
|---|---|
| pct = 0 | before and after are identical |
| Revenue rises enough that net burn ≤ 0 | runway becomes `None` with the label "Not burning cash (cash-flow positive)" |
| Net burn goes from negative to positive (e.g. hiring at a cash-positive business) | runway goes from `None` to a number |
| Cash hits zero inside the horizon | the month is reported ("Mar 2027") |
| pct < −100, or negative hires/salary | `ValueError` |

---

## 10. Anomaly Detection

**File:** `cfox_engine/anomaly.py` · **Main functions:** `build_features(ledger_df)`, `detect_anomalies(ledger_df)`, `evaluate(flags, ground_truth, n_debits)`

### Step 1: features (debits only)

Only payments are scored. Sales credits are not. The model sees engineered numbers, never raw text:

| Feature | Meaning | Catches |
|---|---|---|
| `log_amount` | log of the amount (compresses ₹500 to ₹15 lakh into a usable range) | very large payments |
| `vendor_ratio` | amount ÷ that vendor's median payment | amount outliers |
| `category_ratio` | amount ÷ that category's median payment | big payments in a normally small category |
| `vendor_count` | number of payments to the vendor in the ledger | new or rare vendors |
| `day_of_week` | 0 = Monday … 6 = Sunday | odd timing |
| `is_weekend` | 1 if Sunday (6-day working week) | odd timing |
| `is_public_holiday` | 1 if the date is in `holidays.py` | odd timing |
| `is_cash` | 1 if paid in cash | large cash payments |
| `possible_duplicate` | 1 if an **earlier** payment to the same vendor for the same amount was made within 3 days | duplicate payments |

Only the later payment of a duplicate pair is marked, because the earlier one is presumably the genuine payment. The helper column `duplicate_of` records which earlier transaction it matched.

### Step 2: the model

```python
IsolationForest(n_estimators=200, contamination=0.02, random_state=42)
```

**How Isolation Forest works, in brief:** it builds 200 random trees. Each tree repeatedly picks a random feature and a random split value. Unusual points differ from the crowd, so they get separated ("isolated") after only a few splits. Normal points need many. The average path length across the trees becomes the score. `contamination=0.02` tells the model to set its threshold so that about 2% of payments are flagged: 21 of 1,043 here.

The code reports `anomaly_score = −decision_function`. **Above 0 means flagged, and higher means more unusual.** The model is unsupervised: it is fitted on the ledger it scores, and it never sees the ground-truth labels.

### Step 3: the reason string (deterministic rules, not the model)

Isolation Forest says *that* something is unusual, not *why*. The reason is built by fixed rules from the features, checked in this order, and all the rules that match are joined together:

| Rule | Reason text (example) | Filter tag |
|---|---|---|
| `possible_duplicate` = 1 | "Same vendor and amount as TXN-000451 1 day earlier: possible duplicate" | Possible duplicate |
| vendor has ≥ 3 payments and vendor_ratio ≥ 3 | "Amount ₹1,90,500 is 46.6× this vendor's usual ₹4,090" | Amount unusual for vendor |
| vendor_count = 1 | "First and only payment to this vendor, and in the top 1% of amounts" (the second half only if true) | New or rare vendor |
| vendor_count = 2 | "Rarely used vendor (2 payments in the ledger)" | New or rare vendor |
| Sunday or public holiday | "Paid on a Sunday, when the business is normally closed" | Sunday / holiday payment |
| cash and amount ≥ ₹50,000 | "Large cash payment of ₹1,90,500" | Large cash payment |
| category_ratio ≥ 5 (and no vendor-ratio reason) | "Amount ₹5,33,000 is 32.4× the typical Maintenance payment (₹16,460)" | Amount unusual for category |
| none of the above | "Unusual combination of amount, vendor and timing compared with other payments" | Unusual combination |

The wording is always "unusual / needs review". The word "fraud" is never used, and a test checks this.

### Step 4: evaluation

`evaluate()` compares the flagged IDs with `ground_truth_anomalies.csv`:

- **Precision** = true positives ÷ all flags: "of what we flagged, how much was an injected anomaly"
- **Recall** = true positives ÷ all injected anomalies: "of the injected anomalies, how many did we catch"
- plus true/false positives and negatives, recall per anomaly type, and the list of missed IDs

### Seed-42 results (reported as measured, not tuned)

| | |
|---|---|
| Flagged | 21 of 1,043 debits |
| Precision | **0.48** (10 of 21) |
| Recall | **0.62** (10 of 16); the brief's test requires ≥ 0.6 |
| odd_timing | 4 / 4 caught |
| amount_outlier | 3 / 4 (missed TXN-001778, ₹18,560 at a pantry vendor: small in absolute terms) |
| new_vendor_large | 3 / 4 (missed TXN-001262, ₹6,02,000 in festive October) |
| duplicate_payment | **0 / 4** caught |

**Why duplicates are missed:** the `possible_duplicate` feature marks exactly the 4 injected duplicates and nothing else, so the signal is perfect. But a duplicate's amount, vendor and date are all normal, and Isolation Forest picks split features at random. A single rare yes/no column among nine is rarely used to isolate a point. This is a real limitation of the model, not a bug. The planned fix (not yet implemented, awaiting a team decision) is a deterministic duplicate rule running alongside the model.

**The 11 "false positives"** are real payments that do look unusual. Most are small welding, pantry and stationery payments whose amounts vary a lot relative to their medians. They count as false positives only because they were not *injected*. In real use a reviewer would just clear them.

---

## 11. The Streamlit app

**File:** `prototype_ui/streamlit_app.py` · **Run:** `streamlit run prototype_ui/streamlit_app.py`

The app contains **no calculations**. It calls engine functions, formats the results (₹ with Indian grouping, lakh on chart axes) and displays them. Expensive calls (`compute_summary`, `detect_anomalies`) are cached with `st.cache_data`, so moving a slider does not re-train the model.

### Sidebar

- **Use sample data:** loads `data/ledger.csv`, `company.json`, `employees.csv` and the ground truth, generating them first if `data/` is empty.
- **Upload a ledger CSV:** must have the 13 columns. Since an upload has no `company.json`, there is an **opening cash balance** input (default ₹45,00,000). Uploads have no ground truth and no employee list.
- Shows the company name, row count, date range and every validation warning from `ingest.py`.

### Tab 1: Financial Overview

- Six KPI cards: cash balance, gross burn, net burn, runway, gross margin, net profit margin. Each has an **Evidence** expander with formula, inputs, assumptions and source transaction IDs.
- Monthly revenue vs expenses (line chart)
- Month-end cash balance (line chart)
- Department spend by month (stacked bars) + evidence
- Top 10 vendors table + evidence
- A monthly table expander with every month's revenue, expenses, COGS, net flow, cash and transaction count

### Tab 2: Scenario Simulator

- Choose **Revenue change** (slider −50% to +50%) or **Hiring** (number of people and salary each). For hiring, a caption shows the median current salary overall and by department from `employees.csv` as a reference.
- Before/after table, a message saying whether and when projected cash hits zero, and a 12-month projected cash chart (before solid, after dashed)
- Full assumptions list, and one evidence expander per after-metric

### Tab 3: Anomalies

- Count of payments flagged for review
- Table sorted by score with the reason; a **filter by reason tag**
- **Inspect a flagged payment:** full reason plus the feature values behind it (vendor ratio and median, category ratio, vendor payment count, weekday/holiday, cash, duplicate match, score)
- Evidence on how flags are produced
- **Evaluation on injected anomalies** box (sample data only): precision, recall, caught count, flags not in ground truth, recall by type

Every tab ends with the footer: *"Prototype on synthetic data. All figures computed in Python; no AI language model is used for any number. Decisions remain with the user."*

---

## 12. Tests

Run `pytest -q`. There are 37 tests, and they take about 6 seconds.

| File | What it proves |
|---|---|
| `test_formatting.py` | ₹12,34,567 grouping, negatives, lakh/crore short forms; evidence ID cap at 50 |
| `test_ingest.py` | both date formats, rejection of invalid dates, name cleaning with acronyms, exact-duplicate removal, every warning type, missing columns raise an error, the sample data loads with no warnings |
| `test_analytics.py` | every §7 metric against the hand-calculated fixture; a custom margin period; runway `None` when not burning; an incomplete month excluded from burn but included in cash; the sample data's runway is between 8 and 18 months |
| `test_scenarios.py` | pct = 0 gives identical results; −15% exact numbers; +20% makes runway `None`; hiring exact numbers and cash-zero month; net burn negative → positive; invalid inputs |
| `test_anomaly.py` | recall ≥ 0.6 on seed 42 (and prints precision/recall per type); deterministic output; every flag has a reason; no "fraud" wording; only debits scored; the duplicate feature and each reason rule on small hand-made ledgers; the confusion-matrix maths |
| `test_app_smoke.py` | the app loads sample data, all tabs render with no exceptions, the footer appears on all 3 tabs |

---

## 13. Assumptions in one place

**Data and accounting**
- Amounts exclude GST; GST collected and paid is ignored in the prototype.
- Cash basis: every transaction is treated as settled in bank/cash on its date. There are no receivables, payables or credit periods.
- The opening balance is dated before the first transaction.
- COGS = Raw materials + Logistics/Freight.

**Analytics**
- Burn and runway use the last 3 complete months; margins use the last 12 complete months unless another period is given.
- Runway assumes future months burn at the same average rate as the burn window.

**Scenarios**
- The baseline is held flat for 12 months: no seasonality, growth, financing, capex or tax payments.
- For revenue change: COGS scales proportionally; all other costs stay fixed.
- For hiring: joiners start next month; salaries stay constant (no increments or attrition); only gross salary is counted (no PF/ESIC, recruitment or equipment cost); hires don't change revenue.

**Anomalies**
- Sunday is the weekly off day; the public-holiday list is approximate (Maharashtra).
- Duplicate = same vendor and amount within 3 days of an earlier payment.
- About 2% of payments are always flagged.
- A flag means unusual / needs review, not wrongdoing.

**Human in the loop:** nothing is executed automatically. The simulator shows outcomes; it does not recommend.

---

## 14. Possible doubts, with answers

### About the approach

**Q: Where is the AI? This looks like plain Python.**
It is deliberate. CFOX's core rule is that an LLM must never be the source of a financial number, because LLMs can produce confident, wrong arithmetic. Review 1 builds the trusted foundation that every later layer depends on: the deterministic Analytics Engine, the Scenario Engine and an ML model (Isolation Forest). In the full system, agents will call these same functions and an LLM will only explain the Evidence they return.

**Q: Is Isolation Forest "AI"?**
It is a machine-learning model (an unsupervised tree ensemble from scikit-learn) that learns what normal payments look like from the data itself, with no labels. It is the ML part of this prototype. Forecasting models (Prophet/XGBoost/LSTM) come in a later phase; that choice is not yet made.

**Q: Why synthetic data instead of real company data?**
Real MSME ledgers are confidential and hard to get in time for Review 1. Synthetic data also gives us something real data cannot: **known answers**. Because we injected the anomalies ourselves, we can measure precision and recall honestly. The generator mirrors Indian MSME patterns (festive and monsoon seasonality, GST, UPI/NEFT/RTGS/cash/cheque, Tally-style ledger names), and the uploader accepts a real CSV in the same format.

**Q: Did you tune the data or the model to get good results?**
The data parameters were tuned for one purpose only, stated in the brief: to make the business slightly cash-negative so runway is finite. They were checked across 10 seeds, not just 42. The anomaly model uses exactly the brief's settings (200 trees, 2% contamination, seed 42) and was **not** tuned to pass the recall test. That is why we openly report 0/4 duplicates caught.

**Q: Why Streamlit if the plan says React + FastAPI?**
Streamlit is a temporary display layer for Review 1 so that the team's effort goes into the engine. The engine (`cfox_engine/`) has no UI code, so FastAPI will import it unchanged and React will replace Streamlit without any change to the calculations.

**Q: Why is the package called `cfox_engine` and not `cfox`?**
So it is not confused with the repository folder `cfox/`, and so the later FastAPI backend can `import cfox_engine` directly.

### About the numbers

**Q: How do I verify a number?**
Open its Evidence expander. It shows the formula, every input value and the transactions used. For example, runway: 49,80,050 ÷ 3,46,923 = 14.35. For a fully hand-checkable version, see the 22-row fixture in §8.

**Q: Why is gross burn ₹31 lakh but net burn only ₹3.5 lakh?**
Gross burn is everything you spend each month. Net burn is what you spend *minus what you earn*, so it is the actual monthly drop in cash. Runway uses net burn.

**Q: Why use the last 3 months and not the whole 24?**
Runway should reflect the current state of the business. The last 24 months include a profitable FY 2024-25 that no longer applies (costs and salaries rose in Apr 2026). Three months smooths out one-off spikes without going stale. This is the brief's definition.

**Q: What if the current month is only half over?**
It is excluded from burn (a half month would understate expenses), but its transactions still count towards the cash balance. There is a test for this.

**Q: Why is runway sometimes "Not burning cash"?**
If revenue ≥ expenses on average, cash is growing and runway is infinite. Returning a huge number or dividing by zero would be wrong, so the engine returns `None` with that label.

**Q: Why is net profit margin negative when gross margin is 44%?**
Gross margin only subtracts COGS (raw materials and freight). Salaries (~₹7.5 lakh/month), rent (₹3 lakh), utilities and other overheads take the rest. Over Oct 2025 to Sep 2026 total expenses exceed revenue by 3.1%.

**Q: Why ignore GST?**
GST collected on sales is owed to the government, and GST paid on purchases is mostly claimable as input tax credit. Modelling the monthly GSTR-3B payment cycle is out of scope for Review 1. Using amounts excluding GST keeps revenue and expense figures true. This is stated as an assumption on every metric.

**Q: Isn't a cash balance built only from the ledger unrealistic?**
Yes. It is a cash-basis simplification: every invoice is assumed paid on its date. Real MSMEs have 30–90 day receivables. A later version could reconcile against bank statements.

### About scenarios

**Q: Why does cutting revenue by 15% also cut expenses?**
Less sales means less raw material bought and less freight. We assume COGS scales with revenue. Salaries, rent and overheads do not change. This is listed in the scenario's assumptions.

**Q: Why hold the baseline flat? Real revenue has seasonality.**
A flat baseline makes the scenario's effect easy to see and check by hand. Seasonal projections need the Forecasting Engine, which is planned but not yet built.

**Q: Cash goes negative in the chart. Is that possible?**
Not literally. It means the business would need funding (an overdraft/cash-credit limit or a loan) before that month. The cash-zero month is the key output: "with −15% revenue you run out of cash in Jul 2027".

**Q: Does the simulator tell me whether to hire?**
No. It shows the outcome (runway 14.4 → 11.8 months, cash-zero in Sep 2027). The decision stays with the owner. The planned Decision Engine will add structured decision support, still with a human approving.

**Q: What does the hiring cost include?**
Gross salary only. Employer PF (12%), ESIC, recruitment fees and equipment are not included, so the real cost is somewhat higher. This is stated in the assumptions.

### About anomalies

**Q: Does a flag mean fraud?**
No. It means the payment is statistically unusual and a person should look at it. Most flags have innocent explanations (an annual maintenance contract, an urgent purchase). The system never uses the word "fraud".

**Q: Why always about 2% flagged?**
`contamination=0.02` sets the threshold so the top ~2% most unusual payments are flagged. That keeps the review list short and manageable. A lower value gives fewer, stronger flags; a higher value catches more at the cost of more noise.

**Q: Why are duplicate payments missed?**
See §10. The duplicate feature works perfectly, but Isolation Forest rarely splits on a single rare yes/no column when everything else about the payment is normal. Adding a deterministic duplicate rule alongside the model would fix this (a pending team decision).

**Q: Where does the reason text come from? Does the model write it?**
No. The model only gives a score. The reason is built by fixed if-then rules from the feature values (§10, step 3), so it is fully explainable and repeatable.

**Q: The vendor median includes the anomalous payment itself. Isn't that a problem?**
The median is robust: one extreme value barely moves it, unlike the mean. For a vendor with 24 payments, one 8× payment leaves the median almost unchanged.

**Q: Precision is only 0.48. Is that bad?**
Half the flags are injected anomalies. The other half are real payments that genuinely look unusual (irregular small welding or pantry bills) but were not injected, so by definition they count as false positives. For a review queue of 21 items out of 1,043, a reviewer clears them in minutes. Recall matters more here, because a missed issue costs more than one extra review.

**Q: Why is Sunday the weekend and not Saturday too?**
Most Indian manufacturing MSMEs work a 6-day week. Treating Saturday as off would make ~1/6 of all normal payments look odd.

**Q: Why did you add a public-holiday feature when the brief lists only weekday and weekend?**
The brief's `odd_timing` anomaly is defined as "a Sunday or public holiday", so without a holiday feature the model could not see half of that definition. This was decided before looking at results.

**Q: Is there a train/test split?**
No. Isolation Forest is unsupervised: it learns "normal" from the same ledger it scores, which is how it would run on a real company's books. The labels are used only afterwards, in `evaluate()`, to measure the result.

### About the software

**Q: Can I use my own data?**
Yes. Upload a CSV with the 13 columns (see §5), dates in DD-MM-YYYY or YYYY-MM-DD, and amounts excluding GST, then set the opening cash balance in the sidebar. The evaluation box is hidden because there is no ground truth.

**Q: Will I get the same results on another laptop?**
Yes. Every random step uses a fixed seed (42), and the tests check that anomaly output is deterministic.

**Q: Why are the CSVs not in git?**
They can be regenerated exactly from the seed in under a second, so committing them would just add noise. `.gitignore` excludes `data/*.csv` and `data/*.json`. Only the small test fixture is committed.

**Q: How will this connect to FastAPI and the agents later?**
Each engine function becomes an endpoint (e.g. `GET /analytics/summary` → `compute_summary`). The Analytics, Scenario and Anomaly agents call those endpoints. The Orchestrator passes the returned Evidence to the LLM, which only explains it. None of this is built yet.

---

## 15. Known limitations and what comes next

**Limitations of the current prototype**
- Duplicate payments are not caught by the model (0/4). A rule-based check is proposed but not yet implemented.
- Cash basis only: no receivables/payables, bank reconciliation or GST settlement.
- Only two scenarios (revenue change, hiring). The flat 12-month baseline has no seasonality.
- The holiday list is approximate and covers only the data window (2024–2026).
- Single company, synthetic data. The upload path has only been exercised on the generator's format.
- Long anomaly reasons are cut off in the table (the Inspect panel shows them in full).

**Planned for later phases** (not yet implemented; see `CFOX_Project_Context.md`)
- Forecasting Engine (Prophet vs XGBoost vs LSTM, not yet chosen)
- More scenarios: machinery purchase, loans, budget reallocation
- Decision Engine and confidence scores in the Evidence Layer
- Multi-agent layer (LangGraph vs CrewAI, not yet chosen), RAG for GST/policy documents, LLM explanations
- FastAPI backend, React dashboard, PostgreSQL

---

## 16. Glossary

| Term | Meaning |
|---|---|
| **Lakh / crore** | 1 lakh = ₹1,00,000; 1 crore = ₹1,00,00,000. Charts show values in lakh ("₹30 L"). |
| **Indian digit grouping** | Commas after the thousands, then every two digits: ₹12,34,567 |
| **Gross burn** | Average total monthly spending |
| **Net burn** | Average monthly spending minus average monthly revenue; the monthly cash drop |
| **Runway** | Months until cash runs out at the current net burn |
| **COGS** | Cost of goods sold; here raw materials + freight |
| **Gross margin** | Share of revenue left after COGS |
| **Net profit margin** | Share of revenue left after all expenses |
| **Complete month** | A month the data fully covers, up to its last day |
| **Isolation Forest** | Unsupervised ML model that flags points that are easy to separate from the rest |
| **Contamination** | The share of points the model is told to flag (2%) |
| **Precision** | Of the flagged items, the share that were real (injected) anomalies |
| **Recall** | Of the real (injected) anomalies, the share that were flagged |
| **Ground truth** | The list of anomalies we injected, used only for evaluation |
| **Evidence** | The formula, inputs, assumptions and source IDs attached to every number |
| **NEFT / RTGS / UPI** | Indian bank transfer methods (RTGS is used for ₹2 lakh and above) |
| **OD / CC limit** | Overdraft / cash-credit facility, a common MSME working-capital loan |
| **Tally** | Accounting software widely used by Indian MSMEs; the ledger names follow its style |
