"""Financial Analytics Engine: deterministic KPIs from a cleaned ledger.

Definitions follow docs/PROTOTYPE_BRIEF.md §7 exactly so every number can be
checked by hand. Each KPI is returned as an Evidence object carrying the
formula, inputs, assumptions and source transaction IDs.
"""

from __future__ import annotations

import pandas as pd

from cfox_engine.evidence import Evidence, make_evidence

COGS_CATEGORIES = ("Raw materials", "Logistics/Freight")
BURN_WINDOW_MONTHS = 3
MARGIN_WINDOW_MONTHS = 12
NOT_BURNING_LABEL = "Not burning cash (cash-flow positive)"

GST_ASSUMPTION = "Amounts exclude GST; GST collected and paid is ignored in this prototype"
OPENING_ASSUMPTION = "Opening cash balance is as provided in company settings, dated before the first transaction"


def _with_month(ledger: pd.DataFrame) -> pd.DataFrame:
    df = ledger.copy()
    df["date"] = pd.to_datetime(df["date"])
    df["month"] = df["date"].dt.to_period("M")
    return df


def monthly_table(ledger_df: pd.DataFrame, opening_balance: float | None = None) -> pd.DataFrame:
    """Revenue, expenses, COGS and net cash flow per calendar month.

    Months with no transactions inside the data range appear with zeros. When
    opening_balance is given, a closing cash_balance column is added.
    """
    df = _with_month(ledger_df)
    months = pd.period_range(df["month"].min(), df["month"].max(), freq="M")
    credit = df["transaction_type"] == "credit"
    debit = df["transaction_type"] == "debit"
    cogs = debit & df["category"].isin(COGS_CATEGORIES)
    table = pd.DataFrame({
        "revenue": df[credit].groupby("month")["amount"].sum(),
        "expenses": df[debit].groupby("month")["amount"].sum(),
        "cogs": df[cogs].groupby("month")["amount"].sum(),
        "transactions": df.groupby("month")["amount"].size(),
    }).reindex(months, fill_value=0).fillna(0)
    table["transactions"] = table["transactions"].astype(int)
    table["net_cash_flow"] = table["revenue"] - table["expenses"]
    if opening_balance is not None:
        table["cash_balance"] = opening_balance + table["net_cash_flow"].cumsum()
    table.index.name = "month"
    return table


def data_through(ledger_df: pd.DataFrame, company: dict | None = None) -> pd.Timestamp:
    """The date the ledger is complete up to: company['data_through'] if set, else the last transaction date."""
    if company and company.get("data_through"):
        return pd.Timestamp(company["data_through"])
    return pd.to_datetime(ledger_df["date"]).max().normalize()


def complete_months(ledger_df: pd.DataFrame, company: dict | None = None) -> list[pd.Period]:
    """Months fully covered by the data: a month is complete if data runs through its last day."""
    through = data_through(ledger_df, company)
    months = monthly_table(ledger_df).index
    return [m for m in months if m.end_time.normalize() <= through]


def _ids(df: pd.DataFrame) -> list[str]:
    return df["transaction_id"].astype(str).tolist()


def _margin_period(df: pd.DataFrame, complete: list[pd.Period], period) -> tuple[pd.Period, pd.Period]:
    if period is not None:
        start, end = (pd.Period(p, freq="M") for p in period)
        return start, end
    window = complete[-MARGIN_WINDOW_MONTHS:] if complete else list(df["month"].unique())
    return window[0], window[-1]


def compute_summary(ledger_df: pd.DataFrame, company: dict, period: tuple | None = None) -> dict[str, Evidence]:
    """All headline KPIs as Evidence objects, keyed by metric name.

    period: optional (start_month, end_month), e.g. ("2025-10", "2026-09"), for
    the margin metrics. Defaults to the last 12 complete months.
    """
    df = _with_month(ledger_df)
    opening = float(company.get("opening_cash_balance", 0.0))
    table = monthly_table(df)
    complete = complete_months(df, company)
    if not complete:
        raise ValueError("The ledger has no complete month; burn and runway need at least one.")
    window = complete[-BURN_WINDOW_MONTHS:]
    window_label = f"{window[0].strftime('%b %Y')} to {window[-1].strftime('%b %Y')}"
    win = table.loc[window]
    win_df = df[df["month"].isin(window)]
    debits = df["transaction_type"] == "debit"
    credits = df["transaction_type"] == "credit"
    burn_assumptions = [
        f"Uses the last {len(window)} complete month(s): {window_label}",
        GST_ASSUMPTION,
    ]
    if len(window) < BURN_WINDOW_MONTHS:
        burn_assumptions.append(f"Only {len(window)} complete month(s) available; fewer than {BURN_WINDOW_MONTHS}")

    out: dict[str, Evidence] = {}

    # Cash balance
    total_rev = float(df.loc[credits, "amount"].sum())
    total_exp = float(df.loc[debits, "amount"].sum())
    cash = opening + total_rev - total_exp
    through = data_through(df, company)
    out["cash_balance"] = make_evidence(
        "cash_balance", cash,
        "opening_balance + total_revenue − total_expenses (cumulative net cash flow)",
        {"opening_balance": opening, "total_revenue": total_rev, "total_expenses": total_exp,
         "cumulative_net_cash_flow": total_rev - total_exp,
         "as_of": through.strftime("%Y-%m-%d")},
        [GST_ASSUMPTION, OPENING_ASSUMPTION,
         "All ledger transactions are settled in cash/bank on their transaction date"],
        _ids(df),
    )

    # Burn
    monthly_exp = {m.strftime("%Y-%m"): float(v) for m, v in win["expenses"].items()}
    monthly_rev = {m.strftime("%Y-%m"): float(v) for m, v in win["revenue"].items()}
    gross_burn = float(win["expenses"].mean())
    out["gross_burn"] = make_evidence(
        "gross_burn", gross_burn,
        f"mean(monthly expenses) over last {len(window)} complete months",
        {"monthly_expenses": monthly_exp}, burn_assumptions,
        _ids(win_df[win_df["transaction_type"] == "debit"]),
    )
    monthly_net_burn = {k: monthly_exp[k] - monthly_rev[k] for k in monthly_exp}
    net_burn = float((win["expenses"] - win["revenue"]).mean())
    out["net_burn"] = make_evidence(
        "net_burn", net_burn,
        f"mean(monthly expenses − monthly revenue) over last {len(window)} complete months",
        {"monthly_expenses": monthly_exp, "monthly_revenue": monthly_rev,
         "monthly_net_burn": monthly_net_burn},
        burn_assumptions + ["A negative net burn means the business generated cash on average"],
        _ids(win_df),
    )

    # Runway
    runway = cash / net_burn if net_burn > 0 else None
    out["runway_months"] = make_evidence(
        "runway_months", runway,
        "cash_balance ÷ net_burn (None if net_burn ≤ 0)",
        {"cash_balance": cash, "net_burn": net_burn},
        burn_assumptions + ["Future months burn cash at the same average rate as the burn window"],
        _ids(win_df),
        label=NOT_BURNING_LABEL if runway is None else "",
    )

    # Baseline averages used by the Scenario Simulator
    out["avg_monthly_revenue"] = make_evidence(
        "avg_monthly_revenue", float(win["revenue"].mean()),
        f"mean(monthly revenue) over last {len(window)} complete months",
        {"monthly_revenue": monthly_rev}, burn_assumptions,
        _ids(win_df[win_df["transaction_type"] == "credit"]),
    )
    out["avg_monthly_cogs"] = make_evidence(
        "avg_monthly_cogs", float(win["cogs"].mean()),
        f"mean(monthly COGS) over last {len(window)} complete months; COGS = debits in {' + '.join(COGS_CATEGORIES)}",
        {"monthly_cogs": {m.strftime("%Y-%m"): float(v) for m, v in win["cogs"].items()}},
        burn_assumptions,
        _ids(win_df[(win_df["transaction_type"] == "debit") & win_df["category"].isin(COGS_CATEGORIES)]),
    )

    # Margins over the chosen period
    start, end = _margin_period(df, complete, period)
    in_period = df[(df["month"] >= start) & (df["month"] <= end)]
    p_rev = float(in_period.loc[in_period["transaction_type"] == "credit", "amount"].sum())
    p_debits = in_period[in_period["transaction_type"] == "debit"]
    p_exp = float(p_debits["amount"].sum())
    p_cogs_rows = p_debits[p_debits["category"].isin(COGS_CATEGORIES)]
    p_cogs = float(p_cogs_rows["amount"].sum())
    period_label = f"{start.strftime('%b %Y')} to {end.strftime('%b %Y')}"
    margin_assumptions = [f"Period: {period_label}", GST_ASSUMPTION,
                          f"COGS = debits in categories {', '.join(COGS_CATEGORIES)}"]
    out["cogs"] = make_evidence(
        "cogs", p_cogs, f"sum(debits in {' + '.join(COGS_CATEGORIES)}) over the period",
        {"period": period_label,
         **{f"cogs_{c}": float(p_cogs_rows.loc[p_cogs_rows["category"] == c, "amount"].sum()) for c in COGS_CATEGORIES}},
        margin_assumptions, _ids(p_cogs_rows),
    )
    out["gross_margin"] = make_evidence(
        "gross_margin", (p_rev - p_cogs) / p_rev if p_rev else None,
        "(revenue − COGS) ÷ revenue",
        {"period": period_label, "revenue": p_rev, "cogs": p_cogs},
        margin_assumptions, _ids(in_period[(in_period["transaction_type"] == "credit")]) + _ids(p_cogs_rows),
    )
    out["net_margin"] = make_evidence(
        "net_margin", (p_rev - p_exp) / p_rev if p_rev else None,
        "(revenue − all expenses) ÷ revenue",
        {"period": period_label, "revenue": p_rev, "expenses": p_exp},
        margin_assumptions + ["All debits count as expenses, including salaries and rent"],
        _ids(in_period),
    )
    return out


def department_spend(ledger_df: pd.DataFrame) -> tuple[pd.DataFrame, Evidence]:
    """Debits grouped by department (rows) and month (columns)."""
    df = _with_month(ledger_df)
    debits = df[df["transaction_type"] == "debit"]
    table = debits.pivot_table(index="department", columns="month", values="amount",
                               aggfunc="sum", fill_value=0.0)
    table = table.loc[table.sum(axis=1).sort_values(ascending=False).index]
    ev = make_evidence(
        "department_spend", float(debits["amount"].sum()),
        "sum(debit amount) grouped by department and month",
        {"departments": table.index.tolist(), "months": len(table.columns)},
        [GST_ASSUMPTION, "Department is taken from the ledger's department column as recorded"],
        _ids(debits),
    )
    return table, ev


def top_vendors(ledger_df: pd.DataFrame, n: int = 10) -> tuple[pd.DataFrame, Evidence]:
    """Top n vendors by total debit amount."""
    df = _with_month(ledger_df)
    debits = df[df["transaction_type"] == "debit"]
    table = (debits.groupby("vendor")
             .agg(total_paid=("amount", "sum"), payments=("amount", "size"),
                  category=("category", lambda s: s.mode().iat[0]))
             .sort_values("total_paid", ascending=False).head(n).reset_index())
    rows = debits[debits["vendor"].isin(table["vendor"])]
    ev = make_evidence(
        "top_vendors", float(table["total_paid"].sum()),
        f"sum(debit amount) grouped by vendor, top {n}",
        {"vendors": dict(zip(table["vendor"], table["total_paid"].astype(float)))},
        [GST_ASSUMPTION, "Vendor names are matched after trimming and title-casing"],
        _ids(rows),
    )
    return table, ev


def salary_reference(employees: pd.DataFrame) -> tuple[dict, Evidence]:
    """Median current monthly salary overall and by department (a reference for the hiring scenario)."""
    overall = float(employees["monthly_salary"].median())
    by_dept = {k: float(v) for k, v in employees.groupby("department")["monthly_salary"].median().items()}
    ev = make_evidence(
        "salary_reference", overall, "median(monthly_salary), overall and grouped by department",
        {"employees": int(len(employees)), "by_department": by_dept},
        ["Salaries are current gross monthly salaries from the employee table",
         "A reference only; the user chooses the salary used in a hiring scenario"],
    )
    return {"overall_median": overall, "by_department": by_dept}, ev
