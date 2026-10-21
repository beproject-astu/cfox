import pandas as pd
import pytest

from cfox_engine.anomaly import (
    TAG_DUPLICATE, TAG_NEW_VENDOR, TAG_OFF_DAY, TAG_VENDOR_OUTLIER, _explain, build_features,
    detect_anomalies, evaluate,
)


@pytest.fixture(scope="module")
def result(generated):
    flags, ev = detect_anomalies(generated["ledger"], rules=False)  # model only (Review 1)
    metrics = evaluate(flags, generated["ground_truth"], ev.inputs["debits_scored"])
    return flags, ev, metrics


def test_recall_on_injected_anomalies(result, capsys):
    flags, ev, m = result
    by_type = ", ".join(f"{k} {v['caught']}/{v['injected']}" for k, v in m["by_type"].items())
    with capsys.disabled():
        print(f"\n[anomaly] seed 42: flagged {len(flags)} of {ev.inputs['debits_scored']} debits; "
              f"precision {m['precision']:.2f}, recall {m['recall']:.2f} "
              f"(TP {m['true_positives']}, FP {m['false_positives']}, FN {m['false_negatives']}); "
              f"by type: {by_type}")
    assert m["recall"] >= 0.6


def test_flags_are_deterministic(generated, result):
    again, _ = detect_anomalies(generated["ledger"], rules=False)
    assert list(again["transaction_id"]) == list(result[0]["transaction_id"])


def test_every_flag_has_reason_and_no_fraud_wording(result):
    flags, ev, _ = result
    assert flags["reason"].str.len().gt(0).all()
    text = " ".join(flags["reason"]) + " ".join(ev.assumptions) + ev.notes
    assert "fraud" not in " ".join(flags["reason"]).lower()
    assert flags["anomaly_score"].is_monotonic_decreasing
    assert (flags["anomaly_score"] > 0).all()
    assert "not evidence of fraud" in text


def test_only_debits_scored(generated):
    feats = build_features(generated["ledger"])
    assert (feats["transaction_type"] == "debit").all()


def _ledger(rows):
    base = {"account": "", "customer": "", "department": "Production", "invoice_id": "",
            "gst_amount": 0.0, "description": "", "transaction_type": "debit"}
    return pd.DataFrame([{**base, **r} for r in rows]).assign(date=lambda d: pd.to_datetime(d["date"]))


def test_duplicate_feature_and_reason():
    rows = [{"transaction_id": f"T{i}", "date": f"2026-01-{i + 1:02d}", "vendor": "Alpha",
             "amount": 1000.0 + i, "category": "Raw materials", "payment_method": "NEFT"} for i in range(12)]
    rows.append({"transaction_id": "DUP", "date": "2026-01-14", "vendor": "Alpha",
                 "amount": 1011.0, "category": "Raw materials", "payment_method": "NEFT"})
    feats = build_features(_ledger(rows)).set_index("transaction_id")
    assert feats.loc["DUP", "possible_duplicate"] == 1
    assert feats.loc["DUP", "duplicate_of"] == "T11"
    assert feats.loc["DUP", "duplicate_days"] == 2
    assert feats["possible_duplicate"].sum() == 1  # the earlier payment is not marked

    reason, tags = _explain(feats.loc["DUP"], top1_amount=1e9)
    assert reason.startswith("Same vendor and amount as T11 2 days earlier: possible duplicate")
    assert tags == [TAG_DUPLICATE]


def test_reason_rules_for_outlier_new_vendor_and_sunday():
    rows = [{"transaction_id": f"T{i}", "date": f"2026-01-{i + 1:02d}", "vendor": "Alpha",
             "amount": 10_000.0, "category": "Raw materials", "payment_method": "NEFT"} for i in range(10)]
    rows += [
        {"transaction_id": "BIG", "date": "2026-01-20", "vendor": "Alpha", "amount": 78_000.0,
         "category": "Raw materials", "payment_method": "RTGS"},
        {"transaction_id": "NEW", "date": "2026-01-21", "vendor": "Zeta", "amount": 500_000.0,
         "category": "Raw materials", "payment_method": "RTGS"},
        {"transaction_id": "SUN", "date": "2026-01-25", "vendor": "Alpha", "amount": 10_000.0,
         "category": "Raw materials", "payment_method": "Cash"},  # 25 Jan 2026 is a Sunday
    ]
    feats = build_features(_ledger(rows)).set_index("transaction_id")
    reason, tags = _explain(feats.loc["BIG"], top1_amount=1e9)
    assert reason == "Amount ₹78,000 is 7.8× this vendor's usual ₹10,000"
    assert tags == [TAG_VENDOR_OUTLIER]
    reason, tags = _explain(feats.loc["NEW"], top1_amount=400_000)
    assert reason.startswith("First and only payment to this vendor, and in the top 1% of amounts")
    assert TAG_NEW_VENDOR in tags
    reason, tags = _explain(feats.loc["SUN"], top1_amount=1e9)
    assert "Paid on a Sunday" in reason and tags == [TAG_OFF_DAY]


def test_evaluate_confusion_counts():
    flags = pd.DataFrame({"transaction_id": ["A", "B", "C"]})
    truth = pd.DataFrame({"transaction_id": ["A", "B", "D", "E"],
                          "anomaly_type": ["x", "x", "y", "y"]})
    m = evaluate(flags, truth, n_debits=100)
    assert (m["true_positives"], m["false_positives"], m["false_negatives"], m["true_negatives"]) == (2, 1, 2, 95)
    assert m["precision"] == pytest.approx(2 / 3)
    assert m["recall"] == pytest.approx(0.5)
    assert m["by_type"]["x"]["recall"] == 1.0 and m["by_type"]["y"]["recall"] == 0.0
    assert m["missed"] == ["D", "E"]


def test_duplicate_rule_alongside_model(generated):
    """With the duplicate rule, all 4 injected duplicates are caught and the rule adds no false positives."""
    flags, ev = detect_anomalies(generated["ledger"])  # rules=True by default
    truth = generated["ground_truth"]
    m = evaluate(flags, truth, ev.inputs["debits_scored"])
    model_only = evaluate(flags[flags["detected_by"].str.contains("model")], truth, ev.inputs["debits_scored"])
    assert m["by_type"]["duplicate_payment"]["caught"] == 4
    assert model_only["by_type"]["duplicate_payment"]["caught"] == 0
    assert m["recall"] > model_only["recall"] and m["precision"] >= model_only["precision"]
    rule_rows = flags[flags["detected_by"].str.contains("rule")]
    dupes = set(truth.loc[truth["anomaly_type"] == "duplicate_payment", "transaction_id"])
    assert set(rule_rows["transaction_id"]) == dupes  # every rule flag is a real injected duplicate
    assert rule_rows["reason"].str.contains("possible duplicate").all()
    assert ev.inputs["flagged_by_duplicate_rule"] == 4 and ev.inputs["duplicate_rule_used"] is True
    model_flags = flags[flags["detected_by"].str.contains("model")]
    assert (model_flags["anomaly_score"] > 0).all()
