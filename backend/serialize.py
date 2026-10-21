"""Convert engine results (DataFrames, Periods, numpy types, Evidence) into JSON-safe values."""

from __future__ import annotations

import math
from dataclasses import is_dataclass

import numpy as np
import pandas as pd

from cfox_engine.evidence import Evidence


def to_json(value):
    if isinstance(value, Evidence):
        return to_json(value.to_dict())
    if isinstance(value, pd.DataFrame):
        return [to_json(r) for r in value.to_dict(orient="records")]
    if isinstance(value, pd.Series):
        return {to_json_key(k): to_json(v) for k, v in value.items()}
    if isinstance(value, dict):
        return {to_json_key(k): to_json(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [to_json(v) for v in value]
    if isinstance(value, pd.Period):
        return value.strftime("%Y-%m")
    if isinstance(value, pd.Timestamp):
        return value.strftime("%Y-%m-%d")
    if isinstance(value, (np.integer,)):
        return int(value)
    if isinstance(value, (np.floating, float)):
        f = float(value)
        return None if math.isnan(f) or math.isinf(f) else f
    if isinstance(value, np.bool_):
        return bool(value)
    if value is pd.NaT:
        return None
    if is_dataclass(value):
        raise TypeError(f"serialise {type(value).__name__} explicitly")
    return value


def to_json_key(k):
    if isinstance(k, pd.Period):
        return k.strftime("%Y-%m")
    if isinstance(k, pd.Timestamp):
        return k.strftime("%Y-%m-%d")
    return str(k)
