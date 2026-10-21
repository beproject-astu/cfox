"""CFOX Review 1 prototype UI (temporary; the full system will use React + FastAPI).

Run:  streamlit run prototype_ui/streamlit_app.py

This file only displays results. Every number comes from cfox_engine; no
calculation and no language model lives here.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from cfox_engine import data_gen  # noqa: E402
from cfox_engine.analytics import compute_summary, department_spend, monthly_table, top_vendors  # noqa: E402
from cfox_engine.anomaly import detect_anomalies, evaluate  # noqa: E402
from cfox_engine.evidence import Evidence  # noqa: E402
from cfox_engine.formatting import format_inr, format_months, format_pct  # noqa: E402
from cfox_engine.ingest import LedgerValidationError, load_company, load_employees, load_ledger  # noqa: E402
from cfox_engine.scenarios import hiring, revenue_change  # noqa: E402

DATA_DIR = ROOT / "data"
SEED = 42
BLUE, ORANGE = "#2a78d6", "#eb6834"  # series 1 / series 2
DEPT_COLORS = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4", "#008300", "#4a3aa7", "#e34948"]
MUTED = "#52514e"
GRID = "#e6e4df"
FOOTER = ("Prototype on synthetic data. All figures computed in Python; no AI language model is "
          "used for any number. Decisions remain with the user.")
NON_MONEY_KEYS = {"pct_change", "n_employees", "debits_scored", "true_positives", "false_positives",
                  "false_negatives", "true_negatives", "months"}

st.set_page_config(page_title="CFOX · Review 1 prototype", page_icon="📊", layout="wide")
st.markdown(
    """<style>
    div[data-testid="stMetric"] {background:#ffffff;border:1px solid #e6e4df;border-radius:10px;padding:12px 14px;}
    div[data-testid="stMetricLabel"] p {color:#52514e;}
    .cfox-footer {color:#52514e;font-size:0.85rem;border-top:1px solid #e6e4df;margin-top:2rem;padding-top:0.6rem;}
    </style>""",
    unsafe_allow_html=True,
)


# ---------- helpers ----------

def fmt_value(key: str, value) -> str:
    if isinstance(value, dict):
        return ", ".join(f"{k}: {fmt_value(key, v)}" for k, v in value.items())
    if isinstance(value, list):
        return ", ".join(map(str, value))
    if isinstance(value, bool) or value is None:
        return "—" if value is None else str(value)
    if isinstance(value, (int, float)):
        if key in NON_MONEY_KEYS:
            return f"{value:g}"
        return format_inr(value, decimals=0)
    return str(value)


def render_evidence(ev: Evidence, title: str = "Evidence") -> None:
    with st.expander(title):
        st.markdown(f"**Formula:** `{ev.formula}`")
        if ev.label:
            st.markdown(f"**Result:** {ev.label}")
        if ev.inputs:
            st.markdown("**Inputs**")
            st.dataframe(pd.DataFrame([{"input": k, "value": fmt_value(k, v)} for k, v in ev.inputs.items()]),
                         hide_index=True, width="stretch")
        if ev.assumptions:
            st.markdown("**Assumptions**")
            st.markdown("\n".join(f"- {a}" for a in ev.assumptions))
        if ev.source_count:
            shown = len(ev.source_transaction_ids)
            st.markdown(f"**Source transactions:** {ev.source_count:,}"
                        + (f" (first {shown} shown)" if shown < ev.source_count else ""))
            st.caption(", ".join(ev.source_transaction_ids))
        if ev.notes:
            st.caption(ev.notes)


def style_fig(fig: go.Figure, height: int = 340, yprefix: str = "₹") -> go.Figure:
    fig.update_layout(
        height=height, margin=dict(l=10, r=10, t=30, b=10), plot_bgcolor="white", paper_bgcolor="white",
        font=dict(color="#0b0b0b"), hovermode="x unified",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0),
    )
    fig.update_xaxes(showgrid=False, linecolor=GRID, tickfont=dict(color=MUTED), tickangle=0)
    fig.update_yaxes(gridcolor=GRID, zeroline=True, zerolinecolor="#b5b3ad", tickfont=dict(color=MUTED),
                     tickprefix=yprefix, separatethousands=True)
    return fig


def lakh_axis(fig: go.Figure) -> go.Figure:
    """Show the y axis in lakh (₹ L) so Indian users read it naturally."""
    fig.update_yaxes(tickprefix="₹", ticksuffix=" L", separatethousands=False)
    fig.update_xaxes(tickformat="%b %Y", hoverformat="%b %Y")
    return fig


def footer() -> None:
    st.markdown(f"<div class='cfox-footer'>{FOOTER}</div>", unsafe_allow_html=True)


@st.cache_data(show_spinner=False)
def run_summary(ledger: pd.DataFrame, company: dict):
    return compute_summary(ledger, company)


@st.cache_data(show_spinner="Scoring payments with Isolation Forest…")
def run_anomalies(ledger: pd.DataFrame):
    return detect_anomalies(ledger, rules=False)  # Review 1 behaviour: model only


def load_sample() -> None:
    if not (DATA_DIR / "ledger.csv").exists():
        with st.spinner("Generating sample data (seed 42)…"):
            data_gen.write(DATA_DIR, seed=SEED)
    ledger, warnings = load_ledger(DATA_DIR / "ledger.csv")
    st.session_state.update(
        ledger=ledger, warnings=warnings, source="Sample data: data/ledger.csv",
        company=load_company(DATA_DIR / "company.json"),
        employees=load_employees(DATA_DIR / "employees.csv") if (DATA_DIR / "employees.csv").exists() else None,
        ground_truth=(pd.read_csv(DATA_DIR / "ground_truth_anomalies.csv")
                      if (DATA_DIR / "ground_truth_anomalies.csv").exists() else None),
    )


# ---------- sidebar ----------

with st.sidebar:
    st.markdown("## CFOX")
    st.caption("Virtual CFO for Indian MSMEs · Review 1 prototype")
    if st.button("Use sample data", type="primary", width="stretch"):
        load_sample()
    st.markdown("**or upload a ledger CSV**")
    upload = st.file_uploader("Ledger CSV", type="csv", label_visibility="collapsed")
    opening = st.number_input("Opening cash balance for uploaded ledger (₹)", min_value=0, value=4_500_000,
                              step=100_000, help="Used only for uploaded files; sample data carries its own.")
    if upload is not None and st.session_state.get("upload_name") != (upload.name, upload.size, opening):
        try:
            ledger, warnings = load_ledger(upload)
            st.session_state.update(
                ledger=ledger, warnings=warnings, source=f"Uploaded: {upload.name}",
                company={"company_name": Path(upload.name).stem, "opening_cash_balance": float(opening)},
                employees=None, ground_truth=None, upload_name=(upload.name, upload.size, opening),
            )
        except LedgerValidationError as exc:
            st.error(str(exc))

    if "ledger" in st.session_state:
        led = st.session_state["ledger"]
        st.divider()
        st.markdown(f"**{st.session_state['company'].get('company_name', '')}**")
        st.caption(st.session_state["source"])
        st.markdown(f"Rows: **{len(led):,}**  \nDates: **{led['date'].min():%d %b %Y} – {led['date'].max():%d %b %Y}**")
        warnings = st.session_state["warnings"]
        if warnings:
            st.warning("Validation warnings:\n\n" + "\n".join(f"- {w}" for w in warnings))
        else:
            st.success("Validation: no issues found")

st.title("CFOX: Financial Decision Intelligence")

if "ledger" not in st.session_state:
    st.info("Click **Use sample data** in the sidebar (or upload a ledger CSV) to begin.")
    footer()
    st.stop()

ledger: pd.DataFrame = st.session_state["ledger"]
company: dict = st.session_state["company"]
try:
    summary = run_summary(ledger, company)
except ValueError as exc:
    st.error(f"Cannot compute KPIs: {exc}")
    st.stop()

tab1, tab2, tab3 = st.tabs(["Financial Overview", "Scenario Simulator", "Anomalies"])

# ---------- Tab 1: Financial Overview ----------

with tab1:
    through = summary["cash_balance"].inputs["as_of"]
    st.caption(f"Data through {pd.Timestamp(through):%d %b %Y}. Burn and runway use the last 3 complete months; "
               f"margins use {summary['gross_margin'].inputs['period']}.")
    runway = summary["runway_months"]
    kpis = [
        ("Cash balance", format_inr(summary["cash_balance"].value), summary["cash_balance"]),
        ("Gross burn (per month)", format_inr(summary["gross_burn"].value), summary["gross_burn"]),
        ("Net burn (per month)", format_inr(summary["net_burn"].value), summary["net_burn"]),
        ("Runway", runway.label or format_months(runway.value), runway),
        ("Gross margin", format_pct(summary["gross_margin"].value), summary["gross_margin"]),
        ("Net profit margin", format_pct(summary["net_margin"].value), summary["net_margin"]),
    ]
    for row in (kpis[:3], kpis[3:]):
        cols = st.columns(3)
        for col, (label, value, ev) in zip(cols, row):
            with col:
                st.metric(label, value)
                render_evidence(ev)

    table = monthly_table(ledger, opening_balance=company.get("opening_cash_balance", 0.0))
    x = table.index.to_timestamp()  # date axis: Plotly spaces the month labels itself
    left, right = st.columns(2)
    with left:
        st.subheader("Monthly revenue vs expenses")
        fig = go.Figure()
        fig.add_scatter(x=x, y=table["revenue"] / 1e5, name="Revenue", mode="lines+markers",
                        line=dict(color=BLUE, width=2), marker=dict(size=7),
                        customdata=[format_inr(v) for v in table["revenue"]], hovertemplate="%{customdata}")
        fig.add_scatter(x=x, y=table["expenses"] / 1e5, name="Expenses", mode="lines+markers",
                        line=dict(color=ORANGE, width=2), marker=dict(size=7),
                        customdata=[format_inr(v) for v in table["expenses"]], hovertemplate="%{customdata}")
        st.plotly_chart(lakh_axis(style_fig(fig)), width="stretch")
    with right:
        st.subheader("Cash balance (month end)")
        fig = go.Figure()
        fig.add_scatter(x=x, y=table["cash_balance"] / 1e5, name="Cash balance", mode="lines+markers",
                        line=dict(color=BLUE, width=2), marker=dict(size=7), showlegend=False,
                        customdata=[format_inr(v) for v in table["cash_balance"]], hovertemplate="%{customdata}")
        st.plotly_chart(lakh_axis(style_fig(fig)), width="stretch")

    left, right = st.columns(2)
    with left:
        st.subheader("Department spend by month")
        dept, dept_ev = department_spend(ledger)
        fig = go.Figure()
        for i, (name, vals) in enumerate(dept.iterrows()):
            fig.add_bar(x=vals.index.to_timestamp(), y=vals.values / 1e5, name=name,
                        marker=dict(color=DEPT_COLORS[i % len(DEPT_COLORS)], line=dict(color="white", width=1)),
                        customdata=[format_inr(v) for v in vals.values], hovertemplate="%{customdata}")
        fig.update_layout(barmode="stack", bargap=0.25)
        st.plotly_chart(lakh_axis(style_fig(fig, height=360)), width="stretch")
        render_evidence(dept_ev)
    with right:
        st.subheader("Top 10 vendors by amount paid")
        vendors, vendor_ev = top_vendors(ledger)
        st.dataframe(
            vendors.assign(total_paid=vendors["total_paid"].map(format_inr))
            .rename(columns={"vendor": "Vendor", "total_paid": "Total paid", "payments": "Payments",
                             "category": "Main category"}),
            hide_index=True, width="stretch", height=390,
        )
        render_evidence(vendor_ev)

    with st.expander("Monthly table"):
        st.dataframe(pd.DataFrame({
            "Month": table.index.strftime("%b %Y"),
            "Revenue": table["revenue"].map(format_inr).values,
            "Expenses": table["expenses"].map(format_inr).values,
            "COGS": table["cogs"].map(format_inr).values,
            "Net cash flow": table["net_cash_flow"].map(format_inr).values,
            "Cash balance": table["cash_balance"].map(format_inr).values,
            "Transactions": table["transactions"].values,
        }), hide_index=True, width="stretch")
    footer()

# ---------- Tab 2: Scenario Simulator ----------

with tab2:
    st.caption("What-if calculations on the last-3-month baseline. The simulator shows outcomes; it does not "
               "recommend or execute any decision.")
    kind = st.radio("Scenario", ["Revenue change", "Hiring"], horizontal=True)
    if kind == "Revenue change":
        pct = st.slider("Change in monthly revenue (%)", -50, 50, -15, step=1)
        result = revenue_change(summary, pct)
    else:
        employees = st.session_state.get("employees")
        default_salary = 25_000
        c1, c2 = st.columns(2)
        with c1:
            n = st.number_input("Number of new employees", min_value=0, max_value=50, value=3, step=1)
        with c2:
            salary = st.number_input("Monthly salary each (₹)", min_value=0, value=default_salary, step=1_000)
        if employees is not None and len(employees):
            med = employees["monthly_salary"].median()
            by_dept = employees.groupby("department")["monthly_salary"].median()
            st.caption(f"Reference from employees.csv: median current salary {format_inr(med)}; by department: "
                       + ", ".join(f"{d} {format_inr(v)}" for d, v in by_dept.items()))
        result = hiring(summary, int(n), float(salary))

    comp = result.comparison_table()

    def fmt_metric(key, v):
        if v is None:
            return "Not burning cash"
        return f"{v:.1f}" if key == "runway_months" else format_inr(v)

    def fmt_change(key, v):
        if v is None:
            return "—"
        if key == "runway_months":
            return f"{v:+.1f}"
        return ("+" if v > 0 else "") + format_inr(v)

    left, right = st.columns([1.25, 1])
    with left:
        st.subheader("Before vs after")
        st.dataframe(pd.DataFrame({
            "Metric": comp["metric"],
            "Before": [fmt_metric(k, v) for k, v in zip(comp["key"], comp["before"])],
            "After": [fmt_metric(k, v) for k, v in zip(comp["key"], comp["after"])],
            "Change": [fmt_change(k, v) for k, v in zip(comp["key"], comp["change"])],
        }), hide_index=True, width="stretch")
        zb, za = result.cash_zero_month["before"], result.cash_zero_month["after"]
        if za:
            st.warning(f"With this scenario, projected cash reaches zero in **{za}**"
                       + (f" (baseline: {zb})." if zb else " (baseline: stays above zero for 12 months)."))
        elif zb:
            st.info(f"Baseline cash reaches zero in {zb}; with this scenario it stays above zero for 12 months.")
        else:
            st.success("Projected cash stays above zero for the next 12 months in both cases.")
    with right:
        st.subheader("Projected cash, next 12 months")
        proj = result.projection
        px = pd.to_datetime(proj["month"], format="%b %Y")
        fig = go.Figure()
        fig.add_scatter(x=px, y=proj["cash_before"] / 1e5, name="Before (baseline)", mode="lines+markers",
                        line=dict(color=BLUE, width=2), marker=dict(size=7),
                        customdata=[format_inr(v) for v in proj["cash_before"]], hovertemplate="%{customdata}")
        fig.add_scatter(x=px, y=proj["cash_after"] / 1e5, name="After (scenario)", mode="lines+markers",
                        line=dict(color=ORANGE, width=2, dash="dash"), marker=dict(size=8, symbol="diamond"),
                        customdata=[format_inr(v) for v in proj["cash_after"]], hovertemplate="%{customdata}")
        st.plotly_chart(lakh_axis(style_fig(fig)), width="stretch")

    st.subheader("Assumptions")
    st.markdown("\n".join(f"- {a}" for a in result.assumptions))
    st.subheader("Evidence")
    for ev in result.evidence:
        label = ev.metric.replace("after.", "").replace("_", " ").capitalize()
        value = ev.label or (f"{ev.value:.1f}" if "runway" in ev.metric else format_inr(ev.value))
        render_evidence(ev, title=f"{label} (after): {value}")
    footer()

# ---------- Tab 3: Anomalies ----------

with tab3:
    st.caption("Payments that look unusual compared with the rest of the ledger. A flag means "
               "**unusual / needs review**, not wrongdoing.")
    try:
        flags, anomaly_ev = run_anomalies(ledger)
    except ValueError as exc:
        st.error(str(exc))
        footer()
        st.stop()

    st.metric("Payments flagged for review", f"{len(flags)} of {anomaly_ev.inputs['debits_scored']:,}")
    all_tags = sorted({t for tags in flags["reason_tags"] for t in tags})
    chosen = st.multiselect("Filter by reason", all_tags, default=[])
    view = flags if not chosen else flags[flags["reason_tags"].map(lambda ts: any(t in chosen for t in ts))]

    st.dataframe(pd.DataFrame({
        "Transaction": view["transaction_id"],
        "Date": view["date"].dt.strftime("%d %b %Y"),
        "Vendor": view["vendor"],
        "Category": view["category"],
        "Method": view["payment_method"],
        "Amount": view["amount"].map(format_inr),
        "Score": view["anomaly_score"].round(3),
        "Why it needs review": view["reason"],
    }), hide_index=True, width="stretch",
        column_config={"Why it needs review": st.column_config.TextColumn(width="large")})

    if len(view):
        pick = st.selectbox("Inspect a flagged payment", view["transaction_id"],
                            format_func=lambda t: f"{t} · {view.set_index('transaction_id').loc[t, 'vendor']}")
        row = view.set_index("transaction_id").loc[pick]
        st.markdown(f"**{pick}** · {row['date']:%d %b %Y} · {row['vendor']} · {format_inr(row['amount'])} "
                    f"via {row['payment_method']}")
        st.markdown(f"**Why it needs review:** {row['reason']}")
        st.dataframe(pd.DataFrame([
            {"feature": "Amount ÷ vendor median", "value": f"{row['vendor_ratio']:.2f} (median {format_inr(row['vendor_median'])})"},
            {"feature": "Amount ÷ category median", "value": f"{row['category_ratio']:.2f} (median {format_inr(row['category_median'])})"},
            {"feature": "Payments to this vendor", "value": str(int(row['vendor_count']))},
            {"feature": "Day of week", "value": row['date'].strftime('%A')
             + (" (public holiday)" if row['is_public_holiday'] else "")},
            {"feature": "Cash payment", "value": "Yes" if row['is_cash'] else "No"},
            {"feature": "Possible duplicate of", "value": row['duplicate_of'] or "—"},
            {"feature": "Anomaly score", "value": f"{row['anomaly_score']:.3f}"},
        ]), hide_index=True, width="stretch")
    render_evidence(anomaly_ev, "Evidence: how flags are produced")

    truth = st.session_state.get("ground_truth")
    if truth is not None:
        m = evaluate(flags, truth, anomaly_ev.inputs["debits_scored"])
        with st.container(border=True):
            st.markdown("#### Evaluation on injected anomalies")
            st.caption("The sample generator injected known anomalies and saved their IDs separately "
                       "(ground_truth_anomalies.csv); the model never sees these labels.")
            c1, c2, c3, c4 = st.columns(4)
            c1.metric("Precision", format_pct(m["precision"]))
            c2.metric("Recall", format_pct(m["recall"]))
            c3.metric("Caught", f"{m['true_positives']} of {m['true_positives'] + m['false_negatives']}")
            c4.metric("Flags not in ground truth", m["false_positives"])
            st.dataframe(pd.DataFrame([
                {"Injected type": k.replace("_", " "), "Injected": v["injected"], "Caught": v["caught"],
                 "Recall": format_pct(v["recall"])} for k, v in m["by_type"].items()
            ]), hide_index=True, width="stretch")
            render_evidence(m["evidence"])
    footer()
