"""ML forecasters for the Phase 3 model comparison: Prophet and XGBoost.

Both are compared against the baselines in cfox_engine/forecast.py on exactly
the same rolling-origin backtest. Settings are fixed in advance (not tuned to
the results) and chosen to be deterministic:

Prophet  additive trend + yearly seasonality (Fourier order 6, the most that
         monthly data supports); no weekly/daily terms; no uncertainty sampling.
XGBoost  gradient-boosted trees on lags 1, 2, 3 and 12 plus month of year
         (as sine/cosine); multi-month forecasts are recursive (each prediction
         becomes a lag for the next month); fixed seed, single thread.

LSTM is deliberately not implemented: with 24–60 monthly observations a
recurrent network is not justified (# not yet implemented; revisit only with
much longer or higher-frequency data).
"""

from __future__ import annotations

import logging

import numpy as np
import pandas as pd

ML_METHODS = ("prophet", "xgboost")
MIN_HISTORY = {"prophet": 24, "xgboost": 24}  # months of history needed before a forecast
XGB_LAGS = (1, 2, 3, 12)
XGB_PARAMS = dict(n_estimators=300, max_depth=2, learning_rate=0.05, subsample=1.0, colsample_bytree=1.0,
                  random_state=42, n_jobs=1, tree_method="hist")
PROPHET_YEARLY_ORDER = 6

ML_FORMULAS = {
    "prophet": "Prophet: y(t) = trend(t) + yearly seasonality (Fourier order 6) + noise, fitted on the history; "
               "forecast = fitted trend + seasonality for future months",
    "xgboost": "XGBoost regressor on lag-1, lag-2, lag-3, lag-12 values and month of year; "
               "multi-month forecasts feed each prediction back as a lag",
}


def unavailable_reason(method: str) -> str | None:
    """Why `method` cannot run here (missing package), or None if it can."""
    try:
        if method == "prophet":
            import prophet  # noqa: F401
        elif method == "xgboost":
            import xgboost  # noqa: F401
    except ImportError:
        return f"{method} is not installed (pip install {method})"
    return None


def _check(history: pd.Series, method: str) -> None:
    if not isinstance(history.index, pd.PeriodIndex):
        raise ValueError(f"{method} needs a monthly series indexed by period")
    if len(history) < MIN_HISTORY[method]:
        raise ValueError(f"{method} needs at least {MIN_HISTORY[method]} months of history; got {len(history)}")


def predict_prophet(history: pd.Series, horizon: int) -> list[float]:
    _check(history, "prophet")
    from prophet import Prophet

    for name in ("cmdstanpy", "prophet"):
        logging.getLogger(name).disabled = True
    df = pd.DataFrame({"ds": history.index.to_timestamp(), "y": history.values.astype(float)})
    model = Prophet(yearly_seasonality=PROPHET_YEARLY_ORDER, weekly_seasonality=False, daily_seasonality=False,
                    uncertainty_samples=0)
    model.fit(df)
    future = pd.DataFrame({"ds": pd.period_range(history.index[-1] + 1, periods=horizon, freq="M").to_timestamp()})
    return [float(v) for v in model.predict(future)["yhat"]]


def _features(values: list[float], months: list[int], i: int) -> list[float]:
    """Feature row for position i: lags and month-of-year (sine/cosine)."""
    m = months[i]
    return [values[i - lag] for lag in XGB_LAGS] + [np.sin(2 * np.pi * m / 12), np.cos(2 * np.pi * m / 12)]


def predict_xgboost(history: pd.Series, horizon: int) -> list[float]:
    _check(history, "xgboost")
    from xgboost import XGBRegressor

    values = [float(v) for v in history.values]
    months = [p.month for p in history.index]
    start = max(XGB_LAGS)
    X = np.array([_features(values, months, i) for i in range(start, len(values))])
    y = np.array(values[start:])
    model = XGBRegressor(**XGB_PARAMS)
    model.fit(X, y)
    out = []
    last = history.index[-1]
    for k in range(1, horizon + 1):
        values.append(np.nan)
        months.append((last + k).month)
        pred = float(model.predict(np.array([_features(values, months, len(values) - 1)]))[0])
        values[-1] = pred
        out.append(pred)
    return out


PREDICTORS = {"prophet": predict_prophet, "xgboost": predict_xgboost}
