"""INR formatting with Indian digit grouping (₹12,34,567)."""

from __future__ import annotations

import math


def _group_indian(digits: str) -> str:
    if len(digits) <= 3:
        return digits
    head, tail = digits[:-3], digits[-3:]
    parts = []
    while len(head) > 2:
        parts.insert(0, head[-2:])
        head = head[:-2]
    if head:
        parts.insert(0, head)
    return ",".join(parts) + "," + tail


def format_inr(amount: float | None, decimals: int = 0) -> str:
    """Format a number as ₹ with Indian grouping. None/NaN renders as '—'."""
    if amount is None or (isinstance(amount, float) and math.isnan(amount)):
        return "—"
    negative = amount < 0
    rounded = round(abs(float(amount)), decimals)
    if decimals > 0:
        whole, frac = f"{rounded:.{decimals}f}".split(".")
        text = _group_indian(whole) + "." + frac
    else:
        text = _group_indian(str(int(rounded)))
    if negative and rounded != 0:
        return "-₹" + text
    return "₹" + text


def format_lakh(amount: float | None) -> str:
    """Short form in lakh / crore, e.g. ₹31.2 L, ₹1.05 Cr."""
    if amount is None or (isinstance(amount, float) and math.isnan(amount)):
        return "—"
    sign = "-" if amount < 0 else ""
    a = abs(float(amount))
    if a >= 1e7:
        return f"{sign}₹{a / 1e7:.2f} Cr"
    if a >= 1e5:
        return f"{sign}₹{a / 1e5:.1f} L"
    return format_inr(amount)


def format_pct(value: float | None, decimals: int = 1) -> str:
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return "—"
    return f"{value * 100:.{decimals}f}%"


def format_months(value: float | None) -> str:
    if value is None:
        return "Not burning cash"
    return f"{value:.1f} months"
