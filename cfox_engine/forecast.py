"""Forecasting Engine: baseline forecasters, ML forecasters and their comparison.

Baselines (plain arithmetic):
  naive            next month = last observed month
  seasonal_naive   next month = same calendar month one year earlier
  moving_average   next month = mean of the last 3 months

ML forecasters (cfox_engine/forecast_ml.py): prophet, xgboost.

Every method is scored on the same rolling-origin backtest: each of the last
12 complete months is forecast using only the months before it. "best" is the
method with the lowest backtest MAE. Every forecast and backtest carries
Evidence. Forecasts support planning only; decisions remain with the user.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from cfox_engine.analytics import complete_months, monthly_table
from cfox_engine.evidence import Evidence, make_evidence
from cfox_engine.forecast_ml import MIN_HISTORY as ML_MIN_HISTORY
from cfox_engine.forecast_ml import ML_FORMULAS, ML_METHODS, PREDICTORS, unavailable_reason

TARGETS = ("revenue", "expenses", "net_cash_flow")
METHODS = ("naive", "seasonal_naive", "moving_average")  # baselines
ALL_METHODS = METHODS + ML_METHODS
SEASON = 12
MA_WINDOW = 3
EVAL_MONTHS = 12  # every method is scored on the last 12 complete months
MIN_TRAIN = 12  # kept for backtest_series callers: first forecast position
DEFAULT_HORIZON = 6
DISPLAY_NAMES = {"naive": "Naive", "seasonal_naive": "Seasonal naive", "moving_average": "Moving average",
                 "prophet": "Prophet", "xgboost": "XGBoost"}
MIN_HISTORY = {"naive": 1, "seasonal_naive": SEASON, "moving_average": MA_WINDOW, **ML_MIN_HISTORY}

METHOD_FORMULAS = {
    "naive": "forecast(t+k) = actual(t) for every k",
    "seasonal_naive": "forecast(t+k) = actual(t+k−12), the same calendar month one year earlier",
    "moving_average": f"forecast(t+k) = mean(actual(t−{MA_WINDOW - 1}) … actual(t)) for every k",
    **ML_FORMULAS,
}

BASE_ASSUMPTIONS = [
    "Forecasts use monthly totals from complete months only (amounts exclude GST)",
    "Baselines and ML models (Prophet, XGBoost) are scored on the same backtest; LSTM is not implemented because "
    "it is not justified for this little monthly data",
    "Forecasts learn only from past monthly totals: no new customers, price changes or financing are anticipated",
    "The band is ± the backtest mean absolute error, an empirical error range, not a statistical confidence interval",
    "Forecasts support planning only; decisions remain with the user",
]


# ----------------------------------------------------------------------------- pure functions on a series

def predict(history: pd.Series | list[float], method: str, horizon: int = 1) -> list[float]:
    """Forecast the next `horizon` values from `history`.

    ML methods need a pd.Series indexed by monthly periods.
    """
    if method not in ALL_METHODS:
        raise ValueError(f"method must be one of {ALL_METHODS}")
    if horizon < 1:
        raise ValueError("horizon must be at least 1")
    if method in ML_METHODS:
        reason = unavailable_reason(method)
        if reason:
            raise ValueError(reason)
        return PREDICTORS[method](history, horizon)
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


def eval_start(n_months: int, method: str) -> int:
    """Position of the first backtest month (the last EVAL_MONTHS months), checking the method has enough history."""
    if n_months <= EVAL_MONTHS:
        raise ValueError(f"Forecasting needs more than {EVAL_MONTHS} complete months of data to measure accuracy; "
                         f"this ledger has {n_months}.")
    start = n_months - EVAL_MONTHS
    if start < MIN_HISTORY[method]:
        raise ValueError(f"{method} needs {MIN_HISTORY[method]} months of history before the backtest window "
                         f"(the last {EVAL_MONTHS} months); this ledger has {n_months} months, so it needs at least "
                         f"{MIN_HISTORY[method] + EVAL_MONTHS}.")
    return start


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


def backtest(ledger_df: pd.DataFrame, company: dict, target: str, method: str) -> BacktestResult:
    if method not in ALL_METHODS:
        raise ValueError(f"method must be one of {ALL_METHODS}")
    series = monthly_series(ledger_df, company, target)
    start = eval_start(len(series), method)
    rows = backtest_series(series, method, start)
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
         "training_months_before_first_forecast": start, "mae": metrics["mae"], "rmse": metrics["rmse"],
         "mape_percent": metrics["mape"]},
        BASE_ASSUMPTIONS[:2] + [f"Rolling origin: each month is forecast using only the months before it ({window})"],
        notes=notes,
    )
    return BacktestResult(target, method, rows, metrics, ev)


def compare_models(ledger_df: pd.DataFrame, company: dict, target: str, methods=ALL_METHODS) -> dict:
    """Backtest each method on the same last-12-month window. Methods that cannot run
    (missing package, not enough history) are listed in `unavailable` with the reason."""
    results, unavailable = {}, {}
    for m in methods:
        reason = unavailable_reason(m) if m in ML_METHODS else None
        if reason:
            unavailable[m] = reason
            continue
        try:
            results[m] = backtest(ledger_df, company, target, m)
        except ValueError as exc:
            if not results and m == methods[0] and "more than" in str(exc):
                raise  # the ledger is too short for any forecast
            unavailable[m] = str(exc)
    if not results:
        raise ValueError("No forecasting method has enough data: " + "; ".join(unavailable.values()))
    best = min(results, key=lambda m: results[m].metrics["mae"])
    ev = make_evidence(
        f"best_method.{target}", results[best].metrics["mae"],
        "best = method with the lowest backtest MAE over the same forecast months",
        {m: {"mae": r.metrics["mae"], "rmse": r.metrics["rmse"], "mape_percent": r.metrics["mape"]} for m, r in results.items()}
        | ({"not_compared": unavailable} if unavailable else {}),
        BASE_ASSUMPTIONS[:2] + ["All compared methods are scored on exactly the same months"],
        label=best,
    )
    return {"results": results, "unavailable": unavailable, "best": best, "evidence": ev}


def compare_baselines(ledger_df: pd.DataFrame, company: dict, target: str) -> dict:
    """Backtest only the three baselines."""
    return compare_models(ledger_df, company, target, METHODS)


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
             horizon: int = DEFAULT_HORIZON, comparison: dict | None = None) -> ForecastResult:
    """Forecast `target` for the next `horizon` months.

    method="best" picks the compared method with the lowest backtest MAE; pass a
    precomputed `comparison` (from compare_models) to avoid re-running it.
    """
    if not 1 <= horizon <= 12:
        raise ValueError("horizon must be between 1 and 12 months")
    if method != "best" and method not in ALL_METHODS:
        raise ValueError(f"method must be 'best' or one of {ALL_METHODS}")
    if method == "best":
        comparison = comparison or compare_models(ledger_df, company, target)
        chosen = comparison["best"]
        bt = comparison["results"][chosen]
    else:
        chosen = method
        bt = comparison["results"][chosen] if comparison and chosen in comparison["results"] else \
            backtest(ledger_df, company, target, chosen)
    series = monthly_series(ledger_df, company, target)
    values = predict(series, chosen, horizon)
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
    if chosen in ML_METHODS:
        assumptions.append(f"{DISPLAY_NAMES[chosen]} is refitted on the full history before forecasting; its settings are fixed "
                           "in advance, not tuned to these results")
    if method == "best":
        assumptions.append(f"Method chosen automatically: {DISPLAY_NAMES[chosen]} had the lowest backtest MAE")
    history_used = {"seasonal_naive": SEASON, "moving_average": MA_WINDOW, "naive": 1}.get(chosen, len(series))
    used = series.iloc[-history_used:]
    used_input = ({_fmt_month(k): float(x) for k, x in used.items()} if chosen in METHODS
                  else f"{len(series)} months ({_fmt_month(series.index[0])} to {_fmt_month(series.index[-1])})")
    evidence = [make_evidence(
        f"forecast.{target}.{_fmt_month(m)}", v,
        METHOD_FORMULAS[chosen],
        {"method": chosen, "history_used": used_input,
         "band_plus_minus_backtest_mae": band, "lower": v - band, "upper": v + band},
        assumptions,
    ) for m, v in zip(months, values)]
    return ForecastResult(target, chosen, hist, fc, bt, assumptions, evidence)
