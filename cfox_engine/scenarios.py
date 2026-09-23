"""Scenario Simulation Engine: deterministic what-if calculations.

Baseline = the last-3-complete-month averages from the Analytics Engine,
held flat for a 12-month projection. Python does all the maths; any later
explanation layer only describes these results.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import pandas as pd

from cfox_engine.analytics import NOT_BURNING_LABEL
from cfox_engine.evidence import Evidence, make_evidence
from cfox_engine.formatting import format_inr

HORIZON_MONTHS = 12

BASE_ASSUMPTIONS = [
    "Baseline = average monthly revenue, expenses and COGS over the last 3 complete months, held flat for 12 months",
    "No seasonality, growth, new financing, capital expenditure or tax payments in the projection",
    "Amounts exclude GST; GST is ignored in this prototype",
    "A projected cash balance below zero is a funding shortfall (e.g. an OD/CC limit would be needed), not a real negative balance",
    "The simulator recommends nothing and executes nothing; decisions remain with the user",
]


@dataclass(frozen=True)
class Baseline:
    monthly_revenue: float
    monthly_expenses: float
    monthly_cogs: float
    cash_balance: float
    as_of: pd.Timestamp

    @property
    def net_burn(self) -> float:
        return self.monthly_expenses - self.monthly_revenue

    @classmethod
    def from_summary(cls, summary: dict[str, Evidence]) -> "Baseline":
        return cls(
            monthly_revenue=summary["avg_monthly_revenue"].value,
            monthly_expenses=summary["gross_burn"].value,
            monthly_cogs=summary["avg_monthly_cogs"].value,
            cash_balance=summary["cash_balance"].value,
            as_of=pd.Timestamp(summary["cash_balance"].inputs["as_of"]),
        )


@dataclass
class ScenarioResult:
    name: str
    parameters: dict
    before: dict  # metric -> value
    after: dict
    projection: pd.DataFrame  # month, cash_before, cash_after
    cash_zero_month: dict  # {"before": "Mar 2027" | None, "after": ...}
    assumptions: list[str]
    evidence: list[Evidence] = field(default_factory=list)

    def comparison_table(self) -> pd.DataFrame:
        rows = []
        for key, label in METRIC_LABELS.items():
            b, a = self.before[key], self.after[key]
            change = None if (a is None or b is None) else a - b
            rows.append({"metric": label, "key": key, "before": b, "after": a, "change": change})
        return pd.DataFrame(rows)


METRIC_LABELS = {
    "monthly_revenue": "Monthly revenue",
    "monthly_expenses": "Monthly expenses",
    "net_burn": "Net burn (per month)",
    "runway_months": "Runway (months)",
    "cash_after_6_months": "Cash balance after 6 months",
    "cash_after_12_months": "Cash balance after 12 months",
}


def _as_baseline(summary) -> Baseline:
    return summary if isinstance(summary, Baseline) else Baseline.from_summary(summary)


def _metrics(revenue: float, expenses: float, cash: float) -> dict:
    net_burn = expenses - revenue
    return {
        "monthly_revenue": revenue,
        "monthly_expenses": expenses,
        "net_burn": net_burn,
        "runway_months": cash / net_burn if net_burn > 0 else None,
        "cash_after_6_months": cash - 6 * net_burn,
        "cash_after_12_months": cash - 12 * net_burn,
    }


def _projection(base: Baseline, before: dict, after: dict) -> pd.DataFrame:
    start = base.as_of.to_period("M") + 1
    months = pd.period_range(start, periods=HORIZON_MONTHS, freq="M")
    t = pd.Series(range(1, HORIZON_MONTHS + 1))
    return pd.DataFrame({
        "month": months.strftime("%b %Y"),
        "cash_before": base.cash_balance - t * before["net_burn"],
        "cash_after": base.cash_balance - t * after["net_burn"],
    })


def _zero_month(projection: pd.DataFrame, col: str, starting_cash: float) -> str | None:
    if starting_cash <= 0:
        return "Already at or below zero"
    below = projection[projection[col] <= 0]
    return None if below.empty else below.iloc[0]["month"]


def _evidence(after: dict, formulas: dict, inputs: dict, assumptions: list[str]) -> list[Evidence]:
    out = []
    for key, formula in formulas.items():
        label = NOT_BURNING_LABEL if key == "runway_months" and after[key] is None else ""
        out.append(make_evidence(f"after.{key}", after[key], formula, inputs, assumptions, label=label))
    return out


def _result(name, params, base, after_rev, after_exp, formulas, inputs, assumptions) -> ScenarioResult:
    before = _metrics(base.monthly_revenue, base.monthly_expenses, base.cash_balance)
    after = _metrics(after_rev, after_exp, base.cash_balance)
    proj = _projection(base, before, after)
    common = {
        "cash_balance_now": base.cash_balance,
        "baseline_monthly_revenue": base.monthly_revenue,
        "baseline_monthly_expenses": base.monthly_expenses,
        "baseline_monthly_cogs": base.monthly_cogs,
        "baseline_net_burn": base.net_burn,
        "baseline_as_of": base.as_of.strftime("%Y-%m-%d"),
    }
    all_inputs = {**params, **common, **inputs}
    formulas = {
        **formulas,
        "net_burn": "after_expenses − after_revenue",
        "runway_months": "cash_balance_now ÷ after_net_burn (None if after_net_burn ≤ 0)",
        "cash_after_6_months": "cash_balance_now − 6 × after_net_burn",
        "cash_after_12_months": "cash_balance_now − 12 × after_net_burn",
    }
    return ScenarioResult(
        name=name,
        parameters=params,
        before=before,
        after=after,
        projection=proj,
        cash_zero_month={"before": _zero_month(proj, "cash_before", base.cash_balance),
                         "after": _zero_month(proj, "cash_after", base.cash_balance)},
        assumptions=assumptions,
        evidence=_evidence(after, formulas, all_inputs, assumptions),
    )


def revenue_change(summary: dict[str, Evidence] | Baseline, pct: float) -> ScenarioResult:
    """Revenue changes by pct percent (e.g. -15). COGS scales with revenue; other expenses unchanged."""
    if pct < -100:
        raise ValueError("pct cannot be below -100 (revenue cannot go negative)")
    base = _as_baseline(summary)
    factor = 1 + pct / 100
    new_revenue = base.monthly_revenue * factor
    new_cogs = base.monthly_cogs * factor
    new_expenses = base.monthly_expenses - base.monthly_cogs + new_cogs
    assumptions = BASE_ASSUMPTIONS + [
        f"Revenue changes by {pct:+g}% from next month and stays at that level",
        "COGS (raw materials + freight) scales proportionally with revenue",
        "All other expenses (salaries, rent, utilities, marketing, etc.) remain unchanged",
    ]
    return _result(
        "Revenue change", {"pct_change": pct}, base, new_revenue, new_expenses,
        {"monthly_revenue": "baseline_monthly_revenue × (1 + pct_change/100)",
         "monthly_expenses": "baseline_monthly_expenses − baseline_monthly_cogs + baseline_monthly_cogs × (1 + pct_change/100)"},
        {"after_monthly_cogs": new_cogs}, assumptions,
    )


def hiring(summary: dict[str, Evidence] | Baseline, n_employees: int, monthly_salary_each: float) -> ScenarioResult:
    """Adds n_employees × monthly_salary_each to monthly expenses from next month."""
    if n_employees < 0 or monthly_salary_each < 0:
        raise ValueError("n_employees and monthly_salary_each must be non-negative")
    base = _as_baseline(summary)
    added = n_employees * monthly_salary_each
    assumptions = BASE_ASSUMPTIONS + [
        f"{n_employees} new employee(s) join from next month at {format_inr(monthly_salary_each)}/month each",
        "Salaries remain constant for the whole horizon (no increments or attrition)",
        "Cost counted is gross salary only; employer PF/ESIC, recruitment and equipment costs are not included",
        "New hires do not change revenue in the projection",
    ]
    return _result(
        "Hiring", {"n_employees": n_employees, "monthly_salary_each": monthly_salary_each},
        base, base.monthly_revenue, base.monthly_expenses + added,
        {"monthly_revenue": "baseline_monthly_revenue (unchanged)",
         "monthly_expenses": "baseline_monthly_expenses + n_employees × monthly_salary_each"},
        {"added_monthly_salary_cost": added}, assumptions,
    )
