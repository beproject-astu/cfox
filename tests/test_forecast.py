"""Forecast baseline tests.

Hand-checkable series S (14 months, values in ₹):
  index  0   1   2   3   4   5   6   7   8   9  10  11  12  13
  value 10  20  30  40  50  60  70  80  90 100 110 120  15  25

Backtest with min_train = 12 forecasts months 12 and 13 (one step ahead):
  naive          month 12: 120, month 13: 15    errors  -105, 10   MAE 57.5
  seasonal_naive month 12: 10,  month 13: 20    errors     5,  5   MAE 5.0
  moving_average month 12: (100+110+120)/3=110, month 13: (110+120+15)/3=81.67
                                                errors   -95, -56.67  MAE 75.83
"""

import math

import pandas as pd
import pytest

from cfox_engine.forecast import (
    METHODS, backtest, backtest_series, compare_baselines, error_metrics, forecast, monthly_series, predict,
)

S = pd.Series([10, 20, 30, 40, 50, 60, 70, 80, 90, 100, 110, 120, 15, 25],
              index=pd.period_range("2025-01", periods=14, freq="M"), dtype=float)


def test_predict_each_baseline():
    assert predict(S, "naive", 3) == [25, 25, 25]
    assert predict(S, "moving_average", 2) == pytest.approx([(120 + 15 + 25) / 3] * 2)
    # seasonal naive: next months are the same months one year earlier (indices 2, 3, 4)
    assert predict(S, "seasonal_naive", 3) == [30, 40, 50]


def test_predict_needs_enough_history():
    with pytest.raises(ValueError):
        predict(S.iloc[:11], "seasonal_naive")
    with pytest.raises(ValueError):
        predict(S.iloc[:2], "moving_average")
    with pytest.raises(ValueError):
        predict(S, "prophet")


def test_backtest_series_by_hand():
    naive = backtest_series(S, "naive")
    assert naive["forecast"].tolist() == [120, 15]
    assert naive["error"].tolist() == [-105, 10]
    seasonal = backtest_series(S, "seasonal_naive")
    assert seasonal["forecast"].tolist() == [10, 20]
    ma = backtest_series(S, "moving_average")
    assert ma["forecast"].tolist() == pytest.approx([110, (110 + 120 + 15) / 3])


def test_error_metrics_by_hand():
    m = error_metrics([15, 25], [120, 15])  # errors -105, 10
    assert m["mae"] == pytest.approx(57.5)
    assert m["rmse"] == pytest.approx(math.sqrt((105 ** 2 + 10 ** 2) / 2))
    assert m["mape"] == pytest.approx((105 / 15 + 10 / 25) / 2 * 100)
    assert error_metrics([0, 10], [1, 10])["mape"] is None


@pytest.fixture(scope="module")
def sample(generated):
    return generated["ledger"], generated["company"]


def test_monthly_series_uses_complete_months(sample):
    ledger, company = sample
    s = monthly_series(ledger, company, "revenue")
    assert len(s) == 24
    assert s.index[0].strftime("%Y-%m") == "2024-10" and s.index[-1].strftime("%Y-%m") == "2026-09"


def test_backtest_on_sample_is_fair_and_reproducible(sample):
    ledger, company = sample
    runs = [backtest(ledger, company, "revenue", m) for m in METHODS]
    months = {tuple(r.rows["month"].astype(str)) for r in runs}
    assert len(months) == 1  # every baseline scored on the same 12 months
    assert all(r.metrics["n"] == 12 for r in runs)
    again = backtest(ledger, company, "revenue", "seasonal_naive")
    assert again.metrics == runs[1].metrics
    assert runs[0].evidence.formula and runs[0].evidence.inputs["n_forecasts"] == 12


def test_net_cash_flow_has_no_mape(sample):
    ledger, company = sample
    r = backtest(ledger, company, "net_cash_flow", "naive")
    assert r.metrics["mape"] is None and "MAPE is not reported" in r.evidence.notes


def test_compare_and_forecast(sample, capsys):
    ledger, company = sample
    cmp = compare_baselines(ledger, company, "revenue")
    maes = {m: r.metrics["mae"] for m, r in cmp["results"].items()}
    assert cmp["best"] == min(maes, key=maes.get)
    with capsys.disabled():
        print("\n[forecast] seed 42 revenue backtest MAE (₹): "
              + ", ".join(f"{m} {v:,.0f}" for m, v in maes.items()) + f" -> best {cmp['best']}")
    fc = forecast(ledger, company, "revenue", horizon=6)
    assert fc.method == cmp["best"]
    assert [m.strftime("%Y-%m") for m in fc.forecast["month"]] == [
        "2026-10", "2026-11", "2026-12", "2027-01", "2027-02", "2027-03"]
    band = fc.backtest.metrics["mae"]
    assert (fc.forecast["upper"] - fc.forecast["forecast"]).round(6).eq(round(band, 6)).all()
    assert len(fc.evidence) == 6 and all("not a statistical confidence interval" in " ".join(e.assumptions) for e in fc.evidence)


def test_forecast_explicit_method_and_limits(sample):
    ledger, company = sample
    fc = forecast(ledger, company, "expenses", method="naive", horizon=3)
    assert fc.method == "naive"
    assert fc.forecast["forecast"].nunique() == 1
    with pytest.raises(ValueError):
        forecast(ledger, company, "expenses", horizon=0)
    with pytest.raises(ValueError):
        forecast(ledger, company, "profit")
