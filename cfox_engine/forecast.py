"""Forecasting Engine, baseline stage: deterministic baseline forecasters.

These baselines are the yardstick that the planned ML forecasters must beat
(Prophet vs XGBoost vs LSTM is a choice still to be made, in the model
comparison phase; # TODO: planned). Every forecast and every backtest is
plain arithmetic on monthly totals from the Analytics Engine, and each
result carries Evidence.

Baselines:
  naive            next month = last observed month
  seasonal_naive   next month = same calendar month one year earlier
  moving_average   next month = mean of the last 3 months
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from cfox_engine.analytics import complete_months, monthly_table
from cfox_engine.evidence import Evidence, make_evidence

TARGETS = ("revenue", "expenses", "net_cash_flow")
METHODS = ("naive", "seasonal_naive", "moving_average")
SEASON = 12
MA_WINDOW = 3
MIN_TRAIN = 12  # months of history before the first backtest forecast (needed by seasonal_naive)
DEFAULT_HORIZON = 6

METHOD_FORMULAS = {
    "naive": "forecast(t+k) = actual(t) for every k",
    "seasonal_naive": "forecast(t+k) = actual(t+k−12), the same calendar month one year earlier",
    "moving_average": f"forecast(t+k) = mean(actual(t−{MA_WINDOW - 1}) … actual(t)) for every k",
}

BASE_ASSUMPTIONS = [
    "Forecasts use monthly totals from complete months only (amounts exclude GST)",
    "These are baseline forecasters; ML models (Prophet / XGBoost / LSTM) are planned for the model comparison phase",
    "Baselines carry the past forward unchanged: no new customers, price changes or financing are anticipated",
    "The band is ± the backtest mean absolute error, an empirical error range, not a statistical confidence interval",
    "Forecasts support planning only; decisions remain with the user",
]


# ----------------------------------------------------------------------------- pure functions on a series

def predict(history: pd.Series | list[float], method: str, horizon: int = 1) -> list[float]:
    """Forecast the next `horizon` values from `history` with a baseline method."""
    if method not in METHODS:
        raise ValueError(f"method must be one of {METHODS}")
    if horizon < 1:
        raise ValueError("horizon must be at least 1")
    values = [float(v) for v in history]
    if method == "naive":
        if not values:
            raise ValueError("naive forecast needs at least 1 month of history")
        return [values[-1]] * horizon
    if method == "moving_average":
        if len(values) < MA_WINDOW:
            raise ValueError(f"moving_average needs at least {MA_WINDOW} months of history")
        return [sum(values[-MA_WINDOW:]) / MA_WINDOW] * horizon
    if len(values) < SEASON:
        raise ValueError(f"seasonal_naive needs at least {SEASON} months of history")
    return [values[len(values) - SEASON + (k % SEASON)] for k in range(horizon)]


def error_metrics(actual: list[float], forecast: list[float]) -> dict:
    """MAE, RMSE and MAPE (%). MAPE is None if any actual value is zero."""
    a, f = np.asarray(actual, dtype=float), np.asarray(forecast, dtype=float)
    err = a - f
    mape = None if np.any(a == 0) else float(np.mean(np.abs(err / a)) * 100)
    return {"mae": float(np.mean(np.abs(err))), "rmse": float(math.sqrt(np.mean(err ** 2))), "mape": mape, "n": int(len(a))}


def backtest_series(series: pd.Series, method: str, min_train: int = MIN_TRAIN) -> pd.DataFrame:
    """Rolling-origin, one-step-ahead backtest: for each month t from `min_train`
    onwards, forecast t using only months before t."""
    if len(series) <= min_train:
        raise ValueError(f"Forecasting needs more than {min_train} complete months of data to measure accuracy; "
                         f"this ledger has {len(series)}.")
    rows = []
    for t in range(min_train, len(series)):
        f = predict(series.iloc[:t], method, 1)[0]
        a = float(series.iloc[t])
        rows.append({"month": series.index[t], "actual": a, "forecast": f, "error": a - f})
    return pd.DataFrame(rows)


# ----------------------------------------------------------------------------- ledger-level API

def monthly_series(ledger_df: pd.DataFrame, company: dict, target: str) -> pd.Series:
    """Monthly totals of `target` over complete months, indexed by month."""
    if target not in TARGETS:
        raise ValueError(f"target must be one of {TARGETS}")
    table = monthly_table(ledger_df)
    months = complete_months(ledger_df, company)
    return table.loc[months, target].astype(float)


def _fmt_month(m) -> str:
    return pd.Period(m, freq="M").strftime("%Y-%m")


@dataclass
class BacktestResult:
    target: str
    method: str
    rows: pd.DataFrame  # month, actual, forecast, error
    metrics: dict
    evidence: Evidence


def backtest(ledger_df: pd.DataFrame, company: dict, target: str, method: str,
             min_train: int = MIN_TRAIN) -> BacktestResult:
    series = monthly_series(ledger_df, company, target)
    rows = backtest_series(series, method, min_train)
    metrics = error_metrics(rows["actual"].tolist(), rows["forecast"].tolist())
    notes = "MAPE is not reported because some actual values are zero." if metrics["mape"] is None else ""
    if target == "net_cash_flow":
        metrics["mape"] = None
        notes = "MAPE is not reported for net cash flow: it changes sign and can be near zero, which makes percentages meaningless."
    window = f"{_fmt_month(rows['month'].iloc[0])} to {_fmt_month(rows['month'].iloc[-1])}"
    ev = make_evidence(
        f"backtest.{target}.{method}", metrics["mae"],
        f"{METHOD_FORMULAS[method]}; MAE = mean|actual − forecast|, RMSE = √mean(actual − forecast)², "
        "MAPE = mean|(actual − forecast) ÷ actual| × 100",
        {"method": method, "target": target, "forecast_months": window, "n_forecasts": metrics["n"],
         "training_months_before_first_forecast": min_train, "mae": metrics["mae"], "rmse": metrics["rmse"],
         "mape_percent": metrics["mape"]},
        BASE_ASSUMPTIONS[:2] + [f"Rolling origin: each month is forecast using only the months before it ({window})"],
        notes=notes,
    )
    return BacktestResult(target, method, rows, metrics, ev)


def compare_baselines(ledger_df: pd.DataFrame, company: dict, target: str) -> dict:
    """Backtest every baseline on the same months; the best is the lowest MAE."""
    results = {m: backtest(ledger_df, company, target, m) for m in METHODS}
    best = min(METHODS, key=lambda m: results[m].metrics["mae"])
    ev = make_evidence(
        f"best_baseline.{target}", results[best].metrics["mae"],
        "best = baseline with the lowest backtest MAE over the same forecast months",
        {m: {"mae": r.metrics["mae"], "rmse": r.metrics["rmse"], "mape_percent": r.metrics["mape"]} for m, r in results.items()},
        BASE_ASSUMPTIONS[:2] + ["All baselines are scored on exactly the same months"],
        label=best,
    )
    return {"results": results, "best": best, "evidence": ev}


@dataclass
class ForecastResult:
    target: str
    method: str
    history: pd.DataFrame  # month, actual
    forecast: pd.DataFrame  # month, forecast, lower, upper
    backtest: BacktestResult
    assumptions: list[str]
    evidence: list[Evidence] = field(default_factory=list)


def forecast(ledger_df: pd.DataFrame, company: dict, target: str, method: str = "best",
             horizon: int = DEFAULT_HORIZON) -> ForecastResult:
    """Forecast `target` for the next `horizon` months.

    method="best" picks the baseline with the lowest backtest MAE.
    """
    if not 1 <= horizon <= 12:
        raise ValueError("horizon must be between 1 and 12 months")
    chosen = compare_baselines(ledger_df, company, target)["best"] if method == "best" else method
    if chosen not in METHODS:
        raise ValueError(f"method must be 'best' or one of {METHODS}")
    series = monthly_series(ledger_df, company, target)
    values = predict(series, chosen, horizon)
    bt = backtest(ledger_df, company, target, chosen)
    band = bt.metrics["mae"]
    last = pd.Period(series.index[-1], freq="M")
    months = [last + k for k in range(1, horizon + 1)]
    fc = pd.DataFrame({"month": months, "forecast": values,
                       "lower": [v - band for v in values], "upper": [v + band for v in values]})
    hist = pd.DataFrame({"month": list(series.index), "actual": series.values})
    assumptions = list(BASE_ASSUMPTIONS)
    if chosen == "seasonal_naive":
        assumptions.append("Seasonal naive repeats last year's month, including one-off events such as the "
                           "March 2026 revenue shock in the sample data")
    if method == "best":
        assumptions.append(f"Method chosen automatically: {chosen} had the lowest backtest MAE")
    used = series.iloc[-SEASON:] if chosen == "seasonal_naive" else series.iloc[-(MA_WINDOW if chosen == 'moving_average' else 1):]
    evidence = [make_evidence(
        f"forecast.{target}.{_fmt_month(m)}", v,
        METHOD_FORMULAS[chosen],
        {"method": chosen, "history_used": {_fmt_month(k): float(x) for k, x in used.items()},
         "band_plus_minus_backtest_mae": band, "lower": v - band, "upper": v + band},
        assumptions,
    ) for m, v in zip(months, values)]
    return ForecastResult(target, chosen, hist, fc, bt, assumptions, evidence)
