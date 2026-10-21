"""Data generator tests. The default (24-month, seed 42) dataset is the Review 1 dataset and
must never change: every number in the Review 1 report depends on it."""

import hashlib
import json

import pytest

from cfox_engine.data_gen import generate, month_starts

REVIEW1_SHA256 = {
    "ledger": "0697ed0d0ec6ef4d4e80c154ad08de7dade67ea908b3417b3edde4cb29a90fcb",
    "ground_truth": "708e38656e2f481a8e7769c72b7650612b3f5a8f00808fa2bb107695d3d9e0c7",
    "employees": "6eb8846bbc9b3fcb85f5a02336fe12d86ba0ab279a114b85a87e68f92a6b5cb7",
    "company": "5898536fefc6a77a89c5e55eccba46a6c660c43d2667822572176a54ad571ee5",
}


def _sha(obj):
    text = json.dumps(obj, sort_keys=True) if isinstance(obj, dict) else obj.to_csv(index=False)
    return hashlib.sha256(text.encode()).hexdigest()


def test_review1_dataset_is_unchanged(generated):
    assert {k: _sha(generated[k]) for k in REVIEW1_SHA256} == REVIEW1_SHA256


def test_month_range():
    m = month_starts(60)
    assert len(m) == 60 and m[0].isoformat() == "2021-10-01" and m[-1].isoformat() == "2026-09-01"
    assert month_starts()[0].isoformat() == "2024-10-01"
    with pytest.raises(ValueError):
        month_starts(12)


def test_longer_history_keeps_the_recent_story():
    d = generate(42, months=60)
    dates = d["ledger"]["date"]
    assert dates.min() == "2021-10-01" and dates.max() <= "2026-09-30"
    assert d["company"]["opening_balance_date"] == "2021-10-01"
    assert len(d["ground_truth"]) > 16  # anomalies scale with the number of debits
    assert generate(42, months=60)["ledger"].equals(d["ledger"])  # reproducible
