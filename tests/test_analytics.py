"""Analytics tests against tests/fixtures/tiny_ledger.csv, checked by hand.

Hand calculation (opening balance ₹1,00,000; data Jan-Mar 2026, all complete):

  Month  Revenue   Expenses  COGS (RM + freight)  Net cash flow
  Jan    80,000    50,000    25,000 (20k + 5k)    +30,000
  Feb    60,000    70,000    35,000 (30k + 5k)    -10,000
  Mar    40,000    70,000    30,000 (25k + 5k)    -30,000
  Total 180,000   190,000    90,000               -10,000

  Cash balance  = 1,00,000 + (180,000 - 190,000)          = 90,000
  Gross burn    = (50,000 + 70,000 + 70,000) / 3          = 63,333.33
  Net burn      = (-30,000 + 10,000 + 30,000) / 3         = 3,333.33
  Runway        = 90,000 / 3,333.33                       = 27.0 months
  Gross margin  = (180,000 - 90,000) / 180,000            = 0.50
  Net margin    = (180,000 - 190,000) / 180,000           = -0.0556
  Dept spend    Production Jan 35,000 (20k RM + 15k salary), Feb 45,000, Mar 50,000
                Logistics 5,000/month; Admin Jan 10,000, Feb 10,000, Mar 15,000;
                Sales Feb 10,000
  Top vendor    Alpha Papers 50,000 (2 payments), then Payroll - Production 45,000
"""

import pandas as pd
import pytest

from cfox_engine.analytics import (
    NOT_BURNING_LABEL, complete_months, compute_summary, department_spend,
    monthly_table, top_vendors,
)
from cfox_engine.ingest import load_ledger
from tests.conftest import FIXTURES

COMPANY = {"company_name": "Tiny Test Co", "opening_cash_balance": 100_000}


@pytest.fixture
def ledger():
    df, warnings = load_ledger(FIXTURES / "tiny_ledger.csv")
    assert warnings == []
    return df


@pytest.fixture
def summary(ledger):
    return compute_summary(ledger, COMPANY)


def test_monthly_table(ledger):
    t = monthly_table(ledger, opening_balance=100_000)
    assert list(t.index.strftime("%Y-%m")) == ["2026-01", "2026-02", "2026-03"]
    assert list(t["revenue"]) == [80_000, 60_000, 40_000]
    assert list(t["expenses"]) == [50_000, 70_000, 70_000]
    assert list(t["cogs"]) == [25_000, 35_000, 30_000]
    assert list(t["net_cash_flow"]) == [30_000, -10_000, -30_000]
    assert list(t["cash_balance"]) == [130_000, 120_000, 90_000]


def test_cash_balance(summary):
    ev = summary["cash_balance"]
    assert ev.value == 90_000
    assert ev.inputs["opening_balance"] == 100_000
    assert ev.source_count == 22
    assert any("GST" in a for a in ev.assumptions)


def test_burn(summary):
    assert summary["gross_burn"].value == pytest.approx(63_333.333, abs=0.01)
    assert summary["net_burn"].value == pytest.approx(3_333.333, abs=0.01)
    assert summary["net_burn"].inputs["monthly_net_burn"] == {
        "2026-01": -30_000, "2026-02": 10_000, "2026-03": 30_000}


def test_runway(summary):
    ev = summary["runway_months"]
    assert ev.value == pytest.approx(27.0)
    assert ev.formula.startswith("cash_balance ÷ net_burn")
    assert ev.label == ""


def test_margins_and_cogs(summary):
    assert summary["cogs"].value == 90_000
    assert summary["gross_margin"].value == pytest.approx(0.5)
    assert summary["net_margin"].value == pytest.approx(-10_000 / 180_000)
    assert summary["gross_margin"].inputs["period"] == "Jan 2026 to Mar 2026"


def test_margins_for_chosen_period(ledger):
    s = compute_summary(ledger, COMPANY, period=("2026-02", "2026-03"))
    # Feb-Mar: revenue 100,000, COGS 65,000, expenses 140,000
    assert s["gross_margin"].value == pytest.approx(0.35)
    assert s["net_margin"].value == pytest.approx(-0.40)


def test_scenario_baseline_averages(summary):
    assert summary["avg_monthly_revenue"].value == pytest.approx(60_000)
    assert summary["avg_monthly_cogs"].value == pytest.approx(30_000)


def test_department_spend(ledger):
    table, ev = department_spend(ledger)
    cols = [c.strftime("%Y-%m") for c in table.columns]
    assert cols == ["2026-01", "2026-02", "2026-03"]
    assert list(table.loc["Production"]) == [35_000, 45_000, 50_000]
    assert list(table.loc["Logistics"]) == [5_000, 5_000, 5_000]
    assert list(table.loc["Admin"]) == [10_000, 10_000, 15_000]
    assert list(table.loc["Sales"]) == [0, 10_000, 0]
    assert table.index[0] == "Production"
    assert ev.value == 190_000


def test_top_vendors(ledger):
    table, ev = top_vendors(ledger)
    assert table.iloc[0]["vendor"] == "Alpha Papers"
    assert table.iloc[0]["total_paid"] == 50_000
    assert table.iloc[0]["payments"] == 2
    assert table.iloc[1]["vendor"] == "Payroll - Production"
    assert len(table) == 9  # only 9 vendors in the fixture


def test_runway_none_when_not_burning(ledger):
    # Drop all February and March debits: Feb and Mar become cash-positive.
    positive = ledger[~((ledger["transaction_type"] == "debit") & (ledger["date"] >= "2026-02-01"))]
    s = compute_summary(positive, COMPANY)
    assert s["net_burn"].value < 0
    assert s["runway_months"].value is None
    assert s["runway_months"].label == NOT_BURNING_LABEL


def test_incomplete_month_excluded_from_burn(ledger):
    extra = ledger.iloc[[0]].copy()
    extra["transaction_id"] = "C7"
    extra["date"] = pd.Timestamp("2026-04-10")
    df = pd.concat([ledger, extra], ignore_index=True)
    assert [m.strftime("%Y-%m") for m in complete_months(df)] == ["2026-01", "2026-02", "2026-03"]
    s = compute_summary(df, COMPANY)
    assert s["net_burn"].value == pytest.approx(3_333.333, abs=0.01)  # April not in window
    assert s["cash_balance"].value == 140_000  # but April cash counts


def test_generated_data_has_finite_runway(generated):
    s = compute_summary(generated["ledger"], generated["company"])
    assert s["net_burn"].value > 0
    assert 8 <= s["runway_months"].value <= 18


def test_salary_reference():
    from cfox_engine.analytics import salary_reference
    emp = pd.DataFrame({"department": ["A", "A", "B"], "monthly_salary": [10_000, 20_000, 40_000]})
    ref, ev = salary_reference(emp)
    assert ref == {"overall_median": 20_000, "by_department": {"A": 15_000, "B": 40_000}}
    assert ev.inputs["employees"] == 3
