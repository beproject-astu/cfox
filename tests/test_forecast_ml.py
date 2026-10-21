"""ML forecaster tests (Prophet, XGBoost) and the model comparison."""

import math

import pandas as pd
import pytest

from cfox_engine.data_gen import generate
from cfox_engine.forecast import ALL_METHODS, compare_models, forecast, monthly_series, predict

pytest.importorskip("prophet")
pytest.importorskip("xgboost")


@pytest.fixture(scope="module")
def long_data():
    d = generate(42, months=60)
    return d["ledger"], d["company"]


@pytest.fixture(scope="module")
def revenue_comparison(long_data):
    return compare_models(*long_data, "revenue")


@pytest.mark.parametrize("method", ["prophet", "xgboost"])
def test_ml_predict_is_deterministic(long_data, method):
    s = monthly_series(*long_data, "revenue")
    a = predict(s, method, 3)
    assert len(a) == 3 and all(math.isfinite(v) and v > 0 for v in a)
    assert predict(s, method, 3) == a


@pytest.mark.parametrize("method", ["prophet", "xgboost"])
def test_ml_needs_24_months_and_a_period_index(long_data, method):
    s = monthly_series(*long_data, "revenue")
    with pytest.raises(ValueError, match="24 months"):
        predict(s.iloc[:23], method, 1)
    with pytest.raises(ValueError, match="period"):
        predict(list(s.values), method, 1)


def test_24_month_data_cannot_compare_ml(generated):
    cmp = compare_models(generated["ledger"], generated["company"], "revenue")
    assert set(cmp["unavailable"]) == {"prophet", "xgboost"}
    assert "at least 36" in cmp["unavailable"]["prophet"]
    assert cmp["best"] == "seasonal_naive"  # unchanged from the baseline-only result


def test_60_month_comparison(revenue_comparison):
    cmp = revenue_comparison
    assert set(cmp["results"]) == set(ALL_METHODS) and not cmp["unavailable"]
    months = {tuple(r.rows["month"].astype(str)) for r in cmp["results"].values()}
    assert len(months) == 1  # every method scored on the same 12 months
    maes = {m: r.metrics["mae"] for m, r in cmp["results"].items()}
    assert cmp["best"] == min(maes, key=maes.get)
    assert cmp["evidence"].label == cmp["best"]


def test_forecast_reuses_comparison(long_data, revenue_comparison):
    fc = forecast(*long_data, "revenue", "best", 6, comparison=revenue_comparison)
    assert fc.method == revenue_comparison["best"]
    assert [m.strftime("%Y-%m") for m in fc.forecast["month"]][0] == "2026-10" and len(fc.forecast) == 6
    assert fc.backtest is revenue_comparison["results"][fc.method]
    xgb = forecast(*long_data, "expenses", "xgboost", 3)
    assert xgb.method == "xgboost" and "60 months" in xgb.evidence[0].inputs["history_used"]
    assert any("not tuned" in a for a in xgb.assumptions)
