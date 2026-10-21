"""API tests: every endpoint works and returns exactly the engine's numbers."""


import pytest

pytest.importorskip("fastapi")
from fastapi.testclient import TestClient  # noqa: E402

from backend.main import app  # noqa: E402
from tests.conftest import FIXTURES  # noqa: E402

client = TestClient(app)


@pytest.fixture(scope="module")
def sample_id():
    r = client.post("/api/datasets/sample")
    assert r.status_code == 201
    info = r.json()
    assert info["rows"] == 2483 and info["has_ground_truth"] and info["warnings"] == []
    return info["dataset_id"]


def test_health_and_meta():
    assert client.get("/api/health").json()["status"] == "ok"
    assert "Decision Engine" in client.get("/api/meta").json()["not_yet_implemented"]


def test_summary_matches_engine(sample_id):
    m = client.get(f"/api/datasets/{sample_id}/summary").json()["metrics"]
    assert round(m["cash_balance"]["value"]) == 4_980_050
    assert round(m["net_burn"]["value"]) == 346_923
    assert round(m["runway_months"]["value"], 1) == 14.4
    ev = m["runway_months"]
    assert ev["formula"].startswith("cash_balance ÷ net_burn") and ev["assumptions"] and ev["source_count"] > 0


def test_monthly_departments_vendors(sample_id):
    rows = client.get(f"/api/datasets/{sample_id}/monthly").json()
    assert len(rows) == 24 and rows[0]["month"] == "2024-10" and round(rows[-1]["cash_balance"]) == 4_980_050
    dep = client.get(f"/api/datasets/{sample_id}/departments").json()
    assert len(dep["months"]) == 24 and dep["departments"][0]["name"] == "Production"
    totals = [sum(d["values"][i] for d in dep["departments"]) for i in range(24)]
    assert totals == pytest.approx([r["expenses"] for r in rows])
    v = client.get(f"/api/datasets/{sample_id}/vendors?n=5").json()
    assert len(v["vendors"]) == 5 and v["evidence"]["metric"] == "top_vendors"
    ref = client.get(f"/api/datasets/{sample_id}/salary-reference").json()
    assert ref["overall_median"] == 23_000


def test_scenarios(sample_id):
    r = client.post(f"/api/datasets/{sample_id}/scenarios/revenue-change", json={"pct": -15}).json()
    runway = next(c for c in r["comparison"] if c["key"] == "runway_months")
    assert round(runway["before"], 1) == 14.4 and round(runway["after"], 1) == 9.7
    assert r["cash_zero_month"]["after"] == "Jul 2027" and len(r["projection"]) == 12
    h = client.post(f"/api/datasets/{sample_id}/scenarios/hiring", json={"n_employees": 3, "monthly_salary_each": 25000}).json()
    assert round(next(c for c in h["comparison"] if c["key"] == "runway_months")["after"], 1) == 11.8
    bad = client.post(f"/api/datasets/{sample_id}/scenarios/revenue-change", json={"pct": -150})
    assert bad.status_code == 422


def test_anomalies(sample_id):
    a = client.get(f"/api/datasets/{sample_id}/anomalies").json()
    assert a["debits_scored"] == 1043 and len(a["flags"]) == 25
    assert sum(f["detected_by"] == "rule" for f in a["flags"]) == 4
    assert round(a["evaluation"]["recall"], 3) == 0.875 and round(a["evaluation"]["precision"], 2) == 0.56
    mo = a["evaluation_model_only"]  # the Review 1 numbers
    assert mo["true_positives"] == 10 and round(mo["recall"], 3) == 0.625 and round(mo["precision"], 3) == 0.476
    assert all("fraud" not in f["reason"].lower() for f in a["flags"])


def test_forecast_endpoints(sample_id):
    f = client.get(f"/api/datasets/{sample_id}/forecast?target=revenue&horizon=6").json()
    assert f["method"] == "seasonal_naive" and len(f["forecast"]) == 6 and len(f["history"]) == 24
    assert f["forecast"][0]["month"] == "2026-10" and f["backtest"]["metrics"]["n"] == 12
    c = client.get(f"/api/datasets/{sample_id}/forecast/compare?target=expenses").json()
    assert c["best"] == min(c["results"], key=lambda m: c["results"][m]["mae"])
    assert client.get(f"/api/datasets/{sample_id}/forecast?target=profit").status_code == 422
    assert client.get(f"/api/datasets/{sample_id}/forecast?horizon=24").status_code == 422


def test_upload_and_errors():
    csv = (FIXTURES / "tiny_ledger.csv").read_bytes()
    r = client.post("/api/datasets/upload", files={"file": ("tiny.csv", csv, "text/csv")},
                    data={"opening_cash_balance": "100000"})
    assert r.status_code == 201
    ds = r.json()["dataset_id"]
    assert client.get(f"/api/datasets/{ds}/summary").json()["metrics"]["runway_months"]["value"] == pytest.approx(27.0)
    # only 3 months: forecasting needs more history -> clean 422, not a crash
    assert client.get(f"/api/datasets/{ds}/forecast").status_code == 422
    assert client.get(f"/api/datasets/{ds}/salary-reference").status_code == 404
    bad = client.post("/api/datasets/upload", files={"file": ("x.csv", b"a,b\n1,2\n", "text/csv")})
    assert bad.status_code == 422 and "Missing required columns" in bad.json()["detail"]
    assert client.get("/api/datasets/doesnotexist/summary").status_code == 404


def test_ml_forecasting_needs_longer_history(sample_id):
    r = client.get(f"/api/datasets/{sample_id}/forecast?target=revenue&method=prophet")
    assert r.status_code == 422 and "at least 36" in r.json()["detail"]
    c = client.get(f"/api/datasets/{sample_id}/forecast/compare?target=revenue").json()
    assert set(c["unavailable"]) == {"prophet", "xgboost"} and c["best"] == "seasonal_naive"


def test_long_sample_compares_all_methods():
    pytest.importorskip("prophet")
    info = client.post("/api/datasets/sample?months=60").json()
    assert info["rows"] > 6000 and info["date_from"] == "2021-10-01" and "60 months" in info["source"]
    ds = info["dataset_id"]
    c = client.get(f"/api/datasets/{ds}/forecast/compare?target=revenue").json()
    assert set(c["results"]) == {"naive", "seasonal_naive", "moving_average", "prophet", "xgboost"}
    assert c["best"] == min(c["results"], key=lambda m: c["results"][m]["mae"]) and c["unavailable"] == {}
    f = client.get(f"/api/datasets/{ds}/forecast?target=revenue&method=best&horizon=3").json()
    assert f["method"] == c["best"] and len(f["forecast"]) == 3
    assert f["backtest"]["metrics"]["mae"] == pytest.approx(c["results"][c["best"]]["mae"])
    x = client.get(f"/api/datasets/{ds}/forecast?target=expenses&method=xgboost").json()
    assert x["method"] == "xgboost" and len(x["forecast"]) == 6
    assert client.post("/api/datasets/sample?months=12").status_code == 422
