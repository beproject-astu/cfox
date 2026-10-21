"""Synthetic dataset generator for one fictional Indian MSME.

Company: Shree Ganesh Packaging Pvt Ltd, a corrugated-box manufacturer in
Maharashtra. 24 months of ledger data, Oct 2024 to Sep 2026.

All company, customer, vendor and employee names are fictional (utility
and tax authorities excepted). The data is synthetic and exists only to
demo the Review 1 prototype.

Usage:
    python -m cfox_engine.data_gen --seed 42 --out data/

Writes ledger.csv, ground_truth_anomalies.csv, company.json, employees.csv.
Injected anomaly labels go only to ground_truth_anomalies.csv, never to
ledger.csv, so the anomaly model never sees them.
"""

from __future__ import annotations

import argparse
import json
import time
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

from cfox_engine.holidays import PUBLIC_HOLIDAYS

COMPANY_NAME = "Shree Ganesh Packaging Pvt Ltd"
OPENING_CASH = 4_500_000  # ₹45,00,000 on 1 Oct 2024
START = date(2024, 10, 1)  # first month of the default (Review 1) dataset
END_MONTH = date(2026, 9, 1)  # last month of every generated dataset
N_MONTHS = 24  # default: Oct 2024 .. Sep 2026
MAX_MONTHS = 120
# Longer histories (months > 24) extend backwards in time. Before START the business is
# smaller: revenue and the costs that grow with the business are scaled down by
# PRE_START_GROWTH per year, i.e. it grew ~8% a year into its Oct 2024 size. Rent stays fixed.
PRE_START_GROWTH = 0.08

LEDGER_COLUMNS = [
    "transaction_id", "date", "account", "transaction_type", "amount", "vendor",
    "customer", "department", "category", "payment_method", "invoice_id",
    "gst_amount", "description",
]

# Revenue seasonality by calendar month: festive peak Oct-Nov, monsoon dip Jun-Jul.
SEASONALITY = {
    1: 1.00, 2: 0.98, 3: 1.04, 4: 0.96, 5: 0.98, 6: 0.90,
    7: 0.90, 8: 1.00, 9: 1.06, 10: 1.26, 11: 1.22, 12: 1.04,
}
BASE_MONTHLY_REVENUE = 3_000_000
REVENUE_SHOCK_MONTH = (2026, 3)  # revenue drops ~30% this month
REVENUE_SHOCK_FACTOR = 0.70
# From Apr 2026 a large customer cut orders; input costs rose; salaries got an increment.
FY27_START = date(2026, 4, 1)
FY27_REVENUE_FACTOR = 0.93
RAW_MATERIAL_RATIO = (0.41, 0.49)  # share of revenue, before / from Apr 2026
SALARY_INCREMENT = 0.08  # applied from Apr 2026; employees.csv holds current salaries

CUSTOMERS = [  # (name, relative weight)
    ("Sai Krupa Foods Pvt Ltd", 3.0),
    ("Mahalaxmi Pharma Distributors", 2.2),
    ("Deccan Agro Exports", 2.0),
    ("Konkan Spices & Masala Co", 1.4),
    ("Vighnaharta Electricals", 1.2),
    ("Om Sai Textiles", 1.0),
    ("Nashik Valley Wines & Beverages", 1.0),
    ("Shivneri FMCG Traders", 0.9),
    ("Pune Auto Components LLP", 0.8),
    ("Sahyadri Dairy Products", 0.7),
]


@dataclass(frozen=True)
class Vendor:
    name: str
    category: str
    department: str
    typical: float  # typical (median) payment in ₹, excluding GST
    gst_rate: float
    methods: tuple[str, ...]
    item: str


VENDORS = [
    # Raw materials (kraft paper, board, adhesives, inks)
    Vendor("Maharashtra Kraft Papers Ltd", "Raw materials", "Production", 145_000, 0.18, ("RTGS", "NEFT"), "Kraft paper reels"),
    Vendor("Western India Paper Mills", "Raw materials", "Production", 120_000, 0.18, ("RTGS", "NEFT"), "Duplex board"),
    Vendor("Shri Balaji Paper Traders", "Raw materials", "Production", 85_000, 0.18, ("NEFT",), "Kraft paper, 120 GSM"),
    Vendor("Ambika Corrugators Supply", "Raw materials", "Production", 60_000, 0.18, ("NEFT",), "Corrugated sheets"),
    Vendor("Gajanan Starch & Adhesives", "Raw materials", "Production", 38_000, 0.18, ("NEFT", "UPI"), "Corn starch adhesive"),
    Vendor("Bharat Printing Inks", "Raw materials", "Production", 32_000, 0.18, ("NEFT",), "Flexo printing inks"),
    Vendor("Kolhapur Recycled Fibres", "Raw materials", "Production", 70_000, 0.05, ("NEFT",), "Recycled paper waste"),
    Vendor("Ashtavinayak Stitching Wire", "Raw materials", "Production", 22_000, 0.18, ("NEFT", "UPI"), "Stitching wire coils"),
    # Logistics / freight
    Vendor("Sahyadri Roadways", "Logistics/Freight", "Logistics", 24_000, 0.05, ("NEFT", "UPI"), "Freight outward, local"),
    Vendor("Mumbai Pune Transport Co", "Logistics/Freight", "Logistics", 32_000, 0.05, ("NEFT",), "Freight outward, Pune route"),
    Vendor("Jai Malhar Tempo Services", "Logistics/Freight", "Logistics", 9_500, 0.05, ("UPI", "Cash"), "Tempo hire"),
    Vendor("Ganesh Diesel Point", "Logistics/Freight", "Logistics", 14_000, 0.0, ("UPI",), "Diesel for delivery vans"),
    # Utilities
    Vendor("MSEDCL", "Utilities", "Production", 118_000, 0.0, ("NEFT",), "Electricity bill, factory"),
    Vendor("Bhiwandi Nizampur Municipal Water", "Utilities", "Admin", 9_000, 0.0, ("UPI", "NEFT"), "Water charges"),
    Vendor("Airwave Broadband Services", "Utilities", "Admin", 4_500, 0.18, ("UPI",), "Internet and phone"),
    # Rent
    Vendor("Patil Industrial Estates", "Rent", "Admin", 300_000, 0.18, ("NEFT",), "Factory shed rent"),
    # Marketing
    Vendor("Pixel Pune Digital Marketing", "Marketing", "Sales", 45_000, 0.18, ("NEFT",), "Digital campaign"),
    Vendor("Trade Fair Stalls India", "Marketing", "Sales", 60_000, 0.18, ("NEFT",), "Packaging expo stall"),
    Vendor("Mauli Printers & Signages", "Marketing", "Sales", 12_000, 0.18, ("UPI", "NEFT"), "Brochures and samples"),
    # Maintenance
    Vendor("Precision Machine Tools Services", "Maintenance", "Production", 28_000, 0.18, ("NEFT",), "Corrugator machine service"),
    Vendor("Shree Swami Samarth Electricals", "Maintenance", "Production", 11_000, 0.18, ("UPI", "Cash"), "Electrical repairs"),
    Vendor("Hindustan Rollers & Spares", "Maintenance", "Production", 18_000, 0.18, ("NEFT",), "Roller spares"),
    Vendor("Local Welding Works", "Maintenance", "Production", 5_000, 0.0, ("Cash", "UPI"), "Welding and fabrication"),
    # Office supplies
    Vendor("Datta Stationery Mart", "Office supplies", "Admin", 4_500, 0.18, ("UPI", "Cash"), "Stationery"),
    Vendor("Kumar Computer Solutions", "Office supplies", "Admin", 9_000, 0.18, ("UPI", "NEFT"), "Printer toner and IT supplies"),
    Vendor("Annapurna Pantry Supplies", "Office supplies", "Admin", 3_500, 0.05, ("Cash", "UPI"), "Pantry supplies"),
    # Professional fees
    Vendor("Joshi & Kulkarni Chartered Accountants", "Professional fees", "Admin", 35_000, 0.18, ("NEFT",), "Accounting and GST filing"),
    Vendor("Desai Legal Associates", "Professional fees", "Admin", 25_000, 0.18, ("NEFT",), "Legal retainer"),
    Vendor("TalentBridge HR Consultants", "Professional fees", "HR", 30_000, 0.18, ("NEFT",), "Recruitment fees"),
    Vendor("SafeWork Compliance Advisors", "Professional fees", "HR", 12_000, 0.18, ("NEFT",), "PF/ESIC compliance"),
]

ACCOUNT_BY_CATEGORY = {
    "Sales": "Sales Account",
    "Raw materials": "Purchase - Raw Materials",
    "Salaries": "Salaries & Wages",
    "Rent": "Factory Rent",
    "Utilities": "Electricity & Utilities",
    "Logistics/Freight": "Freight Outward",
    "Marketing": "Advertisement & Promotion",
    "Maintenance": "Repairs & Maintenance",
    "Office supplies": "Office Expenses",
    "Professional fees": "Professional Fees",
}

# Non-scaling monthly spend targets (₹, excl. GST) by category: (vendor pool, target, n_txn range)
MONTHLY_FIXED = {
    "Marketing": (65_000, (1, 3)),
    "Maintenance": (55_000, (2, 5)),
    "Office supplies": (18_000, (2, 5)),
    "Professional fees": (60_000, (1, 3)),
}
LOGISTICS_RATIO = 0.045  # freight as share of revenue

EMPLOYEE_PLAN = [  # department, role, count, salary range (current, ₹/month)
    ("Production", "Machine Operator", 7, (18_000, 24_000)),
    ("Production", "Helper", 3, (13_000, 15_000)),
    ("Production", "Production Supervisor", 1, (42_000, 48_000)),
    ("Production", "Quality Inspector", 1, (26_000, 30_000)),
    ("Sales", "Sales Executive", 3, (28_000, 36_000)),
    ("Sales", "Sales Manager", 1, (65_000, 75_000)),
    ("Admin", "Accountant", 1, (38_000, 44_000)),
    ("Admin", "Office Assistant", 1, (16_000, 18_000)),
    ("Admin", "General Manager", 1, (95_000, 110_000)),
    ("HR", "HR Executive", 1, (30_000, 36_000)),
    ("HR", "Admin & Payroll Assistant", 1, (20_000, 24_000)),
    ("Logistics", "Driver", 3, (19_000, 23_000)),
    ("Logistics", "Dispatch Coordinator", 1, (27_000, 31_000)),
]


def month_starts(months: int = N_MONTHS) -> list[date]:
    """First day of each month in the dataset; the last month is always END_MONTH."""
    if not 13 <= months <= MAX_MONTHS:
        raise ValueError(f"months must be between 13 and {MAX_MONTHS}")
    total = END_MONTH.year * 12 + END_MONTH.month - 1 - (months - 1)
    out, y, m = [], total // 12, total % 12 + 1
    for _ in range(months):
        out.append(date(y, m, 1))
        m += 1
        if m == 13:
            y, m = y + 1, 1
    return out


def month_end(d: date) -> date:
    nxt = date(d.year + (d.month == 12), d.month % 12 + 1, 1)
    return nxt - timedelta(days=1)


def business_days(ms: date) -> list[date]:
    days, d, end = [], ms, month_end(ms)
    while d <= end:
        if d.weekday() != 6 and d not in PUBLIC_HOLIDAYS:
            days.append(d)
        d += timedelta(days=1)
    return days


def next_business_day(d: date, offset: int) -> date:
    out = d + timedelta(days=offset)
    while out.weekday() == 6 or out in PUBLIC_HOLIDAYS:
        out += timedelta(days=1)
    return out


def _round_amount(x: float, step: int = 10) -> float:
    return float(max(step, round(x / step) * step))


def make_employees(rng: np.random.Generator) -> pd.DataFrame:
    rows, n = [], 1
    for dept, role, count, (lo, hi) in EMPLOYEE_PLAN:
        for _ in range(count):
            salary = _round_amount(rng.uniform(lo, hi), 500)
            rows.append({"employee_id": f"EMP-{n:03d}", "department": dept,
                         "role": role, "monthly_salary": salary})
            n += 1
    return pd.DataFrame(rows)


def _row(d, category, ttype, amount, gst_rate, *, vendor="", customer="",
         department="", method="NEFT", invoice_id="", description="", tag=""):
    return {
        "date": d, "account": ACCOUNT_BY_CATEGORY[category], "transaction_type": ttype,
        "amount": float(amount), "vendor": vendor, "customer": customer,
        "department": department, "category": category, "payment_method": method,
        "invoice_id": invoice_id, "gst_amount": round(float(amount) * gst_rate, 2),
        "description": description, "_anomaly": tag,
    }


def _vendor_payments(rng, ms, vendors, target, n_range=None):
    """Draw payments from a vendor pool until the monthly target is reached."""
    days = business_days(ms)
    rows, total = [], 0.0
    if n_range is not None:
        n = int(rng.integers(n_range[0], n_range[1] + 1))
        picks = rng.choice(len(vendors), size=n)
        raw = np.array([vendors[i].typical * rng.lognormal(0, 0.2) for i in picks])
        raw *= target / raw.sum() if raw.sum() > 0 else 1
        pairs = zip(picks, raw)
    else:
        pairs = []
        weights = np.array([1.0 / (1 + i * 0.15) for i in range(len(vendors))])
        weights /= weights.sum()
        while total < target:
            i = int(rng.choice(len(vendors), p=weights))
            amt = vendors[i].typical * rng.lognormal(0, 0.2)
            pairs.append((i, amt))
            total += amt
    for i, amt in pairs:
        v = vendors[i]
        amt = _round_amount(amt)
        method = str(rng.choice(v.methods))
        if amt >= 200_000 and "RTGS" in v.methods:
            method = "RTGS"
        rows.append(_row(days[int(rng.integers(len(days)))], v.category, "debit", amt,
                         v.gst_rate, vendor=v.name, department=v.department,
                         method=method, description=f"{v.item}, bill {int(rng.integers(1000, 9999))}"))
    return rows


def size_factor(ms: date) -> float:
    """Business size relative to Oct 2024: 1.0 from START on, smaller before (growth phase)."""
    if ms >= START:
        return 1.0
    months_before = (START.year - ms.year) * 12 + START.month - ms.month
    return (1 + PRE_START_GROWTH) ** (-months_before / 12)


def generate(seed: int = 42, months: int = N_MONTHS) -> dict:
    """Generate the synthetic dataset. months=24 (default) is the Review 1 dataset."""
    all_months = month_starts(months)
    rng = np.random.default_rng(seed)
    employees = make_employees(rng)
    by_cat: dict[str, list[Vendor]] = {}
    for v in VENDORS:
        by_cat.setdefault(v.category, []).append(v)

    rows: list[dict] = []
    cust_names = [c[0] for c in CUSTOMERS]
    cust_w = np.array([c[1] for c in CUSTOMERS])
    cust_w = cust_w / cust_w.sum()

    for ms in all_months:
        days = business_days(ms)
        fy27 = ms >= FY27_START
        g = size_factor(ms)
        # ---- Revenue (credits) ----
        revenue = BASE_MONTHLY_REVENUE * g * SEASONALITY[ms.month] * rng.normal(1.0, 0.03)
        if fy27:
            revenue *= FY27_REVENUE_FACTOR
        if (ms.year, ms.month) == REVENUE_SHOCK_MONTH:
            revenue *= REVENUE_SHOCK_FACTOR
        n_inv = int(rng.integers(40, 81))
        shares = rng.dirichlet(np.ones(n_inv) * 4)
        customers = rng.choice(len(cust_names), size=n_inv, p=cust_w)
        for k in range(n_inv):
            amt = _round_amount(revenue * shares[k])
            gst = 0.05 if rng.random() < 0.1 else 0.18
            rows.append(_row(days[int(rng.integers(len(days)))], "Sales", "credit", amt, gst,
                             customer=cust_names[customers[k]], department="Sales",
                             method=str(rng.choice(["NEFT", "RTGS", "UPI", "Cheque"], p=[0.5, 0.25, 0.15, 0.1])),
                             invoice_id=f"SGP/{ms:%y%m}/{k + 1:03d}",
                             description="Corrugated boxes supplied"))
        # ---- Raw materials: scale with revenue ----
        rm_ratio = RAW_MATERIAL_RATIO[1] if fy27 else RAW_MATERIAL_RATIO[0]
        rows += _vendor_payments(rng, ms, by_cat["Raw materials"], revenue * rm_ratio * rng.normal(1, 0.02))
        rows += _vendor_payments(rng, ms, by_cat["Logistics/Freight"], revenue * LOGISTICS_RATIO)
        # ---- Salaries: one payroll debit per department, last business day of the month ----
        pay_day = days[-1]
        for dept, grp in employees.groupby("department"):
            total = grp["monthly_salary"].sum()
            if not fy27:
                total = total / (1 + SALARY_INCREMENT)
            total *= g
            rows.append(_row(pay_day, "Salaries", "debit", _round_amount(total), 0.0,
                             vendor=f"Payroll - {dept}", department=dept, method="NEFT",
                             description=f"Salaries {ms:%b %Y}, {len(grp)} employees"))
        # ---- Rent, utilities ----
        rent = by_cat["Rent"][0]
        rows.append(_row(next_business_day(ms, 4), "Rent", "debit", rent.typical, rent.gst_rate,
                         vendor=rent.name, department=rent.department, method="NEFT",
                         description=f"{rent.item} {ms:%b %Y}"))
        for v in by_cat["Utilities"]:
            amt = v.typical * g * (1.1 if ms.month in (4, 5) else 1.0) * rng.normal(1, 0.06)
            rows.append(_row(next_business_day(ms, int(rng.integers(8, 15))), "Utilities", "debit",
                             _round_amount(amt), v.gst_rate, vendor=v.name, department=v.department,
                             method=str(rng.choice(v.methods)), description=f"{v.item} {ms:%b %Y}"))
        for cat, (target, n_range) in MONTHLY_FIXED.items():
            rows += _vendor_payments(rng, ms, by_cat[cat], target * g * rng.normal(1, 0.1), n_range)

    ledger = pd.DataFrame(rows)
    ledger = _inject_anomalies(ledger, rng, all_months)
    ledger = ledger.sort_values(["date", "transaction_type", "vendor", "customer"], kind="stable").reset_index(drop=True)
    ledger.insert(0, "transaction_id", [f"TXN-{i + 1:06d}" for i in range(len(ledger))])
    truth = ledger.loc[ledger["_anomaly"] != "", ["transaction_id", "_anomaly"]].rename(columns={"_anomaly": "anomaly_type"})
    ledger = ledger.drop(columns="_anomaly")
    ledger["date"] = pd.to_datetime(ledger["date"]).dt.strftime("%Y-%m-%d")
    company = {
        "company_name": COMPANY_NAME,
        "location": "Bhiwandi, Maharashtra",
        "industry": "Corrugated packaging manufacturing",
        "currency": "INR",
        "opening_cash_balance": OPENING_CASH,
        "opening_balance_date": all_months[0].isoformat(),
        "data_through": month_end(all_months[-1]).isoformat(),
        "seed": seed,
        "note": "Synthetic data generated for the CFOX Review 1 prototype." if months == N_MONTHS else
                f"Synthetic {months}-month history generated for the CFOX forecasting model comparison.",
    }
    return {"ledger": ledger[LEDGER_COLUMNS], "ground_truth": truth.reset_index(drop=True),
            "company": company, "employees": employees}


def _inject_anomalies(ledger: pd.DataFrame, rng: np.random.Generator, all_months: list[date]) -> pd.DataFrame:
    """Inject four anomaly types into ~1.5% of debits. Labels go to column _anomaly."""
    debits = ledger[ledger["transaction_type"] == "debit"]
    n_each = max(2, int(round(len(debits) * 0.015 / 4)))
    eligible = debits[~debits["category"].isin(["Salaries", "Rent"])]
    new_rows = []

    # duplicate_payment: same vendor and amount, 1-3 days later, new transaction
    for idx in rng.choice(eligible.index, size=n_each, replace=False):
        r = ledger.loc[idx].to_dict()
        r["date"] = next_business_day(r["date"], int(rng.integers(1, 4)))
        r["_anomaly"] = "duplicate_payment"
        new_rows.append(r)

    # amount_outlier: an existing payment raised to 5-10x the vendor's usual amount
    typical = {v.name: v.typical for v in VENDORS}
    pool = eligible[eligible["vendor"].map(ledger["vendor"].value_counts()) >= 20]
    pool = pool.drop(index=[i for i in pool.index if ledger.at[i, "_anomaly"]])
    for idx in rng.choice(pool.index, size=n_each, replace=False):
        vendor = ledger.at[idx, "vendor"]
        amt = _round_amount(typical[vendor] * rng.uniform(5, 10))
        gst_rate = ledger.at[idx, "gst_amount"] / ledger.at[idx, "amount"]
        ledger.at[idx, "amount"] = amt
        ledger.at[idx, "gst_amount"] = round(amt * gst_rate, 2)
        ledger.at[idx, "_anomaly"] = "amount_outlier"

    # new_vendor_large: a one-off vendor with a large payment
    one_offs = [
        ("Apex Industrial Traders", "Raw materials", "Production", "Board purchase, urgent"),
        ("Unity Engineering Solutions", "Maintenance", "Production", "Machine overhaul advance"),
        ("Sterling Business Advisory", "Professional fees", "Admin", "Consulting fees"),
        ("Rapid Cargo Movers", "Logistics/Freight", "Logistics", "Special freight"),
        ("Galaxy Office Interiors", "Office supplies", "Admin", "Office furniture advance"),
        ("Horizon Marketing Ventures", "Marketing", "Sales", "Promotion advance"),
    ]
    for k in range(n_each):
        name, cat, dept, desc = one_offs[k % len(one_offs)]
        ms = all_months[int(rng.integers(len(all_months)))]
        days = business_days(ms)
        new_rows.append(_row(days[int(rng.integers(len(days)))], cat, "debit",
                             _round_amount(rng.uniform(280_000, 650_000), 1000), 0.18,
                             vendor=name, department=dept, method="RTGS", description=desc,
                             tag="new_vendor_large"))

    # odd_timing: large cash payment on a Sunday or public holiday
    cash_vendors = [v for v in VENDORS if v.category in ("Maintenance", "Logistics/Freight", "Office supplies")]
    odd_days = sorted({d for ms in all_months for d in _month_days(ms) if d.weekday() == 6 or d in PUBLIC_HOLIDAYS})
    for _ in range(n_each):
        v = cash_vendors[int(rng.integers(len(cash_vendors)))]
        d = odd_days[int(rng.integers(len(odd_days)))]
        new_rows.append(_row(d, v.category, "debit", _round_amount(rng.uniform(150_000, 400_000), 500),
                             0.0, vendor=v.name, department=v.department, method="Cash",
                             description=f"{v.item}, cash", tag="odd_timing"))

    return pd.concat([ledger, pd.DataFrame(new_rows)], ignore_index=True)


def _month_days(ms: date) -> list[date]:
    return [ms + timedelta(days=i) for i in range((month_end(ms) - ms).days + 1)]


def write(out_dir: str | Path, seed: int = 42, months: int = N_MONTHS) -> dict:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    data = generate(seed, months)
    data["ledger"].to_csv(out / "ledger.csv", index=False)
    data["ground_truth"].to_csv(out / "ground_truth_anomalies.csv", index=False)
    data["employees"].to_csv(out / "employees.csv", index=False)
    (out / "company.json").write_text(json.dumps(data["company"], indent=2))
    return data


def main(argv: list[str] | None = None) -> None:
    from cfox_engine.formatting import format_inr, format_months

    parser = argparse.ArgumentParser(description="Generate synthetic CFOX MSME data.")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--months", type=int, default=N_MONTHS,
                        help="months of history ending Sep 2026 (default 24 = the Review 1 dataset)")
    parser.add_argument("--out", default="data/")
    args = parser.parse_args(argv)

    t0 = time.perf_counter()
    data = write(args.out, args.seed, args.months)
    elapsed = time.perf_counter() - t0
    ledger = data["ledger"]
    dates = pd.to_datetime(ledger["date"])
    print(f"{data['company']['company_name']}: wrote {len(ledger):,} ledger rows to {args.out} in {elapsed:.1f}s")
    print(f"  months: {dates.dt.to_period('M').nunique()} ({dates.min():%d %b %Y} to {dates.max():%d %b %Y})")
    print(f"  credits: {(ledger.transaction_type == 'credit').sum():,}  debits: {(ledger.transaction_type == 'debit').sum():,}")
    print(f"  injected anomalies: {len(data['ground_truth'])} "
          f"({data['ground_truth']['anomaly_type'].value_counts().to_dict()})")
    print(f"  employees: {len(data['employees'])}")
    try:
        from cfox_engine.analytics import compute_summary

        s = compute_summary(ledger, data["company"])
        print(f"  cash balance: {format_inr(s['cash_balance'].value)}  "
              f"net burn: {format_inr(s['net_burn'].value)}/month  "
              f"runway: {format_months(s['runway_months'].value)}")
    except ImportError:
        pass


if __name__ == "__main__":
    main()
