"""Scenario tests. Baseline from tests/fixtures/tiny_ledger.csv (see test_analytics.py):

  avg monthly revenue 60,000 · avg monthly expenses 63,333.33 · avg COGS 30,000
  cash balance 90,000 as of 31 Mar 2026 · net burn 3,333.33 · runway 27.0 months
  Projection months: Apr 2026 .. Mar 2027.
"""

import pandas as pd
import pytest

from cfox_engine.analytics import NOT_BURNING_LABEL, compute_summary
from cfox_engine.ingest import load_ledger
from cfox_engine.scenarios import Baseline, hiring, revenue_change
from tests.conftest import FIXTURES

COMPANY = {"company_name": "Tiny Test Co", "opening_cash_balance": 100_000}


@pytest.fixture
def summary():
    df, _ = load_ledger(FIXTURES / "tiny_ledger.csv")
    return compute_summary(df, COMPANY)


def test_zero_pct_gives_identical_results(summary):
    r = revenue_change(summary, 0)
    assert r.before == r.after
    assert (r.projection["cash_before"] == r.projection["cash_after"]).all()
    assert r.before["runway_months"] == pytest.approx(27.0)
    assert r.cash_zero_month == {"before": None, "after": None}


def test_revenue_decline_15pct(summary):
    # revenue 60,000 × 0.85 = 51,000; COGS 30,000 × 0.85 = 25,500
    # expenses 63,333.33 − 30,000 + 25,500 = 58,833.33; net burn 7,833.33
    r = revenue_change(summary, -15)
    a = r.after
    assert a["monthly_revenue"] == pytest.approx(51_000)
    assert a["monthly_expenses"] == pytest.approx(58_833.333, abs=0.01)
    assert a["net_burn"] == pytest.approx(7_833.333, abs=0.01)
    assert a["runway_months"] == pytest.approx(90_000 / 7_833.333, abs=1e-3)  # 11.49
    assert a["cash_after_6_months"] == pytest.approx(43_000)
    assert a["cash_after_12_months"] == pytest.approx(-4_000)
    # Cash reaches zero within the horizon: month 12 (after 11 months: 3,833.33 left)
    assert r.cash_zero_month == {"before": None, "after": "Mar 2027"}
    assert r.projection["month"].iloc[0] == "Apr 2026"
    assert any("COGS" in s and "proportionally" in s for s in r.assumptions)


def test_revenue_increase_makes_runway_none(summary):
    # revenue 72,000; expenses 63,333.33 + 6,000 = 69,333.33; net burn −2,666.67
    r = revenue_change(summary, 20)
    assert r.after["net_burn"] == pytest.approx(-2_666.667, abs=0.01)
    assert r.after["runway_months"] is None
    assert r.after["cash_after_12_months"] == pytest.approx(122_000)
    runway_ev = next(e for e in r.evidence if e.metric == "after.runway_months")
    assert runway_ev.value is None and runway_ev.label == NOT_BURNING_LABEL


def test_hiring_two_people(summary):
    # expenses 63,333.33 + 2 × 10,000 = 83,333.33; net burn 23,333.33
    r = hiring(summary, 2, 10_000)
    assert r.after["monthly_revenue"] == pytest.approx(60_000)
    assert r.after["monthly_expenses"] == pytest.approx(83_333.333, abs=0.01)
    assert r.after["runway_months"] == pytest.approx(90_000 / 23_333.333, abs=1e-3)  # 3.86
    assert r.after["cash_after_6_months"] == pytest.approx(-50_000)
    # after 3 months 20,000 left; after 4 months −3,333.33 → zero in month 4 (Jul 2026)
    assert r.cash_zero_month["after"] == "Jul 2026"
    assert any("Salaries remain constant" in s for s in r.assumptions)
    assert r.evidence and all(e.formula for e in r.evidence)


def test_net_burn_goes_from_negative_to_positive():
    base = Baseline(monthly_revenue=100_000, monthly_expenses=90_000, monthly_cogs=40_000,
                    cash_balance=50_000, as_of=pd.Timestamp("2026-09-30"))
    r = hiring(base, 1, 25_000)
    assert r.before["net_burn"] == -10_000 and r.before["runway_months"] is None
    assert r.after["net_burn"] == 15_000
    assert r.after["runway_months"] == pytest.approx(50_000 / 15_000)
    assert r.cash_zero_month == {"before": None, "after": "Jan 2027"}  # month 4: 50k − 60k


def test_comparison_table(summary):
    t = revenue_change(summary, -15).comparison_table()
    assert list(t["key"]) == ["monthly_revenue", "monthly_expenses", "net_burn", "runway_months",
                              "cash_after_6_months", "cash_after_12_months"]
    runway = t.set_index("key").loc["runway_months"]
    assert runway["before"] == pytest.approx(27.0)


def test_invalid_inputs(summary):
    with pytest.raises(ValueError):
        revenue_change(summary, -150)
    with pytest.raises(ValueError):
        hiring(summary, -1, 10_000)
