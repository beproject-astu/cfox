"""CFOX API (FastAPI).

Run from the repo root:  uvicorn backend.main:app --reload
Interactive docs:        http://127.0.0.1:8000/docs

Every endpoint calls cfox_engine and returns its results with Evidence. The
API does no financial calculation of its own and uses no language model.
"""

from __future__ import annotations

import io
import os
from typing import Literal

import pandas as pd
from fastapi import Depends, FastAPI, File, Form, HTTPException, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from backend.serialize import to_json
from backend.store import Dataset, DatasetStore
from cfox_engine import data_gen
from cfox_engine.analytics import compute_summary, department_spend, monthly_table, salary_reference, top_vendors
from cfox_engine.anomaly import detect_anomalies, evaluate
from cfox_engine.forecast import ALL_METHODS, DEFAULT_HORIZON, TARGETS, compare_models, forecast
from cfox_engine.ingest import LedgerValidationError, load_ledger
from cfox_engine.scenarios import hiring, revenue_change

MAX_UPLOAD_BYTES = 20 * 1024 * 1024
SAMPLE_SEED = 42

app = FastAPI(
    title="CFOX API",
    version="0.3.0",
    description="Financial decision intelligence for Indian MSMEs. All figures are computed by cfox_engine "
                "(deterministic Python and scikit-learn); no language model is used for any number.",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in os.environ.get("CFOX_CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(",")],
    allow_methods=["*"],
    allow_headers=["*"],
)
store = DatasetStore()


def get_dataset(dataset_id: str) -> Dataset:
    ds = store.get(dataset_id)
    if ds is None:
        raise HTTPException(404, f"Dataset {dataset_id} not found (datasets are kept in memory and reset on restart)")
    return ds


def engine_call(fn, *args, **kwargs):
    """Run an engine function, turning its input errors into HTTP 422."""
    try:
        return fn(*args, **kwargs)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc


def summary_of(ds: Dataset) -> dict:
    if "summary" not in ds.cache:
        ds.cache["summary"] = engine_call(compute_summary, ds.ledger, ds.company)
    return ds.cache["summary"]


def anomalies_of(ds: Dataset):
    with ds.lock:
        if "anomalies" not in ds.cache:
            ds.cache["anomalies"] = engine_call(detect_anomalies, ds.ledger)
    return ds.cache["anomalies"]


def comparison_of(ds: Dataset, target: str) -> dict:
    """Backtest of every forecasting method for `target` (slow with Prophet, so cached per dataset)."""
    key = f"comparison:{target}"
    with ds.lock:
        if key not in ds.cache:
            ds.cache[key] = engine_call(compare_models, ds.ledger, ds.company, target)
    return ds.cache[key]


# ----------------------------------------------------------------------------- datasets

@app.get("/api/health")
def health():
    return {"status": "ok", "datasets_in_memory": len(store.all())}


@app.post("/api/datasets/sample", status_code=201)
def load_sample(months: int = Query(24, ge=24, le=120, description="History length; 24 is the Review 1 dataset")):
    """Generate the seed-42 synthetic MSME dataset in memory and load it.

    months=24 is the Review 1 dataset; longer histories (e.g. 60) end in Sep 2026 and are used for
    the forecasting model comparison."""
    data = data_gen.generate(SAMPLE_SEED, months)
    ledger, warnings = load_ledger(data["ledger"])
    ds = store.add(name=data["company"]["company_name"],
                   source=f"Synthetic sample data (seed {SAMPLE_SEED}, {months} months)",
                   ledger=ledger, company=data["company"], warnings=warnings,
                   ground_truth=data["ground_truth"], employees=data["employees"])
    return ds.info()


@app.post("/api/datasets/upload", status_code=201)
async def upload(file: UploadFile = File(...), opening_cash_balance: float = Form(4_500_000, ge=0)):
    """Upload a ledger CSV with the 13 required columns."""
    raw = await file.read(MAX_UPLOAD_BYTES + 1)
    if len(raw) > MAX_UPLOAD_BYTES:
        raise HTTPException(413, "File larger than 20 MB")
    try:
        ledger, warnings = load_ledger(io.BytesIO(raw))
    except LedgerValidationError as exc:
        raise HTTPException(422, str(exc)) from exc
    except (pd.errors.ParserError, UnicodeDecodeError, pd.errors.EmptyDataError) as exc:
        raise HTTPException(422, f"Could not read the CSV: {exc}") from exc
    if ledger.empty:
        raise HTTPException(422, "No usable rows after validation")
    name = (file.filename or "uploaded").rsplit(".", 1)[0]
    ds = store.add(name=name, source=f"Uploaded: {file.filename}", ledger=ledger,
                   company={"company_name": name, "opening_cash_balance": float(opening_cash_balance)},
                   warnings=warnings)
    return ds.info()


@app.get("/api/datasets")
def list_datasets():
    return [ds.info() for ds in store.all()]


@app.get("/api/datasets/{dataset_id}")
def dataset_info(ds: Dataset = Depends(get_dataset)):
    return ds.info()


# ----------------------------------------------------------------------------- analytics

@app.get("/api/datasets/{dataset_id}/summary")
def summary(ds: Dataset = Depends(get_dataset)):
    """Headline KPIs (cash, burn, runway, margins), each as an Evidence object."""
    return {"metrics": to_json(summary_of(ds))}


@app.get("/api/datasets/{dataset_id}/monthly")
def monthly(ds: Dataset = Depends(get_dataset)):
    table = monthly_table(ds.ledger, opening_balance=ds.company.get("opening_cash_balance", 0.0))
    return to_json(table.reset_index())


@app.get("/api/datasets/{dataset_id}/departments")
def departments(ds: Dataset = Depends(get_dataset)):
    table, ev = department_spend(ds.ledger)
    return {"months": to_json(list(table.columns)),
            "departments": [{"name": name, "values": to_json(list(row.values))} for name, row in table.iterrows()],
            "evidence": to_json(ev)}


@app.get("/api/datasets/{dataset_id}/vendors")
def vendors(ds: Dataset = Depends(get_dataset), n: int = Query(10, ge=1, le=50)):
    table, ev = top_vendors(ds.ledger, n)
    return {"vendors": to_json(table), "evidence": to_json(ev)}


@app.get("/api/datasets/{dataset_id}/salary-reference")
def salary_ref(ds: Dataset = Depends(get_dataset)):
    if ds.employees is None:
        raise HTTPException(404, "This dataset has no employee table")
    ref, ev = salary_reference(ds.employees)
    return {**ref, "evidence": to_json(ev)}


# ----------------------------------------------------------------------------- scenarios

class RevenueChangeIn(BaseModel):
    pct: float = Field(..., ge=-100, le=200, description="Change in monthly revenue, in percent (e.g. -15)")


class HiringIn(BaseModel):
    n_employees: int = Field(..., ge=0, le=500)
    monthly_salary_each: float = Field(..., ge=0)


def scenario_json(result) -> dict:
    return {"name": result.name, "parameters": result.parameters,
            "comparison": to_json(result.comparison_table()), "projection": to_json(result.projection),
            "cash_zero_month": result.cash_zero_month, "assumptions": result.assumptions,
            "evidence": to_json(result.evidence)}


@app.post("/api/datasets/{dataset_id}/scenarios/revenue-change")
def scenario_revenue(body: RevenueChangeIn, ds: Dataset = Depends(get_dataset)):
    return scenario_json(engine_call(revenue_change, summary_of(ds), body.pct))


@app.post("/api/datasets/{dataset_id}/scenarios/hiring")
def scenario_hiring(body: HiringIn, ds: Dataset = Depends(get_dataset)):
    return scenario_json(engine_call(hiring, summary_of(ds), body.n_employees, body.monthly_salary_each))


# ----------------------------------------------------------------------------- anomalies

@app.get("/api/datasets/{dataset_id}/anomalies")
def anomalies(ds: Dataset = Depends(get_dataset)):
    """Payments flagged as unusual / needs review (never 'fraud'), with rule-based reasons.

    Flags come from Isolation Forest plus the deterministic duplicate-payment rule; `detected_by`
    says which. With ground truth, both the combined and the model-only evaluation are returned."""
    flags, ev = anomalies_of(ds)
    out = {"debits_scored": ev.inputs["debits_scored"], "flags": to_json(flags), "evidence": to_json(ev),
           "evaluation": None, "evaluation_model_only": None}
    if ds.ground_truth is not None:
        n = ev.inputs["debits_scored"]
        as_json = lambda m: to_json({k: v for k, v in m.items() if k != "evidence"} | {"evidence": m["evidence"]})
        out["evaluation"] = as_json(evaluate(flags, ds.ground_truth, n))
        out["evaluation_model_only"] = as_json(
            evaluate(flags[flags["detected_by"].str.contains("model")], ds.ground_truth, n))
    return out


# ----------------------------------------------------------------------------- forecasting (baselines)

Target = Literal["revenue", "expenses", "net_cash_flow"]
Method = Literal["best", "naive", "seasonal_naive", "moving_average", "prophet", "xgboost"]


@app.get("/api/datasets/{dataset_id}/forecast")
def forecast_endpoint(ds: Dataset = Depends(get_dataset), target: Target = "revenue", method: Method = "best",
                      horizon: int = Query(DEFAULT_HORIZON, ge=1, le=12)):
    """Forecast for the next `horizon` months with its backtest error and evidence.
    method="best" uses the method with the lowest backtest MAE among those compared."""
    cmp = comparison_of(ds, target)
    if method != "best" and method in cmp["unavailable"]:
        raise HTTPException(422, cmp["unavailable"][method])
    fc = engine_call(forecast, ds.ledger, ds.company, target, method, horizon, cmp)
    return {"target": fc.target, "method": fc.method, "history": to_json(fc.history),
            "forecast": to_json(fc.forecast),
            "backtest": {"metrics": fc.backtest.metrics, "rows": to_json(fc.backtest.rows),
                         "evidence": to_json(fc.backtest.evidence)},
            "assumptions": fc.assumptions, "evidence": to_json(fc.evidence)}


@app.get("/api/datasets/{dataset_id}/forecast/compare")
def forecast_compare(ds: Dataset = Depends(get_dataset), target: Target = "revenue"):
    """Backtest every forecasting method (baselines, Prophet, XGBoost) on the same months.
    Methods that cannot run on this dataset are listed under `unavailable` with the reason."""
    cmp = comparison_of(ds, target)
    return {"target": target, "best": cmp["best"],
            "results": {m: r.metrics for m, r in cmp["results"].items()}, "unavailable": cmp["unavailable"],
            "evidence": to_json(cmp["evidence"])}


@app.get("/api/meta")
def meta():
    return {"forecast_targets": list(TARGETS), "forecast_methods": ["best", *ALL_METHODS],
            "not_yet_implemented": ["LSTM forecaster (not justified for this data size)", "Decision Engine",
                                    "Multi-agent layer", "RAG", "LLM explanations", "PostgreSQL storage",
                                    "Authentication"]}
