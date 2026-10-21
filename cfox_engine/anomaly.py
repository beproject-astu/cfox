"""Anomaly Detection Engine: Isolation Forest on debit transactions.

Flags payments that look unusual compared with the rest of the ledger and
explains each flag with a reason built by deterministic rules. A flag means
"unusual / needs review". It is never a finding of fraud.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest

from cfox_engine.evidence import Evidence, make_evidence
from cfox_engine.formatting import format_inr
from cfox_engine.holidays import PUBLIC_HOLIDAYS

N_ESTIMATORS = 200
CONTAMINATION = 0.02
RANDOM_STATE = 42
DUPLICATE_WINDOW_DAYS = 3

FEATURES = [
    "log_amount", "vendor_ratio", "category_ratio", "vendor_count",
    "day_of_week", "is_weekend", "is_public_holiday", "is_cash", "possible_duplicate",
]

# Reason tags, used by the UI filter
TAG_DUPLICATE = "Possible duplicate"
TAG_VENDOR_OUTLIER = "Amount unusual for vendor"
TAG_NEW_VENDOR = "New or rare vendor"
TAG_OFF_DAY = "Sunday / holiday payment"
TAG_CASH = "Large cash payment"
TAG_CATEGORY_OUTLIER = "Amount unusual for category"
TAG_OTHER = "Unusual combination"

DETECTION_ASSUMPTIONS = [
    "Only debit (payment) transactions are scored",
    "Sunday is treated as the weekly off day (6-day working week); public holidays are an approximate Maharashtra list",
    f"Possible duplicate = same vendor and same amount within {DUPLICATE_WINDOW_DAYS} days of an earlier payment",
    f"Isolation Forest flags about {CONTAMINATION:.0%} of payments (contamination={CONTAMINATION}), so some flags will be normal payments",
    "A flag means unusual / needs review. It is not evidence of fraud or wrongdoing",
]


def build_features(ledger_df: pd.DataFrame) -> pd.DataFrame:
    """Engineered features for each debit transaction (plus helper columns for reasons)."""
    df = ledger_df[ledger_df["transaction_type"] == "debit"].copy()
    df["date"] = pd.to_datetime(df["date"])
    df = df.sort_values(["date", "transaction_id"], kind="stable").reset_index(drop=True)
    amount = df["amount"].clip(lower=1.0)

    df["vendor_median"] = df.groupby("vendor")["amount"].transform("median")
    df["category_median"] = df.groupby("category")["amount"].transform("median")
    df["log_amount"] = np.log(amount)
    df["vendor_ratio"] = amount / df["vendor_median"].clip(lower=1.0)
    df["category_ratio"] = amount / df["category_median"].clip(lower=1.0)
    df["vendor_count"] = df.groupby("vendor")["amount"].transform("size")
    df["day_of_week"] = df["date"].dt.dayofweek
    df["is_weekend"] = (df["day_of_week"] == 6).astype(int)
    df["is_public_holiday"] = df["date"].dt.date.isin(PUBLIC_HOLIDAYS).astype(int)
    df["is_cash"] = (df["payment_method"].str.lower() == "cash").astype(int)

    # Possible duplicate: an earlier payment with the same vendor and amount within the window.
    df["duplicate_of"] = ""
    df["duplicate_days"] = np.nan
    for _, grp in df.groupby(["vendor", "amount"], sort=False):
        if len(grp) < 2:
            continue
        rows = grp.sort_values("date")
        prev_date, prev_id = None, None
        for idx, row in rows.iterrows():
            if prev_date is not None and (row["date"] - prev_date).days <= DUPLICATE_WINDOW_DAYS:
                df.at[idx, "duplicate_of"] = prev_id
                df.at[idx, "duplicate_days"] = (row["date"] - prev_date).days
            prev_date, prev_id = row["date"], row["transaction_id"]
    df["possible_duplicate"] = (df["duplicate_of"] != "").astype(int)
    return df


def _explain(row: pd.Series, top1_amount: float) -> tuple[str, list[str]]:
    reasons, tags = [], []
    amt = format_inr(row["amount"])
    if row["possible_duplicate"]:
        days = int(row["duplicate_days"])
        when = "on the same day" if days == 0 else f"{days} day{'s' if days != 1 else ''} earlier"
        reasons.append(f"Same vendor and amount as {row['duplicate_of']} {when}: possible duplicate")
        tags.append(TAG_DUPLICATE)
    if row["vendor_count"] >= 3 and row["vendor_ratio"] >= 3:
        reasons.append(f"Amount {amt} is {row['vendor_ratio']:.1f}× this vendor's usual {format_inr(row['vendor_median'])}")
        tags.append(TAG_VENDOR_OUTLIER)
    if row["vendor_count"] == 1:
        top = ", and in the top 1% of amounts" if row["amount"] >= top1_amount else ""
        reasons.append(f"First and only payment to this vendor{top}")
        tags.append(TAG_NEW_VENDOR)
    elif row["vendor_count"] == 2:
        reasons.append("Rarely used vendor (2 payments in the ledger)")
        tags.append(TAG_NEW_VENDOR)
    if row["is_weekend"] or row["is_public_holiday"]:
        day = "a Sunday" if row["is_weekend"] else "a public holiday"
        reasons.append(f"Paid on {day}, when the business is normally closed")
        tags.append(TAG_OFF_DAY)
    if row["is_cash"] and row["amount"] >= 50_000:
        reasons.append(f"Large cash payment of {amt}")
        tags.append(TAG_CASH)
    if row["category_ratio"] >= 5 and TAG_VENDOR_OUTLIER not in tags:
        reasons.append(f"Amount {amt} is {row['category_ratio']:.1f}× the typical {row['category']} payment "
                       f"({format_inr(row['category_median'])})")
        tags.append(TAG_CATEGORY_OUTLIER)
    if not reasons:
        reasons.append("Unusual combination of amount, vendor and timing compared with other payments")
        tags.append(TAG_OTHER)
    return "; ".join(reasons), tags


def detect_anomalies(
    ledger_df: pd.DataFrame,
    contamination: float = CONTAMINATION,
    random_state: int = RANDOM_STATE,
    rules: bool = True,
) -> tuple[pd.DataFrame, Evidence]:
    """Score debit transactions and return (flagged rows, evidence).

    Two detectors run side by side:
      model  Isolation Forest; anomaly_score = −decision_function, above 0 means flagged.
      rule   deterministic duplicate check: an earlier payment to the same vendor for the
             same amount within DUPLICATE_WINDOW_DAYS days (the possible_duplicate feature).
             Isolation Forest rarely isolates on this single binary feature, so the rule
             catches what the model misses. rules=False gives the model alone (Review 1).
    Rows are sorted by anomaly score; detected_by says which detector flagged each row.
    """
    feats = build_features(ledger_df)
    if len(feats) < 10:
        raise ValueError("Need at least 10 debit transactions to score anomalies")
    model = IsolationForest(n_estimators=N_ESTIMATORS, contamination=contamination,
                            random_state=random_state)
    X = feats[FEATURES].astype(float).to_numpy()
    model.fit(X)
    feats["anomaly_score"] = -model.decision_function(X)
    feats["model_flag"] = model.predict(X) == -1
    feats["rule_flag"] = (feats["possible_duplicate"] == 1) if rules else False
    feats["detected_by"] = np.select(
        [feats["model_flag"] & feats["rule_flag"], feats["model_flag"], feats["rule_flag"]],
        ["model + rule", "model", "rule"], default="")

    top1 = float(feats["amount"].quantile(0.99))
    flagged = feats[feats["model_flag"] | feats["rule_flag"]].copy()
    explained = flagged.apply(lambda r: _explain(r, top1), axis=1)
    flagged["reason"] = [e[0] for e in explained]
    flagged["reason_tags"] = [e[1] for e in explained]
    flagged = flagged.sort_values("anomaly_score", ascending=False).reset_index(drop=True)
    columns = ["transaction_id", "date", "vendor", "category", "department", "payment_method",
               "amount", "anomaly_score", "detected_by", "reason", "reason_tags", *FEATURES,
               "vendor_median", "category_median", "duplicate_of"]

    formula = (f"IsolationForest(n_estimators={N_ESTIMATORS}, contamination={contamination}, "
               f"random_state={random_state}) on engineered features; flagged if predict = −1")
    if rules:
        formula += (f"; plus duplicate rule: flagged if an earlier payment to the same vendor for the same amount "
                    f"was made within {DUPLICATE_WINDOW_DAYS} days")
    ev = make_evidence(
        "anomalies_flagged", len(flagged), formula,
        {"debits_scored": len(feats), "features": FEATURES, "top_1pct_amount_threshold": top1,
         "flagged_by_model": int(feats["model_flag"].sum()), "flagged_by_duplicate_rule": int(feats["rule_flag"].sum()),
         "flagged_by_both": int((feats["model_flag"] & feats["rule_flag"]).sum()), "duplicate_rule_used": rules},
        DETECTION_ASSUMPTIONS,
        flagged["transaction_id"],
        notes="Reasons are built by fixed rules from the features, not by the model or an LLM.",
    )
    return flagged[columns], ev


def evaluate(flags: pd.DataFrame, ground_truth: pd.DataFrame, n_debits: int | None = None) -> dict:
    """Precision, recall and a confusion summary against injected (ground-truth) anomalies.

    n_debits: total debits scored, needed to report true negatives.
    """
    flagged = set(flags["transaction_id"].astype(str))
    truth = ground_truth.assign(transaction_id=ground_truth["transaction_id"].astype(str))
    actual = set(truth["transaction_id"])
    tp = len(flagged & actual)
    fp = len(flagged - actual)
    fn = len(actual - flagged)
    tn = None if n_debits is None else n_debits - tp - fp - fn
    precision = tp / (tp + fp) if (tp + fp) else None
    recall = tp / (tp + fn) if (tp + fn) else None
    by_type = {}
    for anomaly_type, grp in truth.groupby("anomaly_type"):
        ids = set(grp["transaction_id"])
        by_type[anomaly_type] = {"injected": len(ids), "caught": len(ids & flagged),
                                 "recall": len(ids & flagged) / len(ids)}
    evidence = make_evidence(
        "anomaly_recall", recall, "recall = TP ÷ (TP + FN); precision = TP ÷ (TP + FP)",
        {"true_positives": tp, "false_positives": fp, "false_negatives": fn, "true_negatives": tn},
        ["Ground truth covers only the anomalies injected by the data generator",
         "A flag that is not an injected anomaly counts as a false positive, "
         "even if the payment is genuinely unusual"],
        sorted(actual - flagged),
        notes="source_transaction_ids lists the injected anomalies the model missed.",
    )
    return {"precision": precision, "recall": recall, "true_positives": tp, "false_positives": fp,
            "false_negatives": fn, "true_negatives": tn, "by_type": by_type,
            "missed": sorted(actual - flagged), "evidence": evidence}
