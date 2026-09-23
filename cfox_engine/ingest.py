"""Load, validate and clean a ledger CSV.

Returns (clean_df, warnings). Warnings are plain strings for the UI; the
engine never silently drops data without saying so.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import IO

import pandas as pd

REQUIRED_COLUMNS = [
    "transaction_id", "date", "account", "transaction_type", "amount", "vendor",
    "customer", "department", "category", "payment_method", "invoice_id",
    "gst_amount", "description",
]
# Rows missing any of these cannot be used for any calculation and are dropped.
CRITICAL_COLUMNS = ["transaction_id", "date", "transaction_type", "amount"]
TEXT_COLUMNS = ["account", "vendor", "customer", "department", "category",
                "payment_method", "invoice_id", "description"]
TRANSACTION_TYPES = {"credit", "debit"}

_ISO = re.compile(r"^\d{4}-\d{1,2}-\d{1,2}$")
_DMY = re.compile(r"^\d{1,2}[-/]\d{1,2}[-/]\d{4}$")


class LedgerValidationError(ValueError):
    """The file cannot be used at all (e.g. required columns missing)."""


def parse_date(value) -> pd.Timestamp:
    """Parse a DD-MM-YYYY (or DD/MM/YYYY) or YYYY-MM-DD string. NaT if neither."""
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return pd.NaT
    if isinstance(value, pd.Timestamp):
        return value.normalize()
    s = str(value).strip()
    try:
        if _ISO.match(s):
            return pd.to_datetime(s, format="%Y-%m-%d")
        if _DMY.match(s):
            return pd.to_datetime(s.replace("/", "-"), format="%d-%m-%Y")
    except (ValueError, OverflowError):
        return pd.NaT
    return pd.NaT


def clean_name(value) -> str:
    """Strip, collapse spaces and title-case a party name, keeping acronyms (MSEDCL, LLP)."""
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return ""
    words = str(value).split()
    return " ".join(w if (w.isupper() and len(w) > 1) else w.capitalize() for w in words)


def clean_ledger(raw: pd.DataFrame) -> tuple[pd.DataFrame, list[str]]:
    warnings: list[str] = []
    df = raw.copy()
    df.columns = [str(c).strip().lower() for c in df.columns]

    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        raise LedgerValidationError(f"Missing required columns: {', '.join(missing)}")
    extra = [c for c in df.columns if c not in REQUIRED_COLUMNS]
    if extra:
        warnings.append(f"Ignored {len(extra)} extra column(s): {', '.join(extra)}")
    df = df[REQUIRED_COLUMNS]

    n_before = len(df)
    df = df.drop_duplicates()
    n_dupes = n_before - len(df)
    if n_dupes:
        warnings.append(f"Dropped {n_dupes} exact duplicate row(s)")

    # Types
    df["transaction_id"] = df["transaction_id"].astype("string").str.strip()
    df["transaction_type"] = df["transaction_type"].astype("string").str.strip().str.lower()
    bad_type = df["transaction_type"].notna() & ~df["transaction_type"].isin(TRANSACTION_TYPES)
    if bad_type.any():
        warnings.append(f"{int(bad_type.sum())} row(s) have transaction_type other than credit/debit and were dropped")
        df = df[~bad_type]

    raw_amount = df["amount"]
    df["amount"] = pd.to_numeric(raw_amount, errors="coerce")
    bad_amount = df["amount"].isna() & raw_amount.notna()
    if bad_amount.any():
        warnings.append(f"{int(bad_amount.sum())} row(s) have a non-numeric amount")

    raw_dates = df["date"]
    df["date"] = raw_dates.map(parse_date)
    bad_date = df["date"].isna() & raw_dates.notna()
    if bad_date.any():
        warnings.append(f"{int(bad_date.sum())} row(s) have a date not in DD-MM-YYYY or YYYY-MM-DD format")
    df["date"] = pd.to_datetime(df["date"])

    # Rows unusable for calculations
    critical_missing = df[CRITICAL_COLUMNS].isna().any(axis=1)
    if critical_missing.any():
        warnings.append(
            f"Dropped {int(critical_missing.sum())} row(s) with a missing or invalid "
            f"{'/'.join(CRITICAL_COLUMNS)}"
        )
        df = df[~critical_missing]

    dup_ids = df["transaction_id"].duplicated(keep=False)
    if dup_ids.any():
        warnings.append(f"{int(dup_ids.sum())} row(s) share a transaction_id with another row")

    negative = df["amount"] < 0
    if negative.any():
        warnings.append(
            f"{int(negative.sum())} row(s) have a negative amount (kept; please review): "
            + ", ".join(df.loc[negative, "transaction_id"].head(5))
        )

    raw_gst = df["gst_amount"]
    df["gst_amount"] = pd.to_numeric(raw_gst, errors="coerce")
    if df["gst_amount"].isna().any():
        warnings.append(f"{int(df['gst_amount'].isna().sum())} row(s) have missing/invalid gst_amount (treated as 0)")
        df["gst_amount"] = df["gst_amount"].fillna(0.0)

    for col in ("vendor", "customer"):
        df[col] = df[col].map(clean_name)
    for col in TEXT_COLUMNS:
        if col not in ("vendor", "customer"):
            df[col] = df[col].fillna("").astype(str).str.strip()
    df["payment_method"] = df["payment_method"].replace({"Upi": "UPI", "upi": "UPI", "neft": "NEFT", "rtgs": "RTGS",
                                                         "cash": "Cash", "cheque": "Cheque"})

    debit_no_vendor = (df["transaction_type"] == "debit") & (df["vendor"] == "")
    if debit_no_vendor.any():
        warnings.append(f"{int(debit_no_vendor.sum())} debit row(s) have no vendor")
    credit_no_customer = (df["transaction_type"] == "credit") & (df["customer"] == "")
    if credit_no_customer.any():
        warnings.append(f"{int(credit_no_customer.sum())} credit row(s) have no customer")
    no_category = df["category"] == ""
    if no_category.any():
        warnings.append(f"{int(no_category.sum())} row(s) have no category")

    df["amount"] = df["amount"].astype(float)
    df["transaction_type"] = df["transaction_type"].astype(str)
    df["transaction_id"] = df["transaction_id"].astype(str)
    df = df.sort_values(["date", "transaction_id"], kind="stable").reset_index(drop=True)
    return df, warnings


def load_ledger(source: str | Path | IO | pd.DataFrame) -> tuple[pd.DataFrame, list[str]]:
    """Load a ledger from a path, file-like object or DataFrame and clean it."""
    if isinstance(source, pd.DataFrame):
        raw = source
    else:
        raw = pd.read_csv(source, dtype=str, keep_default_na=True)
    return clean_ledger(raw)


def load_company(path: str | Path) -> dict:
    return json.loads(Path(path).read_text())


def load_employees(path: str | Path) -> pd.DataFrame:
    return pd.read_csv(path)
